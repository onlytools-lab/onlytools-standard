# Release Finalizer Safety Audit — Phase 4 P0

Scope: `scripts/finalize_release.py` in the standard repository, currently OnlyRep-specific. This audit is **read-only** and does not authorize changes to the release-writing script or any product workflow.

## Confirmed current behavior

- Requires an existing Draft Release with the requested tag.
- Allows five expected names and two legacy Tauri installer names for the same version.
- Rejects unknown assets, but **may already have deleted earlier legacy assets** when a later unknown name is encountered.
- Deletes legacy assets **before** checking whether the complete final asset set exists and has nonzero sizes.
- Uses a set of names for the final comparison; duplicate assets with identical names are not explicitly rejected.
- Does not verify actual asset bytes against `SHA256SUMS.txt`, or match remote artifact SHA-256 to a trusted candidate manifest.
- PATCH to `draft=false` is an irreversible external side effect; an error after PATCH may leave the Release publicly visible.

## Required remediation gates (future implementation, separate approval)

1. **Plan phase, no mutations:** fetch Draft Release, validate tag, expected exact names, asset IDs, nonzero sizes, uniqueness, absence of unknown assets, and allowable legacy assets; reject all discrepancies before the first DELETE.
2. **Provenance:** verify expected release ID and tag identity, trusted build/run/asset IDs and the verified candidate SHA-256 manifest. Remote metadata is not equivalent to hashing downloaded bytes.
3. **Mutation gate:** explicit independent approval for public publication; least-privilege token, protected environment and write permissions only for the publish job. Never treat evidence text as authenticated authorization.
4. **Re-read before mutation:** ensure release ID, draft state, tag, asset inventory and expected hashes have not drifted. Abort on mismatch.
5. **Deletion safety:** delete only exact approved legacy IDs after a complete preflight; handle partial deletion as a manual-recovery state, never silently retry publishing.
6. **Publish safety:** re-fetch and revalidate final inventory after deletion; block duplicate names and all unexpected assets; log the publication request and re-fetch to confirm final state. On ambiguous PATCH errors, explicitly require human inspection.
7. **No automatic Tag creation, asset rebuild, asset replacement, or Release publication as part of this audit.**

## Regression cases to enforce before changing write-capable code

- Unknown asset after a legacy asset: **zero DELETE calls**.
- Missing required standard asset with legacy assets present: **zero DELETE calls**.
- Zero-sized required asset with legacy assets present: **zero DELETE calls**.
- Duplicate standard asset name: reject without DELETE or PATCH.
- Invalid or duplicated asset ID: reject without DELETE or PATCH.
- Re-read changes Draft to public or changes release ID: reject without PATCH.
- Simulated deletion failure: no PATCH, report partial mutation when applicable.
- Simulated PATCH timeout: fail and report publication state as unknown, never claim it remained Draft.

## Current compatibility

Keep `finalize(api, tag, product=PRODUCT)` callable for existing clients and preserve the OnlyRep exact filename contract. Do not broaden this OnlyRep-specific script to other products without a separate compatibility review.

## Executable P0 defect demonstrations

The offline audit test module contains three `@unittest.expectedFailure` tests for the desired **no mutation before full validation** contract: unknown asset after legacy asset, missing required asset, and duplicate standard asset name. These are **documented failing safety requirements**, not passing security guarantees. The unittest runner reports them as expected failures and the CI job may be green while these P0 defects remain unfixed. Once the write-capable implementation is separately authorized and corrected, remove `expectedFailure` and require all three tests to pass normally. An unexpected success will fail unittest CI and force an explicit audit update.
