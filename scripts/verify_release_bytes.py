#!/usr/bin/env python3
"""Offline-only byte verifier. Manifest must be independently trusted."""
import hashlib
from pathlib import Path


def verify_bytes(manifest, asset_bytes):
    """Return errors; no I/O, network access or publication side effects.

    manifest: list of {"name": str, "size": positive int, "sha256": hex}.
    asset_bytes: mapping of exact asset name to bytes.
    """
    errors = []
    if not isinstance(manifest, list) or not manifest:
        return ["manifest must be a nonempty list"]
    if not isinstance(asset_bytes, dict):
        return ["asset bytes must be a mapping"]
    expected = set()
    for item in manifest:
        if not isinstance(item, dict) or set(item) != {"name", "size", "sha256"}:
            return ["invalid manifest entry"]
        name, size, digest = item["name"], item["size"], item["sha256"]
        if (not isinstance(name, str) or not name or name in (".", "..")
                or "/" in name or "\\" in name or ":" in name or name in expected):
            errors.append("invalid or duplicate asset name")
            continue
        expected.add(name)
        if type(size) is not int or size <= 0:
            errors.append("invalid size: " + name)
        if (not isinstance(digest, str) or len(digest) != 64
                or any(c not in "0123456789abcdef" for c in digest)):
            errors.append("invalid sha256: " + name)
            continue
        data = asset_bytes.get(name)
        if not isinstance(data, bytes):
            errors.append("missing bytes: " + name)
            continue
        if len(data) != size:
            errors.append("size mismatch: " + name)
        if hashlib.sha256(data).hexdigest() != digest:
            errors.append("sha256 mismatch: " + name)
    if set(asset_bytes) != expected:
        errors.append("asset name set mismatch")
    return errors
