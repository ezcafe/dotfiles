# Example: Has flip drops `skip-review`

**Scenario:** A task starts as `Mode: simple`, `Review profile: skip-review`, and all four `Has` flags `no`. During `design-phase`, the subagent discovers a new API endpoint (`proposed Has: UI=no API=yes DB=no auth/PII/schema=no`, not tiny).

The parent applies **all 5 steps** of the Has flip in [lenses.md](../lenses.md) in the same turn:

1. **Drop `skip-review` → `lite`:** Mandatory (do not ask Decision N).
2. **Switch Gate B → `blocking`:** Because `Has API` flipped to `yes`, Gate B can no longer auto-approve. *(Note: if only `Has UI` had flipped to `yes`, `skip-review` would still drop to `lite`, settle gen would still bump, and `03a` would still reset—but Gate B would remain `auto` because `API=DB=auth=no`.)*
3. **Bump `Gate B settle gen` (+1):** Increment from `0` to `1` and clear any old `Gate B approved`, `Build armed`, or `gate-b auto` tokens.
4. **Record Note:** Add `has-flip — API=yes — gen:1` to `Notes`.
5. **Reset `03a` and re-verify:** Set `03a-design-review-log.md` to `pending` so prior `clean` does not count:
   - In **Mode `simple`:** route to `design-verify-phase`, which writes `03a-api-contract-review.md` and `03a-design-review-log.md` (never launch standalone `api-contract-review` under Mode `simple`).
   - In **Mode `full`:** route to `api-contract-review` first, then `design-review`.

**Never:** keep `skip-review`, build on a pre-flip Gate B settle, or treat overall `03a-design-review-log.md` `clean` as enough when a required Isolated `03a-api` / `03a-db` file is still unpaid.
