# P1 — Release Integrity and Publication Permission Design

Status: **design and offline validation only**. No production release code, workflow permissions, product repository, tag or Release is changed by this proposal.

## Existing boundary

`scripts/finalize_release.py` (OnlyRep-specific) checks Draft/tag identity, five expected asset names, uniqueness, IDs and positive sizes. It can DELETE legacy installer assets and PATCH `draft=false`. It **does not hash remote asset bytes**, authenticate an approval against GitHub environment protections, or guarantee atomicity between API calls.

`schemas/release-evidence.schema.json` records declared SHA-256 digests and approvals, but a syntactically valid record is not proof that the bytes or approver are authentic.

## Proposed integrity contract

1. **Trust anchor:** select an immutable, independently verified build manifest from the approved workflow run and artifact ID. Pin build source SHA, expected names, sizes and SHA-256 values. Do not accept the Release's own uploaded `SHA256SUMS.txt` as the sole trust anchor.
2. **Read-only fetch:** download each expected Release asset by ID as bytes (not the JSON metadata endpoint), stream into SHA-256, compare to the trusted manifest. Apply timeouts, maximum size bounds, and failure-on-redirect-to-untrusted-host rules appropriate for GitHub asset downloads.
3. **Exact inventory:** reject absent, extra, duplicate, empty, or mismatched assets. Validate the manifest itself before hashing; reject duplicate keys and unsafe names.
4. **TOCTOU mitigation:** record release ID, tag, Draft status, asset IDs and digests. Re-fetch inventory immediately before write actions. A second check narrows but cannot eliminate races.
5. **Fail closed:** any download, hash, identity, or manifest failure prevents DELETE and PATCH. On ambiguous API responses, require manual review; never infer the Release stayed Draft.

## Proposed permission boundary

- **Validation job:** `contents: read`, no publish token, no secrets required for offline fixture tests. Save signed or provenance-bound results as immutable CI artifacts.
- **Publish job:** explicit GitHub protected environment with required reviewers; minimal `contents: write` only inside the job after environment approval, restricted to the intended repository and Tag.
- **Authorization:** confirm actual GitHub environment/job approval through platform controls, not free-form `approvals` JSON alone. Treat approval records as audit evidence.
- **Separation:** the validation job must never invoke `delete_asset` or `publish`. The publish job must re-verify trusted manifest and target identity rather than relying solely on an earlier success flag.
- **Recovery:** if DELETE or PATCH has an uncertain outcome, stop automation and require manual state inspection. No automatic retry or recreation of assets.

## Implementation sequence (requires separate approval)

A. Add a pure, offline asset hashing verifier with a strict manifest format and negative tests (tampered bytes, missing/extra/duplicate names, wrong sizes/digests, malformed manifest).

B. Wire a read-only verification job using pinned provenance; validate actual GitHub artifact download behavior in a non-publishing test environment.

C. Propose a separate, protected publication workflow. Review its environment, permissions, tag restrictions and concurrency policy before enabling it.

D. Integrate into `finalize_release.py` only after the above gates and a compatibility assessment of OnlyRep.

## Acceptance criteria

- Offline tests fail on a single-byte change and on a wrong expected SHA-256, and pass for identical verified bytes.
- No network or GitHub credentials in unit tests.
- A public Release cannot be published merely because evidence JSON claims approval.
- The read-only workflow has no write permission and does not create Tag, Draft Release, or public Release.
- Do not describe checksum comparisons as supply-chain authenticity without an independently trusted manifest.
