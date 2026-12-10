from __future__ import annotations

from enum import Enum, auto
from .cwn_relation_types import CwnRelationType
from collections import namedtuple
from typing import (
    TYPE_CHECKING, Any, Callable, ClassVar, Dict, Iterable, List, Optional,
    Sequence, Tuple, Union, cast, overload)
from typing import Literal
#pylint: disable=import-error
from nltk.corpus import wordnet as wn

if TYPE_CHECKING:
    import re
    from ..cwn_graph_utils import CwnGraphUtils

# Type aliases for the relation tuples of the node classes. These assignments
# are evaluated at run time, so they use only constructs that Python 3.8
# accepts, and refer to the classes below by name.

#: The direction of an edge as seen from the node whose relations list it:
#: ``"forward"`` if the node is the source of the edge, else ``"reversed"``.
RelationDirection = Literal["forward", "reversed"]
#: The node at the other end of a relation of a sense or a facet. A facet
#: node is a :class:`CwnFacet`, a subclass of :class:`CwnSense`, and any node
#: other than a facet, a synset or a PWN synset is read as a sense.
SenseRelatedNode = Union["CwnSense", "CwnSynset", "PwnSynset"]
#: ``(edge_type, end_node, direction)``, an item of :attr:`CwnSense.relations`.
SenseRelation = Tuple[str, SenseRelatedNode, RelationDirection]
#: The node at the other end of a relation of a synset or a PWN synset, or
#: None if that node is not a sense, a facet or a synset.
SynsetRelatedNode = Optional[Union["CwnSense", "CwnSynset"]]
#: ``(edge_type, end_node, direction)``, an item of :attr:`CwnSynset.relations`
#: and :attr:`PwnSynset.relations`.
SynsetRelation = Tuple[str, SynsetRelatedNode, RelationDirection]
#: ``(related_sense, edge_type, direction, friend)``, an item of
#: ``CwnSense.paradigmatic_friends(..., debug=True)``.
FriendPath = Tuple["CwnSense", str, RelationDirection, SenseRelatedNode]

class CwnNode:
    # The subclasses, which do not call CwnNode.__init__, set both to strings.
    id: str
    node_type: str

    def __init__(self) -> None:
        self.id = None  # type: ignore[assignment]
        self.node_type = None  # type: ignore[assignment]

    def data(self) -> Dict[str, Any]:
        raise NotImplementedError("abstract method: CwnNode.data")

    def __eq__(self, other: object) -> bool:
        raise NotImplementedError()

    def __hash__(self) -> int:
        raise NotImplementedError()

class CwnGlyph(CwnNode):
    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        ndata = cgu.get_node_data(nid)
        self.cgu = cgu
        self.id = nid
        self.node_type = "glyph"
        self.glyph: str = ndata.get("glyph", "")

    def __repr__(self) -> str:
        return "<CwnGlyph: {glyph}>".format(
            **self.__dict__
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnGlyph):
            return self.glyph == other.glyph
        else:
            return False

    def __hash__(self) -> int:
        return hash(self.glyph)

    def data(self) -> Dict[str, Any]:
        data_fields = ["node_type", "glyph"]
        return {
            k: self.__dict__[k] for k in data_fields
        }

