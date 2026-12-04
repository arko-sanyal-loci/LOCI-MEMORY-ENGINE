import importlib.util
from pathlib import Path
import json
import unittest
import tempfile
import contextlib
import io
from unittest.mock import patch,MagicMock
spec=importlib.util.spec_from_file_location('evaluation',Path(__file__).with_name('evaluate_ollama.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class EvaluationTests(unittest.TestCase):
 def setUp(self):
  self.cases=json.loads(Path(__file__).with_name('cases-v1.json').read_text())['cases']
 def response(self,value,**extra):
  return dict(model=m.MODEL,done=True,done_reason='stop',eval_count=40,prompt_eval_count=300,response=json.dumps(value),**extra)
 def test_fixed_split_and_expected_pass(self):
  self.assertEqual(sum(c['partition']=='dev' for c in self.cases),8)
  self.assertEqual(sum(c['partition']=='heldout' for c in self.cases),8)
  self.assertEqual(len({c['id'] for c in self.cases}),16)
  for c in self.cases:self.assertTrue(m.score_response(self.response(c['expected']),c)['accepted'])
 def test_capped_correct_content_not_accepted(self):
  c=self.cases[0];r=self.response(c['expected']);r['done_reason']='length'
  score=m.score_response(r,c)
  self.assertFalse(score['completed']);self.assertTrue(score['semantic']);self.assertFalse(score['accepted'])
 def test_fences_not_stripped(self):
  c=next(c for c in self.cases if c['kind']=='code');r=self.response({'code':'```python\n'+c['expected']['code']+'\n```'})
  score=m.score_response(r,c);self.assertTrue(score['json_schema']);self.assertFalse(score['strict_format']);self.assertFalse(score['semantic'])
 def test_wrong_citation(self):
  c=next(c for c in self.cases if c['kind']=='grounded_qa');value=dict(c['expected'],citations=['wrong'])
  score=m.score_response(self.response(value),c);self.assertTrue(score['strict_format']);self.assertFalse(score['semantic'])
 def test_bool_not_integer_and_extra_fields(self):
  c=self.cases[0]
  for value in (dict(c['expected'],ticket_count=True),dict(c['expected'],extra='no')):
   self.assertFalse(m.score_response(self.response(value),c)['strict_format'])
 def test_strict_json(self):
  c=self.cases[0]
  for raw in ('{"x":NaN}','{"x":1e999}','{"x":1,"x":2}','{} trailing','```json\n{}\n```'):
   r=self.response(c['expected']);r['response']=raw
   self.assertFalse(m.score_response(r,c)['strict_format'])
 def test_wrong_model_and_overrun(self):
  c=self.cases[0]
  for key,value in [('model','other'),('eval_count',513),('prompt_eval_count',4096),('done',1),('truncated',True)]:
   r=self.response(c['expected']);r[key]=value;self.assertFalse(m.score_response(r,c)['completed'])

 def test_transport_disables_proxies(self):
  opener=MagicMock();opener.open.return_value.__enter__.return_value.read.return_value=b'{}'
  with patch.object(m.urllib.request,'build_opener',return_value=opener) as build:
   self.assertEqual(m.api(11434,'/api/tags'),{})
   handlers=build.call_args.args
   self.assertEqual(handlers[0].proxies,{})
   self.assertIsInstance(handlers[1],m.NoRedirect)
   self.assertEqual(opener.open.call_args.args[0].full_url,'http://127.0.0.1:11434/api/tags')
 def test_redirects_rejected(self):
  for target in ('https://external.invalid/','http://127.0.0.1:9999/api/tags'):
   with self.assertRaises(ValueError):m.NoRedirect().redirect_request(None,None,302,'redirect',{},target)

 def test_v2_preserves_answers_and_clarifies_both_partitions(self):
  second=json.loads(Path(__file__).with_name('cases-v2.json').read_text())['cases']
  self.assertEqual([(c['id'],c['partition'],c['expected']) for c in self.cases],[(c['id'],c['partition'],c['expected']) for c in second])
  for case in second:
   if case['kind']=='extraction':self.assertIn('omit the generic prefix',case['prompt'])
   if case['kind']=='scope_consent':self.assertIn('["work", "personal"]',case['prompt'])

class RepositoryFixtureTests(unittest.TestCase):
 def test_fixed_split_expected_answers_and_negative_scoring(self):
  cases=m.strict_json(Path(__file__).with_name('repo-cases-v1.json').read_text())['cases']
  self.assertEqual(len({c['id'] for c in cases}),16)
  self.assertEqual([sum(c['partition']==p for c in cases) for p in ('dev','heldout')],[8,8])
  for case in cases:
   self.assertTrue(m.schema_valid(case['expected'],case['schema']))
   for model in (m.MODEL,m.CANDIDATE):
    response=dict(model=model,done=True,done_reason='stop',eval_count=100,prompt_eval_count=400,response=json.dumps(case['expected']))
    self.assertTrue(m.score_response(response,case,model)['accepted'])
    response['response']='{}'
    self.assertFalse(m.score_response(response,case,model)['accepted'])

class CandidateSelectionTests(unittest.TestCase):
 def test_candidate_response_identity_is_explicit(self):
  case=json.loads(Path(__file__).with_name('cases-v2.json').read_text())['cases'][0]
  response=dict(model=m.CANDIDATE,done=True,done_reason='stop',eval_count=40,prompt_eval_count=300,response=json.dumps(case['expected']))
  self.assertTrue(m.score_response(response,case,m.CANDIDATE)['accepted'])
  self.assertFalse(m.score_response(response,case)['accepted'])
 def test_candidate_run_pins_catalog_payload_response_and_residency(self):
  fixture=Path(__file__).with_name('cases-v2.json')
  cases=[c for c in json.loads(fixture.read_text())['cases'] if c['partition']=='dev']
  prompts={c['prompt']:c for c in cases}
  def api(port,path,payload=None):
   self.assertEqual(port,11435)
   if path=='/api/tags':return {'models':[{'name':m.CANDIDATE,'digest':m.CANDIDATE_DIGEST}]}
   if path=='/api/ps':return {'models':[{'name':m.CANDIDATE,'digest':m.CANDIDATE_DIGEST,'size':100,'size_vram':100,'context_length':4096}]}
   self.assertEqual(path,'/api/generate');self.assertEqual(payload['model'],m.CANDIDATE)
   case=prompts[payload['prompt']]
   return dict(model=m.CANDIDATE,done=True,done_reason='stop',eval_count=40,prompt_eval_count=300,response=json.dumps(case['expected']))
  with tempfile.TemporaryDirectory() as directory,patch.object(m,'api',side_effect=api),contextlib.redirect_stdout(io.StringIO()):
   out=Path(directory)/'results'
   result=m.run('intel','dev',m.CANDIDATE_DIGEST,fixture,out,m.CANDIDATE)
   self.assertEqual(result['accepted'],len(cases))
   self.assertEqual(json.loads((out/'manifest.json').read_text())['model'],m.CANDIDATE)
 def test_candidate_wrong_lane_or_digest_stops_before_io(self):
  with patch.object(m,'api') as api:
   for lane,digest in [('nvidia',m.CANDIDATE_DIGEST),('intel','0'*64)]:
    with self.assertRaises(ValueError):m.run(lane,'dev',digest,None,None,m.CANDIDATE)
   api.assert_not_called()

if __name__=='__main__':unittest.main()
