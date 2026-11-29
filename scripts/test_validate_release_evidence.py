"""Offline OnlyCut/OnlyRep evidence contract regression tests."""
import copy
import unittest
from scripts.validate_release_evidence import validate


def fixture(product="OnlyCut"):
    version = "1.0.1" if product == "OnlyCut" else "0.7.1"
    record = {
        "schemaVersion": 1, "product": product, "version": version,
        "tag": "v" + version,
        "tagTargetSha": "a" * 40,
        "buildSourceSha": "a" * 40,
        "buildRunId": "46139159100", "artifactId": "15260753305",
        "assets": [{"name": "CutPic-Setup-x64.msi" if product == "OnlyCut" else "OnlyRep-Setup-v0.7.1-x64.msi",
                    "size": 52610127, "sha256": "5" * 64}],
        "checks": [{"id": "local-hash", "status": "PASS"}],
        "approvals": {},
    }
    return record


class EvidenceTests(unittest.TestCase):
    def test_unknown_top_level_field_rejected_by_schema(self):
        record = fixture()
        record["unexpected"] = True
        self.assertTrue(any("schema" in e for e in validate(record)))

    def test_missing_schema_required_field_rejected(self):
        record = fixture()
        del record["artifactId"]
        self.assertTrue(any("schema" in e for e in validate(record)))

    def test_bad_asset_name_type_rejected_without_exception(self):
        record = fixture()
        record["assets"][0]["name"] = ["not-a-name"]
        self.assertTrue(any("schema" in e for e in validate(record)))

    def test_onlycut_candidate(self):
        self.assertEqual([], validate(fixture()))

    def test_onlyrep_candidate(self):
        self.assertEqual([], validate(fixture("OnlyRep")))

    def test_sha_divergence_without_review_fails(self):
        record = fixture()
        record["buildSourceSha"] = "b" * 40
        self.assertTrue(any("divergence" in e for e in validate(record)))

    def test_sha_divergence_reviewed_passes(self):
        record = fixture()
        record["buildSourceSha"] = "b" * 40
        record["sourceTagDivergence"] = {"reviewedPaths": ["docs/release-notes.md"], "riskAcceptance": "Human accepted reviewed documentation-only diff"}
        self.assertEqual([], validate(record))

    def test_wrong_digest_fails(self):
        record = fixture()
        record["assets"][0]["sha256"] = "bad"
        self.assertTrue(any("schema" in e or "SHA256" in e for e in validate(record)))

    def test_duplicate_asset_fails(self):
        record = fixture()
        record["assets"].append(copy.deepcopy(record["assets"][0]))
        self.assertTrue(any("duplicate" in e for e in validate(record)))

    def test_public_requires_separate_approval(self):
        record = fixture()
        record["approvals"]["tagDraft"] = {"approver": "reviewer", "scope": "Tag and Draft only", "evidence": "approval record"}
        self.assertEqual([], validate(record, "draft"))
        self.assertTrue(any("publicRelease" in e for e in validate(record, "public")))

    def test_waiver_without_approver_fails(self):
        record = fixture()
        record["checks"] = [{"id": "gui", "status": "WAIVED", "waiverReason": "Not applicable"}]
        self.assertTrue(any("waiver" in e for e in validate(record)))

    def test_null_draft_approval_fails_closed(self):
        record = fixture()
        record["approvals"]["tagDraft"] = None
        self.assertTrue(any("schema" in e or "tagDraft approval object" in e for e in validate(record, "draft")))

    def test_list_status_fails_closed(self):
        record = fixture()
        record["checks"][0]["status"] = ["PASS"]
        self.assertTrue(any("schema" in e or "invalid check status" in e for e in validate(record)))

    def test_null_public_approval_fails_closed(self):
        record = fixture()
        record["approvals"]["tagDraft"] = {"approver": "r", "scope": "draft", "evidence": "ref"}
        record["approvals"]["publicRelease"] = None
        self.assertTrue(any("schema" in e or "publicRelease approval object" in e for e in validate(record, "public")))

    def test_not_run_blocks_draft(self):
        record = fixture()
        record["checks"] = [{"id": "sandbox", "status": "NOT_RUN"}]
        record["approvals"]["tagDraft"] = {"approver": "reviewer", "scope": "Tag and Draft", "evidence": "approval record"}
        self.assertTrue(any("blocking" in e for e in validate(record, "draft")))


if __name__ == "__main__":
    unittest.main()
