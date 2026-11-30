# Phase C — Cross-Stack Validation Baseline

Status: repository/source inspection only. No product repository has been modified or built as part of this baseline.

This governance baseline changes only the ONLYTOOLS Standard repository; it does not authorize or perform product-repository integration, tagging, publishing, signing, or deployment.

## Purpose

Validate that ONLYTOOLS Standard can guide and govern two materially different Windows desktop stacks without imposing one stack's conventions on the other:

- OnlyRep: React + TypeScript + Vite + Tauri 2 / Rust.
- OnlyCut: .NET 10 / WPF with WiX 5 installer tooling.

This document records observed repository declarations and the checks required for a later controlled product-repository PR. It does not claim that those checks have been executed in this phase.

## Source observations

### OnlyRep — Tauri

Inspected on `onlytools-lab/onlyrep` `main`:

| Area | Observed declaration |
|---|---|
| Frontend | React 18, TypeScript, Vite |
| Desktop shell | Tauri 2 |
| Product version | `package.json` 0.7.1; `src-tauri/tauri.conf.json` 0.7.1 |
| Rust crate metadata | `src-tauri/Cargo.toml` package version 0.5.0 |
| Verify command | `npm run verify` = TypeScript no-emit + Vitest + Vite build |
| E2E command | `npm run test:e2e` = build + `node e2e/run.cjs` |
| Desktop build | `npm run tauri:build` |
| Lockfiles | `package-lock.json`, `src-tauri/Cargo.lock` |
| Existing workflows | ODS validation, E2E, release check/draft/gate/publish |

Important review item: the product config currently does not declare `build.versionFiles`, so ODS retains its legacy default of package.json and tauri.conf.json. The Rust crate's 0.5.0 is not assumed to be a release-version mismatch; determine whether it is intentionally an internal crate version before changing the version source list. Do not automatically rewrite it.

Required future validation:
1. Install dependencies from the committed npm lockfile using the repository's existing lockfile policy.
2. Run `npm run verify`.
3. Run `npm run test:e2e` where the runner supports the required browser/desktop environment.
4. Run `npm run tauri:build` on a supported Windows runner for actual Windows artifacts.
5. Verify package.json and Tauri version alignment; separately document the Rust crate version decision.
6. Preserve existing E2E and release/signing workflows when syncing Standard files.

### OnlyCut — .NET / WPF / WiX

Inspected on `onlytools-lab/onlycut` `master`:

| Area | Observed declaration |
|---|---|
| SDK | `global.json` pins .NET SDK 10.0.402 |
| Application | `CutPic.csproj`, `net10.0-windows`, WPF |
| Installer | WiX CLI 5.0.2 in the candidate workflow |
| Product version | `Directory.Build.props` declares 1.0.1 |
| Version source | `onlytools.config.json` declares `Directory.Build.props` |
| Test command | `dotnet test tests/CutPic.Tests/CutPic.Tests.csproj -c Release` |
| Build command | `dotnet build CutPic.csproj -c Release` |
| Existing workflows | ODS validation on Linux and Windows; manual Windows candidate workflow |

Required future validation:
1. Use the SDK pinned by `global.json`; do not silently float to a different SDK.
2. Run the declared Release build and xUnit test command on Windows.
3. Run `scripts/verify-release.ps1` and the existing candidate/installer verification scripts as appropriate to the authorized task.
4. Preserve the existing WiX version, MSI metadata checks, candidate artifact whitelist, and no-release candidate workflow.
5. Keep upgrade, repair, uninstall, data retention, and GUI checks separate from compile/unit-test results. Mark any unavailable Windows Sandbox or manual GUI check NOT TESTED.

## Standard integration prerequisites

The canonical JSON Schema and ODS foundation has already been merged into `main`. The remaining governance and asset-policy changes are still under PR review. Do not copy the Standard validator contract into product repositories until the relevant Standard changes have been reviewed and the user has explicitly approved that product integration.

When authorized, a product integration must carry the complete validator contract together:
- `scripts/ods.py`
- `schemas/onlytools-config.schema.json`
- `requirements-validation.txt`
- the corresponding ODS workflow updates
- tests and documentation for the product's actual stack

Merge files into existing workflows; do not replace product build, signing, update, release, or installer workflows. The schema validator is an additional dependency and does not replace product tests.

## Evidence classification

| Evidence | What it proves | What it does not prove |
|---|---|---|
| JSON Schema / ODS | Declared configuration shape and supported mechanical checks | Product behavior or Windows compatibility |
| TypeScript / Vitest / xUnit | Tested code paths covered by those tests | GUI usability or full installer lifecycle |
| Linux build | Linux-runner build behavior | Windows installer correctness |
| Windows build | Build succeeds on the selected Windows runner | Clean-machine install/upgrade/uninstall unless tested |
| MSI verifier / sandbox script | Only the exact assertions executed by those tools | Untested OS versions or manual GUI behavior |

## Phase C exit criteria

- [ ] Standard PR stack reviewed and approved before merge.
- [ ] CI uses stable Python versions, read-only permissions, bounded runtime, and dependency installation at every ODS test entry point.
- [ ] AI adapters all point to the same canonical instructions and operational Skill.
- [ ] Cross-agent instruction contract tests pass.
- [ ] OnlyRep product integration validated on its existing Tauri workflow without disturbing E2E/release behavior.
- [ ] OnlyCut product integration validated on its existing Windows/.NET/WiX workflow without disturbing MSI safety controls.
- [ ] All unexecuted Windows/manual checks are explicitly recorded as NOT TESTED.
- [ ] No tag, public Release, or product workflow replacement occurs without explicit authorization.
