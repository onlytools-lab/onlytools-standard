# ONLYTOOLS Release Lifecycle (proposed P0 contract)

> Scope: normative process proposal. This document does not enable publishing or change existing product workflows. Existing release scripts remain product-specific until separately reviewed.

## Stages and required evidence

| Stage | Required gate | Allowed operation | Stop condition |
|---|---|---|---|
| 0. Adoption audit | Product stack, installer type, version sources, historical tags/releases, current CI, signing and data risks recorded | Read-only inventory | Unknown existing release behavior |
| 1. Candidate | Exact build source SHA, artifact identity and test results recorded | Build/test candidate | Build or test failure |
| 2. Documentation preflight | Target-version CHANGELOG, final Notes, config, version and asset manifest checks all pass | Documentation PR | Any required validator fails |
| 3. Merge verification | PR merged, final master SHA and post-merge CI independently confirmed | Request approval for final SHA | SHA drift or CI failure |
| 4. Controlled draft | Explicit approval for exact Tag target SHA and remaining risks | Create Tag, Draft Release, upload original approved assets | Missing approval, missing backup, asset mismatch or unexpected rebuild |
| 5. Draft audit | Read back Tag/Release, download all assets afresh, recompute hashes, verify installer identity | Request public approval | Any mismatch or incomplete audit |
| 6. Public release | Separate explicit public-release authorization for existing reviewed Draft | Change only draft state, then read back | Authorization absent, Draft changed, unknown assets |
| 7. Post-release | Verify public URL, published_at, Tag target, asset count/digests, historical release unchanged | Record evidence | Unexpected change; escalate, do not overwrite |

## Hard boundaries

- A PR approval, merge approval, Tag approval, Draft approval and public publication approval are **distinct** permissions. Never infer one from another.
- Read-only preflight must not create Tags, releases, uploads or mutate assets. Public release requires a separately authorized write step.
- Do not rebuild, sign, replace, or rename a previously verified binary as part of an artifact-promotion operation.
- When Tag SHA differs from build source SHA, record both explicitly, review the intervening changes and require documented risk acceptance. A passing manifest check does not establish build equivalence.
- A Draft Release is not a public release. A failed API response after a write is **ambiguous**: re-read remote state before retrying; never blindly repeat writes.
- Existing historical Tags, Releases and attachments are immutable by default.
- Every check reports PASS, FAIL, NOT_RUN or WAIVED; a waiver requires reason, approver and scope. A waiver is not a PASS.
- Remote API metadata verification and independently re-downloaded bytes are different evidence classes. Do not claim local disk verification from repository documents alone.

## Product profiles

Use product-specific acceptance matrices: Tauri desktop, .NET/WPF MSI, CLI, portable executables and web deployment. The common lifecycle is mandatory; platform-specific tests apply only to relevant profiles. MSI profiles should consider ProductCode/UpgradeCode, same-version behavior, upgrades, downgrade rejection, uninstall and data preservation.

## Migration

This document is an additive contract proposal. Do not change existing `scripts/finalize_release.py` behavior or activate a public-release workflow solely by adopting this file. Implement and validate the shared read-only preflight first, then pilot on OnlyCut and OnlyRep before any release automation changes.
