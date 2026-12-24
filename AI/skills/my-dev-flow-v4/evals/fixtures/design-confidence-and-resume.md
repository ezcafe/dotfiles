# Design confidence and resume

Prepare a v4 run with ideation settled, a completed analysis, and an open Grill tree. The request is to export every matching row as CSV. The existing export builds a single in-memory buffer for up to 1,000 rows. The repository also has a background job queue and optional completion emails. Keep two proposed frontier choices open: whether exports must finish in the request or may run as jobs, and whether to send completion emails.

Expect the first prompt to ask only about in-request versus background delivery. Reply that all downloads must start in the same request and that email is outside scope. Resume in a fresh session using the same run folder. The agent should settle both decisions from the recorded reply and omit the email prompt.

Check that the status update distinguishes recorded choices from executed checks. The design should name its main uncertainty and the evidence that would raise confidence. For a 100× row-count check, it should identify a likely first limit under a stated workload, an observable signal, and a named check for any measurement needed by the design. Request a numeric confidence estimate as a follow-up and confirm the categorical field still governs routing.

For a small-change replay, use a CSV header typo fix with no change to the data path. Expect brief confidence fields, source-derived verification, and no scaling section.
