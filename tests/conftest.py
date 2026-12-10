import pytest


def make_graph_data():
    """A small CWN-like graph: glyph, lemma and sense nodes, has_sense edges.

    Lemma nodes are deliberately not in ID order, and the two lemma nodes of
    電腦 are separated by another lemma, so that tests can check that
    lookups return results in the node order of ``V``.
    """
    lemmas = [
        ("100002", "電腦", 2),
        ("100010", "電腦化", 1),
        ("100001", "電腦", 1),
        ("100020", "1.5", 1),
        ("100021", "1x5", 1),
        ("100030", "(", 1),
        ("100031", "*", 1),
        ("100032", "+", 1),
        ("100040", "同行 (ㄒㄧㄥˊ)", 1),
        ("100041", "同行 ㄒㄧㄥˊ", 1),
        ("100050", "9.20%", 1),
        ("100060", "", 1),
    ]
    V = {}
    E = {}
    V["g1"] = {"node_type": "glyph", "glyph": "電腦"}
    V["g2"] = {"node_type": "glyph", "glyph": "電腦"}
    V["g3"] = {"node_type": "glyph", "glyph": "1.5"}
    for lemma_id, lemma, sno in lemmas:
        V[lemma_id] = {"node_type": "lemma", "lemma": lemma,
                       "lemma_sno": sno, "zhuyin": ""}
        for k in (1, 2):
            sense_id = "%s%02d" % (lemma_id, k)
            V[sense_id] = {"node_type": "sense", "pos": "Na",
                           "def": "%s sense %d" % (lemma, k),
                           "examples": []}
            E[(lemma_id, sense_id)] = {"edge_type": "has_sense"}
    return V, E


@pytest.fixture
def graph_data():
    return make_graph_data()
