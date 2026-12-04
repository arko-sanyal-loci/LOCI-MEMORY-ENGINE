import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from loci_engine.tenant_storage import Identity, TenantStore, IsolationError


class TenantStorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/'tenants'
    def tearDown(self):
        self.tmp.cleanup()
    def store(self, user='alice', workspace='team', scope='work'):
        return TenantStore(self.root,Identity(user,workspace,scope))
    def test_users_same_id_no_bleed(self):
        a,b=self.store(),self.store('bob')
        a.put('document','alice text'); b.put('document','bob text')
        self.assertEqual(a.get('document'),'alice text'); self.assertEqual(b.get('document'),'bob text')
        self.assertNotEqual(a.path,b.path)
        b.put('document','bob revised'); self.assertEqual(a.get('document'),'alice text')
    def test_workspace_and_scope_isolation(self):
        a=self.store(); b=self.store(workspace='other'); c=self.store(scope='personal')
        a.put('same','work'); b.put('same','other'); c.put('same','personal',personal_consent=True)
        self.assertEqual([a.get('same'),b.get('same'),c.get('same',personal_consent=True)],['work','other','personal'])
    def test_personal_consent_every_operation(self):
        store=self.store(scope='personal')
        for consent in (None,False,1,'yes'):
            with self.assertRaises(IsolationError): store.put('x','private',personal_consent=consent)
        self.assertFalse(self.root.exists())
        store.put('x','private',personal_consent=True)
        for consent in (None,False):
            with self.assertRaises(IsolationError): store.get('x',personal_consent=consent)
            with self.assertRaises(IsolationError): self.store(scope='personal').get('x',personal_consent=consent)
        self.assertEqual(store.get('x',personal_consent=True),'private')
    def test_revoked_consent_cannot_overwrite_existing_personal_record(self):
        store=self.store(scope='personal')
        store.put('record','preserved private text',personal_consent=True)
        before=store.path.read_bytes()
        for consent in (None,False,1,'true',{'allowed':True,'reason':'authorized'}):
            with self.assertRaises(IsolationError):
                store.put('record','unauthorized replacement',personal_consent=consent)
            self.assertEqual(store.path.read_bytes(),before)
        self.assertEqual(store.get('record',personal_consent=True),'preserved private text')

    def test_foreign_bound_copy_rejects_write_without_changing_either_file(self):
        original,foreign=self.store(),self.store('bob')
        original.put('record','preserved original')
        foreign.directory.mkdir(mode=0o700)
        shutil.copyfile(original.path,foreign.path);foreign.path.chmod(0o600)
        before_original=original.path.read_bytes();before_foreign=foreign.path.read_bytes()
        with self.assertRaises(IsolationError):foreign.put('record','replacement')
        self.assertEqual(original.path.read_bytes(),before_original)
        self.assertEqual(foreign.path.read_bytes(),before_foreign)

    def test_identity_validation(self):
        for identity in (('', 'w','work'),('../alice','w','work'),('alice','/tmp','work'),('alice','w','public'),('alice',None,'work'),('a'*129,'w','work')):
            with self.assertRaises(IsolationError): Identity(*identity)
        with self.assertRaises(IsolationError): TenantStore(self.root,None)
    def test_composite_unambiguous(self):
        self.assertNotEqual(Identity('a','bc','work').key,Identity('ab','c','work').key)
        self.assertEqual(Identity('a','bc','work').key,Identity('a','bc','work').key)
    def test_foreign_binding(self):
        a,b=self.store(),self.store('bob'); a.put('x','alice')
        b.directory.mkdir(mode=0o700)
        shutil.copyfile(a.path,b.path); b.path.chmod(0o600)
        with self.assertRaises(IsolationError): b.get('x')
        self.assertEqual(a.get('x'),'alice')
    def test_binding_immutable_normal_sql(self):
        a=self.store(); a.put('x','text')
        conn=sqlite3.connect(a.path)
        try:
            for sql in ("UPDATE owner_binding SET identity='foreign'",'DELETE FROM owner_binding',"INSERT OR REPLACE INTO owner_binding VALUES(1,'foreign')"):
                with self.assertRaises(sqlite3.IntegrityError): conn.execute(sql)
                conn.rollback()
        finally: conn.close()
    def test_permissions(self):
        a=self.store(); a.put('x','text')
        self.assertEqual(self.root.stat().st_mode & 0o777,0o700)
        self.assertEqual(a.directory.stat().st_mode & 0o777,0o700)
        self.assertEqual(a.path.stat().st_mode & 0o777,0o600)
        a.path.chmod(0o644)
        with self.assertRaises(IsolationError): a.get('x')
        self.assertEqual(a.path.stat().st_mode & 0o777,0o644)  # no silent permission rewrite
    def test_unsafe_existing_root(self):
        self.root.mkdir(mode=0o755); self.root.chmod(0o755)
        with self.assertRaises(IsolationError): self.store().get('x')
    def test_symlink_db_and_sidecar(self):
        a=self.store(); a.put('x','text')
        target=Path(self.tmp.name)/'target'; target.write_text('untouched'); target.chmod(0o600)
        journal=Path(str(a.path)+'-journal'); journal.symlink_to(target)
        with self.assertRaises(IsolationError): a.get('x')
        journal.unlink(); a.path.unlink(); a.path.symlink_to(target)
        with self.assertRaises(IsolationError): a.put('x','no')
        self.assertEqual(target.read_text(),'untouched')
    def test_symlink_directory(self):
        target=Path(self.tmp.name)/'other'; target.mkdir(mode=0o700)
        self.root.symlink_to(target,target_is_directory=True)
        with self.assertRaises(IsolationError): self.store().get('x')
        self.assertEqual(list(target.iterdir()),[])
    def test_hardlink_database(self):
        a=self.store(); a.put('x','text'); os.link(a.path,Path(self.tmp.name)/'alias')
        with self.assertRaises(IsolationError): a.get('x')
    def test_unbound_database_not_migrated(self):
        a=self.store(); self.root.mkdir(mode=0o700); a.directory.mkdir(mode=0o700)
        conn=sqlite3.connect(a.path); conn.execute('CREATE TABLE legacy(x)'); conn.commit(); conn.close(); a.path.chmod(0o600)
        with self.assertRaises(IsolationError): a.get('x')
        conn=sqlite3.connect(a.path)
        try: self.assertEqual(conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[('legacy',)])
        finally: conn.close()
    def test_traversal_root(self):
        a=TenantStore(Path(self.tmp.name)/'..'/'invalid',Identity('a','w','work'))
        with self.assertRaises(IsolationError): a.get('x')
    def test_invalid_records(self):
        for key in ('','a'*513,None,'a\x00b'):
            with self.assertRaises(IsolationError): self.store().put(key,'x')
        with self.assertRaises(IsolationError): self.store().put('x','x'*1048577)
        self.assertFalse(self.root.exists())
