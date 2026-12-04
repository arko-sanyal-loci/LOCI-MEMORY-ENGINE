import copy
from dataclasses import replace
import unittest
from tests import test_tenant_access as base
from loci_engine.tenant_access import Grant
from loci_engine.reviewed_import import ReviewedImporter, ImportPermit, ImportInterrupted, plan

class ReviewedImportTests(unittest.TestCase):
    setUp=base.TenantAccessTests.setUp
    def packet(self):
        return dict(owner='internal-user',workspace='team',scope='personal',review_status='approved',reviewer_ref='review-1',consent_ref='consent-1',claims=[dict(source_sha256='a'*64,json_pointer='/turns/0',text='Synthetic reviewed claim',event_time=None,observed_time='2026-12-04T00:00:00Z',expected_parent=None)])
    def importer(self,p):
        self.rule=replace(self.rule,grants=self.rule.grants+(Grant('internal-user','team','personal','import',200),))
        self.permit=ImportPermit('internal-user','team','personal',plan(p)['packet_sha256'],'review-1','consent-1',200)
        return ReviewedImporter(self.access,authorize_import=lambda *args:self.permit,clock=lambda:self.now)
    def test_plan_no_io_duplicate_unknown(self):
        p=self.packet();plan(p);self.assertFalse(self.root.exists())
        p['claims']*=2
        with self.assertRaises(ValueError):plan(p)
        p=self.packet();p['review_status']='pending'
        with self.assertRaises(ValueError):plan(p)
    def test_replay_correction_and_changed_source(self):
        p=self.packet();i=self.importer(p);first=i.apply('valid',p);i.apply('valid',p)
        key=first[0][0];h=self.access.history('valid','team','personal',key);self.assertEqual(len(h),1)
        p['claims'][0]['text']='Corrected reviewed claim';i=self.importer(p)
        with self.assertRaises(ImportInterrupted):i.apply('valid',p)
        p['claims'][0]['expected_parent']=h[-1]['revision_id'];i=self.importer(p);i.apply('valid',p)
        self.assertEqual(len(self.access.history('valid','team','personal',key)),2)
        p['claims'][0].update(source_sha256='b'*64,expected_parent=None);i=self.importer(p)
        self.assertNotEqual(i.apply('valid',p)[0][0],key)
    def test_owner_revocation_and_import_grant(self):
        p=self.packet();i=self.importer(p)
        for changed in (replace(self.permit,revoked=True),replace(self.permit,principal='someone-else'),replace(self.permit,expires_at=100)):
            self.permit=changed
            with self.assertRaises(ImportInterrupted):i.apply('valid',p)
        self.assertFalse(self.root.exists())
        i=self.importer(p);self.rule=replace(self.rule,grants=tuple(g for g in self.rule.grants if g.operation!='import'))
        with self.assertRaises(ImportInterrupted):i.apply('valid',p)
        p['owner']='other';i=self.importer(p)
        with self.assertRaises(ImportInterrupted):i.apply('valid',p)
    def test_partial_failure_resume(self):
        p=self.packet();p['claims'].append(dict(p['claims'][0],json_pointer='/turns/1'))
        i=self.importer(p);original=self.access.put;calls=[]
        def fail(*args,**kwargs):
            calls.append(1)
            if len(calls)==2:raise RuntimeError('synthetic interruption')
            return original(*args,**kwargs)
        self.access.put=fail
        with self.assertRaises(ImportInterrupted) as e:i.apply('valid',p)
        self.assertEqual(len(e.exception.completed),1)
        self.access.put=original;done=i.apply('valid',p)
        self.assertEqual(done[0][1],'unchanged')
        for key,_ in done:self.assertEqual(len(self.access.history('valid','team','personal',key)),1)
