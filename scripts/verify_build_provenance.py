#!/usr/bin/env python3
"""Fail-closed consistency checks for normalized GitHub Actions metadata.

This is not a cryptographic artifact-attestation verifier.
The caller must fetch metadata from the fixed repository and normalize it
according to GitHub's REST schema before invoking this function.
"""
import re

_SHA = re.compile(r"^[0-9a-f]{40}$")
_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_BRANCH = re.compile(r"^[^\\s]+$")


def verify_build_provenance(policy, manifest, workflow_run, artifact):
    errors = []
    if not all(isinstance(x, dict) for x in (policy, manifest, workflow_run, artifact)):
        return ["all provenance inputs must be objects"]

    required_policy = ("repository", "workflow_id", "workflow_path", "allowed_events", "allowed_refs")
    if any(k not in policy for k in required_policy):
        return ["incomplete provenance policy"]

    repo = policy["repository"]
    workflow_id = policy["workflow_id"]
    workflow_path = policy["workflow_path"]
    allowed_events = policy["allowed_events"]
    allowed_refs = policy["allowed_refs"]
    if not isinstance(repo, str) or not _REPOSITORY.fullmatch(repo):
        return ["invalid policy repository"]
    if type(workflow_id) is not int or workflow_id <= 0:
        return ["invalid policy workflow_id"]
    if not isinstance(workflow_path, str) or not workflow_path.startswith(".github/workflows/"):
        return ["invalid policy workflow_path"]
    if (not isinstance(allowed_events, list) or not allowed_events or
            any(not isinstance(x, str) or not x for x in allowed_events)):
        return ["invalid policy allowed_events"]
    if (not isinstance(allowed_refs, list) or not allowed_refs or
            any(not isinstance(x, str) or not x.startswith("refs/heads/") for x in allowed_refs)):
        return ["invalid policy allowed_refs"]

    if manifest.get("repository") != repo:
        errors.append("manifest repository mismatch")
    source_sha = manifest.get("buildSourceSha")
    if not isinstance(source_sha, str) or not _SHA.fullmatch(source_sha):
        errors.append("invalid manifest buildSourceSha")

    run_id = manifest.get("buildRunId")
    artifact_id = manifest.get("artifactId")
    if not isinstance(run_id, str) or not run_id.isdigit():
        errors.append("invalid manifest buildRunId")
    if not isinstance(artifact_id, str) or not artifact_id.isdigit():
        errors.append("invalid manifest artifactId")

    if type(workflow_run.get("id")) is not int or str(workflow_run["id"]) != str(run_id):
        errors.append("workflow run ID mismatch")
    if workflow_run.get("repository_full_name") != repo:
        errors.append("workflow run repository mismatch")
    if workflow_run.get("head_repository_full_name") != repo:
        errors.append("workflow source repository mismatch")
    if workflow_run.get("head_sha") != source_sha:
        errors.append("workflow source SHA mismatch")
    if workflow_run.get("workflow_id") != workflow_id:
        errors.append("workflow ID mismatch")
    if workflow_run.get("path") != workflow_path:
        errors.append("workflow path mismatch")
    if workflow_run.get("status") != "completed" or workflow_run.get("conclusion") != "success":
        errors.append("workflow run is not successfully completed")
    if workflow_run.get("event") not in allowed_events:
        errors.append("workflow event is not allowed")

    # GitHub REST workflow_run.head_branch is a branch name (e.g. "main"),
    # while the manifest and policy use a fully qualified Git ref.
    build_ref = manifest.get("buildRef")
    head_branch = workflow_run.get("head_branch")
    if (not isinstance(build_ref, str) or not build_ref.startswith("refs/heads/") or
            not isinstance(head_branch, str) or not _BRANCH.fullmatch(head_branch) or
            build_ref != "refs/heads/" + head_branch or build_ref not in allowed_refs):
        errors.append("workflow ref mismatch or ref is not allowed by policy")

    if type(artifact.get("id")) is not int or str(artifact["id"]) != str(artifact_id):
        errors.append("artifact ID mismatch")
    if artifact.get("name") != manifest.get("artifactName"):
        errors.append("artifact name mismatch")
    if artifact.get("expired") is not False:
        errors.append("artifact is expired or expiry state is unknown")
    artifact_run = artifact.get("workflow_run")
    if not isinstance(artifact_run, dict) or type(artifact_run.get("id")) is not int or str(artifact_run["id"]) != str(run_id):
        errors.append("artifact is not bound to the declared workflow run")
    else:
        if artifact_run.get("head_sha") != source_sha:
            errors.append("artifact source SHA mismatch")
        if artifact_run.get("head_repository_full_name") != repo:
            errors.append("artifact source repository mismatch")

    return errors
