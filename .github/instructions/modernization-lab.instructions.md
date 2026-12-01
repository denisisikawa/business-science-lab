---
applyTo: "modernization-lab/**"
---

This is an independent public demonstration using synthetic data only.
Never import employer code, prompts, configuration, datasets or architecture.
Do not claim a customer deployment, business result or measured AI productivity.
Keep the local service loopback-only and standard-library Python 3.11 compatible.
Preserve request-key deduplication, optimistic versions and transactional state/events.
Do not add real notifications or cloud calls to the local worker.
Graph credentials belong to an authorized host; never put secrets in code, logs or prompts.
Label cloud recipes and adapters separately from locally executed features.
For a change, describe the contract, failure behavior and public reference first.
Run `python -m unittest discover -s modernization-lab/tests -v` from repository root.
Run `npm test` and `npm run build` inside modernization-lab after frontend changes.
Use tests that detect duplicate effects, stale edits, malformed input and failure handling.
Report what ran and what remains unverified; inspect the diff before committing.
Credit named individuals only with verified facts and their consent to the wording/channel.
