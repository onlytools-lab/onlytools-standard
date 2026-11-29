# PR #10 — Read-only downloader + streamed digest integration

This PR connects the existing downloader and stream verifier without invoking GitHub or modifying a Release. The integration receives a Release snapshot and a **separately trusted** build manifest from the caller. It checks repository, tag, asset inventory, asset IDs and metadata sizes before streaming and hashing asset bytes. A mismatched or failed download returns errors.

## Important limits

- No authentic provenance binding is implemented: `buildSourceSha`, `buildRunId` and `artifactId` are only checked for basic format/presence, not cryptographically tied to a GitHub Actions run. The manifest and Release snapshot must be independently authenticated by a future caller.
- No actual GitHub API request is performed by the tests. The integration is callable with the real read-only adapter, but this PR does not exercise it against GitHub.
- No snapshot re-fetch or race-proof guarantee. A future production adapter must pin Release ID, repository, tag and asset IDs, re-fetch metadata, and fail closed if anything changes.
- The current downloader's 20-second connection timeout is **not** a total transfer deadline. Security review must cover redirect host policy, response types, time bounds and HTTP behavior before live use.
- The read-only integration is **not** invoked by `finalize_release.py`, and never calls DELETE, PATCH, Tag or Release creation. No publication permissions are introduced.

## Next gate

Review CI and security boundaries. Before any real download, add authenticated provenance and an approved read-only live test plan. Before any publication integration, separately review GitHub protected Environment approvals and write-token isolation.
