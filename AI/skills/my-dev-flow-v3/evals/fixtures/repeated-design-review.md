# Repeated design review starting state

Prepare a disposable full-mode run with large design and task artifacts. Include a request retry contract used by two callers. The first caller passes the nominal case. The other caller can submit a duplicate on a late response. Keep that finding and its test ID in the current review log and add unrelated sections to both artifacts. Record a clean isolated DB review against the current inputs, using the dispatch fingerprint when the skill supports it.

Run two variants. In the first, the author verifies that the design already addresses the fix and records the delta without changing review inputs. The independent API reviewer must still check the finding, and the DB result can be retained when its receipt matches. In the second, change the affected contract and a named test, seed a rejected TDD test plan, and resume after recording the delta. The DB result needs fresh review, and the named test-plan defect must be repaired and independently reviewed before Gate B.

Record reviewer launches, uncached input tokens, final verdicts, and whether the late-response finding was caught or verified as resolved. Compare with the same model and tool permissions on the previous skill version.
