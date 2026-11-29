"""Offline HTTP fakes for the read-only GitHub asset downloader."""
import unittest
from scripts.github_release_asset_readonly import stream_github_asset


class FakeResponse:
    def __init__(self, status, data=b"", location=None, content_type="application/octet-stream"):
        self.status, self.data, self.location, self.content_type = status, data, location, content_type
        self.position = 0

    def getheader(self, name):
        return self.location if name == "Location" else self.content_type if name == "Content-Type" else None

    def read(self, n):
        chunk = self.data[self.position:self.position+n]
        self.position += len(chunk)
        return chunk


class FakeConnection:
    def __init__(self, host, response, calls):
        self.host, self.response, self.calls = host, response, calls

    def request(self, method, path, headers):
        self.calls.append((self.host, method, path, headers))

    def getresponse(self):
        return self.response

    def close(self):
        pass


class DownloaderTests(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def download(self, responses, **kwargs):
        pending = iter(responses)

        def factory(host, timeout):
            self.assertEqual(timeout, 20)
            return FakeConnection(host, next(pending), self.calls)

        return b"".join(stream_github_asset(
            "onlytools-lab/onlyrep", 123, "read-only-token", 100,
            connection_factory=factory, **kwargs))

    def test_direct_bytes(self):
        self.assertEqual(self.download([FakeResponse(200, b"abc")]), b"abc")

    def test_redirect_strips_token(self):
        self.assertEqual(self.download([
            FakeResponse(302, location="https://release-assets.githubusercontent.com/path?sig=123"),
            FakeResponse(200, b"payload"),
        ]), b"payload")
        self.assertIn("Authorization", self.calls[0][3])
        self.assertNotIn("Authorization", self.calls[1][3])

    def test_reject_http_redirect(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(302, location="http://release-assets.githubusercontent.com/path")])

    def test_reject_untrusted_redirect(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(302, location="https://evil.example/path")])

    def test_reject_host_suffix_attack(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(302, location="https://release-assets.githubusercontent.com.evil.example/path")])

    def test_reject_credentials_in_url(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(302, location="https://user@release-assets.githubusercontent.com/path")])

    def test_reject_json_metadata(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(200, b"{}", content_type="application/json")])

    def test_reject_http_error(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(403)])

    def test_reject_oversized_body(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(200, b"x" * 101)])

    def test_reject_missing_location(self):
        with self.assertRaises(ValueError):
            self.download([FakeResponse(302)])

    def test_reject_invalid_repo(self):
        with self.assertRaises(ValueError):
            list(stream_github_asset("owner/repo/extra", 123, "token", 100))


if __name__ == "__main__":
    unittest.main()
