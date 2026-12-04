import json,pathlib,sys,types
from dataclasses import asdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path(__file__).resolve().parent
pkg=types.ModuleType('loci_engine');pkg.__path__=[str(P/'sources')];sys.modules['loci_engine']=pkg
from loci_engine.tau_gate import OutcomeBinding,VerifiedOutcome,outcome_forecast,outcome_trajectory
summary=json.loads((P/'results/summary.json').read_text())
key=OutcomeBinding('synthetic-agent','synthetic-workspace','example-decline','self_agent','example-v1')
pattern=[True]*9+[False]*11
rows=[VerifiedOutcome(str(i),key,i,v,True,'synthetic-receipt-'+str(i)) for i,v in enumerate(pattern)]
past=outcome_trajectory(key,rows,times=list(range(20)),tau=24)
future=outcome_forecast(key,rows,origin=19,horizons=[0,1,2,4,8,16,32],evidence_tau=24,forecast_tau=summary['selected_forecast_tau'])
fig,axes=plt.subplots(1,2,figsize=(12,4.6));ax=axes[0]
ax.plot([p.at for p in past],[p.confidence for p in past],color='#304d67',label='Observed task-outcome estimate')
ax.plot([p.at for p in future],[p.forecast_mean for p in future],'--',color='#387d6e',label='Future uncertainty-mixture centre')
ax.fill_between([p.at for p in future],[p.envelope_lower for p in future],[p.envelope_upper for p in future],alpha=.2,color='#387d6e',label='±2 model SD envelope — not 95% coverage')
ax.axvline(19,color='#666',linestyle=':');ax.axhline(.5,color='#bbb',linewidth=.7);ax.set_ylim(0,1);ax.set_xlabel('Synthetic time units; forecast starts at dotted line');ax.set_ylabel('Task correctness estimate / model envelope');ax.set_title('Observed decline does not fix future certainty');ax.legend(fontsize=8,loc='lower right');ax.grid(alpha=.2)
ax=axes[1]
ax.plot([p.horizon for p in future],[p.horizon_evidence_support for p in future],color='#bd604d',marker='o',label='Horizon evidence support')
ax.set_ylim(0,1);ax.set_xlabel('Forecast horizon');ax.set_ylabel('Evidence-support index (uncalibrated)',color='#bd604d');ax.tick_params(axis='y',labelcolor='#bd604d')
other=ax.twinx();other.plot([p.horizon for p in future],[p.model_standard_deviation for p in future],color='#4f6ea4',marker='s',label='Model uncertainty SD');other.set_ylim(0,.5);other.set_ylabel('Model uncertainty SD',color='#4f6ea4');other.tick_params(axis='y',labelcolor='#4f6ea4')
ax.set_title('Support decreases while uncertainty widens');ax.grid(alpha=.2)
fig.suptitle('Synthetic forecasting example — no personal data, no calibrated interval claim',fontsize=12);fig.tight_layout();fig.savefig(P/'forecast-uncertainty.png',dpi=170)
(P/'results/plot-example.json').write_text(json.dumps({'pattern':pattern,'historical':[asdict(x) for x in past],'forecast':[asdict(x) for x in future]},indent=2))
