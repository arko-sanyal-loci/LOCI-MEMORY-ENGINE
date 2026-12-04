import sys
from pathlib import Path
import unittest
from dataclasses import replace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from route_policy import Plan
from dispatch_checks import DeviceAttestation, DispatchRejected, validate_residency, validate_response

class DispatchChecksTests(unittest.TestCase):
    def setUp(self):
        self.p=Plan('test','local:q4','a'*64,'intel',4096,512,30000,False,'personal')
        self.a=DeviceAttestation('intel','pci:03:00.0','pci:03:00.0',True,10)
        self.row=dict(name='local:q4',model='local:q4',digest='a'*64,size=4000,size_vram=4000,context_length=4096)
        self.r=dict(model='local:q4',done=True,done_reason='stop',eval_count=20,prompt_eval_count=100,response='{"ok":true}')
    def test_residency(self):
        self.assertTrue(validate_residency(self.p,{'models':[self.row]},self.a))
        self.assertTrue(validate_residency(self.p,{'models':[dict(self.row,digest='sha256:'+'a'*64)]},self.a))
    def test_no_ps_only_attestation(self):
        for a in (None,replace(self.a,verified=False),replace(self.a,lane='nvidia'),replace(self.a,age_ms=5001),replace(self.a,physical_device_id='integrated')):
            with self.assertRaises(DispatchRejected): validate_residency(self.p,{'models':[self.row]},a)
    def test_bad_ps(self):
        for ps in (None,{}, {'models':None},{'models':[None]}, {'models':[]},{'models':[self.row,self.row]}):
            with self.assertRaises(DispatchRejected): validate_residency(self.p,ps,self.a)
    def test_residency_mismatch(self):
        for changes in ({'digest':'b'*64},{'size_vram':3999},{'size_vram':True},{'size':0},{'name':'wrong'},{'context_length':8192}):
            with self.assertRaises(DispatchRejected): validate_residency(self.p,{'models':[dict(self.row,**changes)]},self.a)
    def test_response_text_and_json(self):
        self.assertEqual(validate_response(self.p,self.r),'{"ok":true}')
        self.assertEqual(validate_response(self.p,self.r,require_json=True),{'ok':True})
    def test_response_rejections(self):
        for changes in ({'model':'wrong'},{'done':1},{'done':False},{'done_reason':'length'},{'done_reason':None},{'truncated':True},{'eval_count':513},{'eval_count':True},{'prompt_eval_count':4096},{'response':''},{'response':{}},{'thinking':'secret'},{'error':'failed'}):
            with self.assertRaises(DispatchRejected): validate_response(self.p,dict(self.r,**changes))
    def test_strict_json(self):
        for content in ('```json\n{}\n```','{"a":1,"a":2}','{"x":NaN}','{} trailing','{"x":Infinity}','{"x":1e999}'):
            with self.assertRaises(DispatchRejected): validate_response(self.p,dict(self.r,response=content),require_json=True)
    def test_chat(self):
        r=dict(self.r); del r['response']; r['message']={'role':'assistant','content':'fine'}
        self.assertEqual(validate_response(self.p,r),'fine')
        r['message']['tool_calls']=[]
        with self.assertRaises(DispatchRejected): validate_response(self.p,r)
    def test_ambiguous_shapes(self):
        with self.assertRaises(DispatchRejected): validate_response(self.p,dict(self.r,message={'role':'assistant','content':'x'}))
    def test_thinking_budget(self):
        p=replace(self.p,thinking=True)
        self.assertEqual(validate_response(p,dict(self.r,thinking='considered')),'{"ok":true}')
        with self.assertRaises(DispatchRejected): validate_response(p,dict(self.r,thinking='considered',eval_count=513))
    def test_invalid_plan(self):
        for p in (replace(self.p,digest='a'),replace(self.p,model='x:cloud'),replace(self.p,retries=1),replace(self.p,output_tokens=-1),replace(self.p,privacy='unknown'),replace(self.p,timeout_ms=True),replace(self.p,timeout_ms=300001)):
            with self.assertRaises(DispatchRejected): validate_response(p,self.r)

if __name__=='__main__': unittest.main()
