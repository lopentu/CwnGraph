from CwnGraph.cwn_types import CwnRelationType


def test_relation_types_are_hashable():
    # defining __eq__ without __hash__ had made the members unhashable
    types = {CwnRelationType.hypernym, CwnRelationType.hyponym,
             CwnRelationType.hypernym}
    assert types == {CwnRelationType.hypernym, CwnRelationType.hyponym}
    inverse = {CwnRelationType.hypernym: CwnRelationType.hyponym}
    assert inverse[CwnRelationType["hypernym"]] is CwnRelationType.hyponym
    assert hash(CwnRelationType.synonym) == hash(CwnRelationType.synonym)
