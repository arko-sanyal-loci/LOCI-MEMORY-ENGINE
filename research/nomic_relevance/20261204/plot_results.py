import json,pathlib,sys,types,argparse
from dataclasses import asdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).resolve().parent
# Load only the pure existing trajectory dependencies, not package init or stores.
parser=argparse.ArgumentParser();parser.add_argument('--engine-root',required=True,type=pathlib.Path);args=parser.parse_args()
root=args.engine_root.resolve();pkg=types.ModuleType('loci_engine');pkg.__path__=[str(root)];sys.modules['loci_engine']=pkg
from loci_engine.tau_gate import OutcomeBinding,VerifiedOutcome,outcome_trajectory
rows=json.loads((P/'results/scores.json').read_text());result=json.loads((P/'results/result.json').read_text())
fig,axes=plt.subplots(1,2,figsize=(12,4.5));ax=axes[0]
for grade,color,label in [(0,'#b0b8bf','Unrelated'),(1,'#d1a557','Related'),(2,'#387d6e','Direct answer')]:
 rr=[r for r in rows if r['partition']=='heldout' and r['grade']==grade]
 ax.scatter([r['cosine'] for r in rr],[r['mapped_relevance'] for r in rr],color=color,label=label,s=22)
ax.set_xlabel('Measured Nomic query/document cosine');ax.set_ylabel('Development-fitted relevance score');ax.set_title('Heldout scores — not correctness confidence');ax.legend();ax.grid(alpha=.2)
ax=axes[1];series={}
for label,kind,principal,pattern,color in [('Agent example','self_agent','synthetic-agent',[False,False,True,True,True,True,False,True,True,True],'#4f6ea4'),('User-claim example','user_claim','synthetic-user',[True,True,True,False,False,False,False,True,True,True],'#387d6e')]:
 binding=OutcomeBinding(principal,'synthetic-workspace','fixture-task',kind,'example-v1')
 obs=[VerifiedOutcome(str(i),binding,i+1,v,True,'synthetic-check-'+str(i)) for i,v in enumerate(pattern)]
 points=outcome_trajectory(binding,obs,times=list(range(13)),tau=8)
 series[label]=[asdict(p) for p in points];ax.plot([p.at for p in points],[p.confidence for p in points],label=label,color=color,marker='o')
ax.set_ylim(0,1);ax.set_xlabel('Synthetic time units');ax.set_ylabel('Outcome trajectory mean C(t)');ax.set_title('Illustrative separate trajectories · not personal data');ax.legend();ax.grid(alpha=.2)
fig.suptitle('Relevance, heat and correctness confidence are distinct quantities',fontsize=12);fig.tight_layout();fig.savefig(P/'relevance-and-trajectories.png',dpi=170)
(P/'results/synthetic-trajectory-examples.json').write_text(json.dumps(series,indent=2))
