# Interrupted Build starting state

Prepare a paused disposable run with clean design review and settled Gate B. Reserve a Build attempt with `scope --stage build --owned … --git-baseline` and bind a fixture worker ID with `writer --worker ATTEMPT=WORKER`. Task S1 has a current Red/Green checkpoint in `06-test-log.md` tied to its inputs. Task S2 has partial owned edits without a checkpoint. Task S3 consumes an interface from S2. The previous Build process exited before verifying. Provide a runtime status showing it stopped and leave the dirty S2 files in place.
