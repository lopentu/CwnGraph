from __future__ import annotations

import pdb
import re
from itertools import chain, groupby
from typing import (
    Any, Callable, Collection, Dict, Hashable, Iterable, Iterator, List,
    Optional, Set, Tuple, TypeVar, Union)
from .cwn_types import *
from .cwn_types.cwn_types import EdgeData, EdgeDict, EdgeId, MetaDict, NodeData, NodeDict

_K = TypeVar("_K")
_H = TypeVar("_H", bound=Hashable)

# The lemma index maps a lemma string, with one trailing newline removed, to
# the IDs of the lemma nodes having that string; the glyph index maps a glyph
# to the ID of the first glyph node having it.
_LemmaIndex = Dict[str, List[str]]
_GlyphIndex = Dict[Any, str]


# characters that are special in a regular expression without the VERBOSE flag
_REGEX_SPECIAL_CHARS = frozenset("\\.^$*+?{}[]|()\n")


def _lemma_index_key(lemma: str) -> str:
    """The lemma index key: ``lemma`` with one trailing newline removed."""
    if lemma.endswith("\n"):
        return lemma[:-1]
    return lemma


def _anchored_literal(pattern: object) -> Optional[str]:
    """Return ``X`` if ``pattern`` is ``^X$`` with no special characters in
    ``X``, and None otherwise."""
    if not isinstance(pattern, str) or len(pattern) < 2:
        return None
    if not (pattern.startswith("^") and pattern.endswith("$")):
        return None
    literal = pattern[1:-1]
    if any(ch in _REGEX_SPECIAL_CHARS for ch in literal):
        return None
    return literal


