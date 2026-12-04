import copy,json
import pytest
from loci_engine.card_router import CardRouter

def recall(query,rows,**kw):return CardRouter.execute_card_retrieval(query,rows,**kw)
def item(i,text,heat=.8,t=1,**kw):return dict(id=i,content=text,heat=heat,timestamp=t,**kw)

def test_latest_correction_precedes_heat_and_entity_supplies_lookup_terms():
 rows=[item('old','Old endpoint.',.99,1,entity_id='route'),item('new','Replacement endpoint.',.01,2,entity_id='route')]
 assert [x['id'] for x in recall('current route',rows)['selected_items']]==['new']

def test_heat_and_confidence_do_not_gate_out_relevant_evidence():
 r=recall('recovery token',[item('cold','Recovery token is MANGO.',.01,confidence=.1)])
 assert r['selected_items'][0]['id']=='cold'
 assert r['selected_items'][0]['confidence']==.1

def test_relevant_cold_record_beats_many_irrelevant_hot_records():
 rows=[item('target','Warranty expiry is June.',.01)]+[item(str(i),'Unrelated office inventory.',.99) for i in range(80)]
 assert [x['id'] for x in recall('warranty expiry',rows)['selected_items']]==['target']

def test_no_matching_evidence_returns_empty():
 assert recall('volcano temperature',[item('hot','Office inventory.',.99)])['selected_items']==[]

def test_authoritative_text_alias_is_not_replaced_by_stale_alias():
 r=recall('repair marker',[dict(id='one',canonical_text='Unrelated item.',content='Repair marker FAKE.',heat=.9,timestamp=1)])
 assert not r['selected_items']

@pytest.mark.parametrize('field',['owner','workspace','scope','namespace','principal'])
def test_dedup_preserves_explicit_partition(field):
 rows=[item('a','Route alpha.',.9,1,entity_id='route',**{field:'A'}),item('b','Route beta.',.8,2,entity_id='route',**{field:'B'})]
 r=recall('latest route',rows,count_tokens=lambda _:1)
 assert {x['id'] for x in r['selected_items']}=={'a','b'}

def test_overbudget_latest_does_not_revive_old_revision():
 rows=[item('old','Route old.',.99,1,entity_id='route'),item('new','Route correction '+'x'*1500,.1,2,entity_id='route')]
 r=recall('latest route',rows)
 assert not r['selected_items'] and r['budget_omitted_ids']==['new']

def test_whole_facts_fit_returned_context_and_candidates_unchanged():
 rows=[item('small','Repair marker BIRCH.',.1),item('large','Repair marker '+'x'*1500,.99)]
 before=copy.deepcopy(rows);r=recall('repair marker',rows)
 assert rows==before
 assert r['context_used']==len(r['context_text'].encode())<=r['context_budget']
 assert [x['id'] for x in r['selected_items']]==['small']
 assert json.loads(r['context_text'])[0]['text']=='Repair marker BIRCH.'

@pytest.mark.parametrize('counter',[lambda _:True,lambda _:-1,lambda _:float('nan')])
def test_bad_counter_rejected(counter):
 with pytest.raises(ValueError):recall('repair',[item('a','Repair.',.1)],count_tokens=counter)

@pytest.mark.parametrize('kwargs',[{'sigma':0},{'sigma':float('nan')},{'active_embedding':[0,0]},{'active_embedding':[float('inf'),1]}])
def test_invalid_vector_or_sigma_rejected(kwargs):
 with pytest.raises(ValueError):recall('repair',[item('a','Repair.',embedding=[1,0])],**kwargs)

def test_nomic_style_cosine_precedes_hot_unrelated_vector_and_tiny_sigma_safe():
 rows=[item('answer','Relevant answer.',.01,embedding=[1,0]),item('noise','Other topic.',.99,embedding=[0,1])]
 r=recall('unseen paraphrase',rows,active_embedding=[1,0],sigma=5e-324)
 assert [x['id'] for x in r['selected_items']]==['answer']

@pytest.mark.parametrize('change',[{'heat':float('nan')},{'heat':-1},{'timestamp':float('inf')},{'timestamp':'not-a-date'}])
def test_bad_candidate_metadata_rejected(change):
 row=item('a','Repair.');row.update(change)
 with pytest.raises(ValueError):recall('repair',[row])


def test_exact_counter_receipt_distinguishes_byte_guard():
 rows=[item('a','Repair marker.',.1)]
 default=recall('repair marker',rows)
 assert default['budget_unit']=='utf8_bytes' and default['token_budget_enforced'] is False
 exact=recall('repair marker',rows,count_tokens=lambda context:len(context))
 assert exact['budget_unit']=='tokens' and exact['token_budget_enforced'] is True
 assert exact['context_used']<=exact['context_budget']==exact['token_budget']


def test_budget_can_reach_fitting_candidate_beyond_oversized_top_k():
 rows=[item(str(i),'Repair marker '+'x'*1500,.99) for i in range(7)]
 rows.append(item('fit','Repair marker MAPLE.',.01))
 r=recall('repair marker',rows)
 assert [x['id'] for x in r['selected_items']]==['fit']
 assert len(r['budget_omitted_ids'])==7


def test_blank_entities_are_anonymous_not_one_collapsed_fact():
 rows=[item('a','Route alpha.',entity_id=''),item('b','Route beta.',t=2,entity_id='')]
 assert {x['id'] for x in recall('current route',rows)['selected_items']}=={'a','b'}


def test_semantic_mode_rejects_incomplete_index_instead_of_mixing_scores():
 rows=[item('a','Repair marker.',embedding=[1,0]),item('b','Repair marker.')]
 with pytest.raises(ValueError,match='every candidate embedding'):
  recall('repair marker',rows,active_embedding=[1,0])
