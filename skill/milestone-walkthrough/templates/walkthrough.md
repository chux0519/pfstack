# Walkthrough: <milestone>

> Facts: `collect.py` on <date>, PRs <list>. Every claim links to a PR, commit or file.

## 1. What was built

```mermaid
flowchart LR
  A["Area A (#PR)"] -->|verb| B["Area B (#PR)"]
```

## 2. Merge timeline

```mermaid
gitGraph
  commit id: "base"
  branch b1
  commit id: "#PR1 title"
  checkout main
  merge b1
```

## 3. Numbers

| PR | Area | +/− | Commits | Rounds | Model |
|---|---|---|---|---|---|

## 4. PR by PR

<details><summary><b>#PR title</b> — model, n rounds</summary>

- What: …
- Commit walk:
  1. `sha` headline — why it matters
- Verified: <who reran what on which head>
- Pending: …

</details>

## 5. Review guide

1. Start at <file> — <why>.
2. Decisions made: <decision> (<link>).
3. Open questions: …
