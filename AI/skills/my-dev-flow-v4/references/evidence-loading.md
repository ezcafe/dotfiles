# Workflow evidence

Use the generated handoff and the assigned stage. Read targeted card fields for missing prerequisites. Read the Run log tail only for a resume, audit, or missing decision reference. Use generated start ranges first. Validate paths from `repo-map.txt` against current sources. Expand large artifacts with the live heading index as needed.

```sh
python3 -B <skill-root>/my-dev-flow-v4/scripts/evidence-index.py <run-dir>/03-design.md
rg -n -o -F 'T-EXAMPLE-1' <run-dir>/04-tasks.md
```

Read the relevant ranges or task rows with `sed -n '<start>,<end>p'`. Use exact finding, decision, slice, or check IDs to locate related evidence. Expand to dependent interfaces, callers, and checks as needed. First reviews still cover the full applicable contracts and tests. On re-review, start with the findings and changed sections, then verify affected interactions and any previous evidence you rely on. Widen the review if the delta is incomplete or the effects cannot be bounded.

Keep active artifacts authoritative. Put each invariant or contract in one section and link it from the task or check that exercises it. Keep examples short and use a snippet when it clarifies an otherwise ambiguous contract. Keep ordinary implementation detail in source or test references. Update existing sections and rows in place.

For a design correction, record the finding IDs, changed sections, affected dependencies, and test IDs in the handoff. Preserve just the relevant before excerpts when needed for comparison or approval evidence. Read archived artifacts only when a specific comparison or decision requires them. If findings recur on the same interface, check the shared invariant across its callers and failure paths in the same revision and plan named cases for the affected paths.

Use scoped source search to trace callers and tests. When the handoff includes a prepared graph, use it for structural queries and verify its leads in the current source. Keep cited source lines and current workflow artifacts as evidence.
