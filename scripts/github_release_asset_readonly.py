#!/usr/bin/env python3
"""Read-only GitHub Release asset byte adapter.

Requires an explicitly supplied trusted repository and asset ID. Never writes.
Only redirects to HTTPS hosts on the reviewed allowlist are accepted.
"""
import http.client
import urllib.parse

GITHUB_API_HOST = "api.github.com"
ASSET_HOSTS = frozenset({"release-assets.githubusercontent.com", "objects.githubusercontent.com"})
MAX_REDIRECTS = 3
CHUNK_SIZE = 1024 * 1024


def _read_response(response, max_bytes):
    total = 0
    while True:
        chunk = response.read(min(CHUNK_SIZE, max_bytes - total + 1))
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValueError("asset exceeds size limit")
        yield chunk


def stream_github_asset(repository, asset_id, token, max_bytes, connection_factory=None):
    """Yield bytes from a GitHub Release asset, with strict redirect policy.

    The caller must pin repository, asset ID and trusted manifest independently.
    The token is only transmitted to api.github.com; never to redirect hosts.
    """
    if (not isinstance(repository, str) or len(repository.split("/")) != 2 or
            any(not p or not all(c.isalnum() or c in "._-" for c in p)
                for p in repository.split("/"))):
        raise ValueError("invalid repository")
    if type(asset_id) is not int or asset_id <= 0:
        raise ValueError("invalid asset id")
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("invalid size bound")
    if not isinstance(token, str) or not token:
        raise ValueError("missing read-only token")
    factory = connection_factory or (lambda host, timeout: http.client.HTTPSConnection(host, timeout=timeout))
    host = GITHUB_API_HOST
    path = f"/repos/{repository}/releases/assets/{asset_id}"
    for attempt in range(MAX_REDIRECTS + 1):
        conn = factory(host, 20)
        try:
            headers = {"Accept": "application/octet-stream", "User-Agent": "onlytools-release-readonly-verifier"}
            if host == GITHUB_API_HOST:
                headers["Authorization"] = "Bearer " + token
                headers["X-GitHub-Api-Version"] = "2022-11-28"
            conn.request("GET", path, headers=headers)
            response = conn.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                if attempt == MAX_REDIRECTS:
                    raise ValueError("too many redirects")
                location = response.getheader("Location")
                if not location:
                    raise ValueError("redirect missing Location")
                target = urllib.parse.urlsplit(location)
                if (target.scheme != "https" or target.hostname not in ASSET_HOSTS or
                        target.username or target.password or target.port not in (None, 443) or
                        not target.path.startswith("/")):
                    raise ValueError("untrusted redirect destination")
                host = target.hostname
                path = urllib.parse.urlunsplit(("", "", target.path, target.query, ""))
                continue
            if response.status != 200:
                raise ValueError("asset download HTTP " + str(response.status))
            if host == GITHUB_API_HOST and "json" in (response.getheader("Content-Type") or "").lower():
                raise ValueError("GitHub returned metadata, not asset bytes")
            yield from _read_response(response, max_bytes)
            return
        finally:
            conn.close()
