# ONLYTOOLS Release Asset Naming Policy v1.0

- Status: Proposed — design review required
- Scope: New GitHub Release assets for ONLYTOOLS Windows desktop products
- Applies to: ONLYTOOLS Standard v2.x and all product repositories after explicit adoption
- Policy decision: Mandatory versioned names; fixed `windows-x64` target; grandfather existing historical assets
- This document is a design proposal. It does not authorize renaming, rebuilding, uploading, tagging, or publishing any product artifact.

## 1. Normative decisions

The following decisions are mandatory for every newly created product Release after the product adopts this policy:

1. Every uploaded Release asset MUST include the product slug, artifact type, full release version, platform, architecture, and extension.
2. The platform token MUST be `windows`; the architecture token MUST be `x64`.
3. The release version in every asset filename MUST exactly match the Git tag version and the Release version after removing the leading `v`.
4. Product slug, artifact type, and extension MUST use lowercase ASCII.
5. Historical Releases and their existing asset names are grandfathered. They MUST NOT be renamed, replaced, rebuilt, or re-uploaded merely to satisfy this policy.
6. A historical exception MUST be exact and scoped to a historical tag and exact asset identity. It MUST NOT waive naming checks for a new Release.
7. New Release assets MUST NOT use arbitrary names, unregistered artifact types, unregistered extensions, or ad-hoc suffixes.

The policy is intentionally fixed to Windows x64. Supporting another platform or architecture requires a reviewed policy revision and coordinated configuration/schema/validator/test updates; product teams and AI agents MUST NOT invent new tokens locally.

## 2. Canonical filename grammar

Canonical form:

```text
<product-slug>-<artifact-type>-v<version>-windows-x64.<extension>
```

Examples:

```text
onlyrep-setup-v0.7.2-windows-x64.exe
onlycut-setup-v1.0.2-windows-x64.msi
onlycut-portable-v1.0.2-windows-x64.zip
onlycut-checksums-v1.0.2-windows-x64.txt
onlycut-manifest-v1.0.2-windows-x64.json
onlycut-build-metadata-v1.0.2-windows-x64.json
```

These are illustrative filenames only. They do not assert that the products currently provide those assets or versions, and do not authorize a release.

### 2.1 Version grammar

- Use the complete SemVer version without the leading `v` in the version source and with a literal `v` prefix in the filename.
- Stable example: `v1.0.2`.
- Pre-release example, when the product's release policy supports it: `v1.0.2-rc.1`.
- Do not truncate versions to major/minor, omit patch, use dates as versions, or include a build number not present in the approved release version.
- Build metadata in SemVer (the `+...` portion) is not permitted in Release asset filenames in policy v1.0. If a product needs it, revise this policy rather than inventing escaping rules.
- The validator MUST compare the parsed filename version to the approved release version exactly.

### 2.2 Product slug

The slug MUST come from the product's canonical `onlytools.config.json` value. It MUST NOT be inferred from repository display names, legacy product names, or the human-facing Release title.

### 2.3 Artifact type and extension registry

Policy v1.0 starts with this closed registry:

| Artifact type | Allowed extensions | Purpose |
|---|---|---|
| `setup` | `.msi`, `.exe` | Installable Windows package |
| `portable` | `.zip`, `.7z` | Portable distribution |
| `symbols` | `.zip` | Debug symbols, when intentionally distributed |
| `checksums` | `.txt` | SHA-256 checksum list |
| `manifest` | `.json` | Machine-readable release asset manifest |
| `build-metadata` | `.json` | Build metadata intended for distribution |

The generic `archive` type is intentionally excluded because it does not communicate the asset's purpose. A new type or extension requires a policy change and corresponding schema, validator, tests, and documentation updates.

Each `artifact-type + extension` pair MAY appear at most once per Release. A Release MUST NOT publish two different `.msi` setup packages under the same canonical name. If a future product requires multiple variants of one type, the policy must define a controlled variant token before those variants are published; arbitrary suffixes are not allowed.

A product MUST publish only artifact types it actually produces. This policy does not require every product to produce portable packages, symbols, or build metadata.

