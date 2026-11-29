# ONLYTOOLS Standard Adoption Audit (proposed P0)

Run **before** copying workflows, changing version sources, or editing an existing release process.

| Area | Inventory / decision |
|---|---|
| Product profile | Framework, runtime, Windows architectures, installer/portable/web type |
| Existing version sources | package.json, Tauri config, .csproj/.props, installer metadata, actual Tag |
| Existing CI | Required checks, path filters, dry-run location, permissions and release triggers |
| Release pipeline | Build source, signing, artifact naming, upload, cleanup and publish steps |
| Historical compatibility | Tags, releases, updater links, previous installers, data locations |
| Asset custody | Artifact expiry, backups, expected file set, size and SHA-256 |
| Testing | Unit/integration, GUI, install/repair/upgrade/uninstall, migration, rollback |
| Authorization | PR merge, final SHA, Draft, public publish, destructive operations |
| Evidence gaps | NOT_RUN, unknowns, exceptions and responsible reviewer |

## Required output

Produce a read-only gap matrix: `existing`, `missing`, `conflict`, `not_applicable`, with source path/line or remote URL, impact, priority, proposed change and verification method. Do not interpret a template's TODO values as verified product facts.

## Migration safety

- Preserve existing CLI entry points and existing release automation until regression tests cover their behavior.
- Never copy a product-specific publishing script into another product unchanged.
- If a validation workflow is required by branch protection, ensure its trigger behavior cannot leave required checks permanently pending.
- Keep adoption changes isolated from product source and installer modifications unless separately approved.
- Validate against at least one Tauri product and one MSI product before promoting a rule to all products.
