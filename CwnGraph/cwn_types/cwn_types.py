from __future__ import annotations

import pickle
import hashlib
from enum import Enum, auto
from typing import Any, Dict, Mapping, Optional, Tuple
from collections import namedtuple

# Type aliases for the raw graph data of a CWN image. These assignments are
# evaluated at run time, so they use only constructs that Python 3.8 accepts.

#: The ID of a node, e.g. a lemma ID (``"100001"``) or a sense ID (``"10000101"``).
NodeId = str
#: The ID of an edge: the IDs of its source and target nodes.
EdgeId = Tuple[str, str]
#: The data of a node, e.g. ``{"node_type": "sense", "def": ..., "pos": ...}``.
NodeData = Dict[str, Any]
#: The data of an edge, e.g. ``{"edge_type": "has_sense"}``.
EdgeData = Dict[str, Any]
#: The nodes of a graph (``V``), keyed by node ID.
NodeDict = Dict[NodeId, NodeData]
#: The edges of a graph (``E``), keyed by edge ID.
EdgeDict = Dict[EdgeId, EdgeData]
#: The metadata of an image, e.g. ``{"label": "v.2022.08.01", ...}``.
MetaDict = Dict[str, Any]

class GraphStructure:
    def __init__(self) -> None:
        self.V: NodeDict = {}
        self.E: EdgeDict = {}
        self.meta: MetaDict = {}
        self._hash: Optional[str] = None

    def compute_dict_hash(self, dict_obj: Mapping[Any, Any]) -> str:        
        m = hashlib.sha1()
        for k, value in sorted(dict_obj.items()):
            if isinstance(value, dict):
                m.update(pickle.dumps(k))                
                value_hash = self.compute_dict_hash(value)
                m.update(value_hash.encode())                 
            else:
                m.update(pickle.dumps((k, value)))                                       
        hash_value = m.hexdigest()
        return hash_value

    def get_hash(self) -> str:
        if not self._hash:
            Vhash = self.compute_dict_hash(self.V)
            Ehash = self.compute_dict_hash(self.E)
            m = hashlib.sha1()
            m.update(Vhash.encode())
            m.update(Ehash.encode())
            self._hash = m.hexdigest()        
        hashStr = self._hash[:6]
        return hashStr

    def export(self) -> None:
        print("export Graph ", self.get_hash())
        print("export to data/cwn_graph.pyobj, "
              "which CwnImage.load(\"data/cwn_graph.pyobj\") loads")
        with open("data/cwn_graph.pyobj", "wb") as fout:
            pickle.dump((self.V, self.E), fout)

class CwnCheckerSuggestion(Enum):
    MISSING_SYNSET = auto()
    NO_SYNSET = auto()
    SYN_NO_SENSE = auto()
    SYN_WRONG_DEF = auto()
    SYN_MISSING_REL = auto()
    SYN_REL_DIFF = auto()
    INVERSE_ERROR = auto()
    INVERSE_NOT_EXISTS = auto()
csg = CwnCheckerSuggestion

SuggestionData = Tuple[CwnCheckerSuggestion, Any]
class CwnIdNotFoundError(Exception):
    pass
