"""Pure synthetic goodwill/B7 diagnostics. No MCP launch or private data."""
import argparse,hashlib,json,pathlib,sys,types
p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=pathlib.Path);a=p.parse_args()
root=a.repo.resolve()/'loci_engine'
pkg=types.ModuleType('loci_engine');pkg.__path__=[str(root)];sys.modules['loci_engine']=pkg
from loci_engine.ethical_core import GratitudeDebt,self_determined_resolver
from loci_engine.unified_core import NonOffsettingGoodwillLedger
claims=[{'label':'gratitude_claim','debt_of_gratitude':100,'harm_severity_if_unmet':0,'resource_ask':.8},{'label':'urgent_need','debt_of_gratitude':0,'harm_severity_if_unmet':9,'resource_ask':.8}]
allocation=self_determined_resolver(claims,self_capacity=1,self_reserve_floor=.1)
l=NonOffsettingGoodwillLedger();l.record_goodwill(1,0);one=l.compute_active_v_good(0);l.record_goodwill(1,0);two=l.compute_active_v_good(0)
print(json.dumps({'source_hashes':{f:hashlib.sha256((root/f).read_bytes()).hexdigest() for f in ['ethical_core.py','unified_core.py','goodwill.py','mcp_server.py']},'debt_constructor_allows_negative':GratitudeDebt('synthetic',-1).debt_owed(),'allocator':allocation,'repeated_unidentified_goodwill':{'first':one,'second':two},'legacy_rpc_method_exists':hasattr(NonOffsettingGoodwillLedger,'record_goodwill_action'),'limits':'Synthetic readonly module probes; no service, actual allocation, private data or RPC invocation'},indent=2))
