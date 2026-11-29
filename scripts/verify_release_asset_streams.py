#!/usr/bin/env python3
"""Read-only Release asset verification against caller-pinned build provenance.

The caller MUST independently authenticate the manifest and build identity.
No GitHub token, write method or network operation is implemented here.
"""
import hashlib
import re


_SHA = re.compile(r"^[0-9a-f]{40}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


def verify_release_assets(release, trusted, open_asset, max_asset_bytes=2 * 1024**3):
    """Return validation errors. open_asset(asset_id) yields binary chunks.

    trusted: {repository, tag, buildSourceSha, buildRunId, artifactId, assets}.
    This function checks caller-pinned identity but cannot authenticate it.
    """
    errors = []
    if not isinstance(trusted, dict) or not isinstance(release, dict):
        return ["invalid inputs"]
    for field in ("repository", "tag", "buildRunId", "artifactId"):
        if not isinstance(trusted.get(field), str) or not trusted[field]:
            return ["missing trusted identity: " + field]
    if not _SHA.fullmatch(str(trusted.get("buildSourceSha", ""))):
        return ["invalid trusted buildSourceSha"]
    if (release.get("tag_name") != trusted["tag"] or
            release.get("repository_full_name") != trusted["repository"]):
        return ["release identity mismatch"]
    manifest, inventory = trusted.get("assets"), release.get("assets")
    if not isinstance(manifest, list) or not manifest or not isinstance(inventory, list):
        return ["invalid asset lists"]
    expected = {}
    for item in manifest:
        if not isinstance(item, dict) or set(item) != {"name", "size", "sha256"}:
            return ["invalid manifest item"]
        name, size, digest = item["name"], item["size"], item["sha256"]
        if (not isinstance(name, str) or not name or name in (".", "..") or
                any(x in name for x in ("/", "\\", ":")) or name in expected or
                type(size) is not int or size <= 0 or size > max_asset_bytes or
                not isinstance(digest, str) or not _DIGEST.fullmatch(digest)):
            return ["invalid or duplicate manifest entry"]
        expected[name] = item
    actual = {}
    ids = set()
    for item in inventory:
        if not isinstance(item, dict):
            return ["invalid release asset"]
        name, asset_id, size = item.get("name"), item.get("id"), item.get("size")
        if (not isinstance(name, str) or name in actual or
                type(asset_id) is not int or asset_id <= 0 or asset_id in ids or
                type(size) is not int or size <= 0):
            return ["invalid or duplicate release asset"]
        actual[name] = item
        ids.add(asset_id)
    if set(expected) != set(actual):
        return ["release inventory mismatch"]
    for name, spec in expected.items():
        asset = actual[name]
        if asset["size"] != spec["size"]:
            errors.append("metadata size mismatch: " + name)
            continue
        digest, total = hashlib.sha256(), 0
        try:
            for chunk in open_asset(asset["id"]):
                if not isinstance(chunk, bytes) or not chunk:
                    raise ValueError("invalid chunk")
                total += len(chunk)
                if total > spec["size"] or total > max_asset_bytes:
                    raise ValueError("asset exceeds expected size")
                digest.update(chunk)
        except Exception as exc:
            errors.append("asset read failed: " + name + " (" + type(exc).__name__ + ")")
            continue
        if total != spec["size"]:
            errors.append("downloaded size mismatch: " + name)
        if digest.hexdigest() != spec["sha256"]:
            errors.append("downloaded sha256 mismatch: " + name)
    return errors
