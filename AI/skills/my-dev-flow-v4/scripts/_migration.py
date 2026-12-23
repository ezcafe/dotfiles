"""Explicit, reviewed revision transitions. Never infer compatibility from a version label."""
import json
import os
from pathlib import Path
import tempfile

from _card_lib import (WORKFLOW_ID, append_run_log, binding_error, card_json_object,
                       parse_card, set_field, skill_revision, write_lines)
from _workers import active_workers

# Only add a source revision after checking card schema, gate and receipt semantics.
COMPATIBLE = {
    "9a58e3fe97ea2c291d3f780b54b5cdb8b3365096baa6f7104bc826b9797709ca": "4.1",
    "618c55439ebd2400d241d08abc92fab0c42452878800c984b3819f613ffb7c55": "4.0",
}
VERSION = "4.2"


def migrate(args, router):
    card = args.run_dir / "00-run.md"
    if card.is_symlink() or not card.is_file():
        raise SystemExit("Migration requires the original run card")
    original = card.read_bytes()
    lines = original.decode("utf-8").splitlines()
    fields, _ = parse_card("\n".join(lines))
    if (fields.get("workflow") != WORKFLOW_ID or fields.get("acceptance schema") != "2"
            or fields.get("model policy") != "required" or fields.get("status") not in {"running", "paused"}):
        raise SystemExit("Expected an active, bound v4 schema 2 card")
    binding = card_json_object(fields, "run binding")
    old = binding.get("skill_revision")
    if not isinstance(old, str) or old not in COMPATIBLE:
        raise SystemExit("No reviewed migration from this revision. Resume with the original skills.")
    if active_workers(fields) or fields.get("pending parallel") != "none":
        raise SystemExit("Reconcile outstanding workers on the original revision before migrating")
    if fields.get("gate c execution", "none") != "none" or fields.get("gate c approved", "none") != "none":
        raise SystemExit("Finish or reconcile the existing delivery on its original skill revision")
    new = skill_revision()
    updated = set_field(lines, "Run binding", json.dumps(dict(binding, skill_revision=new)))
    candidate, _ = parse_card("\n".join(updated))
    if mismatch := binding_error(args.run_dir, candidate):
        raise SystemExit(mismatch)
    if {**candidate, "run binding": fields["run binding"]} != fields:
        raise SystemExit("Unexpected card changes during migration")
    route = router.evaluate(args.run_dir, card_text="\n".join(updated))
    if route["validation_errors"] or route["phase"] == "safety":
        raise SystemExit(f"Migration could not validate the candidate: {route['reason']}")
    out = dict(ok=True, action="migrate", compatible=True, applied=False,
               previous=old, current=new, version=VERSION, route=route)
    if not args.apply:
        return out
    if args.from_revision != old:
        raise SystemExit("Supply --from-revision with the exact previous revision from the preview")
    if card.read_bytes() != original:
        raise SystemExit("Card changed since validation. Preview again.")
    with tempfile.NamedTemporaryFile(dir=card.parent, prefix=".before-migration-", suffix=".md",
                                     delete=False) as backup:
        backup.write(original)
        backup.flush()
        os.fsync(backup.fileno())
    updated = append_run_log(updated, f"Skill migration · {COMPATIBLE[old]} {old} → {VERSION} {new}")
    write_lines(card, updated)
    return dict(out, applied=True, backup=str(Path(backup.name)))
