import sys
from pathlib import Path
import unittest
from dataclasses import replace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from route_policy import Request, Profile, Hardware, plan, RouteUnavailable

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.p = Profile('baseline', 'local-coder:q4', 'a'*64, 'nvidia',
                         frozenset({'coding'}), frozenset({0,1}), frozenset({'work','personal'}),
                         4096, 1024, 8000, 10000, True)
        self.r = Request('coding', 1, 1000, 512, 30000, 'personal')
        self.h = Hardware('nvidia', 12000)
    def test_deterministic_and_bounded(self):
        a = plan(self.r,[self.p],[self.h])
        self.assertEqual(a,plan(self.r,[self.p],[self.h]))
        self.assertEqual((a.output_tokens,a.timeout_ms,a.retries),(512,30000,0))
    def test_no_unvalidated_profile(self):
        with self.assertRaises(RouteUnavailable): plan(self.r,[replace(self.p,validated=False)],[self.h])
    def test_no_complexity_escalation(self):
        with self.assertRaises(RouteUnavailable): plan(replace(self.r,complexity=3),[self.p],[self.h])
    def test_embedding_separate(self):
        r=Request('embedding',0,128,0,30000,'work')
        with self.assertRaises(RouteUnavailable): plan(r,[self.p],[self.h])
        p=replace(self.p,tasks=frozenset({'embedding'}),output_tokens=0)
        self.assertEqual(plan(r,[p],[self.h]).output_tokens,0)
    def test_context_and_output_caps(self):
        for r in (replace(self.r,input_tokens=4096),replace(self.r,output_tokens=1025)):
            with self.assertRaises(RouteUnavailable): plan(r,[self.p],[self.h])
    def test_budget_floor(self):
        with self.assertRaises(RouteUnavailable): plan(replace(self.r,timeout_ms=9999),[self.p],[self.h])
    def test_no_pooling(self):
        with self.assertRaises(RouteUnavailable): plan(self.r,[self.p],[Hardware('nvidia',4000),Hardware('intel',32000)])
    def test_busy_unavailable_or_absent(self):
        for hs in ([],[replace(self.h,busy=True)],[replace(self.h,available=False)]):
            with self.assertRaises(RouteUnavailable): plan(self.r,[self.p],hs)
    def test_no_fallback(self):
        other=replace(self.p,name='expensive',lane='intel',priority=1)
        with self.assertRaises(RouteUnavailable): plan(self.r,[other,self.p],[replace(self.h,busy=True),Hardware('intel',32000)])
    def test_thinking_explicit(self):
        with self.assertRaises(RouteUnavailable): plan(replace(self.r,thinking=True),[self.p],[self.h])
        self.assertFalse(plan(self.r,[replace(self.p,thinking=True)],[self.h]).thinking)
    def test_privacy(self):
        with self.assertRaises(RouteUnavailable): plan(replace(self.r,privacy='public'),[self.p],[self.h])
    def test_invalid_input(self):
        for kwargs in ({'complexity':True},{'input_tokens':0},{'output_tokens':-1},{'timeout_ms':300001},{'privacy':'cloud'},{'thinking':1}):
            with self.assertRaises(ValueError): replace(self.r,**kwargs)
    def test_invalid_config(self):
        for kwargs in ({'model':'foo:cloud'},{'model':'latest'},{'digest':'abc'},{'validated':1},{'complexities':frozenset({True})}):
            with self.assertRaises(ValueError): replace(self.p,**kwargs)
    def test_duplicate_config(self):
        with self.assertRaises(ValueError): plan(self.r,[self.p,self.p],[self.h])
        with self.assertRaises(ValueError): plan(self.r,[self.p],[self.h,self.h])

if __name__=='__main__': unittest.main()
