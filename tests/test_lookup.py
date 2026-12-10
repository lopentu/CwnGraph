import re
from itertools import chain

import pytest

from CwnGraph import CwnImage
from CwnGraph.cwn_graph_utils import CwnGraphUtils
from CwnGraph.cwn_types import CwnLemma

REGEX_SPECIAL = set("\\.^$*+?{}[]|()\n")


def regex_find_lemma(cgu, pattern):
    """The original, scanning implementation of find_lemma."""
    pat = re.compile(pattern)
    return [v for v, d in cgu.V.items()
            if d["node_type"] == "lemma" and pat.search(d["lemma"])]


def regex_find_all_senses(cgu, word):
    """The original implementation of find_all_senses."""
    lemma_ids = regex_find_lemma(cgu, "^%s$" % word)
    return [s.id for s in chain.from_iterable(
        CwnLemma(v, cgu).senses for v in lemma_ids)]


def sense_ids(senses):
    return [s.id for s in senses]


@pytest.fixture
def cwn(graph_data):
    V, E = graph_data
    return CwnImage(V, E, {})


def test_find_all_senses_matches_word_literally(cwn):
    assert sense_ids(cwn.find_all_senses("1.5")) == ["10002001", "10002002"]
    assert sense_ids(cwn.find_all_senses("1x5")) == ["10002101", "10002102"]
    assert sense_ids(cwn.find_all_senses("9.20%")) == ["10005001", "10005002"]
    assert sense_ids(cwn.find_all_senses("同行 (ㄒㄧㄥˊ)")) == [
        "10004001", "10004002"]


@pytest.mark.parametrize("word", ["(", "*", "+"])
def test_find_all_senses_accepts_regex_characters(cwn, word):
    # these raised re.error before
    assert len(cwn.find_all_senses(word)) == 2


@pytest.mark.parametrize("word", [")", "[", "a|b", "電.", "^電腦$", "電腦\n"])
def test_find_all_senses_unknown_words(cwn, word):
    assert cwn.find_all_senses(word) == []


def test_find_all_senses_node_order(cwn):
    # lemma node 100002 (電腦_2) precedes 100001 (電腦_1) in V
    assert sense_ids(cwn.find_all_senses("電腦")) == [
        "10000201", "10000202", "10000101", "10000102"]


def test_find_all_senses_same_as_regex_for_plain_words(cwn):
    words = {d["lemma"] for d in cwn.V.values() if d["node_type"] == "lemma"}
    words |= {"電", "腦", "電腦化化", "同行", "x"}
    plain = [w for w in words if not REGEX_SPECIAL & set(w)]
    assert len(plain) > 5
    for word in plain:
        assert sense_ids(cwn.find_all_senses(word)) == \
            regex_find_all_senses(cwn, word), word


def test_find_all_senses_ignores_lemmas_with_trailing_newline(graph_data):
    V, E = graph_data
    V["100003"] = {"node_type": "lemma", "lemma": "電腦\n", "lemma_sno": 3}
    V["10000301"] = {"node_type": "sense", "pos": "Na", "def": "x"}
    E[("100003", "10000301")] = {"edge_type": "has_sense"}
    cwn = CwnImage(V, E, {})
    assert "10000301" not in sense_ids(cwn.find_all_senses("電腦"))
    assert sense_ids(cwn.find_all_senses("電腦\n")) == ["10000301"]
    # find_lemma keeps regex semantics: "$" also matches before a final "\n"
    assert [x.id for x in cwn.find_lemma("^電腦$")] == \
        regex_find_lemma(cwn, "^電腦$") == ["100002", "100001", "100003"]


def test_find_lemma_is_still_a_regex_search(cwn):
    assert [x.id for x in cwn.find_lemma("電腦")] == ["100002", "100010", "100001"]
    assert [x.id for x in cwn.find_lemma("^1.5$")] == ["100020", "100021"]
    assert [x.id for x in cwn.find_lemma(r"^1\.5$")] == ["100020"]
    with pytest.raises(re.error):
        cwn.find_lemma("(")


@pytest.mark.parametrize("pattern", [
    "^電腦$", "^電腦化$", "^1x5$", "^$", "^不存在$", "^同行 ㄒㄧㄥˊ$",
    "電腦", "^電腦", "電腦$", "^1.5$", "^(電腦)$", "^電腦|1x5$", r"^\($",
])
def test_find_lemma_same_as_regex_scan(cwn, pattern):
    assert [x.id for x in cwn.find_lemma(pattern)] == \
        regex_find_lemma(cwn, pattern)


def test_find_glyph(cwn):
    assert cwn.find_glyph("電腦") == "g1"
    assert cwn.find_glyph("1.5") == "g3"
    assert cwn.find_glyph("1x5") is None
    assert cwn.find_glyph(["unhashable"]) is None


def test_lookup_index_follows_added_and_replaced_nodes(cwn):
    assert cwn.find_all_senses("新詞") == []
    assert cwn.find_glyph("新") is None
    cwn.V["200001"] = {"node_type": "lemma", "lemma": "新詞", "lemma_sno": 1}
    cwn.V["20000101"] = {"node_type": "sense", "pos": "Na", "def": "x"}
    cwn.V["g9"] = {"node_type": "glyph", "glyph": "新"}
    cwn.E[("200001", "20000101")] = {"edge_type": "has_sense"}
    cwn.edge_src_index.setdefault("200001", []).append(("200001", "20000101"))
    assert sense_ids(cwn.find_all_senses("新詞")) == ["20000101"]
    assert cwn.find_glyph("新") == "g9"

    cwn.V = {"300001": {"node_type": "lemma", "lemma": "電腦"}}
    assert [x.id for x in cwn.find_lemma("^電腦$")] == ["300001"]


def test_clear_lookup_index_after_in_place_edit(cwn):
    assert [x.id for x in cwn.find_lemma("^1x5$")] == ["100021"]
    cwn.V["100021"]["lemma"] = "1y5"
    cwn.clear_lookup_index()
    assert cwn.find_lemma("^1x5$") == []
    assert [x.id for x in cwn.find_lemma("^1y5$")] == ["100021"]


def test_index_is_built_lazily(graph_data):
    V, E = graph_data
    cgu = CwnGraphUtils(V, E)
    assert getattr(cgu, "_lookup_index", None) is None
    cgu.find_all_senses("電腦")
    assert cgu._lookup_index is not None


def test_lookups_accept_compiled_patterns(cwn):
    assert [x.id for x in cwn.find_lemma(re.compile("^電腦$"))] == \
        ["100002", "100001"]
    assert sense_ids(cwn.find_senses(lemma=re.compile("^1x5$"),
                                     pos=re.compile("^Na$"))) == \
        ["10002101", "10002102"]
