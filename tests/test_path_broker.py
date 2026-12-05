from concurrent.futures import Future
from dataclasses import replace
import threading
import unittest

from loci_engine.path_broker import (
    CompletionUncertain, Job, LaneUnavailable, PathBroker, SpecEvidence, eligible_speculation,
)


def info(job):
    return {"lane": job.lane, "backend": "local-llama.cpp-vulkan",
            "placement_verified": True, "cloud_requests_by_this_runner": 0}


class PathBrokerTests(unittest.TestCase):
    def test_same_lane_serial_other_lane_parallel_and_backpressure(self):
        first, second, other, unblock = [threading.Event() for _ in range(4)]

        def runner(job):
            {"first":first,"second":second,"other":other}[job.key].set()
            if job.key == "first":
                if not unblock.wait(5):
                    raise TimeoutError
            return "ok", info(job)

        broker = PathBroker(runner, max_pending=3)
        try:
            a = broker.submit(Job("first", "x", "nvidia"))
            self.assertTrue(first.wait(5))
            b = broker.submit(Job("second", "x", "nvidia"))
            c = broker.submit(Job("other", "x", "intel"))
            self.assertTrue(other.wait(5))
            self.assertFalse(second.is_set())
            with self.assertRaises(LaneUnavailable):
                broker.submit(Job("dup", "x", "nvidia", prerequisites=("first",)))
            self.assertFalse(a.cancel())  # An in-flight job keeps its reservation.
            unblock.set()
            self.assertLessEqual(a.result().end_ns, b.result().start_ns)
            self.assertLess(c.result().start_ns, a.result().end_ns)
        finally:
            unblock.set()
            broker.close()

    def test_queue_cap_and_cancel_waiter(self):
        entered, release = threading.Event(), threading.Event()

        def runner(job):
            entered.set()
            if not release.wait(5):
                raise TimeoutError
            return "ok", info(job)

        broker = PathBroker(runner, max_pending=2)
        try:
            a = broker.submit(Job("a", "x", "nvidia"))
            self.assertTrue(entered.wait(5))
            b = broker.submit(Job("b", "x", "nvidia"))
            with self.assertRaises(LaneUnavailable):
                broker.submit(Job("c", "x", "intel"))
            self.assertTrue(b.cancel())
            c = broker.submit(Job("c", "x", "intel"))
            release.set()
            self.assertTrue(a.result().response and c.result().response)
        finally:
            release.set()
            broker.close()

    def test_timeout_quarantines_lane_and_independent_lane_continues(self):
        def runner(job):
            if job.lane == "nvidia":
                raise TimeoutError
            return "ok", info(job)

        broker = PathBroker(runner)
        try:
            with self.assertRaises(CompletionUncertain):
                broker.submit(Job("a", "x", "nvidia")).result()
            with self.assertRaises(LaneUnavailable):
                broker.submit(Job("b", "x", "nvidia"))
            self.assertEqual(broker.submit(Job("c", "x", "intel")).result().response, "ok")
        finally:
            broker.close()

    def test_dependency_needs_matching_verified_receipt_and_no_duplicates(self):
        broker = PathBroker(lambda job: ("ok", info(job)))
        try:
            a = broker.submit(Job("a", "x", "nvidia"))
            a.result()
            extra = Job("b", "x", "intel", prerequisites=("a",))
            with self.assertRaises(LaneUnavailable):
                broker.submit(extra)
            fake = Future()
            fake.set_result(a.result())
            with self.assertRaises(ValueError):
                broker.verified("a", fake, lambda _: True)
            self.assertFalse(broker.verified("a", a, lambda _: False))
            with self.assertRaises(LaneUnavailable):
                broker.submit(extra)
            self.assertTrue(broker.verified("a", a, lambda _: True))
            broker.submit(extra).result()
            with self.assertRaises(LaneUnavailable):
                broker.submit(extra)
        finally:
            broker.close()

    def test_bad_placement_is_not_a_success(self):
        broker = PathBroker(lambda job: ("ok", dict(info(job), placement_verified=False)))
        try:
            with self.assertRaises(CompletionUncertain):
                broker.submit(Job("a", "x", "nvidia")).result()
        finally:
            broker.close()

    def test_speculation_requires_matched_evidence_and_headroom(self):
        ref = dict(target="target", draft="draft", backend="binary", fixture="heldout")
        ev = SpecEvidence(**ref, samples=20, output_parity=True, fit_verified=True,
                          median_improvement_lower_bound=.06, p95_ratio=.97)
        self.assertTrue(eligible_speculation(ev, **ref))
        for other in (None, replace(ev, samples=1), replace(ev, output_parity=False),
                      replace(ev, p95_ratio=1.01), replace(ev, draft="other"),
                      replace(ev, median_improvement_lower_bound=.01),
                      replace(ev, fit_verified=False)):
            with self.subTest(other=other):
                self.assertFalse(eligible_speculation(other, **ref))
