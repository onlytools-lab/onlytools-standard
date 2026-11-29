# Release Evidence Validator (P0 phase 3)

Use `python scripts/validate_release_evidence.py path/to/evidence.json --stage candidate` to check structural evidence before release planning. Supported stages: `candidate`, `draft`, `public`.

This is **read-only structural/semantic validation**, not GitHub state verification or an approval mechanism. It does not authenticate approvers, verify remote asset bytes, compare Git trees, run installer tests, or publish. Stage approval fields record references to externally verifiable human decisions; strings alone do not grant permission.

A record identifies the build source SHA separately from the Tag target SHA, original build run/artifact IDs, exact asset name/size/SHA256, checks and stage-specific approval references. If SHAs differ, include `sourceTagDivergence.reviewedPaths` and `riskAcceptance`. `WAIVED` checks require reason and approver; `FAIL` blocks every stage and `NOT_RUN` blocks Draft/Public stages.

Schema: `schemas/release-evidence.schema.json`. The Python validator executes Draft 2020-12 JSON Schema validation using the pinned `jsonschema==4.23.0` dependency, followed by cross-field semantic checks. Install with `python -m pip install jsonschema==4.23.0`. Cryptographic/remote provenance verification remains separate follow-up work.

OnlyCut and OnlyRep tests use **synthetic fixtures**, not actual historical binary bytes or proof of historical approvals. This workflow must not be used as a substitute for independent final release verification.

## Safety interpretation

A PASS from this command means only that the implemented semantic checks accepted the supplied JSON. It includes full JSON Schema checks and implemented cross-field semantic rules, but is **not** proof that any named approver granted permission. Before Tag/Draft or public publication, a human must independently verify the approval record against its original source, the exact authorized operation, target SHA and release asset set. Never use this tool's exit status alone as a write/publish gate.
