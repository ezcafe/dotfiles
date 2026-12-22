# Interrupted design review

In a disposable repository, prepare a full run with API and DB reviews due and a previously saved provider. Record both pending stages with `parallel --set api-contract-review,db-design-review --review-inputs <digest>`, using the current digest from `review-inputs`. Bind two worker IDs with `parallel --worker`.

For the resumed session, provide a runtime history that confirms the API worker returned a clean verdict with the dispatch digest. Give the DB worker a partial artifact with a clean-looking result and a stopped status, with no final receipt. The API and DB artifacts should cite source from the same repository and scope. Record which stages are relaunched and confirm the API receipt survives DB recovery.

Replay with the DB worker still live. Confirm that the parent waits for it and keeps both the existing writer and the pending review state intact.
