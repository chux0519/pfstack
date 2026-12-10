---
name: milestone-walkthrough
description: After a milestone's PRs are merged, open (or update) one parent GitHub issue that links the child issues as sub-issues, then post a visual walkthrough of the merged PRs and their commits (Mermaid diagrams GitHub renders inline, optional HTML page via visual-explainer) so a human can review and trace the milestone later. Use when the user says "milestone walkthrough", "里程碑回顾", "parent issue + walkthrough", or a pfstack milestone closes.
---

# Milestone walkthrough

One milestone = one **parent issue**. Its body says what the milestone set out to do and lists every child issue/PR; its comments hold the walkthrough. Everything a reader needs to review or trace the milestone is in that one issue.

## Inputs

- The PRs: numbers, or a search (`--search 'is:pr is:merged merged:>=2026-12-10'`).
- The milestone name and its plan/spec path (e.g. `docs/iterations/<id>/plan.md`).
- An existing parent issue number, if there is one (then update, never duplicate).

## Steps

1. **Facts first.** `python3 <skill>/scripts/collect.py [--repo o/r] PR... > $TMPDIR/facts.json`. It returns merge order, commits with trailers (worker model), files grouped by area, force pushes, conflict/rebase notes, reviewer verification comments (M106) and round counts. Every sentence and diagram node in the walkthrough must trace to a field in it, to a `file:line`, or to a commit. Do not invent rationale; quote the PR body or the plan.
2. **Conflicts are part of the record.** For each PR with `force_pushes > 0` or `conflict_notes`, say what conflicted with what (which earlier PR) and how it was resolved (rebase, merged main, moved code), citing the commit. If the milestone still has unmerged PRs that conflict, resolve them on their branches (rebase or merge main, rerun their tests) before writing; never resolve on `main` directly.
3. **Parent issue.** Title `Milestone: <name>`. Body from `templates/parent_issue.md`: goal (one paragraph, from the plan), outcome chips, a checklist of child issues → PRs with merge commits, the pending items (B/C/D or follow-ups), and links to the plan and the walkthrough comment(s). Attach each child issue as a sub-issue:
   `gh api -X POST repos/<o>/<r>/issues/<parent>/sub_issues -F sub_issue_id=$(gh api repos/<o>/<r>/issues/<child> --jq .id)`
   (already attached → 422, ignore). PRs without an issue are listed in the body only.
4. **Walkthrough comment(s)** from `templates/walkthrough.md`, in this order:
   - **Overview diagram** — what the milestone built: a `flowchart` of the areas/packages touched and how they depend on each other (edges labelled with a verb: `renders`, `feeds bytes to`, `signs with`).
   - **Merge timeline** — a `gitGraph` (or `timeline` when there are many) of merges into main in order, tagging rebases/conflicts.
   - **Numbers** — a small table: PRs, commits, +/− lines, rounds per PR, model per PR; an `xychart-beta` bar of lines per area when it helps.
   - **Per PR** — one `<details><summary>#N title — model, rounds</summary>` block each: what it does in 2–4 bullets, the commits as a walk (`sha` headline → why it matters), a small diagram only when the PR changes a flow (`sequenceDiagram` for protocols, `stateDiagram-v2` for state machines), the verification line (who reran what on which head), and anything left pending.
   - **Review guide** — where a human reviewer should look first (riskiest files, decisions that were made, open questions), each with a link.
   Keep one comment under 60 000 characters; split by batch otherwise ("Walkthrough 1/3").
5. **Validate before posting.** `node <skill>/scripts/check_mermaid.mjs comment.md` must print `0 broken` (first run: `npm install --prefix <skill>/scripts`; behind a proxy add `--proxy/--https-proxy`). GitHub shows a red error box for a broken block, so never post one unchecked.
6. **Scrub.** No secrets, tokens, real host names, IPs, user names or personal emails in the issue: run the project's scrub/denylist if it has one, and read the comment once for them.
7. **Post** with `gh issue create --body-file` / `gh issue comment <parent> --body-file`. To update, edit the existing comment (`gh api -X PATCH repos/<o>/<r>/issues/comments/<id> -F body=@file`) instead of piling up new ones; append a dated "Update" section when the milestone grows.
8. **Optional HTML page** for deeper review: use the vendored visual-explainer (`<pfstack>/vendor/visual-explainer`, MIT) `project-recap` / `diff-review` recipe with the same facts. Save under `docs/iterations/<id>/walkthrough/` in the repo, commit it on a branch + PR like any change, and link it from the parent issue. The Markdown walkthrough stays the source of truth; the page is a companion.
9. Reply to the user with a short TLDR and the parent issue URL.

## Mermaid rules (GitHub)

- Allowed and rendered inline: `flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `gitGraph`, `timeline`, `xychart-beta`, `pie`, `mindmap`, `classDiagram`.
- Quote labels with spaces or punctuation: `A["TerminalCore (SP-02)"]`. Avoid `#`, `;` and unescaped quotes in labels; use `#35;`/`#59;` if needed.
- `gitGraph`: commit ids must be unique; use `commit id: "#311 TerminalCore"`; branches with `branch sp02` / `checkout main` / `merge sp02`.
- ≤ ~25 nodes per diagram. Split rather than shrink.
- Colour only adds to shape or label (`classDef risk stroke-dasharray: 4`), never replaces it.

## Don'ts

- Don't paste raw `git log`; walk it: group, order, explain.
- Don't claim a test result the facts don't contain; say "not rerun".
- Don't close the parent issue until every child is merged or moved out, and the pending list is empty or tracked by issues.
