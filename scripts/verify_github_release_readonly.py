#!/usr/bin/env python3
"""Read-only integration of the GitHub downloader and streaming SHA-256 verifier.

Release snapshot and manifest are caller-supplied; neither is authenticated here.
"""
from scripts.github_release_asset_readonly import stream_github_asset
from scripts.verify_release_asset_streams import verify_release_assets


def verify_github_release_snapshot(release, trusted, token, *,
                                   downloader=stream_github_asset,
                                   max_asset_bytes=2 * 1024**3):
    """Return errors without modifying any GitHub state.

    Caller must independently authenticate manifest provenance, repository,
    build run, artifact ID, source commit and release snapshot.
    """
    if not isinstance(trusted, dict):
        return ["invalid trusted manifest"]
    repository = trusted.get("repository")
    if not isinstance(repository, str) or not repository:
        return ["invalid trusted repository"]
    if not isinstance(token, str) or not token:
        return ["missing read-only token"]

    def open_asset(asset_id):
        return downloader(repository, asset_id, token, max_asset_bytes)

    return verify_release_assets(
        release, trusted, open_asset, max_asset_bytes=max_asset_bytes)
