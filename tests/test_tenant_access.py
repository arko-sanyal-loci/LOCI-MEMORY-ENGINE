import tempfile
import unittest
from pathlib import Path
from dataclasses import replace
from loci_engine.tenant_access import TenantAccess, VerifiedSession, AccessPolicy, Grant, AccessDenied


class TenantAccessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'stores';self.now=100
        self.session=VerifiedSession('issuer','opaque-subject',200)
        grants=tuple(Grant('internal-user','team',s,o,200) for s in ('work','personal') for o in ('get','put','history'))
        self.rule=AccessPolicy('issuer','opaque-subject','internal-user','team',True,200,False,grants)
        self.calls=[]
        def verify(token):
            if token!='valid':raise ValueError('invalid credential')
            self.calls.append('verify');return self.session
        def policy(issuer,subject,workspace):
            self.calls.append((issuer,subject,workspace));return self.rule
        self.access=TenantAccess(self.root,verify=verify,policy=policy,clock=lambda:self.now)

    def test_valid_ops_parent_history_and_rechecks(self):
        r=self.access.put('valid','team','personal','x','one',expected_parent=None)
        self.access.put('valid','team','personal','x','two',expected_parent=r)
        self.assertEqual(self.access.get('valid','team','personal','x'),'two')
        self.assertEqual(len(self.access.history('valid','team','personal','x')),2)
        self.assertEqual(self.calls.count('verify'),4)

    def test_invalid_identity_membership_and_session(self):
        original=self.rule
        for fields in ({'subject':'other'},{'issuer':'other'},{'workspace':'other'}, {'member':False},{'member':1},{'revoked':True},{'membership_expires_at':100},{'principal':'../bad'}):
            self.rule=replace(original,**fields)
            with self.assertRaises(AccessDenied):self.access.get('valid','team','work','x')
        self.rule=original
        for token in ('invalid',{'email':'admin@example.invalid','profile':'admin'}):
            with self.assertRaises(AccessDenied):self.access.get(token,'team','work','x')
        for expiry in (100,float('nan'),True):
            self.session=replace(self.session,expires_at=expiry)
            with self.assertRaises(AccessDenied):self.access.get('valid','team','work','x')
        self.assertFalse(self.root.exists())

    def test_exact_grants_no_admin_bypass(self):
        g=Grant('internal-user','team','personal','get',200)
        for change in ({'principal':'admin'},{'workspace':'other'},{'scope':'work'},{'operation':'history'},{'operation':'*'},{'expires_at':100},{'revoked':True},{'revoked':0}):
            self.rule=replace(self.rule,grants=(replace(g,**change),))
            with self.assertRaises(AccessDenied):self.access.get('valid','team','personal','x')
        self.rule=replace(self.rule,principal='admin',grants=(Grant('admin','team','work','get',200),))
        with self.assertRaises(AccessDenied):self.access.get('valid','team','personal','x')
        self.assertFalse(self.root.exists())

    def test_revocation_blocks_history_and_write(self):
        self.access.put('valid','team','personal','x','secret')
        self.rule=replace(self.rule,grants=())
        for op in ('get','history'):
            with self.assertRaises(AccessDenied):getattr(self.access,op)('valid','team','personal','x')
        with self.assertRaises(AccessDenied):self.access.put('valid','team','personal','x','bad')
        with self.assertRaises(AccessDenied):self.access.put('valid','team','personal','x','bad',personal_consent=True)

    def test_separate_principals_same_id(self):
        self.access.put('valid','team','work','x','alice')
        self.session=replace(self.session,subject='bob-subject')
        self.rule=replace(self.rule,subject='bob-subject',principal='bob',grants=tuple(replace(g,principal='bob') for g in self.rule.grants))
        self.assertIsNone(self.access.get('valid','team','work','x'))
        self.access.put('valid','team','work','x','bob')
        self.assertEqual(len(self.access.history('valid','team','work','x')),1)

    def test_policy_unavailable_or_expired_during_lookup(self):
        self.access.policy=lambda *args: (_ for _ in ()).throw(RuntimeError('offline'))
        with self.assertRaises(AccessDenied):self.access.get('valid','team','work','x')
        def slow(*args):self.now=201;return self.rule
        self.access.policy=slow
        with self.assertRaises(AccessDenied):self.access.get('valid','team','work','x')
        self.assertFalse(self.root.exists())
