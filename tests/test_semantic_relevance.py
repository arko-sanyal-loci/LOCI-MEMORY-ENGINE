import pytest
from loci_engine.semantic_relevance import cosine_similarity, CosineRelevanceMap, fit_cosine_map

@pytest.mark.parametrize('a,b,expected',[([1,0],[1,0],1),([1,0],[0,1],0),([1,0],[-1,0],-1),([1e308,0],[1e308,0],1)])
def test_cosine(a,b,expected):assert cosine_similarity(a,b)==pytest.approx(expected)

@pytest.mark.parametrize('a,b',[([],[]),([0,0],[1,0]),([1],[1,2]),([float('nan')],[1]),([True],[1]),([float('inf')],[1])])
def test_invalid_vectors(a,b):
 with pytest.raises(ValueError):cosine_similarity(a,b)

def test_map_monotone_bounded_and_fit_uses_explicit_labels():
 m=fit_cosine_map([(-.5,0),(.1,0),(.8,1),(.9,1)])
 assert 0<m.score(-1)<m.score(0)<m.score(1)<1
 assert m.score(.9)>m.score(.1)
 assert 0<CosineRelevanceMap(1000,1000).score(1)<1
 assert 0<CosineRelevanceMap(1000,-1000).score(-1)<1

@pytest.mark.parametrize('pairs',[[[float('nan'),0],[.9,1]],[[0,True],[1,0]],[[0,0],[1,0]],[],[[2,0],[.9,1]]])
def test_invalid_fit(pairs):
 with pytest.raises(ValueError):fit_cosine_map(pairs)


def test_nomic_prefix_is_explicit_and_does_not_rewrite_original():
 from loci_engine.semantic_relevance import nomic_task_input
 text='Original record.'
 assert nomic_task_input(text,task='search_query')=='search_query: Original record.'
 assert nomic_task_input(text,task='search_document')=='search_document: Original record.'
 assert text=='Original record.'
 with pytest.raises(ValueError):nomic_task_input(text,task='guess')
