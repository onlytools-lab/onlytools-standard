"""Offline regression tests for read-only preflight; no GitHub writes."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.release_preflight import inspect

VERSION = "1.0.1"
REPO = "https://github.com/onlytools-lab/onlycut"


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.config = {
            "schemaVersion": 2,
            "product": {"name": "OnlyCut", "slug": "onlycut", "tagline": "Image slicing", "category": "Image Tools", "status": "active"},
            "repository": {"owner": "onlytools-lab", "name": "onlycut", "url": REPO},
            "release": {"tagPrefix": "v", "assetNaming": "explicit manifest", "requireSha256": True},
            "build": {"commands": {}, "versionFiles": ["Version.props"]},
        }
        (self.root / "Version.props").write_text("<Project><PropertyGroup><Version>1.0.1</Version></PropertyGroup></Project>")
        (self.root / "dist").mkdir()
        self.payload = b"approved MSI test fixture"
        (self.root / "dist" / "CutPic-Setup-x64.msi").write_bytes(self.payload)
        self.manifest = {"version": VERSION, "assets": [{
            "name": "CutPic-Setup-x64.msi", "size": len(self.payload),
            "sha256": hashlib.sha256(self.payload).hexdigest()
        }]}
        self.notes = ("# OnlyCut v1.0.1\n\n## Highlights\nApproved fixture\n\n"
                      "## Compatibility\nWindows x64\n\n## Downloads\n"
                      "`CutPic-Setup-x64.msi`\n\n## Verification\nTest fixture\n")
        self.changelog = ("# Changelog\n\n## [Unreleased]\n\n"
                          "## [1.0.1] - 2026-11-29\n\n### Fixed\n- MSI test\n\n"
                          f"[Unreleased]: {REPO}/compare/v1.0.1...HEAD\n"
                          f"[1.0.1]: {REPO}/releases/tag/v1.0.1\n")
        self.save()

    def tearDown(self):
        self.tmp.cleanup()

    def save(self):
        (self.root / "onlytools.config.json").write_text(json.dumps(self.config))
        (self.root / "release-manifest.json").write_text(json.dumps(self.manifest))
        (self.root / "RELEASE-NOTES-v1.0.1.md").write_text(self.notes)
        (self.root / "CHANGELOG.md").write_text(self.changelog)

    def run_check(self):
        self.save()
        return inspect("onlytools.config.json", "RELEASE-NOTES-v1.0.1.md",
                       "release-manifest.json", VERSION, self.root)

    def test_versionless_approved_msi_name_passes(self):
        self.assertEqual([], self.run_check())

    def test_extra_download_rejected(self):
        self.notes = self.notes.replace("`CutPic-Setup-x64.msi`", "`CutPic-Setup-x64.msi`\\n`Unexpected-Setup.exe`")
        self.assertTrue(any("exactly match" in e for e in self.run_check()))

    def test_missing_required_config_field_rejected(self):
        del self.config["product"]["slug"]
        self.assertTrue(any("product.slug" in e for e in self.run_check()))

    def test_wrong_hash_fails(self):
        self.manifest["assets"][0]["sha256"] = "0" * 64
        self.assertTrue(any("asset bytes mismatch" in e for e in self.run_check()))

    def test_missing_changelog_version_fails(self):
        self.changelog = self.changelog.replace("## [1.0.1]", "## [1.0.0]")
        self.assertTrue(any("CHANGELOG" in e for e in self.run_check()))

    def test_unresolved_config_fails(self):
        self.config["product"]["tagline"] = "TODO"
        self.assertTrue(any("placeholders" in e for e in self.run_check()))

    def test_missing_asset_fails(self):
        (self.root / "dist" / "CutPic-Setup-x64.msi").unlink()
        self.assertTrue(any("missing local asset" in e for e in self.run_check()))

    def enable_asset_policy_fixture(self):
        self.config["release"]["assetNamingPolicy"] = {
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
                }
            }
        }
        for item in (self.root / "dist").iterdir():
            if item.is_file():
                item.unlink()
        payload_name = "onlycut-setup-v1.0.1-windows-x64.msi"
        payload_path = self.root / "dist" / payload_name
        payload_path.write_bytes(self.payload)
        digest = hashlib.sha256(self.payload).hexdigest()
        checksums_name = "onlycut-checksums-v1.0.1-windows-x64.txt"
        manifest_name = "onlycut-manifest-v1.0.1-windows-x64.json"
        (self.root / "dist" / checksums_name).write_text(
            f"{digest}  {payload_name}\n", encoding="utf-8"
        )
        manifest = {
            "schemaVersion": 1,
            "version": VERSION,
            "checksums": checksums_name,
            "assets": [{
                "name": payload_name,
                "size": len(self.payload),
                "sha256": digest
            }]
        }
        (self.root / "dist" / manifest_name).write_text(json.dumps(manifest), encoding="utf-8")
        self.notes = (
            "# OnlyCut v1.0.1\n\n## Highlights\nApproved fixture\n\n"
            "## Compatibility\nWindows x64\n\n## Downloads\n"
            f"\x60{payload_name}\x60\n\x60{checksums_name}\x60\n\x60{manifest_name}\x60\n\n"
            "## Verification\nTest fixture\n"
        )
        self.save()
        return "dist/" + manifest_name

    def run_adopted_check(self, manifest_path=None):
        manifest_path = manifest_path or self.enable_asset_policy_fixture()
        self.save()
        return inspect(
            "onlytools.config.json", "RELEASE-NOTES-v1.0.1.md",
            manifest_path, VERSION, self.root
        )

    def test_adopted_asset_policy_preflight_passes_canonical_asset_set(self):
        self.assertEqual([], self.run_adopted_check())

    def test_adopted_asset_policy_preflight_rejects_legacy_filename(self):
        manifest_path = self.enable_asset_policy_fixture()
        payload = self.root / "dist" / "onlycut-setup-v1.0.1-windows-x64.msi"
        legacy = self.root / "dist" / "CutPic-Setup-x64.msi"
        payload.rename(legacy)
        self.assertTrue(any("strict Release asset-set" in e or "asset" in e for e in self.run_adopted_check(manifest_path)))

    def test_adopted_asset_policy_preflight_rejects_extra_dist_asset(self):
        self.enable_asset_policy_fixture()
        (self.root / "dist" / "unexpected.zip").write_bytes(b"extra")
        self.assertTrue(any("strict Release asset-set" in e or "Downloads asset set" in e for e in self.run_adopted_check("dist/onlycut-manifest-v1.0.1-windows-x64.json")))

    def test_adopted_asset_policy_preflight_rejects_missing_manifest_path(self):
        self.enable_asset_policy_fixture()
        self.assertTrue(any("Manifest" in e or "manifest" in e for e in inspect(
            "onlytools.config.json", "RELEASE-NOTES-v1.0.1.md",
            "release-manifest.json", VERSION, self.root
        )))


if __name__ == "__main__":
    unittest.main()
