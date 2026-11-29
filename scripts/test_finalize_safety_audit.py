"""Read-only characterization tests for the current release finalizer.

These tests intentionally assert existing behavior, including known P0 gaps.
They NEVER use network or real GitHub credentials.
"""
import unittest
from scripts.finalize_release import finalize
from scripts.test_finalize_release import FakeApi, make_release, TAG, LEGACY, ALLOW


class TrackingApi(FakeApi):
    def __init__(self, release):
        super().__init__(release)
        self.published = []

    def publish(self, release_id):
        self.published.append(release_id)
        super().publish(release_id)


class FinalizerSafetyAuditTests(unittest.TestCase):
    @unittest.expectedFailure
    def test_p0_unknown_after_legacy_must_not_delete(self):
        # Desired invariant. Current implementation deletes the legacy asset
        # before encountering the later unknown asset.
        release = make_release(extra=[LEGACY[0], "mystery.zip"])
        api = TrackingApi(release)
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.deleted)
        self.assertEqual([], api.published)

    @unittest.expectedFailure
    def test_p0_missing_required_asset_must_not_delete(self):
        # Missing SHA256SUMS must be rejected before legacy cleanup.
        api = TrackingApi(make_release(omit="SHA256SUMS.txt"))
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.deleted)
        self.assertEqual([], api.published)

    @unittest.expectedFailure
    def test_p0_duplicate_standard_name_must_not_publish(self):
        # Name-set comparison currently hides duplicate asset records.
        duplicate = sorted(ALLOW)[0]
        api = TrackingApi(make_release(extra=[duplicate]))
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.published)

    def test_unknown_first_does_not_mutate(self):
        release = make_release(extra=["mystery.zip"])
        release["assets"].insert(0, release["assets"].pop())
        api = TrackingApi(release)
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.deleted)
        self.assertEqual([], api.published)

    def test_non_draft_does_not_mutate(self):
        api = TrackingApi(make_release(draft=False))
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.deleted)
        self.assertEqual([], api.published)

    def test_missing_asset_is_not_published(self):
        api = TrackingApi(make_release(omit="SHA256SUMS.txt"))
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.published)

    def test_zero_size_is_not_published(self):
        api = TrackingApi(make_release(zero_size=True))
        self.assertEqual(1, finalize(api, TAG))
        self.assertEqual([], api.published)


if __name__ == "__main__":
    unittest.main()
