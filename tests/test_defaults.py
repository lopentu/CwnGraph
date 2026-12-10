from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnSense, CwnSynset


def test_meta_default_not_shared():
    a = CwnGraphUtils({}, {})
    b = CwnGraphUtils({}, {})
    a.meta["label"] = "a"
    assert b.meta == {}
    assert CwnGraphUtils({}, {}).meta == {}


def test_meta_passed_through():
    meta = {"label": "x"}
    assert CwnGraphUtils({}, {}, meta).meta is meta


def test_subgraph_meta_default(graph_data):
    V, E = graph_data
    cgu = CwnGraphUtils(V, E)
    sV, sE, meta = cgu.subgraph(["10000101"])
    meta["extra"] = 1
    assert cgu.subgraph(["10000101"])[2] == {"label": "subgraph"}
    assert "100001" in sV
    assert cgu.subgraph(["10000101"], meta={"a": 1})[2] == \
        {"label": "subgraph", "a": 1}


def test_create_examples_default_not_shared():
    cgu = CwnGraphUtils({}, {})
    s1 = CwnSense.create(cgu, "00000001", "Na", "def")
    s1.examples.append("x")
    s2 = CwnSense.create(cgu, "00000002", "Na", "def")
    assert s2.examples == []

    y1 = CwnSynset.create(cgu, "syn_1", "N", "gloss")
    y1.examples.append("x")
    y2 = CwnSynset.create(cgu, "syn_2", "N", "gloss")
    assert y2.examples == []