## 3. Exact Release asset-set contract

The actual uploaded Release asset set MUST equal the declared asset set. No undeclared extra file is permitted.

The following checks are mandatory:

- Every filename matches the canonical grammar.
- Every product slug matches the product configuration.
- Every asset version matches the approved tag/Release version.
- Every platform and architecture token is exactly `windows-x64`.
- Every type-extension pair is in the registry.
- There are no duplicate asset names or duplicate type-extension pairs.
- The Release manifest's payload entries match the actual payload files exactly.
- Every payload entry contains the exact filename, byte size, and lowercase SHA-256 digest.
- Downloaded Release bytes MUST be re-hashed during post-upload verification and compared with the manifest.

### 3.1 Manifest and checksum self-reference rules

To avoid circular hashes:

- Payload assets are the installable/portable packages, symbols, and any distributed build-metadata files.
- The `checksums` file lists SHA-256 values for payload assets only. It MUST NOT list itself or the manifest.
- The `manifest` describes every payload asset and records the canonical checksums filename. It MUST NOT attempt to contain its own hash or its own size.
- The complete expected Release asset set is the payload assets plus exactly one manifest and exactly one checksums file.
- If a product has no payload assets, it MUST NOT publish an empty manifest/checksum pair; the Release workflow must stop and report the invalid release plan.

This means the manifest and checksum file are control assets, while the manifest's own downloaded bytes are verified by the independent post-upload audit record rather than by a self-referential hash.

## 4. Configuration contract

The product's `onlytools.config.json` is the canonical source for the product slug and release naming policy. The proposed configuration shape is:

```json
{
  "release": {
    "assetNaming": {
      "policyVersion": 1,
      "versionRequired": true,
      "platform": "windows",
      "architecture": "x64",
      "allowedTypes": {
        "setup": ["msi", "exe"],
        "portable": ["zip", "7z"],
        "symbols": ["zip"],
        "checksums": ["txt"],
        "manifest": ["json"],
        "build-metadata": ["json"]
      }
    }
  }
}
```

This is a proposed shape, not an instruction to copy it verbatim. The current repository schema and existing product configuration structures MUST be inspected before implementation. Do not replace existing `release.assetNaming` fields or discard existing values; merge the new contract compatibly.

The schema SHOULD enforce:
- `policyVersion` is the integer `1`;
- `versionRequired` is the boolean `true`;
- `platform` is the constant `windows`;
- `architecture` is the constant `x64`;
- artifact types and extensions use the closed registry;
- unknown configuration keys follow the repository's established forward-compatibility policy.

The schema validates configuration structure. It does not, by itself, validate actual filenames or file bytes.

## 5. ODS and CI validation responsibilities

The ODS validator SHOULD expose a focused command such as:

```text
python scripts/ods.py validate-assets --version 1.0.2 --tag v1.0.2 --manifest <path> --assets-dir <path>
```

The exact CLI syntax must be aligned with the existing ODS conventions during implementation. The validator must be deterministic and must not modify files.

Required validation layers:

1. **Configuration validation:** validate the asset policy configuration against the canonical JSON Schema.
2. **Filename validation:** parse every planned asset filename and validate product slug, artifact type, version, platform, architecture, and extension.
3. **Release identity validation:** compare filename version with the approved tag and Release version.
4. **Manifest validation:** compare the declared payload list with the actual payload inventory.
5. **Integrity validation:** verify exact byte sizes and SHA-256 digests from actual file bytes.
6. **Remote Release validation:** after upload, download each asset into a clean directory and repeat the byte-level checks against the approved manifest and expected asset set.

Failure of any mandatory check MUST fail the release gate. A warning-only mode may be used for local migration inventory, but MUST NOT be used by the formal release workflow.

## 6. Historical grandfather policy

Existing published Releases are immutable historical records for purposes of this policy.

- Existing OnlyCut v1.0.1 asset names remain unchanged.
- Existing OnlyRep releases remain unchanged.
- No historical asset is renamed, deleted, overwritten, rebuilt, or re-uploaded to achieve naming compliance.
- Historical audits may record a grandfathered result such as `LEGACY_ACCEPTED`; they must not report those names as compliant with the new grammar.

