# ONLYTOOLS Standard 2.x Baseline Audit

**Audit type:** Read-only repository inspection; this report itself is documentation-only.
**Audited ref:** `main` at `137c9e104184d9746befe5180dce60cd1499f285`.
**Governance decision:** Strategy C — do not introduce mandatory cryptographic build provenance. Preserve pragmatic Level 1 release controls; treat metadata consistency helpers as optional evidence tools.
**Scope:** ODS CLI, JSON Schemas, GitHub Actions workflows, product-engineering Skill, release evidence/preflight/finalizer code and tests.

This report distinguishes observed repository facts from proposed remediation. No product repository, product source, installer, release, tag, or publishing workflow was changed during the audit.

## Executive summary

The repository already contains useful release lifecycle, evidence, asset hashing, read-only download and preflight building blocks. The principal problem is not a lack of features; it is **overlapping contracts and inconsistent enforcement**. Several validators encode product-specific assumptions, some schemas are not enforced by the main ODS entry point, and workflows are split into path-filtered jobs without one clearly documented canonical PR gate. The release finalizer is explicitly OnlyRep-specific and must not be treated as a reusable cross-product publisher.

Recommended direction: freeze feature expansion, define a small Level 1 normative contract, consolidate validation entry points, preserve product-specific adapters, and pilot the contract against one Tauri product (OnlyRep) and one MSI product (OnlyCut).

## Findings by priority

### P0 — Resolve before calling Standard 2.x a stable baseline

| ID | Finding | Evidence | Impact | Recommended change | Verification |
|---|---|---|---|---|---|
| P0-01 | ODS config validation is not the same contract as the JSON Schema. | `scripts/ods.py::config` performs hand-written checks; it does not load `schemas/onlytools-config.schema.json`. The schema requires `release.assetNaming`, while ODS config() does not. Schema permits optional `build.versionFiles`; release_preflight requires it. | A config can pass one gate and fail another, or fail to receive schema-only constraints. | Make one canonical config validator invoke the pinned JSON Schema validator, then apply a small documented semantic layer. If avoiding third-party runtime dependency is a goal, use a clearly documented dependency/pinned CI install rather than silently maintaining two schemas. | Valid/invalid fixtures demonstrate schema and semantic failures consistently through one CLI command. |
| P0-02 | Version validation CLI is product-stack-specific. | `scripts/ods.py::version_check` assumes `package.json` and `src-tauri/tauri.conf.json`; this does not represent .NET/WiX or Python products. | A common ODS command can reject valid non-Tauri projects or validate the wrong version files. | Use `build.versionFiles` as the declared source list and route to the existing cross-stack checker; keep legacy Tauri behavior only as a compatibility profile. | Fixtures for Tauri, .NET/MSBuild/WiX and Python; mismatch and missing-source tests. |
| P0-03 | Release Notes asset naming rule conflicts with the proven OnlyCut asset naming. | `scripts/ods.py::release` requires each non-checksum filename to contain `v{version}`; OnlyCut's approved asset was `CutPic-Setup-x64.msi` (version is in MSI metadata/manifest, not filename). | A valid product asset can be blocked by an arbitrary filename convention. | Validate exact declared asset inventory against manifest; do not infer version from filename. Keep naming as product profile policy, not global invariant. | OnlyCut v1.0.1 historical filename fixture and versioned Tauri fixture both pass; undeclared extra/missing assets fail. |
| P0-04 | Release lifecycle/evidence contracts are not yet a single enforced gate. | `docs/RELEASE-LIFECYCLE.md` describes stages; `scripts/validate_release_evidence.py`, `scripts/release_preflight.py`, `scripts/ods.py` have separate entry points and overlapping checks. | Users/AI must know which command is authoritative; checks can drift. | Publish one documented Level 1 gate map and a thin orchestration command. Reuse validators; do not duplicate logic. Explicitly separate structural evidence, local byte checks, remote read-back and human authorization. | A fixture-driven end-to-end preflight test confirms required stages and exit codes. |
| P0-05 | Release finalizer is product-specific and has write capability. | `scripts/finalize_release.py` hard-codes `PRODUCT = "OnlyRep"`, exact Tauri asset allowlist and performs DELETE/PATCH through GitHub API. | Copying it to OnlyCut or another product could delete unexpected assets or publish the wrong inventory. | Keep it quarantined as OnlyRep adapter. Do not generalize or invoke it from shared ODS. Any future publisher must consume a separately reviewed product profile and require explicit human approval. | Tests assert product mismatch, unknown asset, wrong Tag, non-Draft, duplicate IDs and missing inventory fail before writes. |
| P0-06 | Skill instructions do not fully encode the lifecycle contract. | `skills/onlytools-product-engineering/SKILL.md` says “Build real Windows artifacts” and “wait for explicit approval before publishing” but omits distinct approvals for merge, final SHA, Tag/Draft and public release; does not explicitly require a stop/report on source-vs-Tag SHA divergence or post-upload fresh download verification. | Different AI agents may interpret “release preparation” and authorization scope differently. | Align Skill with `AGENTS.md` and lifecycle docs; make approval scopes distinct and require evidence/NOT_RUN reporting. Keep it concise and link normative docs. | Skill checklist test/review against OnlyCut release timeline; no instruction permits implicit authorization escalation. |

### P1 — Improve reliability and maintainability after P0

