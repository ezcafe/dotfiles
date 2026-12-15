# Optional mechanical sweep

Use only for a large repetitive change across many sites:
1. Inventory sites/files from disk and group by dependency.
2. When replacements are fully determined, preview via existing patch tooling requiring one unique match per site (stop on missing/ambiguous matches; prefer whole-patch verification before writing).
3. Inspect the resulting diff, surface partial writes before retrying, run normal TDD + Verify, and leave work uncommitted until Gate C.
