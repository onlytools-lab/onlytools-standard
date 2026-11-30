#!/usr/bin/env python3
"""ODS regression tests. Install requirements-validation.txt before running."""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ods

CFG = {"schemaVersion": 2, "product": {"name": "OnlyRep", "slug": "onlyrep", "tagline": "t", "category": "Productivity", "status": "stable"},
       "repository": {"owner": "onlytools-lab", "name": "onlyrep", "url": "https://github.com/onlytools-lab/onlyrep"},
       "release": {"tagPrefix": "v", "assetNaming": "OnlyRep-Setup-v{version}-{arch}.exe", "requireSha256": True},
       "build": {"commands": {"test": "pytest", "build": "build"}}}

GOOD_CHANGELOG = """# Changelog

## [Unreleased]

## [0.7.1] - 2026-11-27

### Added
- 背景图支持

### Fixed
- 修复丢图

[Unreleased]: https://github.com/onlytools-lab/onlyrep/compare/v0.7.1...HEAD
[0.7.1]: https://github.com/onlytools-lab/onlyrep/releases/tag/v0.7.1
"""

GOOD_NOTES = """# OnlyRep v0.7.1

## Highlights
背景图。

## Compatibility
- Windows 10/11 x64

## Downloads
- `OnlyRep-Setup-v0.7.1-x64.exe`
- `OnlyRep-Portable-v0.7.1-x64.exe`
- `SHA256SUMS.txt`

## Verification
- 测试通过
"""


