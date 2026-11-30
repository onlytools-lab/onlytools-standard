"""Offline policy tests for GitHub Actions run and artifact metadata."""
import unittest
from scripts.verify_build_provenance import verify_build_provenance


class BuildProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.policy = {
            "repository": "onlytools-lab/onlyrep",
            "workflow_id": 321,
            "workflow_path": ".github/workflows/candidate.yml",
            "allowed_events": ["workflow_dispatch"],
            "allowed_refs": ["refs/heads/main"],
        }
        self.manifest = {
            "repository": "onlytools-lab/onlyrep",
            "buildSourceSha": "a" * 40,
            "buildRunId": "12345",
            "artifactId": "67890",
            "artifactName": "candidate-bundle",
            "buildRef": "refs/heads/main",
        }
        self.run = {
            "id": 12345,
            "repository_full_name": "onlytools-lab/onlyrep",
            "head_repository_full_name": "onlytools-lab/onlyrep",
            "head_sha": "a" * 40,
            "workflow_id": 321,
            "path": ".github/workflows/candidate.yml",
            "status": "completed",
            "conclusion": "success",
            "event": "workflow_dispatch",
            "head_branch": "main",
        }
        self.artifact = {
            "id": 67890,
            "name": "candidate-bundle",
            "expired": False,
            "workflow_run": {
                "id": 12345,
                "head_sha": "a" * 40,
                "head_repository_full_name": "onlytools-lab/onlyrep",
            },
        }

    def verify(self):
        return verify_build_provenance(self.policy, self.manifest, self.run, self.artifact)

    def test_valid_provenance_metadata(self):
        self.assertEqual([], self.verify())

    def test_wrong_repository(self):
        self.manifest["repository"] = "attacker/repo"
        self.assertTrue(self.verify())

    def test_wrong_run_id(self):
        self.run["id"] = 7
        self.assertTrue(self.verify())

    def test_wrong_source_sha(self):
        self.run["head_sha"] = "b" * 40
        self.assertTrue(self.verify())

    def test_wrong_workflow_id(self):
        self.run["workflow_id"] = 999
        self.assertTrue(self.verify())

    def test_wrong_workflow_path(self):
        self.run["path"] = ".github/workflows/untrusted.yml"
        self.assertTrue(self.verify())

    def test_failed_or_incomplete_run(self):
        self.run["conclusion"] = "failure"
        self.assertTrue(self.verify())

    def test_disallowed_event(self):
        self.run["event"] = "pull_request"
        self.assertTrue(self.verify())

    def test_wrong_ref(self):
        self.run["head_branch"] = "refs/heads/untrusted"
        self.assertTrue(self.verify())

    def test_ref_not_allowlisted(self):
        self.manifest["buildRef"] = "refs/heads/release-candidate"
        self.run["head_branch"] = "release-candidate"
        self.assertTrue(self.verify())

    def test_artifact_id_mismatch(self):
        self.artifact["id"] = 111
        self.assertTrue(self.verify())

    def test_artifact_run_mismatch(self):
        self.artifact["workflow_run"]["id"] = 222
        self.assertTrue(self.verify())

    def test_expired_or_unknown_artifact(self):
        self.artifact["expired"] = None
        self.assertTrue(self.verify())

    def test_fork_source_rejected(self):
        self.run["head_repository_full_name"] = "fork/onlyrep"
        self.assertTrue(self.verify())

    def test_invalid_policy_allowed_refs_type(self):
        self.policy["allowed_refs"] = "refs/heads/main"
        self.assertTrue(self.verify())

    def test_boolean_workflow_id_rejected(self):
        self.policy["workflow_id"] = True
        self.assertTrue(self.verify())

    def test_non_branch_ref_rejected(self):
        self.manifest["buildRef"] = "refs/tags/v1.0.0"
        self.run["head_branch"] = "v1.0.0"
        self.assertTrue(self.verify())

    def test_branch_metadata_with_whitespace_rejected(self):
        self.run["head_branch"] = "main branch"
        self.assertTrue(self.verify())

    def test_missing_inputs_fail_closed(self):
        self.assertTrue(verify_build_provenance(None, self.manifest, self.run, self.artifact))


if __name__ == "__main__":
    unittest.main()