class CwnLemma(CwnNode):
    """Class representing a lemma.

    Attributes
    ----------
    senses: list
        a list of senses (:class:`CwnSense <.CwnSense>`) having this
        lemma
    """
    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        ndata = cgu.get_node_data(nid)
        self.cgu = cgu
        self.id = nid
        self.node_type = "lemma"
        self.lemma: str = ndata.get("lemma", "")
        self.lemma_sno: Optional[int] = ndata.get("lemma_sno", 1)
        self.zhuyin: Optional[str] = ndata.get("zhuyin", "")
        self._senses: Optional[List[CwnSense]] = None
        self._synsets: Optional[List[CwnSynset]] = None


    def __repr__(self) -> str:
        return "<CwnLemma: {lemma}_{lemma_sno}>".format(
            **self.__dict__
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnLemma):
            return self.lemma == other.lemma and \
                self.zhuyin == other.zhuyin
        else:
            return False

    def __hash__(self) -> int:
        return hash((self.lemma, self.zhuyin))

    def data(self) -> Dict[str, Any]:
        """Retrieve all data of this lemma.

        Returns
        -------
        dict
            data stored in a dictionary, including the following
            keys: ``node_type``, ``lemma``, ``lemma_sno``, ``zhuyin``,
            ``annot``
        """
        data_fields = ["node_type", "lemma", "lemma_sno", "zhuyin"]
        return {
            k: self.__dict__[k] for k in data_fields
        }

    @classmethod
    def create(cls, cgu: CwnGraphUtils,
            lemma_id: Union[str, int], lemma: str, zhuyin: str,
            lemma_sno: int=1,
            auto_pad_id: bool=True) -> CwnLemma:

        if isinstance(lemma_id, int):
            lemma_id = str(lemma_id)

        if len(lemma_id) < 6 and auto_pad_id:
            lemma_id = lemma_id.zfill(6)
            print("WARNING: lemma_id should have 6 digits. autopad zero as auto_pad_id=True")

        inst = CwnLemma(lemma_id, cgu)
        inst.lemma = lemma
        inst.zhuyin = zhuyin
        inst.lemma_sno = lemma_sno
        return inst

    @staticmethod
    def from_word(word: Union[str, re.Pattern[str]],
                  cgu: CwnGraphUtils) -> List[CwnLemma]:
        """Find lemmas matching search pattern.

        Parameters
        ----------
        word : str
            RegEx pattern to search for.
        cgu : CwnBase
            See :class:`CwnBase <CwnGraph.cwn_base.CwnBase>`.

        Returns
        -------
        list
            A list of :class:`CwnLemma <.CwnLemma>`.
        """
        return cgu.find_lemma(word)

    @property
    def senses(self) -> List[CwnSense]:
        if self._senses is None:
            cgu = self.cgu
            sense_nodes = []
            edges = cgu.find_edges(self.id)
            for edge_x in edges:
                if edge_x.edge_type == "has_sense":
                    sense_nodes.append(CwnSense(edge_x.tgt_id, cgu))
            self._senses = sense_nodes
        return self._senses

    @property
    def synsets(self) -> List[CwnSynset]:
        if self._synsets is None:
            cgu = self.cgu
            synset_nodes = []
            edges = cgu.find_edges(self.id)
            for edge_x in edges:
                if edge_x.edge_type == "has_synset":
                    synset_nodes.append(CwnSynset(edge_x.tgt_id, cgu))
            self._synsets = synset_nodes
        return self._synsets


