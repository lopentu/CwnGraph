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


@pytest.fixture
def sense_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE cwn_sense (sense_id TEXT, lemma_id TEXT,
                                sense_def TEXT, domain_id TEXT);
        CREATE TABLE cwn_facet (facet_id TEXT, sense_id TEXT,
                                facet_def TEXT, domain_id TEXT);
        CREATE TABLE cwn_pos (cwn_id TEXT, pos TEXT);
        CREATE TABLE cwn_example (cwn_id TEXT, example_cont TEXT);
        INSERT INTO cwn_sense VALUES ('10000101', '100001', 'with', NULL),
                                     ('10000102', '100001', 'without', NULL);
        INSERT INTO cwn_facet VALUES ('1000010101', '10000101', 'with', NULL),
                                     ('1000010102', '10000101', 'without', NULL);
        INSERT INTO cwn_pos VALUES ('10000101', 'Na'), ('1000010101', 'Na');
        INSERT INTO cwn_example VALUES ('10000101', ' ex '),
                                       ('1000010101', 'facet ex');
    """)
    graph = CWN_Graph.__new__(CWN_Graph)
    graph.logger = logging.getLogger("test")
    graph.cur = conn.cursor()
    graph.V = {}
    graph.E = {}
    graph.glyph = {}
    yield graph
    conn.close()


def test_import_writes_an_empty_list_for_no_examples(sense_db):
    sense_db.import_node_cwn_sense()
    sense_db.import_node_cwn_facet()
    V = sense_db.V
    assert V["10000101"]["examples"] == ["ex"]
    assert V["1000010101"]["examples"] == ["facet ex"]
    # these used to be "" instead of []
    assert V["10000102"]["examples"] == []
    assert V["1000010102"]["examples"] == []
