import json
from hashlib import sha256
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from loci_engine.code_learning import LearningLane, Scope
from loci_engine.code_goal import prepare_coding_job
from loci_engine.offline_model_profiles import load_profiles
from loci_engine.path_broker import PathBroker
from loci_engine.scoped_reflection import ScopedReflection
from loci_engine.tenant_access import AccessPolicy, Grant, TenantAccess, VerifiedSession


class CodingLearningTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.access = TenantAccess(Path(tmp.name) / "stores", clock=lambda: 10,
            verify=lambda credential: VerifiedSession("issuer", credential, 100),
            policy=lambda issuer, owner, repo: AccessPolicy(
                issuer, owner, owner, repo, True, 100, False,
                tuple(Grant(owner, repo, "work", op, 100) for op in ("get", "put", "reflect"))))
        self.reflection = ScopedReflection(self.access, verify_outcome=lambda *_: None,
                                           authorize_outcome=lambda *_: None)
        raw = (Path(__file__).parents[1] / "docs" / "model-profiles-v1.json").read_bytes()
        self.profiles = load_profiles(raw, sha256(raw).hexdigest())
        self.scope = Scope("owner", "repo", "coder", "a" * 64)
        self.enabled = True
        self.approved = {}
        self.coder = self.lane(self.scope)
        self.small = self.lane(replace(self.scope, role="small", model_sha256="b" * 64))

    def lane(self, scope):
        return LearningLane(scope, profile=self.profiles["froge"], authorize=lambda _: self.enabled, reflection=self.reflection,
                            approved_notes=lambda s: self.approved.get(s.key, frozenset()))

    def record(self, lane, credential="owner", note="sqlite-bind"):
        return lane.record_candidate(credential, goal_id="goal", task_id="task", attempt_id="one",
             repo_revision="c" * 40, artifact_sha256="d" * 64, suite_sha256="e" * 64, note_id=note)

    def test_specialty_and_source(self):
        note, = self.coder.retrieve("bind sqlite placeholders", specialty="data", limit=1)
        self.assertEqual(note.key, "sqlite-bind")
        self.assertTrue(note.source.startswith("https://docs.python.org/"))
        self.assertEqual(self.coder.retrieve("bind placeholders", specialty="review"), ())

    def test_small_corpus_excludes_coder_only(self):
        self.assertEqual(self.small.retrieve("resolve symlink", specialty="filesystem"), ())
        self.assertTrue(self.coder.retrieve("resolve symlink", specialty="filesystem"))

    def test_reviewed_note_only_breaks_tie(self):
        self.approved[self.coder.scope.key] = frozenset({"sqlite-tx"})
        self.assertEqual(self.coder.retrieve("sqlite", specialty="data")[0].key, "sqlite-tx")
        self.assertEqual(self.coder.retrieve("sqlite bind", specialty="data")[0].key, "sqlite-bind")
        self.assertEqual(self.coder.retrieve("git", specialty="data"), ())

    def test_controls_do_not_use_review_registry(self):
        self.approved[self.coder.scope.key] = None
        self.assertEqual(self.coder.retrieve("sqlite", specialty="data", use_reflection=False)[0].key,
                         "sqlite-bind")
        with self.assertRaises(PermissionError):
            self.coder.retrieve("sqlite", specialty="data")

    def test_own_role_cannot_adopt_coder_only_note(self):
        self.approved[self.small.scope.key] = frozenset({"sqlite-tx"})
        with self.assertRaises(PermissionError):
            self.small.retrieve("sqlite", specialty="data")

    def test_role_and_model_reflections_are_distinct(self):
        item = self.record(self.coder)
        small = self.record(self.small)
        changed = self.record(self.lane(replace(self.scope, model_sha256="f" * 64)))
        self.assertEqual(len({i["record_id"] for i in (item, small, changed)}), 3)

    def test_existing_store_keeps_candidate_not_fact(self):
        item = self.record(self.coder)
        found = self.reflection.read("owner", self.coder.workspace, "work", item["record_id"])
        self.assertIsNone(found["candidate"]["outcome"])
        self.assertFalse(found["production_admission"])
        self.assertIn("sqlite-bind", found["candidate"]["reflection"]["lesson"])
        self.assertIsNone(self.reflection.read("other", self.coder.workspace, "work", item["record_id"]))
        self.assertIsNone(self.reflection.read("owner", self.small.workspace, "work", item["record_id"]))
        with self.assertRaises(PermissionError):
            self.record(self.coder, credential="other")
        with self.assertRaises(ValueError):
            LearningLane(self.scope, profile=self.profiles["canvas"], authorize=lambda _: True,
                         approved_notes=lambda _: frozenset(), reflection=self.reflection)
        self.assertEqual(self.coder.retrieve("sqlite", specialty="data")[0].key, "sqlite-bind")

    def test_revocation_blocks_read_and_write(self):
        self.enabled = False
        with self.assertRaises(PermissionError):
            self.coder.retrieve("sqlite", specialty="data")
        with self.assertRaises(PermissionError):
            self.record(self.coder)

    def test_packet_bounds_and_missing_model_digest(self):
        with self.assertRaises(ValueError):
            prepare_coding_job(self.coder, "one", "é" * 2000, specialty="data")
        request = prepare_coding_job(self.coder, "one", "bind sqlite", specialty="data")
        broker = PathBroker(lambda job: ("fixture", {"lane": job.lane, "placement_verified": True,
            "backend": "local-llama.cpp-vulkan", "cloud_requests_by_this_runner": 0}))
        self.addCleanup(broker.close)
        result = broker.submit(request.job).result(timeout=4)
        self.assertFalse(request.receipt_matches(self.coder, result, lambda *_: True))
        self.assertFalse(request.receipt_matches(self.small, result, lambda *_: True))

    def test_two_independent_lanes_and_verified_release(self):
        barrier = Barrier(2, timeout=4)
        by_lane = {"intel": self.small, "nvidia": self.coder}

        def runner(job):
            packet = json.loads(job.prompt.split("\n", 1)[1])
            self.assertEqual(packet["reference_data"][0]["id"], "sqlite-bind")
            barrier.wait()
            return "fixture", {"lane": job.lane, "placement_verified": True,
                "backend": "local-llama.cpp-vulkan", "cloud_requests_by_this_runner": 0,
                "model_sha256": by_lane[job.lane].scope.model_sha256}

        broker = PathBroker(runner)
        self.addCleanup(broker.close)
        prepared = [prepare_coding_job(v, v.scope.role, "bind sqlite", specialty="data")
                    for v in by_lane.values()]
        futures = [(p, broker.submit(p.job)) for p in prepared]
        for p, future in futures:
            lane = by_lane[p.job.lane]
            self.assertTrue(broker.verified(p.job.key, future,
                            lambda r: p.receipt_matches(lane, r, lambda *_: True)))
            self.assertFalse(p.receipt_matches(lane, future.result(), lambda *_: False))
        self.enabled = False
        with self.assertRaises(PermissionError):
            prepared[0].receipt_matches(self.small, futures[0][1].result(), lambda *_: True)
