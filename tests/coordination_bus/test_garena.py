"""Synthetic CPU/SQLite tests; no live servers, credentials or network writes."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest

from coordination_bus.bus import AuthorizationError, ProtocolError, SecureEventBus
from coordination_bus.garena import ComputeSample, GarenaCoordinator, pace

DIGEST = "a" * 64


class Clock:
    now = 1_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds=10):
        self.now += seconds


@pytest.fixture
def setup(tmp_path):
    path = str(tmp_path / "coordination.sqlite3")
    bus = SecureEventBus(path)
    for agent, ops, reviewer in [
        ("director", {"create_task", "approve_review"}, True),
        ("other", {"create_task"}, False),
        ("worker", {"claim_task", "complete_task", "approve_review"}, True),
        ("worker2", {"claim_task", "complete_task"}, False),
        ("reviewer", {"approve_review"}, True),
        ("outsider", {"create_task"}, False),
    ]:
        bus.register_agent(agent, "synthetic-fixture".ljust(32, "x"),
                           projects={"other-project" if agent == "outsider" else "arc"},
                           operations=ops, reviewer=reviewer)
    clock = Clock()
    targets = {"primary": "worker", "standby": "worker2"}
    stream = GarenaCoordinator(path, bus, "arc", targets, clock=clock)
    yield stream, clock, bus, path, targets
    bus.close()


def sample(clock, load=0.20):
    return ComputeSample(clock(), load, 0.20, 0.20, None, True, 0.01, 0.01)


def enqueue(s, key="one", **kwargs):
    args = dict(actor="director", target="primary", request_key=key,
                digest=DIGEST, total_bytes=100, source_at=250.0)
    return s.enqueue(**(args | kwargs))


def claim(s, c, **kwargs):
    return s.claim_next(**(dict(actor="worker", target="primary",
                               sample=sample(c)) | kwargs))


def stage(s, c, update):
    grant = claim(s, c)
    assert grant["update_id"] == update and grant["operation"] == "stage"
    assert s.complete_chunk(actor="worker", update_id=update, lease=grant["lease"],
                            bytes_written=grant["max_bytes"], final_digest=DIGEST) == "staged"
    c.advance()


def approve(s, update, **kwargs):
    s.approve(**(dict(actor="reviewer", update_id=update, digest=DIGEST,
                       target="primary") | kwargs))


def test_idempotent_enqueue_and_mismatch(setup):
    s, *_ = setup
    a = enqueue(s)
    assert enqueue(s) == a
    with pytest.raises(ProtocolError):
        enqueue(s, total_bytes=101)
    assert len(s.notices(actor="director")) == 1


def test_authority_and_target_registry(setup):
    s, c, bus, path, targets = setup
    with pytest.raises(AuthorizationError):
        enqueue(s, actor="outsider")
    with pytest.raises(AuthorizationError):
        enqueue(s, target="unknown")
    with pytest.raises(AuthorizationError):
        claim(s, c, actor="worker2")
    with pytest.raises(AuthorizationError):
        GarenaCoordinator(path, bus, "arc", {**targets, "primary": "worker2"})
    with pytest.raises(ValueError):
        GarenaCoordinator(path + ".wrong", bus, "arc", targets)


def test_two_instances_race_only_one_permit(setup):
    s, c, bus, path, targets = setup
    u = enqueue(s)
    s2 = GarenaCoordinator(path, bus, "arc", targets, clock=c)
    with ThreadPoolExecutor(max_workers=2) as executor:
        grants = list(executor.map(lambda stream: claim(stream, c), [s, s2]))
    assert sorted(g["status"] for g in grants) == ["permitted", "waiting"]
    assert all(g["update_id"] == u for g in grants)
    assert s.status(actor="director", update_id=u)["state"] == "staging"


def test_restart_recovers_fifo_and_pending_receipt(setup):
    s, c, bus, path, targets = setup
    u = enqueue(s)
    enqueue(s, "two")
    grant = claim(s, c)
    restarted = GarenaCoordinator(path, bus, "arc", targets, clock=c)
    assert claim(restarted, c)["reason"] == "worker_receipt_pending"
    assert restarted.complete_chunk(actor="worker", update_id=u, lease=grant["lease"],
                                    bytes_written=100, final_digest=DIGEST) == "staged"
    assert claim(restarted, c)["reason"] == "approval_required"


def test_full_sequence_and_separate_times(setup):
    s, c, *_ = setup
    first = enqueue(s)
    second = enqueue(s, "two")
    stage(s, c, first)
    assert claim(s, c)["reason"] == "approval_required"
    approve(s, first)
    grant = claim(s, c)
    assert grant["operation"] == "apply" and grant["update_id"] == first
    c.advance()
    assert s.complete_apply(actor="worker", update_id=first, lease=grant["lease"],
                            digest=DIGEST) == "applied"
    assert claim(s, c)["reason"] == "worker_receipt_pending"
    applied = s.status(actor="director", update_id=first)
    assert applied["acknowledged_at"] is None
    c.advance()
    s.acknowledge(actor="worker", update_id=first, lease=grant["lease"], digest=DIGEST)
    done = s.status(actor="director", update_id=first)
    assert done["state"] == "acknowledged"
    assert done["source_at"] == 250.0
    assert done["source_at"] < done["queued_at"] <= done["staged_at"] < done["applied_at"] < done["acknowledged_at"]
    assert claim(s, c)["update_id"] == second


def test_independent_targets_can_stage_in_parallel(setup):
    s, c, *_ = setup
    one = enqueue(s)
    two = enqueue(s, target="standby")
    assert claim(s, c)["update_id"] == one
    assert claim(s, c, actor="worker2", target="standby")["update_id"] == two


def test_chunking_adapts_to_pressure_between_receipts(setup):
    s, c, *_ = setup
    u = enqueue(s, total_bytes=2_000_000, intensity=2)
    first = claim(s, c)
    assert first["max_bytes"] == 524_288
    s.complete_chunk(actor="worker", update_id=u, lease=first["lease"],
                     bytes_written=first["max_bytes"])
    assert claim(s, c)["reason"] == "paced_interval"
    c.advance()
    slow = claim(s, c, sample=sample(c, 0.75))
    assert slow["offset"] == first["max_bytes"]
    assert 0 < slow["max_bytes"] < first["max_bytes"]
    assert slow["retry_after_s"] > first["retry_after_s"] and slow["pace"] == "throttled"
    s.complete_chunk(actor="worker", update_id=u, lease=slow["lease"],
                     bytes_written=slow["max_bytes"])
    c.advance()
    assert claim(s, c, sample=sample(c, 0.95))["reason"] == "compute_saturated"
    assert any(n["kind"] == "throttled" for n in s.notices(actor="director"))


@pytest.mark.parametrize("changes,reason", [
    ({"cpu": float("nan")}, "telemetry_invalid"),
    ({"cpu": 1.1}, "telemetry_invalid"),
    ({"observed_at": 900.0}, "telemetry_stale"),
    ({"observed_at": 1001.0}, "telemetry_stale"),
    ({"clock_synchronized": False}, "clock_unverified"),
    ({"clock_offset_s": -0.49, "clock_uncertainty_s": 0.02}, "clock_skew"),
    ({"gpu": 0.95}, "compute_saturated"),
])
def test_unsafe_telemetry_pauses(changes, reason):
    c = Clock()
    result = pace(replace(sample(c), **changes), 1, c())
    assert result.state == "paused" and result.reason == reason and result.chunk_bytes == 0


def test_clock_warning_throttles_and_missing_sample_pauses():
    c = Clock()
    result = pace(replace(sample(c), clock_offset_s=0.12), 1, c())
    assert result.state == "throttled" and result.reason == "clock_uncertain"
    assert pace(None, 1, c()).reason == "telemetry_missing"


def test_notice_cursor_scope_and_no_repeated_pause_spam(setup):
    s, c, *_ = setup
    enqueue(s)
    for _ in range(3):
        assert claim(s, c, sample=None)["reason"] == "telemetry_missing"
    notices = s.notices(actor="director")
    assert [n["kind"] for n in notices] == ["queued", "waiting"]
    assert s.notices(actor="other") == []
    with pytest.raises(AuthorizationError):
        s.notices(actor="outsider")
    assert s.notices(actor="director", after=notices[0]["cursor"]) == notices[1:]
    claim(s, c)
    assert [n["kind"] for n in s.notices(actor="director")][-2:] == ["resumed", "staging"]


def test_corrupt_digest_blocks_next_update(setup):
    s, c, *_ = setup
    u = enqueue(s)
    enqueue(s, "two")
    grant = claim(s, c)
    assert s.complete_chunk(actor="worker", update_id=u, lease=grant["lease"],
                            bytes_written=100, final_digest="b" * 64) == "quarantined"
    with pytest.raises(ProtocolError):
        approve(s, u)
    assert claim(s, c)["reason"] == "reconciliation_required"
    assert s.status(actor="director", update_id=u)["acknowledged_at"] is None


def test_stale_receipt_and_incorrect_chunk_do_not_advance(setup):
    s, c, *_ = setup
    u = enqueue(s)
    grant = claim(s, c)
    with pytest.raises(ProtocolError):
        s.complete_chunk(actor="worker", update_id=u, lease="old",
                         bytes_written=100, final_digest=DIGEST)
    with pytest.raises(ProtocolError):
        s.complete_chunk(actor="worker", update_id=u, lease=grant["lease"],
                         bytes_written=99, final_digest=DIGEST)
    assert s.status(actor="director", update_id=u)["staged_bytes"] == 0
    assert claim(s, c)["reason"] == "worker_receipt_pending"


def test_approval_scope_independence_and_expiry(setup):
    s, c, *_ = setup
    u = enqueue(s)
    stage(s, c, u)
    for actor in ("director", "worker", "other"):
        with pytest.raises(AuthorizationError):
            approve(s, u, actor=actor)
    with pytest.raises(ProtocolError):
        approve(s, u, digest="b" * 64)
    with pytest.raises(ProtocolError):
        approve(s, u, target="standby")
    approve(s, u, ttl_s=1)
    c.advance()
    assert claim(s, c)["reason"] == "approval_required"


def test_ambiguous_receipt_quarantines_and_notifies(setup):
    s, c, *_ = setup
    u = enqueue(s)
    grant = claim(s, c)
    s.report_failure(actor="worker", update_id=u, lease=grant["lease"], reason="receipt_uncertain")
    assert claim(s, c)["reason"] == "reconciliation_required"
    assert any(n["kind"] == "quarantined" and n["reason"] == "receipt_uncertain"
               for n in s.notices(actor="director"))
    with pytest.raises(AuthorizationError):
        s.status(actor="other", update_id=u)