class CwnGraphUtils(GraphStructure):
    """cwn data as graph (vertices and edges)
    """

    # (V, len(V), (lemma_index, glyph_index)), set by _node_lookup_index
    _lookup_index: Optional[Tuple[NodeDict, int, Tuple[_LemmaIndex, _GlyphIndex]]]

    def __init__(self, V: NodeDict, E: EdgeDict,
                 meta: Optional[MetaDict] = None) -> None:
        super(CwnGraphUtils, self).__init__()
        self.V = V
        self.E = E
        self.meta: MetaDict = meta if meta is not None else {}
        self.edge_src_index: Dict[str, List[EdgeId]] = \
            self.build_index(E.keys(), lambda x: x[0])
        self.edge_tgt_index: Dict[str, List[EdgeId]] = \
            self.build_index(E.keys(), lambda x: x[1])

    def build_index(self, data: Iterable[_K],
                    keyfunc: Callable[[_K], _H]) -> Dict[_H, List[_K]]:
        idx: Dict[_H, List[_K]] = {}
        for k in data:
            idx_key = keyfunc(k)
            idx.setdefault(idx_key, []).append(k)
        return idx

    def _node_lookup_index(self) -> Tuple[_LemmaIndex, _GlyphIndex]:
        """Return the lazily built indexes used by the exact lookups.

        The indexes are built on first use and rebuilt when ``self.V`` is
        replaced or its number of nodes changes. After editing the data of
        existing nodes in place, call :meth:`clear_lookup_index`.

        Returns
        -------
        tuple
            ``(lemma_index, glyph_index)``. ``lemma_index`` maps a lemma
            string, with one trailing newline removed, to the IDs of the
            lemma nodes having that string, in the node order of ``V``.
            ``glyph_index`` maps a glyph string to the ID of the first glyph
            node having that string.
        """
        cached: Optional[Tuple[NodeDict, int, Tuple[_LemmaIndex, _GlyphIndex]]] = \
            getattr(self, "_lookup_index", None)
        if (cached is not None and cached[0] is self.V
                and cached[1] == len(self.V)):
            return cached[2]

        lemma_index: _LemmaIndex = {}
        glyph_index: _GlyphIndex = {}
        for v, vdata in self.V.items():
            node_type = vdata.get("node_type")
            if node_type == "lemma":
                lemma = vdata.get("lemma")
                if isinstance(lemma, str):
                    key = _lemma_index_key(lemma)
                    lemma_index.setdefault(key, []).append(v)
            elif node_type == "glyph":
                glyph = vdata.get("glyph")
                try:
                    glyph_index.setdefault(glyph, v)
                except TypeError:
                    # unhashable glyph data cannot be found by find_glyph
                    pass
        index = (lemma_index, glyph_index)
        self._lookup_index = (self.V, len(self.V), index)
        return index

    def clear_lookup_index(self) -> None:
        """Discard the indexes used by :meth:`find_lemma`,
        :meth:`find_all_senses` and :meth:`find_glyph`.

        Call this after changing the data of existing nodes in ``V`` in
        place; the indexes are rebuilt on the next lookup.
        """
        self._lookup_index = None

    def find_glyph(self, instr: str) -> Optional[str]:
        """Find the glyph node whose glyph is exactly ``instr``.

        Parameters
        ----------
        instr : str
            The glyph to look up.

        Returns
        -------
        str or None
            The ID of the first matching glyph node, or None.
        """
        _, glyph_index = self._node_lookup_index()
        try:
            return glyph_index.get(instr)
        except TypeError:
            return None

    def find_lemma(self, instr_regex: Union[str, re.Pattern[str]]) -> List[CwnLemma]:
        """Find lemmas matching search pattern.

        Parameters
        ----------
        instr_regex : str or re.Pattern
            RegEx pattern to search for. Lemmas are matched with
            ``re.search``, so the pattern matches anywhere in the lemma
            unless it is anchored, e.g. ``"^電腦$"``.

        Returns
        -------
        list
            A list of :class:`CwnLemma <CwnGraph.cwn_types.CwnLemma>`.
        """
        literal = _anchored_literal(instr_regex)
        if literal is not None:
            # ``^literal$`` matches the lemma ``literal`` and, since ``$``
            # also matches before a final newline, ``literal + "\n"``;
            # both are stored under the same index key.
            lemma_index, _ = self._node_lookup_index()
            return [CwnLemma(v, self) for v in lemma_index.get(literal, [])]

        ret = []
        pat = re.compile(instr_regex)
        for v, vdata in self.V.items():
            if vdata["node_type"] == "lemma":
                if pat.search(vdata["lemma"]) is not None:
                   ret.append(CwnLemma(v, self))
        return ret

    def find_all_senses(self, lemma: str) -> List[CwnSense]:
        """Find all senses of the lemmas spelled exactly ``lemma``.

        Unlike :meth:`find_lemma`, ``lemma`` is a word, not a pattern:
        characters such as ``.``, ``(`` or ``*`` are matched literally.

        Parameters
        ----------
        lemma : str
            The word to look up.

        Returns
        -------
        list
            A list of :class:`CwnSense <CwnGraph.cwn_types.CwnSense>`,
            grouped by lemma in the node order of ``V``.
        """
        if not isinstance(lemma, str):
            lemma = str(lemma)
        lemma_index, _ = self._node_lookup_index()
        lemma_ids = lemma_index.get(_lemma_index_key(lemma), [])
        sense_lists = (CwnLemma(v, self).senses for v in lemma_ids
                       if self.V.get(v, {}).get("lemma") == lemma)
        sense_iter = chain.from_iterable(sense_lists)
        return list(sense_iter)

    def find_senses(self, lemma: Union[str, re.Pattern[str]] = "",
                    pos: Union[str, re.Pattern[str]] = "", definition: str = "",
                    examples: str = "") -> List[CwnSense]:
        """Find senses with lemmas, definitions, or examples matching
        search patterns.

        Parameters
        ----------
        lemma : str or re.Pattern, optional
            RegEx pattern for searching the lemma of a sense, by default ""
        definition : str, optional
            RegEx pattern for searching the definition of a sense, by default ""
        examples : str, optional
            RegEx pattern for searching the examples of a sense, by default ""

        Returns
        -------
        list
            A list of :class:`CwnSense <CwnGraph.cwn_types.CwnSense>` matching
        """

        lemma_re = re.compile(lemma)
        pos_re = re.compile(pos)
        def_re = re.compile(re.escape(definition))
        ex_re = re.compile(re.escape(examples))

        sense_list = []
        for node_id, node_x in self.V.items():
            if not node_x["node_type"] == "sense":
                continue
            sense_x = CwnSense(node_id, self)
            is_matched = True
            if lemma:
                lemma_matched = any(lemma_re.search(lemma_x.lemma)
                    for lemma_x in sense_x.lemmas)
                is_matched &= lemma_matched

            if pos and is_matched:
                pos_matched = pos_re.search(sense_x.pos)
                is_matched &= pos_matched is not None

            if definition and is_matched:
                def_matched = def_re.search(sense_x.definition)
                is_matched &= def_matched is not None

            if examples and is_matched:
                ex_san_re = re.compile(r"[\<\>]")
                example_matched = any([ex_re.search(ex_san_re.sub("", ex_x))
                    for ex_x in sense_x.examples])
                is_matched &= example_matched

            if is_matched:
                sense_list.append(sense_x)
        return sense_list

    def senses(self) -> Iterator[CwnSense]:
        sense_iter = filter(lambda x: x[1].get("node_type", "") == "sense",
                        self.V.items())
        for sense_id, sense_data in sense_iter:
            try:
                yield CwnSense(sense_id, self)
            except Exception as ex:
                print(ex)

    def find_edges(self, node_id: str, is_directed: bool = True) -> List[CwnRelation]:
        ret = []

        for e in self.edge_src_index.get(node_id, []):
            ret.append(CwnRelation(e, self))
        if not is_directed:
            for e in self.edge_tgt_index.get(node_id, []):
                ret.append(CwnRelation(e, self, reversed=True))

        return ret

    def subgraph(self, node_ids: Collection[str], meta: Optional[MetaDict] = None,
                 include_lemma: bool = True, include_synset: bool = True
                 ) -> Tuple[NodeDict, EdgeDict, MetaDict]:
        meta = meta if meta is not None else {}
        sV = {nid: self.V[nid] for nid in node_ids}
        sE = {eid: self.E[eid] for eid in self.E
              if eid[0] in node_ids and
                 eid[1] in node_ids}
        
        ## make sure all sense node also has its lemma node
        to_add_nodes: NodeDict = {}
        for nid, ndata in sV.items():
            if ndata["node_type"] != "sense":
                continue
            edges = self.find_edges(nid, is_directed=False)
            
            for edge_x in edges:                
                if include_lemma and edge_x.relation_type=="has_sense":
                    lemma_id = edge_x.src_id
                    to_add_nodes[lemma_id] = self.V[lemma_id]
                    sE[(lemma_id, nid)] = self.E[(lemma_id, nid)]

                if include_synset and edge_x.relation_type=="is_synset":
                    synset_id = edge_x.tgt_id
                    to_add_nodes[synset_id] = self.V[synset_id]
                    sE[(nid, synset_id)] = self.E[(nid, synset_id)]                                             
            
        sV.update(to_add_nodes)

        return (sV, sE, {"label": "subgraph", **meta})

    def connected(self, node_id: str, is_directed: bool=False,
            max_conn: int=1000, max_depth: int=-1, lemma_guard: bool=True, 
            include_upper_relations: bool=True,
            include_lower_relations: bool=True,
            include_synonym: bool=True,
            include_facets: bool=False) -> Set[str]:
        '''
        connected(self, node_id, is_directed=False,
            max_conn=1000, max_depth=-1, lemma_guard=True)
        
        Parameters
        -----------

        lemma_guard: bool
            the (undirected) exploration of new nodes are stopped when seeing a lemma node
        upper_relations_only: bool
            only explore those relations that has `is_upper_relation` is True. Setting this
            arg to True implies is_directed is True.
        '''

        ret = set([node_id])
        visited: Set[str] = set()
        buf = [(node_id, 0)]
        is_directed = is_directed or include_upper_relations or include_lower_relations

        while buf:
            node_x, depth = buf.pop()
            if node_x in visited:
                continue

            conn_edges = self.find_edges(node_x, is_directed)
            for conn_edge_x in conn_edges:
                if conn_edge_x.reversed:
                    conn_node_x = conn_edge_x.src_id
                else:
                    conn_node_x = conn_edge_x.tgt_id
                
                conn_node_type = self.V.get(conn_node_x, {}).get("node_type")
                if conn_node_type=="facet" and not include_facets:
                    continue                    

                rel_type = CwnRelationType[conn_edge_x.relation_type]
                include_relation = rel_type.is_upper_relation() and \
                                    include_upper_relations                                    
                include_relation |= rel_type.is_lower_relation() and \
                                    include_lower_relations
                include_relation |= rel_type.is_synonym_relation() and \
                                    include_synonym
                                
                if include_relation:
                    ret.add(conn_node_x)
                else:
                    # if this relation is not included, 
                    # it will not be further explored
                    continue
                
                # explore the connected edges
                ntype = self.V.get(conn_node_x, {}).get("node_type", "")
                within_depth_limit = max_depth > 0 and depth < max_depth
                is_lemma_guarded = lemma_guard and ntype=="lemma"


                if (within_depth_limit and
                    not is_lemma_guarded):
                    buf.append((conn_node_x, depth+1))
            visited.add(node_x)
            if max_conn and len(ret) > max_conn:
                break
        return ret

    def find_shortest_path(self, src_id: str, tgt_id: str,
                           is_directed: bool = True) -> List[str]:
        buf = [(src_id, 0)]
        backtrace: Dict[str, Tuple[str, int]] = {}
        visited: Set[str] = set()
        is_found = False

        while buf:
            nid, depth = buf.pop(0)
            if nid in visited:
                continue
            
            conn_edges = self.find_edges(nid, is_directed)

            for conn_edge_x in conn_edges:
                if conn_edge_x.reversed:
                    conn_node_x = conn_edge_x.src_id
                else:
                    conn_node_x = conn_edge_x.tgt_id

                prev_depth = backtrace.get(conn_node_x, (None, 999))[1]
                if depth < prev_depth:
                    backtrace[conn_node_x] = (nid, depth)

                if conn_node_x == tgt_id:
                    is_found = True
                    break   
                buf.append((conn_node_x, depth+1))

            visited.add(nid)            
                            
        ## backtracking
        trace = []
        if is_found:
            nid = tgt_id
            trace.append(tgt_id)
            while True:
                if nid==src_id:
                    break
                nid = backtrace[nid][0]
                trace.append(nid)                
            trace = trace[::-1]
        return trace

    def has_id(self, node_id: Union[str, EdgeId]) -> bool:
        return node_id in self.V or node_id in self.E

    def get_node_data(self, node_id: str) -> NodeData:
        return self.V.get(node_id, {})

    def get_edge_data(self, edge_id: EdgeId) -> EdgeData:
        return self.E.get(edge_id, {})

    def from_sense_id(self, sense_id: str) -> CwnSense:
        return CwnSense(sense_id, self)

    def get_all_lemmas(self) -> Dict[str, List[CwnLemma]]:
        lemmas = [CwnLemma(nid, self) for nid, ndata in self.V.items()
                    if ndata["node_type"] == "lemma"]
        lemmas = sorted(lemmas, key=lambda x: (x.lemma, x.lemma_sno or 0))
        lemma_group_iter = groupby(lemmas, key=lambda x: x.lemma)
        lemma_groups = {grp_key: list(grp_iter)
            for grp_key, grp_iter in lemma_group_iter if grp_key}
        return lemma_groups

    def get_all_senses(self) -> List[CwnSense]:
        senses = [CwnSense(nid, self) for nid, ndata in self.V.items()
                    if ndata["node_type"] == "sense"]
        return senses

    def get_all_synsets(self) -> List[CwnSynset]:
        synsets = [CwnSynset(nid, self) for nid, ndata in self.V.items()
                    if ndata["node_type"] == "synset"]
        return synsets

