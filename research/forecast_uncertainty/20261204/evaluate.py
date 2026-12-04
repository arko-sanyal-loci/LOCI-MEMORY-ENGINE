import sys,types,json,pathlib,time,hashlib
from dataclasses import asdict
P=pathlib.Path(__file__).resolve().parent
pkg=types.ModuleType('loci_engine');pkg.__path__=[str(P/'sources')];sys.modules['loci_engine']=pkg
from loci_engine.tau_gate import OutcomeBinding,VerifiedOutcome,outcome_forecast,outcome_trajectory
protocol=json.loads((P/'protocol.json').read_text())
for name,digest in protocol['code_hashes'].items():assert hashlib.sha256((P/'sources'/name).read_bytes()).hexdigest()==digest

def evaluate(tau,partition):
 result=[]
 for name,values in protocol['series'].items():
  key=OutcomeBinding('synthetic-agent','synthetic-workspace',name,'self_agent','fixture-v1')
  for origin in range(protocol['minimum_origin'],len(values)-max(protocol['horizons']),protocol['origin_step']):
   if partition=='train' and origin+max(protocol['horizons'])>=protocol['split_at']:continue
   if partition=='test' and origin<protocol['split_at']:continue
   rows=[VerifiedOutcome(str(i),key,i,bool(y),True,'synthetic-receipt-'+str(i)) for i,y in enumerate(values[:origin+1])]
   base=outcome_trajectory(key,rows,times=[origin],tau=protocol['evidence_tau'])[0]
   points=outcome_forecast(key,rows,origin=origin,horizons=protocol['horizons'],evidence_tau=protocol['evidence_tau'],forecast_tau=tau,envelope_sd_multiplier=protocol['envelope_sd_multiplier'])
   for f in points:
    target=values[origin+int(f.horizon)]
    result.append({'series':name,'partition':partition,'origin':origin,'horizon':f.horizon,'target':target,'forecast':asdict(f),'squared_error':(f.forecast_mean-target)**2,'frozen_origin_squared_error':(base.confidence-target)**2})
 return result

def summarize(rows):
 return {str(h):{'n':len(rr:= [r for r in rows if r['horizon']==h]),'mean_squared_error':sum(r['squared_error'] for r in rr)/len(rr),'frozen_origin_mean_squared_error':sum(r['frozen_origin_squared_error'] for r in rr)/len(rr),'mean_support_index':sum(r['forecast']['horizon_evidence_support'] for r in rr)/len(rr),'mean_model_sd':sum(r['forecast']['model_standard_deviation'] for r in rr)/len(rr)} for h in protocol['horizons']}

if __name__=='__main__':
 start=time.monotonic();out=P/'results';out.mkdir(mode=0o700)
 scores={}
 for tau in protocol['candidate_forecast_taus']:
  r=evaluate(tau,'train');scores[tau]=sum(x['squared_error'] for x in r)/len(r)
 selected=min(scores,key=lambda t:(scores[t],-t));test=evaluate(selected,'test')
 with (out/'test-records.jsonl').open('x') as f:
  for r in test:f.write(json.dumps(r)+'\n')
 summary={'protocol_sha256':hashlib.sha256((P/'protocol.json').read_bytes()).hexdigest(),'training_scores':scores,'selected_forecast_tau':selected,'test_horizons':summarize(test),'records':len(test),'seconds':time.monotonic()-start,'code_hashes':protocol['code_hashes'],'note':'No inference/GPU/private data. These are deterministic synthetic chronological diagnostics; no nominal interval coverage or production probability calibration claim.'}
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
