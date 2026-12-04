"""Opt-in physical SQLite isolation for trusted application identities.

Not wired into existing LOCI/RAG entrypoints, not an authentication provider,
not an encrypted vault, and not permission to embed or export private data.
A trusted auth adapter MUST derive principal/workspace and authorize each call;
never accept these values or personal_consent from a profile label or client
self-claim. personal_consent=True attests fresh authorization for THIS operation.
No database handle is returned or retained between operations, so revocation is
checked at the next call. In-flight operations are not retroactively cancelled.

Different application principals get separate files under one service OS UID.
That UID and root can bypass this isolation or alter SQLite files/triggers.
Filesystem checks reject preexisting links/unsafe modes, but do not sandbox a
malicious same-UID process racing pathname operations. Use separate OS accounts
or a privileged storage service for that stronger threat model.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import uuid
from datetime import datetime, timezone

_ANY_PARENT = object()


class IsolationError(ValueError):
    """Identity, consent, owner binding or filesystem boundary was rejected."""


@dataclass(frozen=True)
class Identity:
    principal: str
    workspace: str
    scope: str

    def __post_init__(self):
        for value in (self.principal, self.workspace):
            if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}', value):
                raise IsolationError('principal and workspace require canonical bounded identifiers')
        if self.scope not in ('work', 'personal') or type(self.scope) is not str:
            raise IsolationError('explicit work or personal scope required')

    @property
    def binding(self):
        return json.dumps([1, self.principal, self.workspace, self.scope], separators=(',', ':'), ensure_ascii=True)

    @property
    def key(self):
        return hashlib.sha256(self.binding.encode('ascii')).hexdigest()


def _safe_ancestors(path):
    if not path.is_absolute() or '..' in path.parts:
        raise IsolationError('storage root must be absolute without traversal')
    for parent in reversed((path, *path.parents)):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise IsolationError('directory path contains a link or non-directory')


def _directory(path):
    _safe_ancestors(path)
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        pass
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise IsolationError('storage directory must be owned by service UID with mode 0700')


def _check_file(path, *, create=False):
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    if create:
        flags |= os.O_CREAT
    try:
        fd = os.open(path, flags, 0o600)
    except OSError as exc:
        raise IsolationError('storage file is unavailable or linked') from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise IsolationError('storage file must be single-link, service-owned and mode 0600')
    finally:
        os.close(fd)


class TenantStore:
    """Minimal scoped text KV substrate; construction performs no I/O."""
    def __init__(self, root, identity):
        if not isinstance(identity, Identity):
            raise IsolationError('explicit trusted Identity required')
        self.root = Path(root)
        self.identity = identity
        self.directory = self.root / identity.key
        self.path = self.directory / 'records.sqlite'

    def _connect(self, personal_consent, *, migrate=False):
        if personal_consent is not None and type(personal_consent) is not bool:
            raise IsolationError('consent must be explicit boolean or omitted')
        if self.identity.scope == 'personal' and personal_consent is not True:
            raise IsolationError('fresh personal-scope consent required for each operation')
        _directory(self.root)
        _directory(self.directory)
        _check_file(self.path, create=True)
        for suffix in ('-journal', '-wal', '-shm'):
            sidecar = Path(str(self.path) + suffix)
            if os.path.lexists(sidecar):
                _check_file(sidecar)
        conn = sqlite3.connect(str(self.path), timeout=5)
        try:
            conn.execute('PRAGMA trusted_schema=OFF')
            conn.execute('BEGIN IMMEDIATE')
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if tables and 'owner_binding' not in tables:
                raise IsolationError('existing unbound database refused; no implicit migration')
            if not tables:
                conn.execute('CREATE TABLE owner_binding (singleton INTEGER PRIMARY KEY CHECK(singleton=1), identity TEXT NOT NULL)')
                conn.execute('INSERT INTO owner_binding VALUES (1, ?)', (self.identity.binding,))
                self._create_history(conn)
                conn.execute("CREATE TRIGGER owner_no_insert BEFORE INSERT ON owner_binding BEGIN SELECT RAISE(ABORT,'immutable owner binding'); END")
                conn.execute("CREATE TRIGGER owner_no_update BEFORE UPDATE ON owner_binding BEGIN SELECT RAISE(ABORT,'immutable owner binding'); END")
                conn.execute("CREATE TRIGGER owner_no_delete BEFORE DELETE ON owner_binding BEGIN SELECT RAISE(ABORT,'immutable owner binding'); END")
            rows = conn.execute('SELECT singleton, identity FROM owner_binding').fetchall()
            if rows != [(1, self.identity.binding)]:
                raise IsolationError('database owner binding mismatch')
            triggers = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
            if not {'owner_no_insert', 'owner_no_update', 'owner_no_delete'} <= triggers:
                raise IsolationError('owner binding protections missing')
            if 'revisions' not in {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}:
                if not migrate:
                    raise IsolationError('legacy entries require explicit migrate()')
                self._migrate_entries(conn)
            required = {'revisions_no_update','revisions_no_delete','revisions_no_replace'}
            if not required <= {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}:
                raise IsolationError('history protections missing')
            # Keep the write lock through the caller operation, including parent checks.
            return conn
        except BaseException:
            conn.rollback()
            conn.close()
            raise

    @staticmethod
    def _record_id(record_id):
        if type(record_id) is not str or not 1 <= len(record_id) <= 512 or '\x00' in record_id:
            raise IsolationError('bounded nonempty record ID required')

    @staticmethod
    def _guard(conn, table, key):
        conn.execute(f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT,'immutable history'); END")
        conn.execute(f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT,'immutable history'); END")
        # REPLACE's implicit DELETE may bypass delete triggers when recursive_triggers
        # is off. Reject conflicting keys BEFORE INSERT instead.
        conn.execute(f"CREATE TRIGGER {table}_no_replace BEFORE INSERT ON {table} WHEN EXISTS(SELECT 1 FROM {table} WHERE {key}=NEW.{key} OR rowid=NEW.rowid) BEGIN SELECT RAISE(ABORT,'immutable history'); END")

    @classmethod
    def _create_history(cls, conn):
        conn.execute('CREATE TABLE revisions (revision_id TEXT PRIMARY KEY, record_id TEXT NOT NULL, parent_id TEXT, value TEXT NOT NULL, content_sha256 TEXT NOT NULL, recorded_at TEXT NOT NULL, provenance TEXT NOT NULL)')
        conn.execute('CREATE TABLE latest (record_id TEXT PRIMARY KEY, revision_id TEXT NOT NULL)')
        cls._guard(conn, 'revisions', 'revision_id')

    def _migrate_entries(self, conn):
        columns = [r[1] for r in conn.execute('PRAGMA table_info(entries)')]
        if columns != ['record_id', 'value']:
            raise IsolationError('unsupported legacy schema')
        rows = conn.execute('SELECT record_id, value FROM entries ORDER BY record_id').fetchall()
        for key, value in rows:
            self._record_id(key)
            if type(value) is not str or len(value.encode('utf-8')) > 1048576:
                raise IsolationError('invalid legacy value')
        conn.execute('ALTER TABLE entries RENAME TO legacy_entries_snapshot')
        self._guard(conn, 'legacy_entries_snapshot', 'record_id')
        conn.execute("CREATE TRIGGER legacy_no_append BEFORE INSERT ON legacy_entries_snapshot BEGIN SELECT RAISE(ABORT,'immutable snapshot'); END")
        self._create_history(conn)
        digest = hashlib.sha256(json.dumps(rows, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
        for key, value in rows:
            self._append(conn, key, value, None, json.dumps({'source':'bound-entries-v1','snapshot_sha256':digest},sort_keys=True))

    def migrate(self, *, personal_consent=None):
        """Explicit atomic, idempotent migration of this bound KV store only.

        Does not migrate RAG/StorageEngine files or reconstruct lost versions.
        The preserved legacy table is the snapshot; digests attest contents,
        not authentication. Reopening after success performs no import again.
        """
        conn = self._connect(personal_consent, migrate=True)
        try:
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _append(conn, record_id, value, parent, provenance):
        revision = uuid.uuid4().hex
        conn.execute('INSERT INTO revisions VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (revision,record_id,parent,value,hashlib.sha256(value.encode()).hexdigest(),
                      datetime.now(timezone.utc).isoformat(),provenance))
        conn.execute('INSERT INTO latest VALUES (?, ?) ON CONFLICT(record_id) DO UPDATE SET revision_id=excluded.revision_id', (record_id,revision))
        return revision

    def put(self, record_id, value, *, personal_consent=None, expected_parent=_ANY_PARENT):
        """Append a revision; omitted parent preserves last-writer API behavior.

        Supply None for create-only, or a revision ID for compare-and-append.
        Returns the new revision ID. No inferred authorization is performed.
        """
        self._record_id(record_id)
        if type(value) is not str or len(value.encode('utf-8')) > 1048576:
            raise IsolationError('value must be bounded UTF-8 text')
        if expected_parent is not _ANY_PARENT and expected_parent is not None and (
                type(expected_parent) is not str or not re.fullmatch('[0-9a-f]{32}',expected_parent)):
            raise IsolationError('invalid expected parent')
        conn = self._connect(personal_consent)
        try:
            with conn:
                row = conn.execute('SELECT revision_id FROM latest WHERE record_id=?',(record_id,)).fetchone()
                parent = row[0] if row else None
                if expected_parent is not _ANY_PARENT and expected_parent != parent:
                    raise IsolationError('stale expected parent')
                return self._append(conn,record_id,value,parent,'application')
        finally:
            conn.close()

    def get(self, record_id, *, personal_consent=None):
        self._record_id(record_id)
        conn = self._connect(personal_consent)
        try:
            row = conn.execute('SELECT r.value FROM latest l JOIN revisions r ON r.revision_id=l.revision_id WHERE l.record_id=?',(record_id,)).fetchone()
            conn.commit()
            return row[0] if row else None
        finally:
            conn.close()

    def history(self, record_id, *, personal_consent=None):
        """Authorized history, oldest first; not a revocation bypass."""
        self._record_id(record_id)
        conn = self._connect(personal_consent)
        try:
            rows = conn.execute('SELECT revision_id,parent_id,value,content_sha256,recorded_at,provenance FROM revisions WHERE record_id=? ORDER BY rowid',(record_id,)).fetchall()
            conn.commit()
            return [dict(zip(('revision_id','parent_id','value','content_sha256','recorded_at','provenance'),row)) for row in rows]
        finally:
            conn.close()
