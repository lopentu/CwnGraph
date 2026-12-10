from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnLemma


def test_lemma_synsets_do_not_replace_senses():
    V = {
        "100001": {"node_type": "lemma", "lemma": "電腦", "lemma_sno": 1},
        "10000101": {"node_type": "sense", "pos": "Na", "def": "sense"},
        "syn_000001": {"node_type": "synset", "gloss": "gloss"},
    }
    E = {
        ("100001", "10000101"): {"edge_type": "has_sense"},
        ("100001", "syn_000001"): {"edge_type": "has_synset"},
    }
    lemma = CwnLemma("100001", CwnGraphUtils(V, E))
    # synsets used to store its result in the senses cache and return None
    assert [x.id for x in lemma.synsets] == ["syn_000001"]
    assert [x.id for x in lemma.senses] == ["10000101"]
    assert [x.id for x in lemma.synsets] == ["syn_000001"]
