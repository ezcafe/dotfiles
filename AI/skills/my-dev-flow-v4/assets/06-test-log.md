# Test log

**Result:** pending | success | fail  
**Test path last run:** none | lite | full | skip-review  
**Smoke source:** pending | Build-verify | Smoke-Task  
**Updated:** none
**Verified revision:** none
**Smoke updated:** none
**Smoke revision:** none

## Smoke

## Suite / e2e

## Acceptance evidence

<!-- Canonical parsed revisions live in the header (**Verified revision:** and **Smoke revision:**). Record per-execution state in the table below. -->

| Case from 04 | Required | Command or procedure | Red → Green & boundary check | Outcome and evidence | Paths, contract or fixture exercised | Tested state and environment |
|--------------|----------|----------------------|------------------------------|----------------------|--------------------------------------|------------------------------|

Outcomes: `PASS`, `FAIL`, `BLOCKED`, `NOT RUN`. Preserve prior rows on rerun.

For shared checks, keep one row per execution. On rerun, append a new row under the same check ID with its own evidence reference and capture time. Record the exercised inputs and the tested state for that execution so a reviewer can check freshness after later runs.

## Build checkpoints

Fill as each slice finishes in a multi-slice Build. Include the final command and exit status, or manual procedure and observed result, with an evidence reference.

| Slice ID | Gate B generation | Owned paths and inputs checked | Red / Green or baseline / final evidence | Tested state fingerprint |
|----------|-------------------|--------------------------------|-------------------------------------------|--------------------------|

## Plan corrections

| Correction ID | Affected slice or check IDs | Original instruction | Repo evidence | Chosen correction, rationale, and consequence if wrong |
|---------------|-----------------------------|----------------------|---------------|-------------------------------------------------------|

## Failure investigations

| Stage and attempt | Command or procedure, failure and evidence | Classification | Hypothesis, check and result |
|-------------------|--------------------------------------------|----------------|------------------------------|
