from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnGlyph, CwnLemma, CwnSense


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


def test_all_relations_does_not_modify_relations():
    V = {
        "10000101": {"node_type": "sense", "pos": "Na", "def": "sense"},
        "1000010101": {"node_type": "facet", "pos": "Na", "def": "facet"},
        "10000201": {"node_type": "sense", "pos": "Na", "def": "other"},
    }
    E = {
        ("10000101", "1000010101"): {"edge_type": "has_facet"},
        ("1000010101", "10000201"): {"edge_type": "synonym"},
    }
    sense = CwnSense("10000101", CwnGraphUtils(V, E))
    relations = list(sense.relations)
    all_relations = sense.all_relations()
    assert all_relations == relations + sense.facets[0].relations
    # all_relations used to append the facet relations to the cached
    # relations, which then grew on every call
    assert sense.relations == relations
    assert sense.all_relations() == all_relations


def test_glyph_repr_and_data():
    cgu = CwnGraphUtils({"g1": {"node_type": "glyph", "glyph": "電"}}, {})
    glyph = CwnGlyph("g1", cgu)
    # repr and data() used to raise KeyError
    assert repr(glyph) == "<CwnGlyph: 電>"
    assert glyph.data() == {"node_type": "glyph", "glyph": "電"}
    assert glyph.id == "g1"
