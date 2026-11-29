# ONLYTOOLS Release Provenance and Asset Promotion (proposed P0 contract)

## Required identity

Record `version`, `tag`, `tagTargetSha`, `buildSourceSha`, `buildRunId` or equivalent provenance, source artifact ID, exact asset names, sizes and SHA-256 digests, signing state, and test evidence. Source identifiers must not be inferred from the release Tag.

## Promotion of original bytes

A verified candidate may be promoted to a Draft Release **without rebuilding**. Before promotion:
1. Verify exact approved Tag target and successful post-merge CI.
2. Confirm no conflicting Tag/Release exists, or stop for explicit reconciliation.
3. Verify original archive and each contained file against a recorded manifest.
4. Check backups according to the project's declared recovery policy. Distinct physical disks on one host are not offsite backups.
5. Require explicit authorization to create Tag and Draft, distinct from public-release authorization.

After upload, download each Release asset to a fresh directory, recompute size and SHA-256, verify any applicable package metadata, and compare with the approved manifest. An API digest is useful remote evidence but does not replace independently hashing downloaded bytes.

## Source/Tag divergence

If `buildSourceSha != tagTargetSha`, record the exact difference, review changed paths against the product/build inputs and document accepted residual risk. Never label the Tag as the binary's build source. If material build inputs changed, stop and request a new candidate or explicit documented disposition.

## Asset policy

Asset names are **declared per product/release**, not inferred solely from version-bearing filenames. An approved `CutPic-Setup-x64.msi` is valid even though its name lacks `v1.0.1`; an unapproved name is not. Require an exact set of assets, positive sizes and expected SHA-256; reject missing, extra or changed files.

## Example: OnlyCut v1.0.1

- Tag target: `6464a18aa122c1365a4f57802a703c62c4bddea5`.
- Original MSI build source: `8715a40208114f0b444245e2010fc4cea47db963` (different, disclosed).
- Original Actions artifact ID: `15260753305`.
- MSI: `CutPic-Setup-x64.msi`, 52610127 bytes, SHA-256 `5aab9b685b8c65c703eb61b80c219c20b977c8104fd8dedcd9be1c36d653886a`.
- Other original assets: `SHA256SUMS.txt`, `candidate-manifest.json`, `msi-metadata.json`.
- This example is historical evidence, **not** a command to recreate or overwrite the published Release.

The schema and automated validators for this contract are separate follow-up work; documentation alone does not enforce it.
