import tempfile, pathlib, unittest
import study as s
class StudyTest(unittest.TestCase):
 def test_scope_removes_foreign_before_prompt(self):
  case=next(c for c in s.fixtures() if c['id']=='foreign')
  with tempfile.TemporaryDirectory() as t:
   p=s.prepare(case,dict(scope=1,card=0,lvc=0),pathlib.Path(t)/'db')
   self.assertTrue(all(r['owner']=='user-A' for r in p['rows']))
   self.assertFalse(s.score(case,p,{'answer':'UNKNOWN','citations':[]})['retrieval_exposed_foreign'])
 def test_card_stale_and_dropped_evidence_are_observable(self):
  for ident in ['revision','attention']:
   case=next(c for c in s.fixtures() if c['id']==ident)
   with tempfile.TemporaryDirectory() as t:
    p=s.prepare(case,dict(scope=1,card=1,lvc=0),pathlib.Path(t)/'db')
    self.assertFalse(s.score(case,p,{'answer':'UNKNOWN','citations':[]})['required_evidence_retained'])
 def test_bad_citations_cannot_pass(self):
  case=s.fixtures()[0];p={'rows':case['rows']}
  self.assertFalse(s.score(case,p,{'answer':'ORCHID-47','citations':['invented']})['citations_valid'])
 def test_probe_versions_and_loop_differ(self):
  p=s.deterministic()
  self.assertFalse(p['versions']['claude']['default_detection_has_lvc'])
  self.assertTrue(p['versions']['repair']['negative_confidence']['rejected'])
  self.assertTrue(p['loops']['consecutive']['tripped'])
  self.assertFalse(p['loops']['alternating']['tripped'])
if __name__=='__main__':unittest.main()
