"""Approval-gated session promotion and request-local LOCI heat."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import hmac
import json
import re
import sqlite3

from .heat import decay

_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}\Z")
_HASH = re.compile(r"[a-f0-9]{64}\Z")
_DAY = 86400
MAX_CANDIDATES = 512
NOISE = frozenset("the and for from with what which this that about were have your would please show when was recent latest current earlier history original timeline audit verified evidence check since now last yesterday today".split())


def _id(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("expected opaque identifier")
    return value


def _time(value):
    if type(value) is not int or not 0 <= value <= 253402300799:
        raise ValueError("expected Unix seconds")
    return value


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


@dataclass(frozen=True)
class Session:
    workspace: str
    project: str
    category: str
    source_id: str
    revision: int
    observed_at: int
    title: str
    summary: str
    evidence_sha256: str
    restored_at: int | None = None

    def canonical(self):
        for key in (self.workspace, self.project, self.category, self.source_id):
            _id(key)
        if type(self.revision) is not int or not 1 <= self.revision <= 2**31 - 1:
            raise ValueError("invalid revision")
        _time(self.observed_at)
        if self.restored_at is not None and _time(self.restored_at) < self.observed_at:
            raise ValueError("restore predates observation")
        for value, bound in ((self.title, 240), (self.summary, 1800)):
            if (not isinstance(value, str) or not value.strip()
                    or len(value.encode()) > bound
                    or any(ord(c) < 32 and c != "\n" for c in value)):
                raise ValueError("invalid or oversized text")
        if not isinstance(self.evidence_sha256, str) or not _HASH.fullmatch(self.evidence_sha256):
            raise ValueError("source evidence digest required")
        return _json(asdict(self))

    def digest(self):
        return sha256(self.canonical().encode()).hexdigest()


@dataclass(frozen=True)
class Approval:
    workspace: str
    project: str
    digest: str
    reviewer: str
    issued_at: int
    expires_at: int
    mac: str
    destination: str

    def message(self):
        return _json(["loci.approved-session.v1", self.destination, self.workspace, self.project,
                      self.digest, self.reviewer, self.issued_at, self.expires_at]).encode()


class FocusedStore:
    """Trusted adapter only. Never expose its SQLite file or verifier key to the agent."""

    def __init__(self, connection: sqlite3.Connection, *, workspace: str, project: str, destination: str):
        if connection.in_transaction or getattr(connection, "autocommit", -1) != -1:
            raise ValueError("use a dedicated sqlite3 connection with default transaction mode")
        self.db = connection
        self.destination = _id(destination)
        self.workspace, self.project = _id(workspace), _id(project)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS focused_destination (singleton INTEGER PRIMARY KEY CHECK (singleton=1), name TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS focused_stage (
            workspace TEXT NOT NULL, project TEXT NOT NULL, digest TEXT NOT NULL,
            payload TEXT NOT NULL, PRIMARY KEY(workspace, project, digest));
          CREATE TABLE IF NOT EXISTS focused_live (
            workspace TEXT NOT NULL, project TEXT NOT NULL, source TEXT NOT NULL,
            revision INTEGER NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL,
            reviewer TEXT NOT NULL, promoted_at INTEGER NOT NULL, observed INTEGER NOT NULL,
            PRIMARY KEY(workspace, project, source, revision),
            UNIQUE(workspace, project, digest));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO focused_destination VALUES (1,?)", (self.destination,))
            configured = self.db.execute("SELECT name FROM focused_destination WHERE singleton=1").fetchone()
            if configured != (self.destination,):
                raise PermissionError("database destination mismatch")

    @property
    def scope(self):
        return self.workspace, self.project

    def stage(self, record: Session, *, now: int):
        if (record.workspace, record.project) != self.scope:
            raise PermissionError("scope mismatch")
        payload, digest = record.canonical(), record.digest()
        if record.observed_at > _time(now) or (record.restored_at or 0) > now:
            raise ValueError("future-dated evidence")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO focused_stage SELECT ?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM focused_live WHERE workspace=? AND project=? AND digest=?)",
                            (*self.scope, digest, payload, *self.scope, digest))
        return digest

    def promote(self, approval: Approval, *, key: bytes, now: int) -> bool:
        """True for a new approved revision, False for a verified idempotent retry."""
        _time(now)
        if approval.destination != self.destination or (approval.workspace, approval.project) != self.scope:
            raise PermissionError("approval scope mismatch")
        if type(key) is not bytes or len(key) < 32:
            raise ValueError("verifier key too short")
        _id(approval.reviewer)
        if (not _HASH.fullmatch(approval.digest) or not _HASH.fullmatch(approval.mac)
                or not _time(approval.issued_at) <= now < _time(approval.expires_at)
                or approval.expires_at - approval.issued_at > _DAY
                or not hmac.compare_digest(hmac.new(key, approval.message(), sha256).hexdigest(),
                                           approval.mac)):
            raise PermissionError("invalid approval")
        if self.db.in_transaction:
            raise RuntimeError("promotion requires its own transaction")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            staged = self.db.execute("SELECT payload FROM focused_stage WHERE workspace=? AND project=? AND digest=?",
                                     (*self.scope, approval.digest)).fetchone()
            if not staged:
                existing = self.db.execute(
                    "SELECT 1 FROM focused_live WHERE workspace=? AND project=? AND digest=?",
                    (*self.scope, approval.digest)).fetchone()
                if existing:
                    return False
                raise LookupError("approved item was not staged")
            payload = staged[0]
            record = Session(**json.loads(payload))
            if (record.workspace, record.project) != self.scope or record.digest() != approval.digest:
                raise PermissionError("staged payload differs from approval")
            prior = self.db.execute(
                "SELECT max(revision) FROM focused_live WHERE workspace=? AND project=? AND source=?",
                (*self.scope, record.source_id)).fetchone()[0]
            if prior is not None and record.revision <= prior:
                existing = self.db.execute(
                    "SELECT digest FROM focused_live WHERE workspace=? AND project=? AND source=? AND revision=?",
                    (*self.scope, record.source_id, record.revision)).fetchone()
                if existing and existing[0] == approval.digest:
                    return False
                raise ValueError("stale or conflicting revision")
            self.db.execute("INSERT INTO focused_live VALUES (?,?,?,?,?,?,?,?,?)",
                            (*self.scope, record.source_id, record.revision, approval.digest,
                             payload, approval.reviewer, now, record.observed_at))
            self.db.execute("DELETE FROM focused_stage WHERE workspace=? AND project=? AND digest=?",
                            (*self.scope, approval.digest))
            return True

    def receipt(self, digest: str):
        """Read a durable, scope-bound receipt without exposing summary text."""
        if not _HASH.fullmatch(digest):
            raise ValueError("invalid digest")
        row = self.db.execute(
            "SELECT source, revision, reviewer, promoted_at FROM focused_live WHERE workspace=? AND project=? AND digest=?",
            (*self.scope, digest)).fetchone()
        return None if row is None else dict(zip(
            ("source", "revision", "reviewer", "promoted_at"), row, strict=True),
            workspace=self.workspace, project=self.project, digest=digest,
            destination=self.destination)

    def focus(self, request: str, *, now: int, category: str | None = None, limit: int = 8):
        """Return query-local heat; no persistent heat updates or pending-record reads."""
        _time(now)
        if type(limit) is not int or not 1 <= limit <= 32:
            raise ValueError("limit out of range")
        if not isinstance(request, str) or len(request.encode()) > 4096:
            raise ValueError("request too large")
        if category is not None:
            _id(category)
        words = _terms(request)
        mode = ("timeline" if words & {"timeline", "history", "original", "earlier"}
                else "recent" if words & {"recent", "latest", "current", "today", "yesterday"}
                else "topic")
        focus = words - NOISE
        # Mode words alter ranking only; they cannot make unrelated material relevant.
        if not focus and category is None:
            return {"mode": mode, "candidates": 0, "truncated": False, "hits": []}
        rows = self.db.execute("""
           SELECT l.payload FROM focused_live l
           WHERE l.workspace=? AND l.project=? AND l.observed<=?
             AND l.revision=(SELECT max(x.revision) FROM focused_live x
               WHERE x.workspace=l.workspace AND x.project=l.project AND x.source=l.source)
           ORDER BY l.observed DESC,l.source ASC LIMIT ?
        """, (*self.scope, now, MAX_CANDIDATES + 1)).fetchall()
        considered, hits = 0, []
        for (value,) in rows[:MAX_CANDIDATES]:
            item = Session(**json.loads(value))
            if (item.workspace, item.project) != self.scope:
                raise PermissionError("stored payload scope mismatch")
            if category is not None and item.category != category:
                continue
            considered += 1
            terms = _terms(f"{item.title} {item.summary} {item.category}")
            matched = focus & terms
            if focus and not matched:
                continue
            relevance = len(matched) / len(focus) if focus else 1.0
            recency = decay(0.999, (now - item.observed_at) / _DAY, 7.0)
            heat = (0.55 * relevance + 0.45 * recency if mode == "recent"
                    else 0.95 * relevance + 0.05 * recency)
            hits.append({"session": item, "heat": round(heat, 6),
                         "matched": tuple(sorted(matched))})
        if mode == "timeline":
            hits.sort(key=lambda x: (x["session"].observed_at, x["session"].source_id))
        else:
            hits.sort(key=lambda x: (-x["heat"], -x["session"].observed_at, x["session"].source_id))
        return {"mode": mode, "candidates": considered, "truncated": len(rows) > MAX_CANDIDATES,
                "hits": hits[:limit]}


def _terms(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - {"a", "i", "it", "to", "of", "me", "in", "is"}
