"""Offline, injected-stream tests. Never access GitHub or publish."""
import hashlib
import unittest
from scripts.verify_release_asset_streams import verify_release_assets


class StreamVerificationTests(unittest.TestCase):
    def setUp(self):
        self.payload = b"trusted build output"
        self.trusted = {
            "repository": "onlytools-lab/onlyrep",
            "tag": "v0.7.1",
            "buildSourceSha": "a" * 40,
            "buildRunId": "12345",
            "artifactId": "67890",
            "assets": [{
                "name": "candidate.exe", "size": len(self.payload),
                "sha256": hashlib.sha256(self.payload).hexdigest(),
            }],
        }
        self.release = {
            "repository_full_name": "onlytools-lab/onlyrep",
            "tag_name": "v0.7.1",
            "assets": [{"name": "candidate.exe", "id": 100, "size": len(self.payload)}],
        }

    def check(self, payload=None):
        data = self.payload if payload is None else payload
        return verify_release_assets(self.release, self.trusted,
                                     lambda asset_id: [data[:5], data[5:]])

    def test_valid_stream(self):
        self.assertEqual([], self.check())

    def test_single_byte_tamper(self):
        self.assertTrue(self.check(b"X" + self.payload[1:]))

    def test_missing_byte(self):
        self.assertTrue(self.check(self.payload[:-1]))

    def test_extra_byte(self):
        self.assertTrue(self.check(self.payload + b"x"))

    def test_wrong_repository(self):
        self.release["repository_full_name"] = "other/repo"
        self.assertTrue(self.check())

    def test_wrong_tag(self):
        self.release["tag_name"] = "v0.7.2"
        self.assertTrue(self.check())

    def test_invalid_build_sha(self):
        self.trusted["buildSourceSha"] = "not-a-sha"
        self.assertTrue(self.check())

    def test_duplicate_release_asset(self):
        self.release["assets"].append(dict(self.release["assets"][0], id=101))
        self.assertTrue(self.check())

    def test_unknown_release_asset(self):
        self.release["assets"].append({"name": "unknown", "id": 101, "size": 1})
        self.assertTrue(self.check())

    def test_duplicate_manifest_name(self):
        self.trusted["assets"].append(dict(self.trusted["assets"][0]))
        self.assertTrue(self.check())

    def test_metadata_size_mismatch(self):
        self.release["assets"][0]["size"] += 1
        self.assertTrue(self.check())

    def test_stream_failure(self):
        def failing(asset_id):
            yield b"partial"
            raise OSError("network failure")
        self.assertTrue(verify_release_assets(self.release, self.trusted, failing))

    def test_oversized_chunk(self):
        self.assertTrue(verify_release_assets(
            self.release, self.trusted, lambda asset_id: [b"x" * 1000]))

    def test_nonbytes_chunk(self):
        self.assertTrue(verify_release_assets(
            self.release, self.trusted, lambda asset_id: ["invalid"]))


if __name__ == "__main__":
    unittest.main()
