"""Garena: ordered, durable, load-aware staging for the canonical coordination bus.

Internal service API only. Actor IDs, target assignments, telemetry and worker
receipts must be bound to authenticated server-side adapters. This module never
moves bytes, executes commands, starts a VPS job or grants external authority.
Use one authoritative database on a local filesystem, not replicated SQLite.
"""
from __future__ import annotations

import math
import os
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass

from .bus import AuthorizationError, ProtocolError, SecureEventBus

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_CHUNK = 1_048_576
_MAX_AGE = 15.0
_WARN_CLOCK = 0.100
_STOP_CLOCK = 0.500


@dataclass(frozen=True)
class ComputeSample:
    observed_at: float
    cpu: float
    memory: float
    io: float
    gpu: float | None = None
    clock_synchronized: bool = False
    clock_offset_s: float | None = None
    clock_uncertainty_s: float | None = None


@dataclass(frozen=True)
class Pace:
    state: str
    reason: str
    chunk_bytes: int
    interval_s: float


def pace(sample: ComputeSample | None, intensity: int, now: float) -> Pace:
    """Conservative initial policy; calibrate on real host telemetry."""
    if type(intensity) is not int or intensity not in (1, 2, 3):
        raise ProtocolError("invalid compute intensity")
    paused = lambda reason: Pace("paused", reason, 0, 2.0)
    if sample is None:
        return paused("telemetry_missing")
    if not isinstance(sample.observed_at, (float, int)) or not math.isfinite(sample.observed_at):
        return paused("telemetry_invalid")
    if sample.observed_at > now + _WARN_CLOCK or now - sample.observed_at > _MAX_AGE:
        return paused("telemetry_stale")
    loads = [sample.cpu, sample.memory, sample.io]
    if sample.gpu is not None:
        loads.append(sample.gpu)
    if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in loads):
        return paused("telemetry_invalid")
    offset, uncertainty = sample.clock_offset_s, sample.clock_uncertainty_s
    if (sample.clock_synchronized is not True or type(offset) not in (int, float)
            or type(uncertainty) not in (int, float)
            or not math.isfinite(offset) or not math.isfinite(uncertainty) or uncertainty < 0):
        return paused("clock_unverified")
    clock_error = abs(offset) + uncertainty
    if clock_error > _STOP_CLOCK:
        return paused("clock_skew")
    pressure = max(loads)
    if pressure >= 0.85:
        return paused("compute_saturated")
    if pressure >= 0.60 or clock_error > _WARN_CLOCK:
        fraction = max(0.125, 1.0 - pressure)
        reason = "clock_uncertain" if clock_error > _WARN_CLOCK else "compute_pressure"
        return Pace("throttled", reason, max(1, int(_CHUNK * fraction / intensity)),
                    0.5 * intensity / fraction)
    return Pace("normal", "capacity_available", _CHUNK // intensity, 0.1 * intensity)


class GarenaCoordinator:
    """One logical sequencer; independent local clients share its transactions.

    A claim is a fenced permit, not evidence of transmission. An ambiguous or
    quarantined operation blocks the target FIFO until explicit reconciliation.
    """

    def __init__(self, db_path: str, bus: SecureEventBus, project: str,
                 target_workers: dict[str, str], *, clock=time.time):
        if db_path == ":memory:" or not db_path:
            raise ValueError("a durable local database path is required")
        bus_file = bus.db.execute("PRAGMA database_list").fetchone()[2]
        if not bus_file or os.path.realpath(bus_file) != os.path.realpath(db_path):
            raise ValueError("Garena must share the authoritative coordination database")
        self.db_path = os.path.realpath(db_path)
        self.bus = bus
        self.project = project
        self.target_workers = dict(target_workers)
        self.clock = clock
        with self._tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS garena_targets (
                project TEXT NOT NULL, target TEXT NOT NULL, worker TEXT NOT NULL,
                PRIMARY KEY(project,target)
            )""")
            for target, worker in self.target_workers.items():
                if not isinstance(target, str) or not target.strip() or not isinstance(worker, str):
                    raise ValueError("invalid target registry")
                existing = db.execute("SELECT worker FROM garena_targets WHERE project=? AND target=?",
                                      (project, target)).fetchone()
                if existing and existing["worker"] != worker:
                    raise AuthorizationError("target worker registry conflicts with durable assignment")
                db.execute("INSERT OR IGNORE INTO garena_targets VALUES (?,?,?)",
                           (project, target, worker))
            db.execute("""CREATE TABLE IF NOT EXISTS garena_updates (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
                target TEXT NOT NULL, request_key TEXT NOT NULL, requester TEXT NOT NULL,
                digest TEXT NOT NULL, total_bytes INTEGER NOT NULL,
                intensity INTEGER NOT NULL, source_at REAL, queued_at REAL NOT NULL,
                state TEXT NOT NULL DEFAULT 'queued', staged_bytes INTEGER NOT NULL DEFAULT 0,
                lease TEXT, permit_bytes INTEGER NOT NULL DEFAULT 0,
                next_at REAL NOT NULL DEFAULT 0, wait_reason TEXT,
                approved_by TEXT, approval_until REAL, staged_at REAL, applied_at REAL,
                acknowledged_at REAL, UNIQUE(project,target,request_key)
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS garena_fifo
                ON garena_updates(project,target,id)""")
            db.execute("""CREATE TABLE IF NOT EXISTS garena_notices (
                cursor INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
                requester TEXT NOT NULL, update_id INTEGER NOT NULL, target TEXT NOT NULL,
                kind TEXT NOT NULL, reason TEXT NOT NULL, event_at REAL NOT NULL,
                staged_bytes INTEGER NOT NULL, total_bytes INTEGER NOT NULL
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS garena_notice_scope
                ON garena_notices(project,requester,cursor)""")

    @contextmanager
    def _tx(self, *, read_only=False):
        db = sqlite3.connect(self.db_path, timeout=5, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            if read_only:
                db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def _target(self, target):
        if target not in self.target_workers:
            raise AuthorizationError("target is not registered")
        return self.target_workers[target]

    def _worker(self, actor, target, operation):
        self.bus.authorize(actor, self.project, operation)
        if self._target(target) != actor:
            raise AuthorizationError("worker is not assigned to target")

    def _row(self, db, update_id):
        row = db.execute("SELECT * FROM garena_updates WHERE id=? AND project=?",
                         (update_id, self.project)).fetchone()
        if row is None:
            raise ProtocolError("unknown update")
        return row

    def _notice(self, db, row, kind, reason, now):
        db.execute("""INSERT INTO garena_notices
            (project,requester,update_id,target,kind,reason,event_at,staged_bytes,total_bytes)
            VALUES (?,?,?,?,?,?,?,?,?)""",
                   (self.project, row["requester"], row["id"], row["target"],
                    kind, reason, now, row["staged_bytes"], row["total_bytes"]))

    def _wait(self, db, row, reason, now, retry_s=2.0):
        if row["wait_reason"] != reason:
            db.execute("UPDATE garena_updates SET wait_reason=? WHERE id=?",
                       (reason, row["id"]))
            self._notice(db, row, "waiting", reason, now)
        return {"status": "waiting", "update_id": row["id"],
                "reason": reason, "retry_after_s": max(0.1, retry_s)}

    def enqueue(self, *, actor: str, target: str, request_key: str, digest: str,
                total_bytes: int, intensity: int = 1, source_at: float | None = None) -> int:
        self.bus.authorize(actor, self.project, "create_task")
        self._target(target)
        if (not isinstance(digest, str) or not _SHA256.fullmatch(digest)
                or not isinstance(request_key, str) or not 1 <= len(request_key) <= 200
                or type(total_bytes) is not int or not 1 <= total_bytes <= 2**50
                or type(intensity) is not int or intensity not in (1, 2, 3)
                or (source_at is not None and (type(source_at) not in (float, int)
                                               or not math.isfinite(source_at)))):
            raise ProtocolError("invalid update metadata")
        now = self.clock()
        with self._tx() as db:
            existing = db.execute("""SELECT * FROM garena_updates
                WHERE project=? AND target=? AND request_key=?""",
                                  (self.project, target, request_key)).fetchone()
            if existing:
                if (existing["requester"], existing["digest"], existing["total_bytes"],
                    existing["intensity"], existing["source_at"]) != (
                        actor, digest, total_bytes, intensity, source_at):
                    raise ProtocolError("idempotency key reused with different metadata")
                return existing["id"]
            cur = db.execute("""INSERT INTO garena_updates
                (project,target,request_key,requester,digest,total_bytes,intensity,source_at,queued_at)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                             (self.project, target, request_key, actor, digest, total_bytes,
                              intensity, source_at, now))
            update_id = cur.lastrowid
            self._notice(db, self._row(db, update_id), "queued", "awaiting_staging", now)
            return update_id

    def claim_next(self, *, actor: str, target: str, sample: ComputeSample | None) -> dict:
        self._worker(actor, target, "claim_task")
        with self._tx() as db:
            now = self.clock()
            row = db.execute("""SELECT * FROM garena_updates WHERE project=? AND target=?
                AND state!='acknowledged' ORDER BY id LIMIT 1""",
                             (self.project, target)).fetchone()
            if row is None:
                return {"status": "idle"}
            if row["state"] == "quarantined":
                return self._wait(db, row, "reconciliation_required", now)
            if row["lease"] is not None:
                return self._wait(db, row, "worker_receipt_pending", now)
            applying = row["state"] == "staged"
            if applying and (row["approval_until"] is None or row["approval_until"] <= now):
                return self._wait(db, row, "approval_required", now)
            if row["state"] not in ("queued", "staging", "staged"):
                return self._wait(db, row, "reconciliation_required", now)
            plan = pace(sample, row["intensity"], now)
            if plan.state == "paused":
                return self._wait(db, row, plan.reason, now, plan.interval_s)
            if now < row["next_at"]:
                return self._wait(db, row, "paced_interval", now, row["next_at"] - now)
            if row["wait_reason"]:
                self._notice(db, row, "resumed", plan.reason, now)
            lease = uuid.uuid4().hex
            amount = 0 if applying else min(plan.chunk_bytes, row["total_bytes"] - row["staged_bytes"])
            state = "applying" if applying else "staging"
            db.execute("""UPDATE garena_updates SET state=?,lease=?,permit_bytes=?,
                next_at=?,wait_reason=NULL WHERE id=?""",
                       (state, lease, amount, now + plan.interval_s, row["id"]))
            self._notice(db, self._row(db, row["id"]),
                         "throttled" if plan.state == "throttled" else state, plan.reason, now)
            return {"status": "permitted", "update_id": row["id"], "lease": lease,
                    "operation": "apply" if applying else "stage", "digest": row["digest"],
                    "offset": row["staged_bytes"], "max_bytes": amount,
                    "pace": plan.state, "retry_after_s": plan.interval_s}

    def complete_chunk(self, *, actor: str, update_id: int, lease: str,
                       bytes_written: int, final_digest: str | None = None) -> str:
        now = self.clock()
        with self._tx() as db:
            row = self._row(db, update_id)
            self._worker(actor, row["target"], "complete_task")
            if not lease or row["lease"] != lease or row["state"] != "staging":
                raise ProtocolError("stale or invalid staging receipt")
            if type(bytes_written) is not int or bytes_written != row["permit_bytes"]:
                raise ProtocolError("receipt must match the permitted chunk")
            total = row["staged_bytes"] + bytes_written
            state = "staging"
            reason = "chunk_received"
            if total == row["total_bytes"]:
                state = "staged" if final_digest == row["digest"] else "quarantined"
                reason = "matching_digest_reported_by_worker" if state == "staged" else "digest_mismatch"
            elif final_digest is not None:
                raise ProtocolError("final digest is accepted only on the last chunk")
            db.execute("""UPDATE garena_updates SET state=?,staged_bytes=?,lease=NULL,
                permit_bytes=0,wait_reason=NULL,staged_at=? WHERE id=?""",
                       (state, total, now if state == "staged" else None, update_id))
            self._notice(db, self._row(db, update_id), state, reason, now)
            return state

    def approve(self, *, actor: str, update_id: int, digest: str, target: str,
                ttl_s: int = 900) -> None:
        self.bus.authorize(actor, self.project, "approve_review")
        if not self.bus.policies[actor].reviewer:
            raise AuthorizationError("reviewer role required")
        if type(ttl_s) is not int or not 1 <= ttl_s <= 3600:
            raise ProtocolError("invalid approval lifetime")
        now = self.clock()
        with self._tx() as db:
            row = self._row(db, update_id)
            if actor in (row["requester"], self._target(row["target"])):
                raise AuthorizationError("independent reviewer required")
            if row["state"] != "staged" or target != row["target"] or digest != row["digest"]:
                raise ProtocolError("approval must bind a staged artifact with matching worker digest and target")
            db.execute("""UPDATE garena_updates SET approved_by=?,approval_until=?,
                wait_reason=NULL WHERE id=?""", (actor, now + ttl_s, update_id))
            self._notice(db, self._row(db, update_id), "approved", "apply_authorized", now)

    def complete_apply(self, *, actor: str, update_id: int, lease: str, digest: str) -> str:
        now = self.clock()
        with self._tx() as db:
            row = self._row(db, update_id)
            self._worker(actor, row["target"], "complete_task")
            if not lease or row["lease"] != lease or row["state"] != "applying":
                raise ProtocolError("stale or invalid apply receipt")
            state = "applied" if digest == row["digest"] else "quarantined"
            db.execute("""UPDATE garena_updates SET state=?,applied_at=?,wait_reason=NULL
                WHERE id=?""", (state, now if state == "applied" else None, update_id))
            self._notice(db, self._row(db, update_id), state,
                         "apply_receipt" if state == "applied" else "digest_mismatch", now)
            return state

    def acknowledge(self, *, actor: str, update_id: int, lease: str, digest: str) -> None:
        now = self.clock()
        with self._tx() as db:
            row = self._row(db, update_id)
            self._worker(actor, row["target"], "complete_task")
            if (not lease or row["lease"] != lease or row["state"] != "applied"
                    or digest != row["digest"]):
                raise ProtocolError("invalid acknowledgement")
            db.execute("""UPDATE garena_updates SET state='acknowledged',lease=NULL,
                acknowledged_at=?,wait_reason=NULL WHERE id=?""", (now, update_id))
            self._notice(db, self._row(db, update_id), "acknowledged", "worker_confirmed", now)

    def report_failure(self, *, actor: str, update_id: int, lease: str, reason: str) -> None:
        """Fence ambiguous outcomes; never retry an uncertain external write."""
        if reason not in ("transfer_failed", "integrity_failed", "apply_failed", "receipt_uncertain"):
            raise ProtocolError("unknown failure reason")
        now = self.clock()
        with self._tx() as db:
            row = self._row(db, update_id)
            self._worker(actor, row["target"], "complete_task")
            if (not lease or row["lease"] != lease
                    or row["state"] not in ("staging", "applying", "applied")):
                raise ProtocolError("stale or invalid failure receipt")
            db.execute("UPDATE garena_updates SET state='quarantined',wait_reason=NULL WHERE id=?",
                       (update_id,))
            self._notice(db, self._row(db, update_id), "quarantined", reason, now)

    def status(self, *, actor: str, update_id: int) -> dict:
        """Return the requesting user's metadata only; never expose worker leases."""
        policy = self.bus.policies.get(actor)
        if not policy or self.project not in policy.projects:
            raise AuthorizationError("project membership required")
        with self._tx(read_only=True) as db:
            row = self._row(db, update_id)
            if row["requester"] != actor:
                raise AuthorizationError("requester scope required")
            fields = ("id", "target", "digest", "state", "total_bytes", "staged_bytes",
                      "source_at", "queued_at", "staged_at", "applied_at",
                      "acknowledged_at", "next_at", "wait_reason", "approval_until")
            return {name: row[name] for name in fields}

    def notices(self, *, actor: str, after: int = 0, limit: int = 100) -> list[dict]:
        """Replay committed requester-scoped notices using a global cursor."""
        policy = self.bus.policies.get(actor)
        if not policy or self.project not in policy.projects:
            raise AuthorizationError("project membership required")
        if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 500:
            raise ProtocolError("invalid notice cursor or limit")
        with self._tx(read_only=True) as db:
            rows = db.execute("""SELECT * FROM garena_notices WHERE project=? AND requester=?
                AND cursor>? ORDER BY cursor LIMIT ?""",
                              (self.project, actor, after, limit)).fetchall()
            return [dict(row) for row in rows]
