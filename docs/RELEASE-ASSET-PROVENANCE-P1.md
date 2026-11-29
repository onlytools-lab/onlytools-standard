# P1 / PR #8 — Read-only streamed asset verification

This PR adds **a pure verification core**, not a production GitHub downloader.

The caller supplies a separately trusted manifest containing repository, tag, build source SHA, workflow run ID, artifact ID, and the expected asset name/size/SHA-256 records. The verifier checks those declared identities against the supplied Release snapshot, rejects duplicate/unknown assets, and hashes byte streams by asset ID with a bounded maximum size. The stream provider is injected and can be replaced with a read-only GitHub downloader **only after** authentication and redirect review.

## Trust and security limits

- The function **does not prove** that `buildRunId`, `artifactId`, `buildSourceSha`, or manifest digests actually belong to a trusted GitHub Actions run. The caller must independently validate workflow identity, repository, immutable run/artifact provenance, and the manifest signature or digest.
- GitHub Release responses normally do not contain `repository_full_name`; an adapter must inject this value from a verified, fixed repository context rather than accepting an untrusted payload.
- No network access, token, GitHub API calls, DELETE, PATCH, tag creation, or publishing occurs in this PR.
- Real downloader requirements: authenticate against the intended repo; request asset bytes (not JSON metadata); constrain redirects to reviewed GitHub asset delivery hosts; bound time and bytes; fail closed on network failures.
- Never use the Release's own `SHA256SUMS.txt` as the sole trust anchor.
- A snapshot and re-read can narrow but not eliminate GitHub-side time-of-check/time-of-use races.

## Gate before production integration

1. Review a concrete immutable build provenance mechanism and repository/tag restrictions.
2. Build and test a read-only GitHub download adapter with no write permissions.
3. Demonstrate real asset byte checks in a non-publishing environment.
4. Separately review protected GitHub Environment approvals and write-token isolation.
5. Keep the existing OnlyRep finalizer unchanged until the above are approved.
