# PR #11 — GitHub Actions build provenance metadata gate

This PR adds a fail-closed, pure policy function for comparing a candidate manifest with GitHub Actions workflow-run and artifact metadata.

It requires an explicitly configured repository, workflow ID, workflow path, allowed event types and allowed refs. It checks run ID, repository/source repository, source SHA, workflow ID/path, completed-success conclusion, event, ref, artifact ID/name/expiry, and the artifact's associated run/SHA/repository.

## Required caller contract

A future read-only GitHub API adapter must fetch these records from the fixed repository using a read-only credential and normalize them into the documented fields. It must not accept repository names, workflow IDs, workflow paths or allowed refs from the candidate manifest itself. Those values belong to reviewed policy configuration.

## Critical limitation

This is **metadata consistency validation, not cryptographic provenance verification**. It does not validate GitHub Artifact Attestations, Sigstore signatures, OIDC claims, artifact contents, or prove that the workflow definition itself was trustworthy at the time of execution. A compromised workflow or a forged caller-supplied metadata object can still satisfy a pure function. Do not call this a supply-chain authenticity guarantee.

Before production use, add a separate attestation verification step (for example, GitHub artifact attestations verified against the expected repository, workflow identity and source ref), and validate the exact workflow file at the pinned source commit. Only then may the verified manifest be passed into the existing byte-level Release verifier.

No live API calls, credentials, downloads, write permissions, finalizer integration, Tag or Release operations occur in this PR.


## GitHub REST field normalization

GitHub Actions workflow-run `head_branch` is a branch name (for example `main`), not a fully qualified ref. The verifier expects the adapter to preserve that API value and the manifest/policy to use `refs/heads/main`; it compares them as a pair. This gate intentionally allows branch refs only, not tag refs. The adapter must normalize repository full names and artifact workflow-run metadata from the API response without accepting these values from the candidate manifest.