If an explicit legacy registry is needed, its entries MUST include:
- repository/product slug;
- exact historical tag;
- exact original asset filename;
- exact SHA-256 where bytes are available;
- reason for grandfathering;
- evidence/reference to the historical Release.

The registry MUST be read-only during normal release execution. A legacy entry MUST only match the exact historical tag and asset identity. A new tag or version MUST never inherit a legacy exemption. There is no wildcard exemption and no repository-wide `allowLegacyNames=true` switch.

## 7. Migration and rollout

Recommended rollout:

1. Approve this policy design.
2. Implement the JSON Schema additions, ODS validator, and positive/negative tests in ONLYTOOLS Standard on an isolated branch.
3. Validate the implementation against fixtures for OnlyRep and OnlyCut, including the historical OnlyCut v1.0.1 filename as a legacy-only case.
4. Integrate the policy into the Standard CI and release preflight workflows.
5. Update product configurations and workflows through separate Draft PRs.
6. Run each product's existing CI and release preflight in non-publishing mode.
7. Make the policy effective for each product's first new Release after that product's explicit adoption.
8. Preserve all previously published Releases and assets without modification.

Do not silently apply the policy retroactively to historical Releases. Do not rename OnlyCut v1.0.1 assets as part of adoption.

## 8. Required regression test matrix

Positive cases:
- valid `setup` MSI and EXE names;
- valid `portable` ZIP and 7Z names;
- valid `checksums`, `manifest`, and `build-metadata` names;
- supported SemVer pre-release name if pre-releases are enabled for that product;
- a Release with one payload, one manifest, and one checksum file.

Negative cases:
- missing version;
- wrong version, product slug, platform, or architecture;
- uppercase or malformed tokens;
- unknown artifact type;
- invalid type-extension combination;
- duplicate type-extension pair;
- extra undeclared asset;
- missing manifest entry or missing actual payload;
- wrong byte size or SHA-256;
- malformed or duplicate manifest entries;
- manifest/checksum self-reference;
- empty payload set;
- legacy filename accepted only for its exact historical tag and rejected for a new tag.

## 9. Security, compatibility, and operational boundaries

- This policy is naming and artifact-integrity governance. It is not cryptographic build provenance or proof of source-to-binary derivation.
- SHA-256 proves byte equality against the recorded digest; it does not prove who built the artifact or from which source commit.
- Existing signing, installer safety checks, Windows tests, and product-specific workflows remain in force.
- New checks MUST be additive and MUST NOT replace existing MSI identity, upgrade, rollback, signing, E2E, or release controls.
- The release validator MUST be read-only. It MUST NOT rename artifacts, rebuild installers, sign binaries, create tags, create Releases, upload assets, or publish Releases.
- Any policy exception for a new Release requires a separately reviewed policy revision; AI agents MUST NOT approve their own exceptions.

## 10. Acceptance criteria for implementation

The implementation is ready for review only when:

- the JSON Schema and ODS consume one canonical policy definition;
- all positive and negative tests in Section 8 pass;
- the existing OnlyRep and OnlyCut ODS/release regression suites remain green;
- the historical OnlyCut v1.0.1 filename is recorded as grandfathered and is not renamed;
- a simulated new OnlyCut release rejects the legacy filename and accepts only canonical names;
- a simulated OnlyRep release uses the configured product slug and exact version;
- Release preflight verifies the exact asset set and file hashes;
- CI exercises the validator without creating tags, Releases, or uploading assets;
- documentation clearly states the adoption boundary for each product.

## 11. Decisions intentionally deferred

This policy does not decide:
- whether Windows ARM64 or other platforms will ever be supported;
- whether future products will distribute MSIX, installers from other vendors, or additional archive formats;
- whether a future artifact type requires a controlled variant token;
- whether cryptographic attestations or signed provenance should be introduced.

Those questions require separate evidence and explicit policy review. They must not be solved by ad-hoc filename exceptions.
