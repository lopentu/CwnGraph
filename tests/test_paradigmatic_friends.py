import pytest

from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnSense


@pytest.fixture
def cgu():
    """Senses A and C share the hypernym T; A, B and D are synonyms."""
    V = {nid: {"node_type": "sense", "pos": "Na", "def": nid}
         for nid in ("A", "B", "C", "D", "T")}
    E = {
        ("A", "T"): {"edge_type": "hypernym"},
        ("T", "A"): {"edge_type": "hyponym"},
        ("C", "T"): {"edge_type": "hypernym"},
        ("T", "C"): {"edge_type": "hyponym"},
        ("A", "B"): {"edge_type": "synonym"},
        ("B", "A"): {"edge_type": "synonym"},
        ("B", "D"): {"edge_type": "synonym"},
        ("D", "B"): {"edge_type": "synonym"},
    }
    return CwnGraphUtils(V, E)


@pytest.mark.parametrize("relations, expected", [
    (["hypernym"], ["C"]),
    (["synonym"], ["D"]),
])
def test_paradigmatic_friends_excludes_self(cgu, relations, expected):
    sense = CwnSense("A", cgu)
    friends = sense.paradigmatic_friends(relations)
    assert [x.id for x in friends] == expected

    debug_friends = sense.paradigmatic_friends(relations, debug=True)
    # previously the debug result also held the tuples leading back to A
    assert [x[-1].id for x in debug_friends] == expected
    assert all(x[-1] != sense for x in debug_friends)
