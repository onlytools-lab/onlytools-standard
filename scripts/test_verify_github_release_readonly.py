"""Offline integration tests; all HTTP bytes are injected, no real API calls."""
import hashlib
import unittest

from scripts.verify_github_release_readonly import verify_github_release_snapshot


class ReadOnlyIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.payload = b"known-build-asset"
        self.trusted = {
            "repository": "onlytools-lab/onlyrep",
            "tag": "v0.7.1",
            "buildSourceSha": "a" * 40,
            "buildRunId": "123",
            "artifactId": "456",
            "assets": [{
                "name": "candidate.exe",
                "size": len(self.payload),
                "sha256": hashlib.sha256(self.payload).hexdigest(),
            }],
        }
        self.release = {
            "repository_full_name": "onlytools-lab/onlyrep",
            "tag_name": "v0.7.1",
            "assets": [{"name": "candidate.exe", "id": 99, "size": len(self.payload)}],
        }
        self.calls = []

    def verify(self, data=None, downloader=None):
        if downloader is None:
            payload = self.payload if data is None else data

            def downloader(repo, asset_id, token, limit):
                self.calls.append((repo, asset_id, token, limit))
                return (payload[i:i+4] for i in range(0, len(payload), 4))

        return verify_github_release_snapshot(
            self.release, self.trusted, "read-only-token", downloader=downloader)

    def test_success_and_pinned_asset_id(self):
        self.assertEqual([], self.verify())
        self.assertEqual("onlytools-lab/onlyrep", self.calls[0][0])
        self.assertEqual(99, self.calls[0][1])

    def test_single_byte_tamper(self):
        self.assertTrue(self.verify(b"X" + self.payload[1:]))

    def test_truncated_download(self):
        self.assertTrue(self.verify(self.payload[:-1]))

    def test_oversized_download(self):
        self.assertTrue(self.verify(self.payload + b"x"))

    def test_wrong_repository_fails_before_download(self):
        self.release["repository_full_name"] = "attacker/repo"
        self.assertTrue(self.verify())
        self.assertFalse(self.calls)

    def test_wrong_tag_fails_before_download(self):
        self.release["tag_name"] = "v0.7.2"
        self.assertTrue(self.verify())
        self.assertFalse(self.calls)

    def test_unexpected_asset_fails_before_download(self):
        self.release["assets"].append({"name": "other", "id": 100, "size": 1})
        self.assertTrue(self.verify())
        self.assertFalse(self.calls)

    def test_duplicate_asset_id_fails_before_download(self):
        self.release["assets"].append({"name": "other", "id": 99, "size": 1})
        self.assertTrue(self.verify())
        self.assertFalse(self.calls)

    def test_http_failure_is_reported(self):
        def failing(*args):
            raise OSError("offline simulated failure")
        self.assertTrue(self.verify(downloader=failing))

    def test_invalid_manifest_fails_without_download(self):
        self.trusted["assets"][0]["sha256"] = "bad"
        self.assertTrue(self.verify())
        self.assertFalse(self.calls)

    def test_missing_token(self):
        self.assertTrue(verify_github_release_snapshot(
            self.release, self.trusted, "", downloader=lambda *args: ()))

    def test_invalid_manifest_input(self):
        self.assertTrue(verify_github_release_snapshot(
            self.release, None, "token", downloader=lambda *args: ()))


if __name__ == "__main__":
    unittest.main()
