import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import unittest
from tests import test_tenant_storage as base
from loci_engine.tenant_storage import TenantStore, IsolationError


class TenantHistoryTests(unittest.TestCase):
    setUp = base.TenantStorageTests.setUp
    tearDown = base.TenantStorageTests.tearDown
    store = base.TenantStorageTests.store
    def legacy(self, scope='work'):
        s=self.store(scope=scope);s.put('x','old',personal_consent=True)
        with sqlite3.connect(s.path) as c:
            c.execute('DROP TABLE latest');c.execute('DROP TABLE revisions')
            c.execute('CREATE TABLE entries (record_id TEXT PRIMARY KEY, value TEXT NOT NULL)')
            c.execute("INSERT INTO entries VALUES ('x','old')")
        return s

    def test_revisions_and_stale_parent(self):
        s=self.store();r=s.put('x','one',expected_parent=None)
        r2=s.put('x','two',expected_parent=r)
        with self.assertRaises(IsolationError):s.put('x','lost',expected_parent=r)
        self.assertEqual(s.get('x'),'two')
        self.assertEqual([x['value'] for x in s.history('x')],['one','two'])
        self.assertEqual(s.history('x')[1]['parent_id'],r)
        self.assertNotEqual(r,r2)

    def test_two_writers_one_parent(self):
        s=self.store();r=s.put('x','one')
        def append(value):
            try:return self.store().put('x',value,expected_parent=r)
            except IsolationError:return None
        with ThreadPoolExecutor(2) as pool:results=list(pool.map(append,['two','three']))
        self.assertEqual(sum(x is not None for x in results),1)
        self.assertEqual(len(s.history('x')),2)

    def test_sql_guards_recursive_off(self):
        s=self.store();s.put('x','one')
        with sqlite3.connect(s.path) as c:
            c.execute('PRAGMA recursive_triggers=OFF')
            for sql in ('UPDATE revisions SET value="bad"','DELETE FROM revisions','INSERT OR REPLACE INTO revisions SELECT * FROM revisions', "INSERT OR REPLACE INTO revisions SELECT rowid, 'different-id', record_id, parent_id, value, content_sha256, recorded_at, provenance FROM revisions".replace('INTO revisions SELECT', 'INTO revisions(rowid,revision_id,record_id,parent_id,value,content_sha256,recorded_at,provenance) SELECT')):
                with self.assertRaises(sqlite3.IntegrityError):c.execute(sql)
        self.assertEqual(s.get('x'),'one')

    def test_explicit_migration_restart_idempotence(self):
        s=self.legacy()
        with self.assertRaises(IsolationError):s.get('x')
        s.migrate();before=s.history('x');self.store().migrate()
        self.assertEqual(s.history('x'),before)
        self.assertEqual(json.loads(before[0]['provenance'])['source'],'bound-entries-v1')
        s.put('x','new');self.assertEqual([r['value'] for r in s.history('x')],['old','new'])
        with sqlite3.connect(s.path) as c:
            self.assertEqual(c.execute('SELECT * FROM legacy_entries_snapshot').fetchall(),[('x','old')])
            c.execute('PRAGMA recursive_triggers=OFF')
            for sql in ('DELETE FROM legacy_entries_snapshot','UPDATE legacy_entries_snapshot SET value="bad"','INSERT OR REPLACE INTO legacy_entries_snapshot VALUES ("x","bad")'):
                with self.assertRaises(sqlite3.IntegrityError):c.execute(sql)

    def test_migration_rollback(self):
        s=self.legacy()
        with patch.object(TenantStore,'_append',side_effect=RuntimeError('interruption')):
            with self.assertRaises(RuntimeError):s.migrate()
        with sqlite3.connect(s.path) as c:
            self.assertEqual(c.execute('SELECT * FROM entries').fetchall(),[('x','old')])
            self.assertEqual(c.execute("SELECT name FROM sqlite_master WHERE name='revisions'").fetchall(),[])
        s.migrate();self.assertEqual(s.get('x'),'old')

    def test_history_scope_and_revocation(self):
        s=self.store(scope='personal');s.put('x','secret',personal_consent=True)
        for consent in (None,False,1):
            with self.assertRaises(IsolationError):s.history('x',personal_consent=consent)
        self.assertEqual(self.store('bob').history('x'),[])
        self.assertEqual(self.store().history('x'),[])
        self.assertEqual(s.history('x',personal_consent=True)[0]['value'],'secret')

    def test_projection_failure_rolls_back_revision(self):
        s=self.store();s.put('x','one')
        with sqlite3.connect(s.path) as c:
            c.execute("CREATE TRIGGER deny_latest BEFORE UPDATE ON latest BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
        with self.assertRaises(sqlite3.IntegrityError):s.put('x','two')
        self.assertEqual(s.get('x'),'one')
        self.assertEqual(len(s.history('x')),1)

    def test_personal_migration_consent_and_missing_guards(self):
        s=self.legacy(scope='personal')
        with self.assertRaises(IsolationError):s.migrate(personal_consent=False)
        s.migrate(personal_consent=True)
        with sqlite3.connect(s.path) as c:c.execute('DROP TRIGGER revisions_no_replace')
        with self.assertRaises(IsolationError):s.history('x',personal_consent=True)
