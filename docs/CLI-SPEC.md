# ONLYTOOLS CLI — Current ODS Interface and Future CLI Boundary

The commands below are implemented by `scripts/ods.py`. The standalone `onlytools` executable remains a future proposal.

## Implemented ODS commands

`validate-config` delegates structural validation to `schemas/onlytools-config.schema.json` (JSON Schema Draft 2020-12). The optional `--schema` flag overrides the default repository schema path. Product-repository integrations must copy the schema alongside `scripts/ods.py` and install `requirements-validation.txt`; ODS does not maintain a second hand-written config contract.

```bash
python -m pip install -r requirements-validation.txt
python scripts/ods.py validate-config --config onlytools.config.json --schema schemas/onlytools-config.schema.json
python scripts/ods.py validate-readme --readme README.md
python scripts/ods.py validate-version --version 1.2.3 --config onlytools.config.json
python scripts/ods.py validate-changelog --version 1.2.3
python scripts/ods.py validate-changelog --structure-only
python scripts/ods.py validate-release --notes RELEASE-NOTES-v1.2.3.md --version 1.2.3
python scripts/ods.py validate-release --notes RELEASE-NOTES-v1.2.3.md --version 1.2.3 --manifest release-manifest.json
python scripts/ods.py hash-artifacts dist/*
python scripts/ods.py release-notes --version 1.2.3
```

### Version sources

`validate-version` reads `build.versionFiles` from the product configuration and checks every declared JSON or MSBuild XML source. If `versionFiles` is absent, it retains the historical Tauri default (`package.json` and `src-tauri/tauri.conf.json`) for backward compatibility. New product integrations should declare the complete source list explicitly.

### Release asset inventory

Release Notes validation no longer assumes that an asset filename contains the product version or begins with the product display name. When `--manifest` is supplied, it checks the manifest version, unique safe asset names, positive sizes, SHA-256 syntax, and exact equality between the Downloads section and manifest asset names.

This command validates the declared inventory's structure only. It does not hash local bytes, verify a GitHub Release, authenticate approvals, or publish. Use the read-only release preflight and byte-verification tools for their separate evidence scopes.

## Future `onlytools` executable

The following is a proposal, not an implemented command:

```bash
onlytools init
onlytools validate
```

Requirements: read `onlytools.config.json`; never invent facts; return non-zero on failed checks; keep output CI-friendly; never publish by default; never store tokens in project config; support Windows/macOS/Linux if implemented.

Out of scope: public Release publishing, personal cloud-drive uploads, and binary signing without an explicitly configured signing system.
