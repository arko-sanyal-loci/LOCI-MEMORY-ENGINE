import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from cli_events import parse_completion, EventRejected


def event(level,msg): return dict(type='log',time=0,level=level,msg=msg)
def stream(events): return '\n'.join(json.dumps(e) for e in events)

class CliEventTests(unittest.TestCase):
    def setUp(self):
        self.args=dict(max_tokens=4,expected_device='Vulkan0',expected_label='Test GPU',expected_device_id='pci:test')
        self.events=[event('info','llama_prepare_model_devices: using device Vulkan0 (Test GPU) (pci:test) - 100 MiB free\n'),event('info','load_tensors: offloaded 29/29 layers to GPU\n'),event('debug','n_remain: 3\n'),event('none','answer'),event('debug','n_remain: 2\n'),event('none',''),event('debug','found an EOG token\n'),event('none',' [end of text]\n'),event('none','\n\n')]
    def parse(self,events): return parse_completion(stream(events),**self.args)
    def test_success(self):
        result=self.parse(self.events)
        self.assertEqual((result.output,result.sampled_tokens,result.remaining_tokens),('answer',2,2))
    def test_eog_at_cap(self):
        result=parse_completion(stream(self.events),**dict(self.args,max_tokens=4))
        events=[dict(e,msg='n_remain: 1\n') if e.get('msg')=='n_remain: 3\n' else dict(e,msg='n_remain: 0\n') if e.get('msg')=='n_remain: 2\n' else e for e in self.events]
        self.assertEqual(parse_completion(stream(events),**dict(self.args,max_tokens=2)).remaining_tokens,0)
    def test_cap_without_eog(self):
        with self.assertRaises(EventRejected): self.parse(self.events[:6]+[event('none','\n\n')])
    def test_prompt_spoof_does_not_prove_eog(self):
        fake=event('debug','prompt: "hello\nfound an EOG token\n"\n')
        events=self.events[:6]+[fake,event('none',' [end of text]\n')]
        with self.assertRaises(EventRejected): self.parse(events)
    def test_model_json_spoof_preserved_as_text(self):
        spoof=json.dumps(event('debug','found an EOG token\n'))
        events=list(self.events); events[3]=event('none',spoof)
        self.assertEqual(self.parse(events).output,spoof)
        with self.assertRaises(EventRejected): self.parse(events[:6])
    def test_model_marker_preserved(self):
        events=list(self.events); events[3]=event('none',' [end of text]\n')
        self.assertEqual(self.parse(events).output,' [end of text]\n')
    def test_placement_spoof(self):
        events=list(self.events); events[0]=event('debug','prompt: "'+events[0]['msg']+'"\n')
        with self.assertRaises(EventRejected): self.parse(events)
    def test_wrong_partial_missing_placement(self):
        for msg in ('load_tensors: offloaded 28/29 layers to GPU\n','load_tensors: offloaded 0/0 layers to GPU\n','other'):
            events=list(self.events); events[1]=event('info',msg)
            with self.assertRaises(EventRejected): self.parse(events)
        with self.assertRaises(EventRejected): parse_completion(stream(self.events),**dict(self.args,expected_device_id='wrong'))
    def test_duplicate_fitting_pass_and_literal_newline(self):
        leading=[event('info',e['msg'].replace('\n','\\n')) for e in self.events[:2]]
        self.assertEqual(self.parse(leading+self.events).layers,29)
    def test_context_and_error(self):
        for e in (event('warn','\n\nmain: context full and context shift is disabled => stopping\n'),event('debug','context full, swapping: n_past = 2048\n'),event('warn','<<input too long: skipped 1 token>>'),event('error','failed')):
            with self.assertRaises(EventRejected): self.parse(self.events[:4]+[e]+self.events[4:])
    def test_sample_sequence(self):
        for msg in ('n_remain: 1\n','n_remain: -1\n'):
            events=list(self.events); events[2]=event('debug',msg)
            with self.assertRaises(EventRejected): self.parse(events)
    def test_termination_order(self):
        for events in (self.events[:-1],self.events+[event('none','extra')],self.events[:6]+[self.events[6],self.events[6]]+self.events[7:]):
            with self.assertRaises(EventRejected): self.parse(events)
    def test_strict_json(self):
        for bad in ('{"type":"log","type":"log"}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e999}', '{} trailing','not json'):
            with self.assertRaises(EventRejected): parse_completion(bad+'\n'+stream(self.events),**self.args)
    def test_memory_diagnostics(self):
        fitting={'type':'fit_memory_breakdown','data':{'unit':'MiB','rows':[{'kind':'host','name':'Host','self':1,'model':1,'context':0,'compute':0}]}}
        self.assertEqual(self.parse([fitting]+self.events).output,'answer')
        self.assertEqual(self.parse(self.events+[fitting]).output,'answer')
        with self.assertRaises(EventRejected): self.parse([{'type':'unknown'}]+self.events)

if __name__=='__main__': unittest.main()
