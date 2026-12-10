from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnFacet, CwnGlyph, CwnLemma, CwnSense, PwnSynset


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


def test_facet_without_sense_has_no_lemmas():
    cgu = CwnGraphUtils(
        {"1000010101": {"node_type": "facet", "pos": "Na", "def": "facet"}}, {})
    facet = CwnFacet("1000010101", cgu)
    assert facet.sense is None
    # lemmas and head_word used to raise AttributeError
    assert facet.lemmas == []
    assert facet.head_word == ""
    assert repr(facet) == "<CwnFacet[1000010101](----): facet>"


def test_facet_lemmas_are_the_lemmas_of_its_sense():
    V = {
        "100001": {"node_type": "lemma", "lemma": "電腦", "lemma_sno": 1},
        "10000101": {"node_type": "sense", "pos": "Na", "def": "sense"},
        "1000010101": {"node_type": "facet", "pos": "Na", "def": "facet"},
    }
    E = {
        ("100001", "10000101"): {"edge_type": "has_sense"},
        ("10000101", "1000010101"): {"edge_type": "has_facet"},
    }
    facet = CwnFacet("1000010101", CwnGraphUtils(V, E))
    assert [x.id for x in facet.lemmas] == ["100001"]
    assert facet.head_word == "電腦"
    assert repr(facet) == "<CwnFacet[1000010101](電腦): facet>"


def test_pwn_synset_neighbours_of_other_types_are_skipped():
    V = {
        "pwn_00001": {"node_type": "pwn_synset", "synset_sno": "1",
                      "synset_word1": "computer"},
        "100001": {"node_type": "lemma", "lemma": "電腦", "lemma_sno": 1},
        "10000101": {"node_type": "sense", "pos": "Na", "def": "sense"},
        "1000010101": {"node_type": "facet", "pos": "Na", "def": "facet"},
        "syn_000001": {"node_type": "synset", "gloss": "gloss"},
        "pwn_00002": {"node_type": "pwn_synset", "synset_sno": "2"},
    }
    E = {
        ("100001", "pwn_00001"): {"edge_type": "generic"},
        ("10000101", "pwn_00001"): {"edge_type": "generic"},
        ("1000010101", "pwn_00001"): {"edge_type": "hypernym"},
        ("syn_000001", "pwn_00001"): {"edge_type": "generic"},
        ("pwn_00002", "pwn_00001"): {"edge_type": "generic"},
    }
    pwn = PwnSynset("pwn_00001", CwnGraphUtils(V, E))
    # the lemma and the other PWN synset have no node object (None), which
    # used to raise AttributeError
    assert [x.id for x in pwn.senses] == ["10000101"]
    assert [x.id for x in pwn.facets] == ["1000010101"]
    assert [x.id for x in pwn.cwn_synsets] == ["syn_000001"]


def test_senses_accept_empty_string_examples():
    # published images store "" for senses and facets without examples
    V = {
        "10000101": {"node_type": "sense", "pos": "Na", "def": "sense",
                     "examples": ""},
        "1000010101": {"node_type": "facet", "pos": "Na", "def": "facet",
                       "examples": ""},
    }
    E = {("10000101", "1000010101"): {"edge_type": "has_facet"}}
    sense = CwnSense("10000101", CwnGraphUtils(V, E))
    assert sense.examples == ""
    assert sense.all_examples() == []
