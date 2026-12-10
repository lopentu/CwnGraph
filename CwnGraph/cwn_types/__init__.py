# The redundant "X as X" aliases mark the names as re-exported for type
# checkers (PEP 484); they do not change what the package exports.
from .cwn_node_types import (
    CwnNode as CwnNode, CwnGlyph as CwnGlyph, CwnLemma as CwnLemma,
    CwnSense as CwnSense)
from .cwn_node_types import (
    CwnFacet as CwnFacet, CwnSynset as CwnSynset, PwnSynset as PwnSynset)
from .cwn_relation_types import (
    CwnRelationType as CwnRelationType, CwnRelation as CwnRelation)
from .cwn_types import (
    csg as csg, CwnCheckerSuggestion as CwnCheckerSuggestion,
    SuggestionData as SuggestionData)
from .cwn_types import GraphStructure as GraphStructure
from .cwn_types import CwnIdNotFoundError as CwnIdNotFoundError
from .labels import (
    cwn_relation_labels as cwn_relation_labels,
    cwn_pos_labels as cwn_pos_labels)
