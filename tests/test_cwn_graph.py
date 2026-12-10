import logging
import sqlite3

import pytest

from CwnGraph.cwn_graph import CWN_Graph


@pytest.fixture
def lemma_db():
    """A CWN_Graph whose cursor reads only a cwn_lemma table.

    CWN_Graph.__init__ imports a whole CWN database, so the fixture sets
    the attributes that the methods under test use.
    """
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE cwn_lemma "
                 "(lemma_id TEXT, lemma_type TEXT, lemma_sno INTEGER)")
    conn.executemany("INSERT INTO cwn_lemma VALUES (?, ?, ?)", [
        ("100001", "電腦", 1),
        ("100002", "電腦", 2),
        ("100003", 'say "hi"', 1),
        ("100004", "it's", 1),
    ])
    graph = CWN_Graph.__new__(CWN_Graph)
    graph.logger = logging.getLogger("test")
    graph.cur = conn.cursor()
    graph.V = {}
    graph.E = {}
    graph.glyph = {}
    yield graph
    conn.close()


def test_resolve_lemma_uses_parameters(lemma_db):
    # quotes in the lemma used to break the query built with an f-string
    assert lemma_db.resolve_lemma('say "hi"', None) == "100003"
    assert lemma_db.resolve_lemma("it's", 1) == "100004"
    assert lemma_db.resolve_lemma('"; DROP TABLE cwn_lemma; --', None) is None
    assert lemma_db.resolve_lemma("電腦", "2") == "100002"
    assert lemma_db.resolve_lemma("電腦", 1) == "100001"
    assert lemma_db.resolve_lemma("電腦", None) == "100001"
    assert lemma_db.resolve_lemma("電腦", "3") is None


def test_resolve_refid_reads_a_final_digit_as_sense_number(lemma_db):
    assert lemma_db.resolve_refid(None, "0200", "電腦2") == "10000202"
    assert lemma_db.resolve_refid(None, "0102", "電腦1") == "1000010102"
    assert lemma_db.resolve_refid(None, "0100", '說"hi"1') == ""
    assert lemma_db.resolve_refid(None, "0100", 'say "hi"1') == "10000301"
    assert lemma_db.resolve_refid("100001", None, "電腦") == "100001"
