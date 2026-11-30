#!/usr/bin/env python3
"""Read-only, cross-product release preflight. Never accesses GitHub or writes files."""
import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from . import ods
    from .check_product_version import check as check_versions
except ImportError:
    import ods
    from check_product_version import check as check_versions

SHA256 = re.compile(r"^[0-9a-f]{64}$")
STATUS = {"active", "beta", "development", "archived"}


def inspect(config_path, notes_path, manifest_path, version, root=Path(".")):
    root = Path(root).resolve()
    errors = []
    def load(path):
        p = root / path
        if Path(path).is_absolute() or ".." in Path(path).parts:
            raise ValueError("unsafe path: " + str(path))
        if not p.resolve().is_relative_to(root):
            raise ValueError("path escapes release root: " + str(path))
        return json.loads(p.read_text(encoding="utf-8"))
    try:
        cfg = load(config_path)
        product = cfg.get("product", {})
        release = cfg.get("release", {})
        build = cfg.get("build", {})
        version_pattern = ods.ASSET_SEMVER_RE if release.get("assetNamingPolicy") is not None else ods.SEMVER
        if not version_pattern.fullmatch(version):
            errors.append("invalid target version")
        if cfg.get("schemaVersion") != 2:
            errors.append("schemaVersion must be 2")
        for field in ("name", "slug", "tagline", "category", "status"):
            if not isinstance(product.get(field), str) or not product[field].strip():
                errors.append("missing product." + field)
        if not re.fullmatch(r"[a-z0-9-]+", str(product.get("slug", ""))):
            errors.append("invalid product.slug")
        if product.get("status") not in STATUS:
            errors.append("invalid product.status")
        repository = cfg.get("repository", {})
        for field in ("name", "url"):
            if not isinstance(repository.get(field), str) or not repository[field].strip():
                errors.append("missing repository." + field)
        if cfg.get("repository", {}).get("owner") != "onlytools-lab":
            errors.append("invalid repository.owner")
        if not isinstance(release.get("assetNaming"), str) or not release["assetNaming"].strip():
            errors.append("missing release.assetNaming")
        if not isinstance(build.get("commands"), dict):
            errors.append("missing build.commands")
        if release.get("tagPrefix") != "v" or release.get("requireSha256") is not True:
            errors.append("release must require v tags and SHA256")
        if "TODO" in json.dumps(cfg, ensure_ascii=False) or "待确认" in json.dumps(cfg, ensure_ascii=False):
            errors.append("config has unresolved placeholders")
        version_files = build.get("versionFiles")
        if not isinstance(version_files, list) or not version_files:
            errors.append("build.versionFiles must explicitly list version sources")
        else:
            for source in version_files:
                if not isinstance(source, str) or not source or Path(source).is_absolute() or ".." in Path(source).parts or not (root / source).resolve().is_relative_to(root):
                    raise ValueError("unsafe version source: " + str(source))
            previous = Path.cwd()
            try:
                import os
                os.chdir(root)
                check_versions(version, version_files)
            finally:
                os.chdir(previous)
        notes = root / notes_path
        if Path(notes_path).is_absolute() or ".." in Path(notes_path).parts or not notes.resolve().is_relative_to(root):
            raise ValueError("unsafe notes path")
        body = notes.read_text(encoding="utf-8")
        if not body.startswith("# " + product.get("name", "") + " v" + version + "\n"):
            errors.append("Release Notes title/version mismatch")
        for section in ("Highlights", "Compatibility", "Downloads", "Verification"):
            if not re.search(r"(?m)^## " + section + r"\s*$", body):
                errors.append("missing Notes section: " + section)
        if "TODO" in body or "待补充" in body or ods.PH.search(body):
            errors.append("Notes contain placeholders")
        manifest = load(manifest_path)
        match = re.search(r"(?ms)^## Downloads\s*(.*?)(?=^## |\Z)", body)
        downloads = set(re.findall(r"\x60([^\x60]+)\x60", match.group(1))) if match else set()
        download_assets = {item for item in downloads if re.search(r"\.(?:exe|msi|msix|zip|7z|html|txt|json)$", item, re.I)}
        dist = root / "dist"
        if release.get("assetNamingPolicy") is not None:
            if ods.config(str(root / config_path)) != 0:
                errors.append("product config failed canonical JSON Schema validation")
            manifest_file = root / manifest_path
            if not dist.is_dir():
                errors.append("dist directory missing for adopted asset policy")
            elif manifest_file.resolve().parent != dist.resolve():
                errors.append("adopted-policy Manifest must be located directly inside dist")
            elif ods.validate_assets(
                version, "v" + version, str(manifest_file), str(dist), str(root / config_path)
            ) != 0:
                errors.append("strict Release asset-set validation failed")
            if dist.is_dir():
                actual = {p.name for p in dist.iterdir() if p.is_file() and not p.is_symlink()}
                if not actual or actual != download_assets:
                    errors.append("Notes Downloads asset set must exactly match validated dist inventory")
        else:
            # Historical/legacy products retain their pre-adoption manifest contract.
            if manifest.get("version") != version:
                errors.append("manifest version mismatch")
            assets = manifest.get("assets")
            if not isinstance(assets, list) or not assets:
                errors.append("manifest assets must be nonempty")
                assets = []
            names = set()
            for asset in assets:
                if not isinstance(asset, dict):
                    errors.append("invalid asset entry")
                    continue
                name = asset.get("name", "")
                if (not isinstance(name, str) or not name or name in names or
                        Path(name).name != name or name in (".", "..")):
                    errors.append("invalid/duplicate asset name")
                    continue
                names.add(name)
                size, digest = asset.get("size"), asset.get("sha256")
                if type(size) is not int or size <= 0 or not isinstance(digest, str) or not SHA256.fullmatch(digest):
                    errors.append("invalid size/digest: " + name)
                    continue
                local = root / "dist" / name
                if not local.resolve().is_relative_to((root / "dist").resolve()):
                    errors.append("asset path escapes dist: " + name)
                    continue
                if not local.is_file():
                    errors.append("missing local asset: " + name)
                    continue
                data_hash = hashlib.sha256()
                with local.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        data_hash.update(chunk)
                if local.stat().st_size != size or data_hash.hexdigest() != digest:
                    errors.append("asset bytes mismatch: " + name)
            if not names or names != download_assets:
                errors.append("Notes Downloads asset set must exactly match manifest")
            if dist.is_dir():
                actual = {p.name for p in dist.iterdir() if p.is_file()}
                if actual != names:
                    errors.append("dist asset set must exactly match manifest")
        # Reuse existing target-version changelog gate without changing its CLI.
        previous = Path.cwd()
        try:
            import os
            os.chdir(root)
            if ods.changelog_check("CHANGELOG.md", version, config_path) != 0:
                errors.append("target-version CHANGELOG gate failed")
        finally:
            os.chdir(previous)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, ET.ParseError) as exc:
        errors.append(str(exc))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--config", default="onlytools.config.json")
    parser.add_argument("--notes", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    errors = inspect(args.config, args.notes, args.manifest, args.version, args.root)
    for error in errors:
        print("ERROR: " + error, file=sys.stderr)
    if errors:
        return 1
    print("Read-only release preflight PASS for v" + args.version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
