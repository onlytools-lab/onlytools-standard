# ONLYTOOLS AI Engineering Handoff

> Copy this file into the task handoff or replace every bracketed field. Do not claim work or checks that were not performed.

## Task identity
- Product / repository: [name and URL]
- Task: [one-sentence objective]
- Source branch: [branch]
- Base commit: [full SHA]
- Working branch: [branch]
- Current head commit: [full SHA]
- Related issue / PR: [URL or none]

## Authority and constraints
- Canonical instructions read: `AGENTS.md` [yes/no]
- Product config read: `onlytools.config.json` [yes/no]
- ONLYTOOLS Skill read: [yes/no]
- Explicitly authorized scope: [scope]
- Prohibited actions: [e.g. no merge, no tag, no public release, no deploy]
- Existing workflows / signing / installer behavior to preserve: [list]

## Repository findings
- Actual stack and toolchain: [verified manifests]
- Current version sources: [paths and values]
- Relevant tests / build scripts: [exact paths and commands]
- Known risks or unknown facts: [list]

## Changes made
| Path | Change | Reason |
|---|---|---|
| [path] | [change] | [reason] |

## Validation evidence
| Command / workflow | Result | Evidence / run URL |
|---|---|---|
| [exact command] | PASS / FAIL / NOT RUN | [link or output] |

- Tests passed: [count and suite]
- Tests failed: [count and cause]
- Tests not run: [list and reason]
- Windows-only checks: [PASS / FAIL / NOT TESTED]
- Manual GUI / install lifecycle checks: [PASS / FAIL / NOT TESTED]

## Residual risk
- [risk and impact]
- [compatibility concern]
- [required follow-up]

## Handoff decision
- PR: [Draft / Ready for Review / none]
- Merge authorized: [yes/no]
- Tag / public Release authorized: [yes/no]
- Deployment authorized: [yes/no]
- Recommended next action: [single concrete action]

## Final statement
Separate what was inspected, changed, and executed. A green CI result proves only the checks that actually ran; it does not imply untested Windows behavior or release approval.
