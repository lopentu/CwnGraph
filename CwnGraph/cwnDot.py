from __future__ import annotations

import os
from typing import TYPE_CHECKING, Optional, Set, Union

if TYPE_CHECKING:
    from .cwn_types.cwn_types import EdgeDict, NodeDict

def get_node_color(ntype: str) -> Optional[str]:
    if ntype == "glyph":
        return "red"
    elif ntype == "lemma":
        return "yellow"
    elif ntype == "sense":
        return "green"
    elif ntype == "facet":
        return "cyan"
    return None

def cwn_to_dot(fpath: Union[str, os.PathLike[str]], V: NodeDict, E: EdgeDict) -> None:
    with open(fpath, "w", encoding="UTF-8") as fout:
        fout.write("graph{\n")
        fout.write("graph [bgcolor=\"#333333\"];\n")
        fout.write(
                "node [style=\"filled\", shape=\"point\"," + 
                "color=\"transparent\"];\n")
        nsub: Set[str] = set()
        for nid, ndata in V.items():
            # nsub.add(nid)
            # if len(nsub) > 1000: break

            fout.write("\"%s\" [label=\"\", fillcolor=\"%s\", node_type=\"%s\"];\n" % 
                    (nid, get_node_color(ndata["node_type"]), ndata["node_type"]))
        
        for eid in E.keys():
            # if eid[0] not in nsub or eid[1] not in nsub:
            #     continue
            fout.write("\"%s\" -- \"%s\";\n" % (eid[0], eid[1]))

        fout.write("}")


