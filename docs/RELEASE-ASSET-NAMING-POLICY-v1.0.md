# ONLYTOOLS Release Asset Naming Policy v1.0

- Status: Approved — v1.0 design; implementation is staged through separate reviewed changes
- Scope: New GitHub Release assets for ONLYTOOLS Windows desktop products
- Applies: Per product, beginning with its first new Release after explicit policy adoption
- Approved policy decisions: mandatory versioned names; fixed `windows-x64`; grandfather existing historical assets
- This document is a design proposal. It does not authorize product migrations, artifact renaming, rebuilding, signing, tagging, uploading, or publishing.

## 1. Normative decisions

For every new Release after a product explicitly adopts this policy:

1. Every uploaded asset MUST include the canonical product slug, registered artifact type, full release version, platform, architecture, and registered extension.
2. Platform MUST be `windows`; architecture MUST be `x64`.
3. Filename version MUST exactly match the approved SemVer release version and the Git tag/Release version (excluding the tag's leading `v`).
4. Product slug, artifact type, platform, architecture, and extension tokens MUST use lowercase ASCII.
5. Historical Releases and assets are grandfathered and MUST NOT be renamed, replaced, rebuilt, or re-uploaded merely to satisfy this policy.
6. A historical exception MUST bind to an exact historical repository, tag, tag target commit, Release ID, Asset ID, filename, and SHA-256 when available. It MUST NOT waive checks for a new Release.
7. New Releases MUST NOT use unregistered types, extensions, aliases, arbitrary suffixes, or ad-hoc platform/architecture tokens.
8. A product adopts this policy only through an approved product-repository change that adds the policy configuration and release-gate enforcement. Merely merging this policy document does not silently migrate or activate enforcement in product repositories.

The policy is intentionally fixed to Windows x64. Supporting another platform or architecture requires a reviewed policy revision and coordinated configuration, Schema, validator, tests, and product adoption. Product teams and AI agents MUST NOT invent local tokens.

## 2. Canonical filename grammar

```text
<product-slug>-<artifact-type>-v<version>-windows-x64.<extension>
```

Illustrative examples only; these do not assert that a product currently ships the asset or authorize a release:

```text
onlyrep-setup-v0.7.2-windows-x64.exe
onlycut-setup-v1.0.2-windows-x64.msi
onlycut-portable-v1.0.2-windows-x64.zip
onlycut-checksums-v1.0.2-windows-x64.txt
onlycut-manifest-v1.0.2-windows-x64.json
onlycut-build-metadata-v1.0.2-windows-x64.json
```

### 2.1 Version grammar

- Use a complete SemVer 2.0.0 version: `MAJOR.MINOR.PATCH`, optionally followed by a permitted pre-release suffix.
- Stable filename example: `onlycut-setup-v1.0.2-windows-x64.msi`.
- Pre-release example, only when the product's release policy explicitly permits pre-releases: `onlycut-setup-v1.0.2-rc.1-windows-x64.msi`.
- Numeric core identifiers MUST NOT contain leading zeroes: `v01.0.2` is invalid.
- Major, minor, and patch components are all mandatory. Dates, shortened versions, and unapproved build numbers are invalid.
- SemVer build metadata (the `+...` portion) is prohibited in asset filenames under policy v1.0.
- Pre-release identifiers MUST follow SemVer syntax. Whether pre-releases are permitted is a product-level release decision; the validator MUST reject them unless explicitly enabled for that product.
- The validator MUST parse the complete version and compare it exactly with the approved release version. It MUST NOT compare only the numeric core or silently normalize malformed versions.

### 2.2 Product slug

The slug MUST come from `product.slug` in the product's canonical `onlytools.config.json`. It MUST NOT be inferred from repository display names, legacy product names, package names, or Release titles.

### 2.3 Closed artifact type and extension registry

Policy v1.0 uses this closed registry:

| Artifact type | Allowed extensions | Default cardinality | Purpose |
|---|---|---:|---|
| `setup` | `.msi`, `.exe` | 1 total | Installable Windows package |
| `portable` | `.zip`, `.7z` | 1 | Portable distribution |
| `symbols` | `.zip` | 1 | Debug symbols, when intentionally distributed |
| `checksums` | `.txt` | exactly 1 when payload exists | User-facing SHA-256 list |
| `manifest` | `.json` | exactly 1 when payload exists | Machine-readable release manifest |
| `build-metadata` | `.json` | 1 | Build metadata intended for distribution |

The generic `archive` type is excluded because it does not communicate purpose. New types or extensions require a policy revision and matching Schema, validator, tests, and documentation updates.

Cardinality and optionality:

- `setup` is the normal distributable package for an installer-based product. A product may publish MSI or EXE; it MUST NOT publish both in one Release by default. The structured policy configuration MUST express permitted extension combinations explicitly (see `allowedExtensionSets` below). The default setup combinations are exactly `[["msi"], ["exe"]]`; publishing both requires an explicit product-level configuration of exactly `[["msi", "exe"]]` and a regression test for that exact asset set. Merely increasing `maxCount` to 2 MUST NOT permit two MSI files or two EXE files.
- `portable`, `symbols`, and `build-metadata` are optional. Their absence is valid unless a product's own release plan explicitly requires them.
- A Release with at least one payload asset MUST include exactly one `manifest` and exactly one `checksums` asset.
- A Release MUST NOT contain more than one asset for the same artifact type unless an explicitly approved product configuration permits that exact combination.
- A product MUST publish only artifact types it actually produces. This policy does not require every product to ship every registered type.
- Arbitrary suffixes and unregistered variant tokens are prohibited. A future need for multiple variants requires a reviewed policy change or an explicitly standardized variant field.

## 3. Exact Release asset-set contract

The actual uploaded Release asset set MUST equal the declared Release plan. No undeclared extra file is permitted.

Mandatory checks:

- Every filename matches the canonical grammar.
- Product slug matches `product.slug` in configuration.
- Filename version matches the approved SemVer version, Git tag, and Release version.
- Platform and architecture are exactly `windows-x64`.
- Type-extension pair is in the closed registry.
- Cardinality and required/optional rules in Section 2.3 are satisfied.
- No duplicate asset names, duplicate Asset IDs, or undeclared files exist.
- Manifest payload entries match the actual payload files exactly.
- Each payload entry contains exact filename, byte size, and lowercase SHA-256.
- Downloaded Release bytes are re-hashed in a clean directory during post-upload verification.

### 3.1 Payload, manifest, and checksums responsibilities

The Manifest is the single machine-readable source of truth for payload metadata and hashes. The Checksums file is a generated user-facing representation of the payload hashes in the Manifest; it is not an independent source of truth.

Definitions:

- Payload assets: `setup`, `portable`, `symbols`, and distributed `build-metadata` files.
- Control assets: exactly one `manifest` and one `checksums` file when the Release contains payload assets.

Rules:

1. The Manifest MUST list every payload asset exactly once, with filename, byte size, and lowercase SHA-256.
2. The Manifest MUST identify the Release version and canonical Checksums filename.
3. The Checksums file MUST be generated from the Manifest's payload entries. CI MUST parse it and verify that its filename/hash pairs exactly represent those entries (allowing only the documented formatting convention).
4. Neither the Manifest nor the Checksums file lists its own hash or the other control asset's hash. This avoids self-reference and circular generation.
5. The expected Release asset set is exactly the payload assets plus one Manifest and one Checksums file. No undeclared asset is allowed.
6. If there are no payload assets, the release plan is invalid; do not publish an empty Manifest/Checksums pair.
7. After upload, every asset—including Manifest and Checksums—MUST be downloaded to a clean directory and hashed. Payload hashes are compared with the Manifest; control-asset hashes are recorded in the independent post-upload audit evidence. The audit evidence is not itself a Release asset and does not become a self-referential manifest entry.

This establishes one authoritative payload-hash source while still verifying the exact bytes of all uploaded files.

#### 3.2 Canonical Manifest and Checksums file format

The v1.0 Manifest is UTF-8 JSON with exactly these top-level fields:

```json
{
  "schemaVersion": 1,
  "version": "1.0.2",
  "checksums": "onlycut-checksums-v1.0.2-windows-x64.txt",
  "assets": [
    {
      "name": "onlycut-setup-v1.0.2-windows-x64.msi",
      "size": 52610127,
      "sha256": "lowercase-64-character-hex-digest"
    }
  ]
}
```

- `assets` lists payload assets only; it MUST NOT list the Manifest or Checksums control asset.
- Every payload entry has exactly `name`, `size`, and `sha256`; unknown fields are rejected.
- `schemaVersion` MUST be integer `1`; `version` MUST be the exact release SemVer.
- `checksums` MUST be the exact canonical Checksums asset filename in the same Release asset directory.
- The Checksums file is UTF-8 text. Each line is exactly `<lowercase-sha256><two ASCII spaces><payload-filename>\n`.
- Lines MUST be sorted by payload filename in ascending ASCII/bytewise order, and the file MUST end with one LF. CRLF, tabs, extra whitespace, blank lines, comments, and additional entries are invalid.
- The Checksums file is generated from Manifest payload entries. The Manifest remains authoritative; neither control asset contains the other's digest.

The local deterministic validator is invoked as:

```text
python scripts/ods.py validate-assets --version 1.0.2 --tag v1.0.2 --manifest dist/onlycut-manifest-v1.0.2-windows-x64.json --assets-dir dist --config onlytools.config.json
```

The Manifest MUST be inside the supplied asset directory. The validator is read-only and hashes every asset; it does not rename, rebuild, sign, upload, tag, or publish.

## 4. Configuration and Schema compatibility contract

### 4.1 Existing configuration must remain valid during migration

The current Standard Schema defines `release.assetNaming` as a string. The inspected OnlyRep and OnlyCut product configurations also use this string field (their current values are different legacy templates/names).

Policy implementation MUST NOT change `release.assetNaming` from string to object in place while those product configurations remain on the existing schema contract.

For the policy adoption transition:

- Keep the existing `release.assetNaming` string field valid as a deprecated legacy template/compatibility field.
- Introduce a separate optional object field named `release.assetNamingPolicy` for the structured v1 policy.
- The new field MUST be defined in the canonical JSON Schema before product repositories adopt it.
- A product opts into mandatory policy enforcement by adding a valid `assetNamingPolicy` object and enabling the corresponding release gate in the same product-repository change.
- The ODS validator MUST clearly distinguish a legacy configuration (no policy object: legacy mode, not policy-compliant) from an adopted configuration (policy object present: strict enforcement).
- A new Release from a product that has adopted the policy MUST fail if the structured policy object is missing or invalid.
- Deprecation/removal of the old string field is a future schema-version migration and is outside this policy document's v1.0 implementation scope. Do not remove it while existing product configurations depend on it.

This avoids a breaking type change and prevents an intermediate state where Schema, product config, and CI disagree.

### 4.2 Proposed structured configuration

The following is the canonical additive v1.0 configuration shape implemented by the A1 Schema change. The existing string-valued `assetNaming` remains required and unchanged; `assetNamingPolicy` is optional until a product explicitly adopts it:

```json
{
  "release": {
    "assetNaming": "{product}-Setup-v{version}-{arch}.exe",
    "assetNamingPolicy": {
      "policyVersion": 1,
      "versionRequired": true,
      "platform": "windows",
      "architecture": "x64",
      "allowPrerelease": false,
      "allowedTypes": {
        "setup": {
          "extensions": ["msi", "exe"],
          "allowedExtensionSets": [["msi"], ["exe"]],
          "maxCount": 1,
          "required": true
        },
        "portable": {
          "extensions": ["zip", "7z"],
          "allowedExtensionSets": [["zip"], ["7z"]],
          "maxCount": 1,
          "required": false
        },
        "symbols": {
          "extensions": ["zip"],
          "allowedExtensionSets": [["zip"]],
          "maxCount": 1,
          "required": false
        },
        "checksums": {
          "extensions": ["txt"],
          "allowedExtensionSets": [["txt"]],
          "maxCount": 1,
          "requiredWhenPayloadExists": true
        },
        "manifest": {
          "extensions": ["json"],
          "allowedExtensionSets": [["json"]],
          "maxCount": 1,
          "requiredWhenPayloadExists": true
        },
        "build-metadata": {
          "extensions": ["json"],
          "allowedExtensionSets": [["json"]],
          "maxCount": 1,
          "required": false
        }
      }
    }
  }
}
```

The example's legacy `assetNaming` value is retained only to illustrate backward-compatible coexistence; its old template MUST NOT override or weaken the canonical grammar when `assetNamingPolicy` is enabled.

The Schema SHOULD enforce:
- `policyVersion` is integer `1`;
- `versionRequired` is boolean `true`;
- `platform` is constant `windows`;
- `architecture` is constant `x64`;
- `allowPrerelease` is an explicit boolean;
- artifact types are restricted to the closed registry;
- extensions are restricted by artifact type;
- every configured artifact type MUST declare `allowedExtensionSets`, an array of non-empty, duplicate-free extension sets whose members are a subset of that artifact type's `extensions`;
- for `setup`, the default exact sets are `[["msi"], ["exe"]]`; a product that explicitly ships both formats changes this to `[["msi", "exe"]]` and sets `maxCount: 2`;
- actual Release inventory MUST equal one explicitly allowed extension set for each artifact type; `maxCount` is only a ceiling and MUST NOT replace exact-set validation;
- cardinality values are positive bounded integers;
- unknown policy keys are rejected unless a documented forward-compatibility rule explicitly permits them.

The Schema validates configuration structure. It does not validate actual filenames, file inventory, file bytes, or hashes.

## 5. ODS and CI responsibilities

ODS SHOULD expose a deterministic, read-only command, for example:

```text
python scripts/ods.py validate-assets --version 1.0.2 --tag v1.0.2 --manifest <path> --assets-dir <path> --config onlytools.config.json
```

Exact CLI syntax must follow existing ODS conventions during implementation.

Validation layers:

1. Validate product configuration against the canonical JSON Schema.
2. Determine whether the product is in legacy mode or has explicitly adopted `assetNamingPolicy`.
3. In adopted mode, parse each filename and validate product slug, artifact type, complete SemVer version, platform, architecture, and extension.
4. Compare filename version with the approved tag and Release version exactly; enforce the product's pre-release setting.
5. Enforce required/optional asset types and cardinality.
6. Compare Manifest payload entries with actual payload inventory.
7. Verify byte sizes and SHA-256 against actual local file bytes.
8. Verify Checksums file contents are generated from and exactly agree with Manifest payload hashes.
9. After upload, download every asset to a clean directory and repeat exact-set and byte-level checks, including hashing the control assets for independent audit evidence.

Any mandatory check failure MUST fail the formal release gate. Warning-only mode may be used for local migration inventory, never for a formal Release workflow. A legacy configuration may be reported as `LEGACY_MODE`; it MUST NOT be reported as compliant with policy v1.0.

## 6. Historical grandfather policy

Existing published Releases are immutable historical records for this policy.

- Existing OnlyCut v1.0.1 asset names remain unchanged.
- Existing OnlyRep Releases remain unchanged.
- Do not rename, delete, overwrite, rebuild, or re-upload historical assets to achieve naming compliance.
- Historical audits may report `LEGACY_ACCEPTED`; they MUST NOT label legacy names as compliant with the new grammar.
- The grandfather rule applies to already-existing historical Releases only. It does not permit a newly created Release to reuse an old filename.

If a machine-readable legacy registry is implemented, each entry MUST bind all available identity fields:

- repository/product slug;
- exact historical Git tag;
- full tag target Commit SHA;
- GitHub Release ID;
- GitHub Asset ID;
- exact original asset filename;
- SHA-256 of the original bytes, when available;
- reason for grandfathering;
- evidence/reference to the historical Release and verification record.

The registry is read-only during normal Release execution. An exception matches only the exact historical repository, tag, commit, Release ID, Asset ID, filename, and recorded digest (where available). No wildcard, version range, filename-only global exception, or repository-wide `allowLegacyNames=true` switch is permitted. A new tag/version never inherits a historical exception. If a required identity field cannot be verified, the audit MUST report the limitation and MUST NOT broaden the exception.

## 7. Migration and rollout

1. Approve this policy design.
2. Implement the additive `assetNamingPolicy` Schema contract while retaining the existing string `assetNaming` field.
3. Implement ODS validation and positive/negative tests on an isolated Standard branch.
4. Test fixtures for OnlyRep and OnlyCut. Verify that their current string-only configurations remain valid in legacy mode and are not falsely reported as policy-compliant.
5. Add explicit policy adoption to each product through separate Draft PRs that update configuration and release gates together.
6. For OnlyCut, preserve the historical v1.0.1 asset names and verify that a simulated new Release rejects those legacy names.
7. For OnlyRep, validate the canonical product slug from configuration and the exact approved version.
8. Run each product's CI and Release preflight in non-publishing mode.
9. Make the policy effective for each product's first new Release after its explicit adoption.
10. Preserve all previously published Releases and assets unchanged.

Do not silently apply the policy retroactively or make policy adoption implicit merely because the Standard document has merged.

## 8. Required regression matrix

Positive cases:
- valid setup MSI and EXE names independently;
- both MSI and EXE in one Release only when the product explicitly configures and tests that combination;
- valid portable ZIP and 7Z names;
- valid symbols, checksums, manifest, and build-metadata names;
- valid stable SemVer with all three numeric components;
- valid pre-release only when explicitly enabled;
- one payload plus exactly one Manifest and one Checksums file;
- Checksums content exactly generated from Manifest payload entries;
- current OnlyRep and OnlyCut string-only configs remain schema-valid in legacy mode.

Negative cases:
- missing version, missing patch, numeric leading zero, malformed SemVer, unapproved pre-release, or build metadata;
- wrong product slug, platform, or architecture;
- uppercase or malformed tokens;
- unknown artifact type or invalid type-extension pair;
- duplicate filename or duplicate type/extension beyond configured cardinality;
- both MSI and EXE without explicit product permission;
- extra undeclared asset or missing declared asset;
- missing Manifest entry or missing actual payload;
- wrong byte size or SHA-256;
- Checksums content differing from Manifest;
- malformed or duplicate Manifest entries;
- Manifest/Checksums self-reference;
- empty payload set with control assets;
- legacy filename accepted only for its exact historical identity and rejected for a new tag;
- legacy configuration reported as legacy mode, never policy-compliant;
- adopted configuration missing or containing an invalid `assetNamingPolicy`.

## 9. Safety and operational boundaries

- This is naming and artifact-integrity governance, not cryptographic provenance or proof of source-to-binary derivation.
- SHA-256 proves byte equality against a recorded digest; it does not prove who built the artifact or from which source commit.
- Existing signing, installer safety, Windows tests, and product-specific workflows remain in force.
- New checks are additive; they MUST NOT replace MSI identity, upgrade, rollback, signing, E2E, or release controls.
- The validator is read-only. It MUST NOT rename artifacts, rebuild, sign, create tags/Releases, upload assets, or publish.
- AI agents MUST NOT approve their own policy exceptions.

## 10. Implementation acceptance criteria

The implementation is ready for independent review only when:

- The canonical Schema adds `assetNamingPolicy` without breaking current string-only OnlyRep and OnlyCut configurations.
- ODS and Schema consume one canonical policy contract; no conflicting duplicated registries exist.
- All positive and negative cases in Section 8 pass.
- Existing OnlyRep and OnlyCut ODS/release regression suites remain green.
- OnlyCut v1.0.1 is grandfathered and unchanged.
- A simulated new OnlyCut Release rejects its legacy filename and accepts only canonical names after explicit adoption.
- A simulated OnlyRep Release uses configured slug and exact version after explicit adoption.
- Manifest is the authoritative payload-hash source and Checksums is mechanically verified against it.
- Preflight verifies exact asset set, cardinality, sizes, and hashes.
- CI exercises the validator without creating tags, Releases, or uploading assets.
- Product adoption boundaries are explicit and documented.
- No product repository, historical Release, or binary is modified by the Standard policy implementation PR.

## 11. Deferred decisions

This policy does not decide future ARM64/other platforms, MSIX or other installer formats, additional artifact types, arbitrary variant naming, cryptographic attestations, or removal of the legacy string `assetNaming` field. Each requires separate evidence, a reviewed policy/schema revision, and explicit adoption; none may be introduced through ad-hoc product exceptions.
