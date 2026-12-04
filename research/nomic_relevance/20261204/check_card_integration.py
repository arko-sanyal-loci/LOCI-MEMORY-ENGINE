"""Deterministic post-hoc heat-sensitivity check, no new model calls."""
import argparse,hashlib,importlib.util,json,pathlib,subprocess,sys,types
p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=pathlib.Path);a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
pkg=types.ModuleType('loci_engine');pkg.__path__=[str(a.repo.resolve()/'loci_engine')];sys.modules['loci_engine']=pkg
from loci_engine.card_router import CardRouter
original=subprocess.check_output(['git','-C',str(a.repo),'show','ee3ed77958bf468cf45857d0c3d4991ecc8b467d:loci_engine/card_router.py'])
old=types.ModuleType('original_card');exec(compile(original,'<pinned-original-card>','exec'),old.__dict__)
v=json.loads((root/'results/synthetic-vectors.json').read_text());proto=json.loads((root/'protocol.json').read_text());cases=[]
for q in proto['queries']:
 if q['partition']!='heldout':continue
 candidates=[dict(id=did,content=text,heat=.01 if q['qrels'].get(did)==2 else .99,timestamp=1,embedding=v['document:'+did]) for did,text in proto['documents'].items()]
 result={}
 for label,cls in [('original',old.CardRouter),('repaired',CardRouter)]:
  selected=cls.execute_card_retrieval(q['text'],candidates,active_embedding=v['query:'+q['id']])['selected_items']
  result[label]={'selected_ids':[r['id'] for r in selected],'direct_answer_first':bool(selected) and q['qrels'].get(selected[0]['id'])==2}
 cases.append({'query':q['id'],**result})
print(json.dumps({'design':'post-hoc adversarial heat-sensitivity fixture using already-exposed labels/vectors; not independent heldout validation','original_source_sha256':hashlib.sha256(original).hexdigest(),'cases':cases},indent=2))