class CwnSense(CwnNode):
    """Class representing a sense.

    Attributes
    ----------
    lemmas: list
        a list of :class:`CwnLemma <.CwnLemma>` belonging to this sense.
    relations: list
        a list of tuples ``(edge_type, end_node, edge_direction)``
        giving the information of the edges linked to this sense
    semantic_relations: list
        a list of senses or facets (:class:`CwnSense <.CwnSense>` or
        :class:`CwnSynset <.CwnSynset>`) related to this sense
    hypernym: list
        a list of hypernyms (:class:`CwnSense <.CwnSense>`) of this
        sense.
    hyponym: list
        a list of hyponym (:class:`CwnSense <.CwnSense>`) of this
        sense.
    synset: list
        a synset (:class:`CwnSynset <.CwnSynset>`) containing this
        sense.
    synonym: list
        a list of synonyms (:class:`CwnSense <.CwnSense>`) of this
        sense.
    facets: list
        a list of sense facets (:class:`CwnFacet <.CwnFacet>`)
        belonging to this sense.
    """
    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        ndata = cgu.get_node_data(nid)
        self.cgu = cgu
        self.id = nid
        self.pos: str = ndata.get("pos", "")
        self.node_type = "sense"
        self.definition: str = ndata.get("def", "")
        self.src: Optional[str] = ndata.get("src", None)
        # a list of examples, or "" in images that store no examples as ""
        self.examples: Sequence[str] = ndata.get("examples", [])
        self.domain: str = ndata.get("domain", "")
        self.supplementary: str = ndata.get("supplementary", "")
        self._relations: Optional[List[SenseRelation]] = None
        self._lemmas: Optional[List[CwnLemma]] = None

    def __repr__(self) -> str:
        try:
            head_word = self.lemmas[0].lemma
        except (IndexError, AttributeError):
            head_word = "----"
        return "<CwnSense[{id}]({head}，{pos}): {definition}>".format(
            head=head_word, **self.__dict__
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnSense):
            return self.id == other.id and \
                self.definition == other.definition and \
                self.pos == other.pos and \
                self.src == other.src
        else:
            return False

    def __hash__(self) -> int:
        return hash((self.id, self.definition, self.pos, self.src))

    @classmethod
    def create(cls, cgu: CwnGraphUtils,
            sense_id: Union[str, int], pos: str, definition: str,
            examples: Optional[List[str]]=None, domain: str="",
            supplementary: str="",
            auto_pad_id: bool=True) -> CwnSense:

        if isinstance(sense_id, int):
            sense_id = str(sense_id)

        if len(sense_id) < 8 and auto_pad_id:
            sense_id = sense_id.zfill(8)
            print("WARNING: sense_id should have 8 digits. autopad zero as auto_pad_id=True")

        inst = CwnSense(sense_id, cgu)
        inst.pos = pos
        inst.definition = definition
        inst.examples = examples if examples is not None else []
        inst.domain = domain
        inst.supplementary = supplementary
        return inst

    def data(self) -> Dict[str, Any]:
        """Retrieve all data of this sense.

        Returns
        -------
        dict
            data stored in a dictionary, including the following
            keys: ``node_type``, ``pos``, ``examples``, ``domain``,
            ``annot``, ``def``
        """
        data_fields = ["node_type", "pos", "examples",
                       "domain", "supplementary"]
        data_dict= {
            k: self.__dict__[k] for k in data_fields
        }
        data_dict["def"] = self.definition
        return data_dict

    def all_examples(self) -> List[str]:
        """Retrieve all example sentences of this sense,
        including examples inside each sense facet.

        Returns
        -------
        list
            a list of example sentences (``str``)
        """
        examples = [x for x in self.examples if x]


        # has_facet edges lead from a sense to its facets
        for facet_x in cast("List[CwnFacet]", self.facets):
            examples.extend(facet_x.examples)
        return examples

    def all_relations(self) -> List[SenseRelation]:
        """Retrieve all relations in this sense,
        including relations links of sense facets.

        Returns
        -------
        list
            a list of relation tuples (``Tuple[str, CwnSense, str]``)
        """
        # copy the cached list, which extend() would otherwise modify
        relations = list(self.relations)

        # has_facet edges lead from a sense to its facets
        for facet_x in cast("List[CwnFacet]", self.facets):
            relations.extend(facet_x.relations)
        return relations

    @property
    def lemmas(self) -> List[CwnLemma]:
        if self._lemmas is None:
            cgu = self.cgu
            lemma_nodes = []
            edges = cgu.find_edges(self.id, is_directed=False)
            for edge_x in edges:
                if edge_x.edge_type == "has_sense":
                    lemma_nodes.append(CwnLemma(edge_x.src_id, cgu))
            self._lemmas = lemma_nodes
        return self._lemmas

    @property
    def head_word(self) -> str:
        lemmas = self.lemmas
        if lemmas:
            return lemmas[0].lemma
        else:
            return ""

    @property
    def relations(self) -> List[SenseRelation]:
        if self._relations is None:
            cgu = self.cgu
            relation_infos: List[SenseRelation] = []
            edges = cgu.find_edges(self.id, is_directed=False)
            for edge_x in edges:
                if edge_x.edge_type.startswith("has_sense"):
                    continue

                edge_direction: RelationDirection
                if not edge_x.reversed:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.tgt_id
                    edge_direction = "forward"
                else:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.src_id
                    edge_direction = "reversed"

                node_data = cgu.get_node_data(end_node_id)
                ntype = node_data.get("node_type")
                end_node: SenseRelatedNode
                if ntype == "facet":
                    end_node = CwnFacet(end_node_id, cgu)
                elif ntype == "synset":
                    end_node = CwnSynset(end_node_id, cgu)
                elif ntype == "pwn_synset":
                    end_node = PwnSynset(end_node_id, cgu)
                else:
                    end_node = CwnSense(end_node_id, cgu)

                relation_infos.append((edge_type, end_node, edge_direction))

            self._relations = relation_infos
        return self._relations

    @property
    def semantic_relations(self) -> List[SenseRelation]:
        relation_infos = [rel_x
            for rel_x in self.relations
            if rel_x[2] == 'forward']

        sem_relations = []
        for rel_x in relation_infos:
            rel_type = CwnRelationType[rel_x[0]]
            if rel_type.is_semantic_relation():
                sem_relations.append(rel_x)
        return sem_relations


    @overload
    def paradigmatic_friends(self,
            relations: Iterable[str],
            include_reversed: bool = ...,
            debug: Literal[False] = ...) -> List[SenseRelatedNode]: ...

    @overload
    def paradigmatic_friends(self,
            relations: Iterable[str],
            include_reversed: bool,
            debug: Literal[True]) -> List[FriendPath]: ...

    @overload
    def paradigmatic_friends(self,
            relations: Iterable[str],
            include_reversed: bool = ...,
            *,
            debug: Literal[True]) -> List[FriendPath]: ...

    @overload
    def paradigmatic_friends(self,
            relations: Iterable[str],
            include_reversed: bool = ...,
            debug: bool = ...
            ) -> Union[List[SenseRelatedNode], List[FriendPath]]: ...

    def paradigmatic_friends(self,
            relations: Iterable[str],
            include_reversed: bool=False,            
            debug: bool=False
            ) -> Union[List[SenseRelatedNode], List[FriendPath]]:

        relation_types = [CwnRelationType[x]
                          for x in relations]

        friends: List[SenseRelatedNode] = []
        friend_paths: List[FriendPath] = []
        for rel_name, tgt_sense, rel_dir in self.relations:
            rel_type = CwnRelationType[rel_name]

            # skip reversed relations if include_reverse is False
            if not include_reversed and rel_dir=="reversed":
                continue

            if rel_type not in relation_types:
                continue

            if not isinstance(tgt_sense, CwnSense):
                continue
            
            # the reversed direction use itself as inverse
            inv_relation_type: Optional[CwnRelationType]
            if rel_dir == "reversed":
                inv_relation_type = rel_type
            else:
                inv_relation_type = rel_type.inverse(assume_symmetry=True)
                
            # skip if there is no inverse relation
            if not inv_relation_type:
                continue

            inv_relation = inv_relation_type.name
            for pa_rel_type, pa_tgt_sense, pa_rel_dir in tgt_sense.relations:
                if pa_rel_type == inv_relation and \
                   pa_rel_dir == rel_dir:
                   if debug:
                    friend_paths.append((tgt_sense, pa_rel_type, pa_rel_dir, pa_tgt_sense))
                   else:
                    friends.append(pa_tgt_sense)

        if debug:
            # each friend is a tuple whose last element is the friend sense
            friend_path_set = {x for x in set(friend_paths) if x[-1] != self}
            return sorted(list(friend_path_set), key=lambda x: x[-1].id)
        else:
            friend_set = set(friends)
            friend_set.discard(self)
            return sorted(list(friend_set), key=lambda x: x.id)

    @property
    def hypernym(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        hypernym = [x[1] for x in relation_infos if x[0] == "hypernym" and x[2] == "forward"]
        return hypernym

    @property
    def hyponym(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        hypernym = [x[1] for x in relation_infos if x[0] == "hyponym" and x[2] == "forward"]
        return hypernym

    @property
    def holonym(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        holonym = [x[1] for x in relation_infos if x[0] == "holonym" and x[2] == "forward"]
        return holonym

    @property
    def meronym(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        meronym = [x[1] for x in relation_infos if x[0] == "meronym" and x[2] == "forward"]
        return meronym

    @property
    def pwn_synsets(self) -> List[Tuple[str, PwnSynset]]:
        relation_infos = self.relations
        pwn_synsets = [(x[0], x[1]) for x in relation_infos if x[1].node_type=="pwn_synset"]
        # only PwnSynset nodes have the node type pwn_synset
        return cast("List[Tuple[str, PwnSynset]]", pwn_synsets)

    @property
    def synset(self) -> Optional[SenseRelatedNode]:
        relation_infos = self.relations
        synsets = [x[1] for x in relation_infos if x[0] == "is_synset" and x[2] == "forward"]
        synset = None
        if len(synsets) == 1:
            synset = synsets[0]
        elif len(synsets) > 1:
            print("WARNING: more than one synset, returning the first")
            synset = synsets[0]
        return synset

    @property
    def synonym(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        synonyms = [x[1] for x in relation_infos
                    if x[0] == "synonym" and x[2]=="forward"]
        return synonyms

    @property
    def facets(self) -> List[SenseRelatedNode]:
        relation_infos = self.relations
        facets = [x[1] for x in relation_infos if x[0] == "has_facet" and x[2] == "forward"]
        return facets

class CwnFacet(CwnSense):
    """Class representing a sense facet.

    Attributes
    ----------
    sense: CwnSense
        the sense (:class:`CwnSense <.CwnSense>`) of this
        sense facet
    """
    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        super(CwnFacet, self).__init__(nid, cgu)
        self.node_type = "facet"
        self._sense: Optional[CwnSense] = None

    def __repr__(self) -> str:
        try:
            # self.sense is None, raising AttributeError, for a facet without a sense
            head_word = self.sense.lemmas[0].lemma  # type: ignore[union-attr]
        except (IndexError, AttributeError):
            head_word = "----"
        return "<CwnFacet[{id}]({head}): {definition}>".format(
            head=head_word, **self.__dict__
        )

    @property
    def lemmas(self) -> List[CwnLemma]:
        # raises AttributeError if the facet has no sense
        return self.sense.lemmas  # type: ignore[union-attr]

    @property
    def sense(self) -> Optional[CwnSense]:
        if self._sense is None:
            cgu = self.cgu
            edges = cgu.find_edges(self.id, is_directed=False)
            for edge_x in edges:
                if edge_x.edge_type == "has_facet":
                    self._sense = CwnSense(edge_x.src_id, cgu)
                    break
        return self._sense


class CwnSynset(CwnNode):
    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        ndata = cgu.get_node_data(nid)
        self.cgu = cgu
        self.id = nid
        self.node_type = "synset"
        self.pos: str = ndata.get("pos", "")
        self.gloss: str = ndata.get("gloss", "")
        self.examples: Sequence[str] = ndata.get("examples", [])
        self.pwn_word: Optional[str] = ndata.get("pwn_word", "")
        self.pwn_id: Optional[str] = ndata.get("pwn_id", "")
        self._relations: Optional[List[SynsetRelation]] = None

    def __repr__(self) -> str:
        return "<CwnSynset[{id}]: {gloss}>".format(
            **self.__dict__
        )

    def data(self) -> Dict[str, Any]:
        data_fields = ["node_type", "pos", "gloss",
                       "examples", "pwn_word", "pwn_id"]
        data_dict= {
            k: self.__dict__[k] for k in data_fields
        }
        return data_dict


    @classmethod
    def create(cls, cgu: CwnGraphUtils,
            synset_id: str, pos: str, gloss: str,
            examples: Optional[List[str]]=None,
            pwn_word: str="", pwn_id: str="") -> CwnSynset:
        inst = CwnSynset(synset_id, cgu)
        inst.pos = pos
        inst.gloss = gloss
        inst.examples = examples if examples is not None else []
        inst.pwn_word = pwn_word
        inst.pwn_id = pwn_id
        return inst

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnSynset):
            return self.gloss == other.gloss
        else:
            return False

    def __hash__(self) -> int:
        return hash(self.gloss)

    @property
    def definition(self) -> str:
        return self.gloss

    @property
    def relations(self) -> List[SynsetRelation]:
        if self._relations is None:
            cgu = self.cgu
            relation_infos: List[SynsetRelation] = []
            edges = cgu.find_edges(self.id, is_directed=False)
            for edge_x in edges:
                if edge_x.edge_type.startswith("has_sense"):
                    continue

                edge_direction: RelationDirection
                if not edge_x.reversed:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.tgt_id
                    edge_direction = "forward"
                else:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.src_id
                    edge_direction = "reversed"

                node_data = cgu.get_node_data(end_node_id)
                ntype = node_data.get("node_type")
                end_node: SynsetRelatedNode
                if ntype == "facet":
                    end_node = CwnFacet(end_node_id, cgu)
                elif ntype == "sense":
                    end_node = CwnSense(end_node_id, cgu)
                elif ntype == "synset":
                    end_node = CwnSynset(end_node_id, cgu)
                else:
                    end_node = None

                relation_infos.append((edge_type, end_node, edge_direction))

            self._relations = relation_infos
        return self._relations

    @property
    def semantic_relations(self) -> List[SynsetRelation]:
        relation_infos = self.relations
        sem_relations = []
        for rel_x in relation_infos:
            rel_type = CwnRelationType[rel_x[0]]
            if rel_type.is_semantic_relation():
                sem_relations.append(rel_x)
        return sem_relations

    @property
    def senses(self) -> List[SynsetRelatedNode]:
        relation_infos = self.relations
        senses = [x[1] for x in relation_infos if x[0].startswith("is_synset")]
        return senses

class PwnSynset(CwnNode):
    WN_RELATIONS: ClassVar[List[str]] = [
        "hypernyms", "hyponyms", "hypernym_paths",
        "member_holonyms", "member_meronyms",
        "part_holonyms", "part_meronyms",
        "substance_holonyms", "substance_meronyms"
    ]

    if TYPE_CHECKING:
        # The methods of the NLTK synset named in WN_RELATIONS, which
        # __getattr__ provides. Type checkers see these declarations instead
        # of __getattr__, so that other attribute names remain errors.
        hypernyms: Callable[[], List[Any]]
        hyponyms: Callable[[], List[Any]]
        hypernym_paths: Callable[[], List[List[Any]]]
        member_holonyms: Callable[[], List[Any]]
        member_meronyms: Callable[[], List[Any]]
        part_holonyms: Callable[[], List[Any]]
        part_meronyms: Callable[[], List[Any]]
        substance_holonyms: Callable[[], List[Any]]
        substance_meronyms: Callable[[], List[Any]]

    def __init__(self, nid: str, cgu: CwnGraphUtils) -> None:
        ndata = cgu.get_node_data(nid)
        self.cgu = cgu
        self.id = nid
        self.node_type = "pwn_synset"
        self.synset_word1_wn16: Optional[str] = ndata.get("synset_word1", "")
        self.synset_sno_wn16: str = ndata.get("synset_sno", "")
        self.synset_wn30_name: str = ndata.get("wn30_name", "")
        # an nltk.corpus.reader.wordnet.Synset, or None
        self.synset_wn30: Any
        try:
            self.synset_wn30 = wn.synset(ndata.get("wn30_name", ""))
        except:
            self.synset_wn30 = None
        self._relations: Optional[List[SynsetRelation]] = None

    def __repr__(self) -> str:
        return "<PwnSynset[{id}]: {synset_wn30_name}>".format(
            **self.__dict__
        )

    def __eq__(self, other: object) -> bool:
        if isinstance(other, PwnSynset):
            return self.synset_word1_wn16 == other.synset_word1_wn16
        else:
            return False

    def __hash__(self) -> int:
        return hash(self.synset_word1_wn16)

    if not TYPE_CHECKING:
        def __getattr__(self, attr: str) -> Any:
            if attr in PwnSynset.WN_RELATIONS:
                if not self.synset_wn30:
                    raise AttributeError("attribute not found: " + attr)
                else:
                    rel_method = getattr(self.synset_wn30, attr)
                    return rel_method
            else:
                raise AttributeError("attribute not found: " + attr)

    @property
    def has_wn30(self) -> bool:
        return bool(self.synset_wn30_name)

    def data(self) -> Dict[str, Any]:
        data_fields = ["node_type"]
        data_dict= {
            k: self.__dict__[k] for k in data_fields
        }
        return data_dict

    @property
    def wn30_synset(self) -> Any:
        try:
            return wn.synset(self.synset_wn30_name)
        except Exception:
            raise ValueError("Cannot find synset or no mapping exists")

    @property
    def relations(self) -> List[SynsetRelation]:
        if self._relations is None:
            cgu = self.cgu
            relation_infos: List[SynsetRelation] = []
            edges = cgu.find_edges(self.id, is_directed=False)
            for edge_x in edges:

                edge_direction: RelationDirection
                if not edge_x.reversed:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.tgt_id
                    edge_direction = "forward"
                else:
                    edge_type = edge_x.edge_type
                    end_node_id = edge_x.src_id
                    edge_direction = "reversed"

                node_data = cgu.get_node_data(end_node_id)
                ntype = node_data.get("node_type")
                end_node: SynsetRelatedNode
                if ntype == "facet":
                    end_node = CwnFacet(end_node_id, cgu)
                elif ntype == "sense":
                    end_node = CwnSense(end_node_id, cgu)
                elif ntype == "synset":
                    end_node = CwnSynset(end_node_id, cgu)
                else:
                    end_node = None

                relation_infos.append((edge_type, end_node, edge_direction))

            self._relations = relation_infos
        return self._relations

    @property
    def senses(self) -> List[CwnSense]:
        relation_infos = self.relations
        # x[1] is None, raising AttributeError, if a neighbour is not a
        # sense, a facet or a synset
        senses = [x[1] for x in relation_infos if x[1].node_type=="sense"]  # type: ignore[union-attr]
        # only CwnSense nodes have the node type sense
        return cast("List[CwnSense]", senses)

    @property
    def facets(self) -> List[CwnFacet]:
        relation_infos = self.relations
        senses = [x[1] for x in relation_infos if x[1].node_type=="facet"]  # type: ignore[union-attr]
        # only CwnFacet nodes have the node type facet
        return cast("List[CwnFacet]", senses)

    @property
    def cwn_synsets(self) -> List[CwnSynset]:
        relation_infos = self.relations
        senses = [x[1] for x in relation_infos if x[1].node_type=="synset"]  # type: ignore[union-attr]
        # only CwnSynset nodes have the node type synset
        return cast("List[CwnSynset]", senses)