| ID | Finding | Evidence | Impact | Recommended change | Verification |
|---|---|---|---|---|---|
| P1-01 | JSON Schema validation dependency is isolated to release-evidence validator. | `scripts/validate_release_evidence.py` imports `jsonschema`; its workflow pins 4.23.0, while `ods.py` uses stdlib only and does not validate the product config schema. | Inconsistent environment requirements and duplicated validation behavior. | Document a minimal pinned validation dependency set and invoke consistently in CI; keep developer setup straightforward. | Clean Python 3.12 environment installs pinned requirements and runs all standard tests. |
| P1-02 | PR checks are fragmented across multiple path-filtered workflows. | ODS, evidence, finalizer, preflight, stream, downloader and integration workflows each have their own `pull_request.paths`. | Hard to know the complete required gate; path-filtered required checks can be confusing if branch protection expects a skipped workflow. | Add one stable aggregate validation workflow that always runs on PR and reports applicable suites; specialized suites can remain conditional jobs. | Change files in each domain and unrelated docs; aggregate check always completes and reports skipped/applicable suites explicitly. |
| P1-03 | Product config schema allows unspecified properties and does not fully express operational constraints. | `schemas/onlytools-config.schema.json` has no `additionalProperties: false`; several objects have loosely typed fields such as build.commands object. | Typos can silently pass; downstream scripts discover missing or malformed fields later. | Decide which sections are extensible; reject unknown keys in normative sections, type command values and document extension points. | Unknown key and malformed nested-value fixtures fail with clear path. |
| P1-04 | Release evidence schema and semantic validator split constraints. | `schemas/release-evidence.schema.json` provides shape; Python adds tag/version, SHA divergence, waiver and stage rules. | Some consumers may validate JSON Schema only and miss semantic conditions. | Document Python semantic validator as the canonical evidence command; add schema-only misuse warning in docs/CLI. | CLI tests cover candidate/draft/public stage transitions and assert schema-only is never described as full PASS. |
| P1-05 | Existing test fixtures mix realistic historical identifiers with synthetic content. | `test_validate_release_evidence.py` describes OnlyCut/OnlyRep evidence but uses synthetic digest and fixture values; docs already warn this. | Readers may mistake test fixtures for historical binary verification. | Rename/label fixtures as synthetic and keep explicit “not actual asset proof” text in test output/docs. | Test names and generated report clearly say synthetic. |
| P1-06 | Workflow actions use major tags rather than immutable commit pins. | Current workflows use `actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`. | Action refs can move within major line; this is a supply-chain hardening opportunity. | Treat as optional maintenance hardening, not a blocker under Strategy C; pin reviewed SHAs if/when maintenance budget allows. | Renovation process and tests preserve action behavior. |

### P2 — Optional, only when there is a clear need

- Cryptographic Artifact Attestations / Sigstore verification: explicitly deferred under Strategy C; not a release blocker.
- Reproducible builds and independent rebuild comparison: defer until product distribution scale or threat model justifies the cost.
- A generic multi-provider publishing platform: do not build; keep publication product-specific and human-approved.
- Full SBOM generation and vulnerability policy: introduce only when dependencies/distribution obligations justify maintenance.

## Current pull request disposition

| PR | Current state | Strategy C recommendation |
|---|---|---|
| #8 Stream verifier core | Merged | Keep as reusable optional byte-stream helper; avoid expanding without caller need. |
| #9 GitHub asset downloader | Merged | Keep isolated/read-only; do not wire to publisher by default. |
| #10 Downloader + SHA integration | Merged | Keep as optional audit helper; not a mandatory release gate. |
| #11 Build metadata policy | Open, Ready for Review | Do not describe as cryptographic provenance. Keep optional; decide merge only after this audit's P0 contract is agreed. |

PR #11 checks metadata consistency against caller-supplied normalized GitHub records. It is not a live API adapter, not an attestation verifier, and not required by Strategy C. Its existence does not change the selected governance strategy.

## Proposed implementation sequence

### Phase A — Freeze and document the baseline (first)
1. Adopt this audit as the working gap register.
2. Define the Level 1 required checks and optional helpers.
3. Publish a compact canonical command map for adoption, PR, candidate, draft, and public stages.
4. Keep PR #11 open but out of the mandatory gate; do not merge it merely to continue feature accumulation.

### Phase B — Consolidate validators
1. Make config schema + semantic validation consistent.
2. Make version checking stack-neutral through declared `versionFiles`.
3. Replace filename-derived version assumptions with exact manifest inventory checks.
4. Establish one orchestration entry point that calls existing validators and returns clear PASS/FAIL/NOT_RUN.

### Phase C — Normalize workflows and AI instructions
1. Add a stable aggregate PR check.
2. Align Skill and AGENTS with separate authorization scopes and lifecycle stop conditions.
3. Keep finalizer write capability product-specific and out of shared validation workflows.

### Phase D — Pilot and promote
1. Pilot OnlyRep (Tauri) and OnlyCut (.NET/WPF/WiX) in read-only/adoption mode.
2. Compare false positives, missing checks, execution time and manual handoffs.
3. Promote only common rules to Standard; retain stack-specific adapters in product repos.

## Acceptance criteria for Standard 2.x baseline

- One canonical config-validation contract (schema + semantic rules).
- One stack-neutral version-check command driven by declared version sources.
- One exact asset-manifest contract; filenames are not used as a proxy for version.
- One documented Level 1 release lifecycle and command map.
- One stable aggregate PR check that always reports a result.
- AI Skill and AGENTS have matching authorization and evidence rules.
- OnlyRep and OnlyCut adoption audits pass without changing product behavior.
- No mandatory cryptographic attestation, no automatic public publishing, and no cross-product reuse of the OnlyRep finalizer.

## Non-goals

This audit does not authorize merging PR #11, changing product repositories, changing product versions, creating Tags/Releases, enabling write permissions, or publishing any artifact.
