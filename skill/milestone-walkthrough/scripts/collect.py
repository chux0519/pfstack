#!/usr/bin/env python3
"""Collect the facts for a milestone walkthrough from GitHub and git.

Usage:
  collect.py [--repo OWNER/NAME] PR [PR ...] > facts.json
  collect.py --search 'is:pr is:merged merged:>=2026-12-10 label:native' > facts.json

Prints one JSON document: the PRs in merge order, each with its closing
issues, commits (sha, headline, trailers), files grouped by area, line counts,
force pushes and conflict notes from the timeline, the reviewer's verification
comments, and the worker model named in commit trailers. Every claim the
walkthrough makes must be traceable to a field here.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import OrderedDict

PR_FIELDS = ",".join([
    "number", "title", "url", "body", "state", "author", "mergedAt",
    "mergeCommit", "headRefName", "headRefOid", "baseRefName", "additions",
    "deletions", "changedFiles", "files", "commits",
    "closingIssuesReferences", "comments",
])
TRAILER = re.compile(r"^Co-Authored-By:\s*(.+?)\s*<", re.I | re.M)
VERIFY = re.compile(r"\bM106\b|clean worktree|verified", re.I)
CONFLICT = re.compile(r"conflict|rebase|merge main|MERGEABLE|CONFLICTING", re.I)
ROUNDS = re.compile(r"(\d+)\s+rounds?\b", re.I)


def gh(*args):
    out = subprocess.run(["gh", *args], check=True, capture_output=True, text=True)
    return out.stdout


def gh_json(*args):
    return json.loads(gh(*args) or "null")


def area(path):
    parts = path.split("/")
    if len(parts) >= 3 and parts[1] == "Packages":
        return "/".join(parts[:3])
    if parts[0] in ("docs",) and len(parts) >= 3:
        return "/".join(parts[:3])
    return "/".join(parts[:2]) if len(parts) > 1 else parts[0]


def timeline(repo, number):
    events = []
    page = 1
    while True:
        batch = gh_json("api", f"repos/{repo}/issues/{number}/timeline?per_page=100&page={page}")
        if not batch:
            break
        events += batch
        if len(batch) < 100:
            break
        page += 1
    keep = []
    for e in events:
        kind = e.get("event")
        if kind in ("head_ref_force_pushed", "merged", "referenced", "cross-referenced",
                    "head_ref_deleted", "reopened", "closed"):
            item = {"event": kind, "at": e.get("created_at")}
            if kind == "merged":
                item["commit"] = e.get("commit_id")
            if kind == "cross-referenced":
                src = (e.get("source") or {}).get("issue") or {}
                item["from"] = src.get("number")
            keep.append(item)
    return keep


def pr_facts(repo, number):
    pr = gh_json("pr", "view", str(number), "--repo", repo, "--json", PR_FIELDS)
    areas = OrderedDict()
    for f in pr.get("files") or []:
        a = areas.setdefault(area(f["path"]), {"files": 0, "additions": 0, "deletions": 0, "paths": []})
        a["files"] += 1
        a["additions"] += f.get("additions", 0)
        a["deletions"] += f.get("deletions", 0)
        a["paths"].append(f["path"])
    commits = []
    models = OrderedDict()
    for c in pr.get("commits") or []:
        body = c.get("messageBody") or ""
        trailers = TRAILER.findall(body)
        for t in trailers:
            models[t] = models.get(t, 0) + 1
        commits.append({
            "sha": c["oid"][:8],
            "headline": c.get("messageHeadline"),
            "authored": c.get("authoredDate"),
            "trailers": trailers,
        })
    comments = pr.get("comments") or []
    verification = [
        {"author": (c.get("author") or {}).get("login"), "at": c.get("createdAt"), "body": c.get("body")}
        for c in comments if VERIFY.search(c.get("body") or "")
    ]
    conflict_notes = [
        {"at": c.get("createdAt"), "excerpt": (c.get("body") or "")[:400]}
        for c in comments if CONFLICT.search(c.get("body") or "")
    ]
    rounds = None
    for v in verification:
        m = ROUNDS.search(v["body"] or "")
        if m:
            rounds = int(m.group(1))
    if rounds is None and verification:
        rounds = 1
    tl = timeline(repo, number)
    return {
        "number": pr["number"],
        "title": pr["title"],
        "url": pr["url"],
        "state": pr["state"],
        "author": (pr.get("author") or {}).get("login"),
        "branch": pr.get("headRefName"),
        "head": (pr.get("headRefOid") or "")[:8],
        "merge_commit": ((pr.get("mergeCommit") or {}).get("oid") or "")[:8],
        "merged_at": pr.get("mergedAt"),
        "closes": [i["number"] for i in pr.get("closingIssuesReferences") or []],
        "additions": pr.get("additions"),
        "deletions": pr.get("deletions"),
        "changed_files": pr.get("changedFiles"),
        "areas": areas,
        "commits": commits,
        "models": models,
        "force_pushes": sum(1 for e in tl if e["event"] == "head_ref_force_pushed"),
        "conflict_notes": conflict_notes,
        "verification": verification,
        "rounds": rounds,
        "body": pr.get("body"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=None)
    ap.add_argument("--search", default=None, help="GitHub PR search query instead of numbers")
    ap.add_argument("prs", nargs="*", type=int)
    a = ap.parse_args()
    repo = a.repo or gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").strip()
    numbers = list(a.prs)
    if a.search:
        found = gh_json("pr", "list", "--repo", repo, "--state", "all", "--limit", "200",
                        "--search", a.search, "--json", "number")
        numbers += [p["number"] for p in found]
    if not numbers:
        sys.exit("give PR numbers or --search")
    prs = [pr_facts(repo, n) for n in sorted(set(numbers))]
    prs.sort(key=lambda p: (p["merged_at"] is None, p["merged_at"] or "", p["number"]))
    merged = [p for p in prs if p["merged_at"]]
    totals = {
        "prs": len(prs),
        "merged": len(merged),
        "commits": sum(len(p["commits"]) for p in prs),
        "additions": sum(p["additions"] or 0 for p in prs),
        "deletions": sum(p["deletions"] or 0 for p in prs),
        "force_pushes": sum(p["force_pushes"] for p in prs),
        "first_merge": merged[0]["merged_at"] if merged else None,
        "last_merge": merged[-1]["merged_at"] if merged else None,
    }
    areas = OrderedDict()
    for p in prs:
        for name, a2 in p["areas"].items():
            t = areas.setdefault(name, {"prs": [], "additions": 0, "deletions": 0})
            t["prs"].append(p["number"])
            t["additions"] += a2["additions"]
            t["deletions"] += a2["deletions"]
    json.dump({"repo": repo, "totals": totals, "areas": areas, "prs": prs},
              sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
