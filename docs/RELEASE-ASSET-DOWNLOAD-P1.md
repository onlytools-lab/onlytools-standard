# PR #9 — GitHub Release read-only asset downloader

Scope: isolated downloader and offline fake-HTTP tests. No production release access or mutation.

`stream_github_asset(repository, asset_id, token, max_bytes)` calls GitHub's release asset endpoint with `Accept: application/octet-stream`, streams bytes with an upper bound and a 20-second per-connection timeout, rejects non-200 results and JSON metadata, and follows at most three HTTPS redirects to `release-assets.githubusercontent.com` or `objects.githubusercontent.com`. The authorization header is **never** forwarded to a redirect host. The caller supplies a token with read-only repository access; this module cannot enforce token scope.

**Important:** A connection timeout is not a total download deadline. The adapter is a standalone building block and is not yet wired to the offline SHA-256 verifier or a real GitHub CI run. In particular, no independent manifest provenance is authenticated and no real download behavior has been validated. A subsequent review must examine actual GitHub redirect patterns, total transfer deadlines, response content-type checks, and potential hostname/DNS or proxy policy concerns before live use.

A protected publish environment, `contents: write`, and the existing OnlyRep finalizer are explicitly out of scope. No Tag or Release is created.
