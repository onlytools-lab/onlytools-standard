#!/usr/bin/env python3
"""Fail-closed policy checks for GitHub Actions run and artifact metadata.

This validates consistency of API metadata supplied by an authenticated caller.
It is NOT a cryptographic artifact-attestation verifier.
"""
import re

_SHA = re.compile(r"^[0-9a-f]{40}$")


def verify_build_provenance(policy, manifest, workflow_run, artifact):
    errors = []
    if not all(isinstance(x, dict) for x in (policy, manifest, workflow_run, artifact)):
        return ["all provenance inputs must be objects"]

    required_policy = ("repository", "workflow_id", "workflow_path", "allowed_events", "allowed_refs")
    if any(k not in policy for k in required_policy):
        return ["incomplete provenance policy"]
    repo = policy["repository"]
    if not isinstance(repo, str) or repo.count("/") != 1:
        return ["invalid policy repository"]

    if manifest.get("repository") != repo:
        errors.append("manifest repository mismatch")
    if not isinstance(manifest.get("buildSourceSha"), str) or not _SHA.fullmatch(manifest["buildSourceSha"]):
        errors.append("invalid manifest buildSourceSha")
    run_id = manifest.get("buildRunId")
    artifact_id = manifest.get("artifactId")
    if not isinstance(run_id, str) or not run_id.isdigit():
        errors.append("invalid manifest buildRunId")
    if not isinstance(artifact_id, str) or not artifact_id.isdigit():
        errors.append("invalid manifest artifactId")

    if str(workflow_run.get("id")) != str(run_id):
        errors.append("workflow run ID mismatch")
    if workflow_run.get("repository_full_name") != repo:
        errors.append("workflow run repository mismatch")
    if workflow_run.get("head_repository_full_name") != repo:
        errors.append("workflow source repository mismatch")
    if workflow_run.get("head_sha") != manifest.get("buildSourceSha"):
        errors.append("workflow source SHA mismatch")
    if workflow_run.get("workflow_id") != policy.get("workflow_id"):
        errors.append("workflow ID mismatch")
    if workflow_run.get("path") != policy.get("workflow_path"):
        errors.append("workflow path mismatch")
    if workflow_run.get("status") != "completed" or workflow_run.get("conclusion") != "success":
        errors.append("workflow run is not successfully completed")
    if workflow_run.get("event") not in policy.get("allowed_events", []):
        errors.append("workflow event is not allowed")
    if workflow_run.get("head_branch") != manifest.get("buildRef") or manifest.get("buildRef") not in policy.get("allowed_refs", []):
        errors.append("workflow ref mismatch or ref is not allowed by policy")

    if str(artifact.get("id")) != str(artifact_id):
        errors.append("artifact ID mismatch")
    if artifact.get("name") != manifest.get("artifactName"):
        errors.append("artifact name mismatch")
    if artifact.get("expired") is not False:
        errors.append("artifact is expired or expiry state is unknown")
    artifact_run = artifact.get("workflow_run")
    if not isinstance(artifact_run, dict) or str(artifact_run.get("id")) != str(run_id):
        errors.append("artifact is not bound to the declared workflow run")
    elif artifact_run.get("head_sha") != manifest.get("buildSourceSha"):
        errors.append("artifact source SHA mismatch")
    elif artifact_run.get("head_repository_full_name") != repo:
        errors.append("artifact source repository mismatch")

    return errors