class T(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        d = Path(self.dir.name)
        (d / "onlytools.config.json").write_text(json.dumps(CFG), encoding="utf-8")
        (d / "package.json").write_text(json.dumps({"version": "0.7.1"}), encoding="utf-8")
        (d / "src-tauri").mkdir()
        (d / "src-tauri" / "tauri.conf.json").write_text(json.dumps({"version": "0.7.1"}), encoding="utf-8")
        (d / "CHANGELOG.md").write_text(GOOD_CHANGELOG, encoding="utf-8")
        (d / "RN.md").write_text(GOOD_NOTES, encoding="utf-8")
        self.d = d

    def tearDown(self):
        self.dir.cleanup()

    def w(self, name, text):
        p = self.d / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    # ---- canonical JSON Schema ----
    def test_config_schema_ok(self):
        schema = Path(__file__).parent.parent / "schemas" / "onlytools-config.schema.json"
        self.assertEqual(ods.config(str(self.d / "onlytools.config.json"), str(schema)), 0)

    def test_all_product_starters_conform_to_schema(self):
        root = Path(__file__).parent.parent
        schema = root / "schemas" / "onlytools-config.schema.json"
        for config_path in sorted((root / "products").glob("*/onlytools.config.json")):
            with self.subTest(config=str(config_path)):
                self.assertEqual(ods.config(str(config_path), str(schema)), 0)

    def test_config_schema_rejects_invalid_slug(self):
        bad = dict(CFG)
        bad["product"] = dict(CFG["product"], slug="Only Rep")
        config_path = self.w("invalid-config.json", json.dumps(bad))
        schema = Path(__file__).parent.parent / "schemas" / "onlytools-config.schema.json"
        self.assertEqual(ods.config(config_path, str(schema)), 1)

    def test_config_schema_rejects_missing_release_contract(self):
        bad = dict(CFG)
        bad["release"] = {"tagPrefix": "v"}
        config_path = self.w("invalid-release-config.json", json.dumps(bad))
        schema = Path(__file__).parent.parent / "schemas" / "onlytools-config.schema.json"
        self.assertEqual(ods.config(config_path, str(schema)), 1)

    def asset_policy_config(self):
        cfg = json.loads(json.dumps(CFG))
        cfg["release"]["assetNamingPolicy"] = {
            "policyVersion": 1,
            "versionRequired": True,
            "platform": "windows",
            "architecture": "x64",
            "allowPrerelease": False,
            "allowedTypes": {
                "setup": {
                    "extensions": ["msi", "exe"],
                    "allowedExtensionSets": [["msi"], ["exe"]],
                    "maxCount": 1,
                    "required": True
                },
                "portable": {
                    "extensions": ["zip", "7z"],
                    "allowedExtensionSets": [["zip"], ["7z"]],
                    "maxCount": 1,
                    "required": False
                },
                "symbols": {
                    "extensions": ["zip"],
                    "allowedExtensionSets": [["zip"]],
                    "maxCount": 1,
                    "required": False
                },
                "checksums": {
                    "extensions": ["txt"],
                    "allowedExtensionSets": [["txt"]],
                    "maxCount": 1,
                    "requiredWhenPayloadExists": True
                },
                "manifest": {
                    "extensions": ["json"],
                    "allowedExtensionSets": [["json"]],
                    "maxCount": 1,
                    "requiredWhenPayloadExists": True
                },
                "build-metadata": {
                    "extensions": ["json"],
                    "allowedExtensionSets": [["json"]],
                    "maxCount": 1,
                    "required": False
                }
            }
        }
        return cfg

    def validate_config_object(self, cfg, filename):
        schema = Path(__file__).parent.parent / "schemas" / "onlytools-config.schema.json"
        return ods.config(self.w(filename, json.dumps(cfg)), str(schema))

    def test_asset_naming_policy_schema_accepts_valid_additive_contract(self):
        self.assertEqual(self.validate_config_object(self.asset_policy_config(), "valid-policy.json"), 0)

    def test_asset_naming_policy_schema_accepts_explicit_dual_installer_set(self):
        cfg = self.asset_policy_config()
        setup = cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]
        setup["allowedExtensionSets"] = [["msi", "exe"]]
        setup["maxCount"] = 2
        self.assertEqual(self.validate_config_object(cfg, "dual-installer-policy.json"), 0)

    def test_asset_naming_policy_schema_rejects_max_count_two_without_dual_installer_set(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["maxCount"] = 2
        self.assertEqual(self.validate_config_object(cfg, "setup-max-count-without-dual-set.json"), 1)

    def test_asset_naming_policy_schema_rejects_dual_installer_set_without_max_count_two(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["allowedExtensionSets"] = [["msi", "exe"]]
        self.assertEqual(self.validate_config_object(cfg, "dual-set-without-max-count.json"), 1)

    def test_asset_naming_policy_keeps_legacy_string_asset_naming(self):
        cfg = self.asset_policy_config()
        self.assertIsInstance(cfg["release"]["assetNaming"], str)
        self.assertEqual(self.validate_config_object(cfg, "legacy-string-plus-policy.json"), 0)

    def test_asset_naming_policy_rejects_asset_naming_type_change(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNaming"] = {"policyVersion": 1}
        self.assertEqual(self.validate_config_object(cfg, "breaking-asset-naming.json"), 1)

    def test_asset_naming_policy_rejects_unknown_artifact_type(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["archive"] = {
            "extensions": ["zip"],
            "allowedExtensionSets": [["zip"]],
            "maxCount": 1
        }
        self.assertEqual(self.validate_config_object(cfg, "unknown-artifact-type.json"), 1)

    def test_asset_naming_policy_rejects_invalid_extension_for_type(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["extensions"] = ["zip"]
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["allowedExtensionSets"] = [["zip"]]
        self.assertEqual(self.validate_config_object(cfg, "invalid-setup-extension.json"), 1)

    def test_asset_naming_policy_rejects_missing_required_policy_fields(self):
        cfg = self.asset_policy_config()
        del cfg["release"]["assetNamingPolicy"]["architecture"]
        self.assertEqual(self.validate_config_object(cfg, "missing-policy-field.json"), 1)

    def test_asset_naming_policy_requires_explicit_payload_optionality(self):
        cfg = self.asset_policy_config()
        del cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["required"]
        self.assertEqual(self.validate_config_object(cfg, "missing-setup-required.json"), 1)

    def test_asset_naming_policy_requires_control_assets_when_payload_exists(self):
        cfg = self.asset_policy_config()
        del cfg["release"]["assetNamingPolicy"]["allowedTypes"]["manifest"]["requiredWhenPayloadExists"]
        self.assertEqual(self.validate_config_object(cfg, "missing-manifest-requiredness.json"), 1)

    def test_asset_naming_policy_control_asset_requirement_cannot_be_disabled(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["checksums"]["requiredWhenPayloadExists"] = False
        self.assertEqual(self.validate_config_object(cfg, "disabled-checksums-requiredness.json"), 1)

    def test_asset_naming_policy_rejects_unknown_policy_keys(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowAnything"] = True
        self.assertEqual(self.validate_config_object(cfg, "unknown-policy-key.json"), 1)

    def test_asset_naming_policy_rejects_duplicate_or_empty_extension_sets(self):
        cfg = self.asset_policy_config()
        cfg["release"]["assetNamingPolicy"]["allowedTypes"]["setup"]["allowedExtensionSets"] = [["msi", "msi"]]
        self.assertEqual(self.validate_config_object(cfg, "duplicate-extension-set.json"), 1)

    # ---- changelog ----
    def test_changelog_ok(self):
        self.assertEqual(ods.changelog_check(str(self.d / "CHANGELOG.md"), "0.7.1", str(self.d / "onlytools.config.json")), 0)

    def test_changelog_fake_date_rejected(self):
        p = self.w("CHANGELOG.md", GOOD_CHANGELOG.replace("2026-11-27", "2026-99-99"))
        self.assertEqual(ods.changelog_check(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_changelog_empty_category_rejected(self):
        p = self.w("CHANGELOG.md", GOOD_CHANGELOG.replace("### Added\n- 背景图支持", "### Added\n"))
        # Fixed 仍有条目→应通过；全空才拒。再把 Fixed 掏空：
        p = self.w("CHANGELOG.md", GOOD_CHANGELOG.replace("### Added\n- 背景图支持", "### Added\n").replace("### Fixed\n- 修复丢图", "### Fixed\n"))
        self.assertEqual(ods.changelog_check(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_changelog_missing_section(self):
        p = self.w("CHANGELOG.md", GOOD_CHANGELOG.replace("## [0.7.1] - 2026-11-27", "## [0.7.0] - 2026-11-25"))
        self.assertEqual(ods.changelog_check(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_changelog_missing_link_def(self):
        p = self.w("CHANGELOG.md", GOOD_CHANGELOG.replace("[0.7.1]: https://github.com/onlytools-lab/onlyrep/releases/tag/v0.7.1\n", ""))
        self.assertEqual(ods.changelog_check(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_changelog_structure_only_no_version_needed(self):
        self.assertEqual(ods.changelog_check(str(self.d / "CHANGELOG.md"), "", str(self.d / "onlytools.config.json"), structure_only=True), 0)

    # ---- release notes ----
    def test_release_ok(self):
        self.assertEqual(ods.release(str(self.d / "RN.md"), "0.7.1", str(self.d / "onlytools.config.json")), 0)

    def test_release_wrong_title_rejected(self):
        p = self.w("RN.md", GOOD_NOTES.replace("# OnlyRep v0.7.1", "# OnlyRep v0.7.0"))
        self.assertEqual(ods.release(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_release_filename_does_not_define_version(self):
        p = self.w("RN.md", GOOD_NOTES.replace("OnlyRep-Setup-v0.7.1-x64.exe", "OnlyRep-Setup-x64.exe"))
        self.assertEqual(ods.release(p, "0.7.1", str(self.d / "onlytools.config.json")), 0)

    def test_release_stale_versioned_asset_rejected(self):
        p = self.w("RN.md", GOOD_NOTES.replace("OnlyRep-Setup-v0.7.1-x64.exe", "OnlyRep-Setup-v0.7.0-x64.exe"))
        self.assertEqual(ods.release(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    def test_onlycut_manifest_asset_without_version_in_filename(self):
        notes = GOOD_NOTES.replace("# OnlyRep v0.7.1", "# OnlyCut v1.0.1").replace(
            "OnlyRep-Setup-v0.7.1-x64.exe", "CutPic-Setup-x64.msi").replace(
            "OnlyRep-Portable-v0.7.1-x64.exe", "SHA256SUMS.txt")
        notes_path = self.w("OnlyCut-Notes.md", notes)
        manifest = {"version": "1.0.1", "assets": [
            {"name": "CutPic-Setup-x64.msi", "size": 123, "sha256": "a" * 64},
            {"name": "SHA256SUMS.txt", "size": 88, "sha256": "b" * 64}
        ]}
        manifest_path = self.w("manifest.json", json.dumps(manifest))
        cfg = dict(CFG)
        cfg["product"] = dict(CFG["product"], name="OnlyCut", slug="onlycut")
        cfg_path = self.w("onlycut.config.json", json.dumps(cfg))
        self.assertEqual(ods.release(notes_path, "1.0.1", cfg_path, manifest_path), 0)

    def test_release_manifest_extra_asset_rejected(self):
        manifest = {"version": "0.7.1", "assets": [
            {"name": "unexpected.exe", "size": 12, "sha256": "a" * 64}
        ]}
        manifest_path = self.w("manifest.json", json.dumps(manifest))
        self.assertEqual(ods.release(str(self.d / "RN.md"), "0.7.1", str(self.d / "onlytools.config.json"), manifest_path), 1)

    def test_release_todo_rejected(self):
        p = self.w("RN.md", GOOD_NOTES + "\nTODO\n")
        self.assertEqual(ods.release(p, "0.7.1", str(self.d / "onlytools.config.json")), 1)

    # ---- version ----
    def test_version_ok(self):
        self.assertEqual(ods.version_check("0.7.1", str(self.d / "package.json"), str(self.d / "src-tauri" / "tauri.conf.json")), 0)

    def test_version_mismatch_rejected(self):
        self.assertEqual(ods.version_check("0.7.2", str(self.d / "package.json"), str(self.d / "src-tauri" / "tauri.conf.json")), 1)

    def test_version_legacy_keyword_api_is_preserved(self):
        self.assertEqual(ods.version_check(
            version="0.7.1",
            pkg_path=str(self.d / "package.json"),
            tauri_path=str(self.d / "src-tauri" / "tauri.conf.json")
        ), 0)

    def test_version_uses_declared_dotnet_sources(self):
        project = self.d / "OnlyCut.csproj"
        project.write_text("<Project><PropertyGroup><Version>1.0.1</Version></PropertyGroup></Project>", encoding="utf-8")
        cfg = dict(CFG)
        cfg["build"] = {"versionFiles": ["OnlyCut.csproj"]}
        cfg_path = self.w("onlycut.config.json", json.dumps(cfg))
        self.assertEqual(ods.version_check("1.0.1", config_path=cfg_path), 0)

    def test_version_malformed_msbuild_returns_failure(self):
        project = self.d / "Broken.csproj"
        project.write_text("<Project>", encoding="utf-8")
        cfg = dict(CFG)
        cfg["build"] = {"versionFiles": ["Broken.csproj"]}
        cfg_path = self.w("broken.config.json", json.dumps(cfg))
        self.assertEqual(ods.version_check("1.0.1", config_path=cfg_path), 1)

    def test_adopted_asset_policy_requires_manifest(self):
        cfg = dict(CFG)
        cfg["release"] = {"assetNamingPolicy": {"policyVersion": 1}}
        cfg_path = self.w("adopted.config.json", json.dumps(cfg))
        self.assertEqual(ods.release(str(self.d / "RN.md"), "0.7.1", cfg_path), 1)

    def test_adopted_asset_policy_fails_closed_even_with_manifest(self):
        cfg = dict(CFG)
        cfg["release"] = {"assetNamingPolicy": {"policyVersion": 1}}
        cfg_path = self.w("adopted-with-manifest.config.json", json.dumps(cfg))
        manifest = {"version": "0.7.1", "assets": [
            {"name": "OnlyRep-Setup-v0.7.1-x64.exe", "size": 10, "sha256": "a" * 64}
        ]}
        manifest_path = self.w("manifest.json", json.dumps(manifest))
        self.assertEqual(ods.release(str(self.d / "RN.md"), "0.7.1", cfg_path, manifest_path), 1)

    def test_legacy_asset_config_remains_compatible(self):
        self.assertEqual(ods.release(str(self.d / "RN.md"), "0.7.1", str(self.d / "onlytools.config.json")), 0)

    def test_validate_version_cli_uses_config_driven_api(self):
        import unittest.mock
        with unittest.mock.patch.object(sys, "argv", [
            "ods.py", "validate-version", "--version", "0.7.1",
            "--config", str(self.d / "onlytools.config.json")
        ]):
            self.assertEqual(ods.main(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
