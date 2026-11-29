#!/usr/bin/env python3
"""Read-only semantic validation of ONLYTOOLS release evidence.

Does not verify remote GitHub state, authorization authenticity or artifact bytes.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "release-evidence.schema.json"


def schema_errors(record):
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    return ["schema " + ".".join(map(str, error.absolute_path)) + ": " + error.message
            for error in sorted(validator.iter_errors(record), key=lambda e: str(list(e.absolute_path)))]


SHA = re.compile(r"^[a-f0-9]{40}$")
HASH = re.compile(r"^[a-f0-9]{64}$")
VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
STATES = {"PASS", "FAIL", "NOT_RUN", "WAIVED"}


def validate(record, stage="candidate"):
    errors = schema_errors(record)
    if errors:
        return errors
    if not isinstance(record, dict):
        return ["record must be an object"]
    if record.get("schemaVersion") != 1:
        errors.append("schemaVersion must be 1")
    version = record.get("version")
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        errors.append("invalid version")
    if record.get("tag") != "v" + str(version):
        errors.append("tag/version mismatch")
    for field in ("tagTargetSha", "buildSourceSha"):
        value = record.get(field)
        if not isinstance(value, str) or not SHA.fullmatch(value):
            errors.append("invalid " + field)
    for field in ("product", "buildRunId", "artifactId"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            errors.append("missing " + field)
    if (record.get("tagTargetSha") != record.get("buildSourceSha")):
        divergence = record.get("sourceTagDivergence")
        if not isinstance(divergence, dict) or not isinstance(divergence.get("reviewedPaths"), list) or not divergence["reviewedPaths"] or not isinstance(divergence.get("riskAcceptance"), str) or not divergence["riskAcceptance"].strip():
            errors.append("source/tag divergence requires reviewedPaths and riskAcceptance")
    assets = record.get("assets")
    if not isinstance(assets, list) or not assets:
        errors.append("assets must be nonempty")
        assets = []
    names = set()
    for asset in assets:
        if not isinstance(asset, dict):
            errors.append("invalid asset")
            continue
        name = asset.get("name")
        if not isinstance(name, str) or not name or Path(name).name != name or name in (".", "..") or name in names:
            errors.append("invalid or duplicate asset name")
            continue
        names.add(name)
        if type(asset.get("size")) is not int or asset["size"] <= 0:
            errors.append("invalid asset size: " + name)
        digest = asset.get("sha256")
        if not isinstance(digest, str) or not HASH.fullmatch(digest):
            errors.append("invalid asset SHA256: " + name)
    checks = record.get("checks")
    if not isinstance(checks, list) or not checks:
        errors.append("checks must be nonempty")
        checks = []
    ids = set()
    for check in checks:
        if not isinstance(check, dict):
            errors.append("invalid check")
            continue
        ident = check.get("id")
        status = check.get("status")
        if not isinstance(ident, str) or not ident.strip() or ident in ids:
            errors.append("invalid or duplicate check id")
        else:
            ids.add(ident)
        if not isinstance(status, str) or status not in STATES:
            errors.append("invalid check status")
        if status == "WAIVED" and not all(isinstance(check.get(k), str) and check[k].strip() for k in ("waiverReason", "waiverApprover")):
            errors.append("waiver requires reason and approver")
        if status == "FAIL" or (stage in ("draft", "public") and status == "NOT_RUN"):
            errors.append("blocking check: " + str(ident))
    approvals = record.get("approvals")
    if not isinstance(approvals, dict):
        errors.append("approvals must be object")
        approvals = {}
    if stage not in ("candidate", "draft", "public"):
        errors.append("invalid stage")
    for key in (("tagDraft",) if stage == "draft" else ("tagDraft", "publicRelease") if stage == "public" else ()):
        approval = approvals.get(key)
        if not isinstance(approval, dict):
            errors.append("missing " + key + " approval object")
            continue
        for field in ("approver", "scope", "evidence"):
            value = approval.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append("missing " + key + " approval " + field)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence")
    parser.add_argument("--stage", choices=["candidate", "draft", "public"], default="candidate")
    args = parser.parse_args()
    try:
        record = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
        errors = validate(record, args.stage)
    except (OSError, ValueError) as exc:
        errors = [str(exc)]
    for error in errors:
        print("ERROR: " + error, file=sys.stderr)
    if errors:
        return 1
    print("Release evidence structural preflight PASS (not an authorization)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
