from dataclasses import replace
import hashlib
import hmac
from pathlib import Path
import sqlite3
import tempfile
import unittest

from loci_engine.focused_sessions import Approval, FocusedStore, Session

KEY = b"test-only-review-key".ljust(32, b".")
NOW = 2_000_000
DAY = 86400

def make(title="GPU power", **data):
    return replace(Session("lab", "arc", "engineering", "event-1", 1,
                           NOW - 10 * DAY, title, title + "\n- Verified test.", "a" * 64),
                   **data)

def approve(item, now=NOW):
    a = Approval(item.workspace, item.project, item.digest(), "reviewer", now - 12, now + 60, "", "target")
    return replace(a, mac=hmac.new(KEY, a.message(), hashlib.sha256).hexdigest())

class FocusTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "focus.db"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.store = FocusedStore(self.db, workspace="lab", project="arc", destination="target")

    def publish(self, item, store=None):
        store = store or self.store
        store.stage(item, now=NOW)
        self.assertTrue(store.promote(approve(item), key=KEY, now=NOW))

    def test_pending_and_changed_are_not_retrievable(self):
        item = make()
        changed = replace(item, summary="unapproved change")
        self.store.stage(changed, now=NOW)
        with self.assertRaises(LookupError):
            self.store.promote(approve(item), key=KEY, now=NOW)
        self.assertEqual(self.store.focus("GPU", now=NOW)["hits"], [])

    def test_denies_cross_workspace_and_expired_forged_receipts(self):
        other = make(workspace="other")
        with self.assertRaises(PermissionError):
            self.store.stage(other, now=NOW)
        with self.assertRaises(PermissionError):
            self.store.promote(approve(other), key=KEY, now=NOW)
        candidate = make()
        self.store.stage(candidate, now=NOW)
        for approval, time in ((approve(candidate), NOW + 61),
                               (replace(approve(candidate), mac="0" * 64), NOW)):
            with self.assertRaises(PermissionError):
                self.store.promote(approval, key=KEY, now=time)

    def test_exactly_once_and_receipt_after_restart(self):
        candidate = make()
        self.publish(candidate)
        original = self.store.receipt(candidate.digest())
        with sqlite3.connect(self.path) as db:
            restarted = FocusedStore(db, workspace="lab", project="arc", destination="target")
            restarted.stage(candidate, now=NOW + 1)
            self.assertFalse(restarted.promote(approve(candidate), key=KEY, now=NOW + 1))
            self.assertEqual(restarted.receipt(candidate.digest()), original)
            self.assertEqual(db.execute("SELECT count(*) FROM focused_live").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM focused_stage").fetchone()[0], 0)

    def test_focus_breathes_without_cross_scope_or_history_reheat(self):
        self.publish(make(restored_at=NOW))
        self.publish(make("Firmware recovery", source_id="event-2", observed_at=NOW - DAY))
        other = FocusedStore(self.db, workspace="other", project="arc", destination="target")
        self.publish(make("GPU crash", workspace="other", observed_at=NOW), other)
        project = FocusedStore(self.db, workspace="lab", project="other", destination="target")
        self.publish(make("GPU driver", project="other", observed_at=NOW), project)
        before = self.db.total_changes
        gpu = self.store.focus("GPU", now=NOW)["hits"]
        self.assertEqual([x["session"].title for x in gpu], ["GPU power"])
        self.assertEqual(self.store.focus("firmware", now=NOW)["hits"][0]["session"].title,
                         "Firmware recovery")
        old = self.store.focus("latest GPU", now=NOW)["hits"][0]["heat"]
        later = self.store.focus("latest GPU", now=NOW + DAY)["hits"][0]["heat"]
        self.assertLess(later, old)
        self.assertEqual(self.db.total_changes, before)

    def test_latest_revision_category_and_chronology(self):
        self.publish(make())
        self.publish(make("GPU measured", revision=2))
        self.publish(make("GPU publication", source_id="e2", category="research",
                          observed_at=NOW - DAY))
        self.assertEqual(self.store.focus("latest GPU", now=NOW)["hits"][0]["session"].source_id,
                         "e2")
        self.assertEqual(self.store.focus("GPU timeline", now=NOW)["hits"][0]["session"].revision,
                         2)
        self.assertEqual(len(self.store.focus("GPU", category="research", now=NOW)["hits"]), 1)
        self.assertEqual(self.store.focus("latest", now=NOW)["hits"], [])

    def test_future_invalid_and_stored_payload_mismatch(self):
        with self.assertRaises(ValueError):
            self.store.stage(make(observed_at=NOW+1), now=NOW)
        with self.assertRaises(ValueError):
            self.store.stage(make(summary="x"*1801), now=NOW)
        item = make()
        self.store.stage(item, now=NOW)
        with self.db:
            self.db.execute("UPDATE focused_stage SET payload=?", (make("different").canonical(),))
        with self.assertRaises(PermissionError):
            self.store.promote(approve(item), key=KEY, now=NOW)
        self.assertIsNone(self.store.receipt(item.digest()))

    def test_destination_cannot_be_swapped(self):
        item = make()
        self.store.stage(item, now=NOW)
        with self.assertRaises(PermissionError):
            self.store.promote(replace(approve(item), destination="elsewhere"), key=KEY, now=NOW)
        with self.assertRaises(PermissionError):
            FocusedStore(self.db, workspace="lab", project="arc", destination="elsewhere")

    def test_version_conflict_does_not_replace_good_revision(self):
        self.publish(make())
        bad = make("Same revision, changed")
        self.store.stage(bad, now=NOW)
        with self.assertRaises(ValueError):
            self.store.promote(approve(bad), key=KEY, now=NOW)
        self.assertEqual(self.store.focus("GPU", now=NOW)["hits"][0]["session"].title,
                         "GPU power")

if __name__ == "__main__":
    unittest.main()
