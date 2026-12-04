import hashlib,json,math,pathlib,sys,time,urllib.request
from semantic_relevance import cosine_similarity,fit_cosine_map
ROOT=pathlib.Path(__file__).resolve().parent
P=json.loads((ROOT/'protocol.json').read_text())

def api(path,data=None):
 req=urllib.request.Request(P['runtime']['endpoint']+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=P['runtime']['request_seconds']) as f:return json.load(f)

def run():
 out=ROOT/'results';out.mkdir(mode=0o700);start=time.monotonic()
 assert any(x['name']==P['model'] and x['digest']==P['digest'] for x in api('/api/tags')['models'])
 assert not api('/api/ps').get('models'),'Intel lane busy: no displacement'
 (out/'launch.json').write_text(json.dumps({'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'files':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in ['protocol.json','run.py','semantic_relevance.py']}},indent=2))
 docs=P['documents'];queries=P['queries'];vectors={};receipts=[]
 for kind,items,prefix in [('document',list(docs.items()),P['document_prefix']),('query',[(q['id'],q['text']) for q in queries],P['query_prefix'])]:
  assert time.monotonic()-start<P['runtime']['global_seconds']
  inputs=[prefix+t for _,t in items];assert len(inputs)<=P['runtime']['max_batch_inputs'] and all(len(x.encode())<2048 for x in inputs)
  t=time.monotonic();r=api('/api/embed',dict(model=P['model'],input=inputs,truncate=False,keep_alive='60s'));elapsed=time.monotonic()-t
  embedding=r.pop('embeddings');assert len(embedding)==len(items)
  for (name,_),v in zip(items,embedding):
   assert len(v)==P['dimensions'] and all(type(x) in (float,int) and math.isfinite(x) for x in v) and math.fsum(x*x for x in v)>0
   vectors[kind+':'+name]=v
  ps=api('/api/ps');resident=[m for m in ps['models'] if m['name']==P['model'] and m['digest']==P['digest']]
  receipt={'kind':kind,'elapsed_seconds':elapsed,'n':len(items),'response':r,'residency':resident}
  receipts.append(receipt);(out/'receipts.json').write_text(json.dumps(receipts,indent=2))
  assert resident and resident[0].get('size_vram',0)>=resident[0].get('size',1),'not fully reported GPU resident: stop before more calls'
 (out/'synthetic-vectors.json').write_text(json.dumps(vectors))
 pairs=[];table=[]
 for q in queries:
  for did,text in docs.items():
   score=cosine_similarity(vectors['query:'+q['id']],vectors['document:'+did]);grade=q['qrels'].get(did,0)
   table.append(dict(query=q['id'],partition=q['partition'],document=did,cosine=score,grade=grade))
   if q['partition']=='train':pairs.append((score,int(grade>=P['fit']['positive_grade'])))
 model=fit_cosine_map(pairs,steps=P['fit']['steps'],learning_rate=P['fit']['learning_rate'],l2=P['fit']['l2'])
 for r in table:r['mapped_relevance']=model.score(r['cosine'])
 metrics={}
 for partition in ['train','heldout']:
  ranked=[]
  for q in queries:
   if q['partition']!=partition:continue
   rr=sorted([r for r in table if r['query']==q['id']],key=lambda r:(-r['cosine'],r['document']))
   ideal=sorted([x['grade'] for x in rr],reverse=True)[:3]
   dcg=sum((2**r['grade']-1)/math.log2(i+2) for i,r in enumerate(rr[:3]));idcg=sum((2**g-1)/math.log2(i+2) for i,g in enumerate(ideal))
   rank=next(i+1 for i,r in enumerate(rr) if r['grade']>=2)
   ranked.append(dict(query=q['id'],top3=[r['document'] for r in rr[:3]],first_direct_answer_rank=rank,reciprocal_rank=1/rank,ndcg3=dcg/idcg))
  selected=[r for r in table if r['partition']==partition]
  brier=sum((r['mapped_relevance']-int(r['grade']>=2))**2 for r in selected)/len(selected)
  metrics[partition]=dict(queries=ranked,mrr=sum(x['reciprocal_rank'] for x in ranked)/len(ranked),ndcg3=sum(x['ndcg3'] for x in ranked)/len(ranked),binary_relevance_brier=brier,pairs=len(selected))
 result=dict(model=P['model'],digest=P['digest'],dimensions=P['dimensions'],slope=model.slope,intercept=model.intercept,formula='R(s)=1/(1+exp(-(a*s+b)))',fit_pairs=len(pairs),metrics=metrics,elapsed_seconds=time.monotonic()-start,requests=len(receipts),warning='Synthetic English diagnostic relevance scale, not truth/owner/confidence probability. Heldout evaluated once; no retuning. Monotone mapping preserves cosine ordering.')
 (out/'scores.json').write_text(json.dumps(table,indent=2));(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':run()
