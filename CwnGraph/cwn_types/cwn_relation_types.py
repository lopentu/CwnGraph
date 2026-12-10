from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple
from enum import Enum, auto

if TYPE_CHECKING:
    from ..cwn_graph_utils import CwnGraphUtils

class CwnRelationType(Enum):
    holonym = 1
    antonym = 2
    meronym = 3
    hypernym = 4
    hyponym = 5
    variant = 6
    nearsynonym = 7
    paranym = 8
    synonym = 9
    varword = 11
    instance_of = 12
    has_instance = 13        
    generic = -1    
    has_sense = 91
    has_lemma = 92
    has_facet = 93
    is_synset = 94
    has_synset = 95  # pre-declare for lemma-synset relations

    def __repr__(self) -> str:
        return f"<CwnRelationType: {str(self.name)}>"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnRelationType):
            return other.value == self.value
        else:
            return False

    # Defining __eq__ sets __hash__ to None; members that are equal have
    # the same value, so hashing the value keeps hash consistent with ==.
    def __hash__(self) -> int:
        return hash(self.value)

    def is_semantic_relation(self) -> bool:
        return 0 < self.value <= 20

    def is_upper_relation(self) -> bool:
        return self.name in (
            "holonym", "hypernym"
        )
    
    def is_lower_relation(self) -> bool:
        return self.name in (
            "meronym", "hyponym"
        )

    def is_synonym_relation(self) -> bool:
        return self.name in (
            "synonym", "is_synset", "has_synset"
        )
    def inverse(self, assume_symmetry: bool = False) -> Optional[CwnRelationType]:
        cls = self.__class__
        inverse_pairs = [
            (cls.has_instance, cls.instance_of),
            (cls.hypernym, cls.hyponym),
            (cls.holonym, cls.meronym)            
        ]

        if assume_symmetry:
            inverse_pairs.extend([
                (cls.synonym, cls.synonym),
                (cls.antonym, cls.antonym)
            ])

        for rel_x, rel_y in inverse_pairs:
            if self == rel_x:
                return rel_y

            if self == rel_y:
                return rel_x
        
        return None

    @staticmethod
    def from_zhLabel(zhlabel: str) -> CwnRelationType:
        label_map = {
            "全體詞": CwnRelationType.holonym,
            "反義詞": CwnRelationType.antonym,
            "部分詞": CwnRelationType.meronym,
            "上位詞": CwnRelationType.hypernym,
            "下位詞": CwnRelationType.hyponym,
            "異體": CwnRelationType.variant,
            "近義詞": CwnRelationType.nearsynonym,
            "類義詞": CwnRelationType.paranym,
            "同義詞": CwnRelationType.synonym,
            "事例": CwnRelationType.has_instance,
            "之事例": CwnRelationType.instance_of,
            "同義詞集": CwnRelationType.is_synset
        }

        return label_map.get(zhlabel, CwnRelationType.generic)


class CwnRelation:
    def __init__(self, eid: Tuple[str, str], cgu: CwnGraphUtils,
                 reversed: bool = False) -> None:
        edata = cgu.get_edge_data(eid)
        self.cgu = cgu
        self.id = eid
        self.edge_type: str = edata.get("edge_type", "generic")        
        self.reversed = reversed

    def __hash__(self) -> int:
        return hash((self.id, self.edge_type, self.reversed))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, CwnRelation):
            return self.id == other.id and \
                self.edge_type == other.edge_type and \
                self.reversed == other.reversed
        else:
            return False

    @classmethod
    def create(cls, cgu: CwnGraphUtils, src_id: str, tgt_id: str,
               edge_type: CwnRelationType) -> CwnRelation:
        eid = (src_id, tgt_id)
        inst = CwnRelation(eid, cgu)
        inst.edge_type = edge_type.name
        return inst
        
    def __repr__(self) -> str:
        src_id = self.id[0]
        tgt_id = self.id[1]
        if not self.reversed:
            return f"<CwnRelation> {self.edge_type}: {src_id} -> {tgt_id}"
        else:
            return f"<CwnRelation> {self.edge_type}(rev): {tgt_id} <- {src_id}"

    def data(self) -> Dict[str, Any]:
        data_fields = ["edge_type"]
        data_dict= {
            k: self.__dict__[k] for k in data_fields
        }
        return data_dict

    @property
    def src_id(self) -> str:
        return self.id[0]

    @property
    def tgt_id(self) -> str:
        return self.id[1]

    @property
    def relation_type(self) -> str:
        return self.edge_type

    @relation_type.setter
    def relation_type(self, x: CwnRelationType) -> None:
        if not isinstance(x, CwnRelationType):
            raise ValueError(f"{x} is not instance of CwnRelationType")
        else:
            self.edge_type = x.name