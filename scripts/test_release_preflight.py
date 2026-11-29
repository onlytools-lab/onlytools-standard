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


if __name__ == "__main__":
    unittest.main()
