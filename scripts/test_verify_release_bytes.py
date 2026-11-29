"""Offline negative and positive tests; no GitHub token or network."""
import hashlib
import unittest
from scripts.verify_release_bytes import verify_bytes


class VerifyReleaseBytesTests(unittest.TestCase):
    def setUp(self):
        self.data = b"known candidate artifact bytes"
        self.manifest = [{
            "name": "OnlyRep-Setup.exe",
            "size": len(self.data),
            "sha256": hashlib.sha256(self.data).hexdigest(),
        }]

    def test_identical_bytes_pass(self):
        self.assertEqual([], verify_bytes(self.manifest, {"OnlyRep-Setup.exe": self.data}))

    def test_tampered_bytes_fail(self):
        bad = self.data[:-1] + b"!"
        self.assertTrue(verify_bytes(self.manifest, {"OnlyRep-Setup.exe": bad}))

    def test_wrong_digest_fails(self):
        manifest = [dict(self.manifest[0], sha256="0" * 64)]
        self.assertTrue(verify_bytes(manifest, {"OnlyRep-Setup.exe": self.data}))

    def test_missing_bytes_fail(self):
        self.assertTrue(verify_bytes(self.manifest, {}))

    def test_extra_bytes_fail(self):
        self.assertTrue(verify_bytes(self.manifest, {"OnlyRep-Setup.exe": self.data, "extra": b"x"}))

    def test_duplicate_manifest_names_fail(self):
        self.assertTrue(verify_bytes(self.manifest * 2, {"OnlyRep-Setup.exe": self.data}))

    def test_size_mismatch_fails(self):
        manifest = [dict(self.manifest[0], size=len(self.data) + 1)]
        self.assertTrue(verify_bytes(manifest, {"OnlyRep-Setup.exe": self.data}))

    def test_unsafe_name_fails(self):
        manifest = [dict(self.manifest[0], name=r"..\\evil.exe")]
        self.assertTrue(verify_bytes(manifest, {r"..\\evil.exe": self.data}))

    def test_malformed_manifest_fails(self):
        self.assertTrue(verify_bytes([{"name": "x"}], {"x": b"x"}))


if __name__ == "__main__":
    unittest.main()
