from __future__ import annotations

import os
import pickle
from shutil import copyfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional, Set, Tuple, TypeVar, Union, cast
from .download import (
    get_manifest, get_cache_dir,
    ensure_image)
from .cwn_graph_utils import CwnGraphUtils
from . import cwn_stat
from . import cwnio
from .cwn_types import CwnSense, CwnSynset
from .cwn_types.cwn_types import EdgeDict, MetaDict, NodeDict

if TYPE_CHECKING:
    import graphviz

# a string bound, since os.PathLike is not subscriptable at run time in 3.8
_PathT = TypeVar("_PathT", bound="Union[str, os.PathLike[str]]")

def load_cwn_image(fpath: Union[str, os.PathLike[str]]
                   ) -> Tuple[NodeDict, EdgeDict, MetaDict]:
    meta: MetaDict
    with open(fpath, "rb") as fin:
        data = pickle.load(fin)
        if len(data) == 2:
            V, E = data
            meta = {}
        else:
            V, E, meta = data
    return V, E, meta

class CwnImage(CwnGraphUtils):
    def __init__(self, V: NodeDict, E: EdgeDict, meta: Optional[MetaDict]) -> None:
        super(CwnImage, self).__init__(V, E, meta)

    def __repr__(self) -> str:
        return "<CwnImage: {}>".format(self.meta.get("label", "<cwn-image>"))    

    @classmethod
    def load(cls, img_path_or_tag: Union[str, os.PathLike[str]]) -> CwnImage:
        """Load a CWN image from a file path or an image tag.

        Parameters
        ----------
        img_path_or_tag : str or os.PathLike
            The path of an image file, or a tag listed in the manifest
            (e.g. ``"latest"``, ``"beta"``, ``"v.2022.08.01"``). A path
            object or a string naming an existing file is loaded
            directly, without reading or downloading the manifest, even
            if the string is also a tag; the manifest is consulted only
            for other values.

        Returns
        -------
        CwnImage
            A :class:`CwnImage`, also when ``load`` is called on a
            subclass. :class:`CwnBase` in particular always holds the
            base image and takes no constructor arguments, so an image
            loaded through it is a plain :class:`CwnImage`;
            ``CwnBase.latest()`` likewise returns the latest image as a
            :class:`CwnImage`.
        """
        image_path: Union[str, os.PathLike[str]]
        is_path = isinstance(img_path_or_tag, os.PathLike) or (
            isinstance(img_path_or_tag, str)
            and os.path.isfile(img_path_or_tag))
        if is_path:
            image_path = img_path_or_tag
        else:
            manifest = get_manifest()
            tags = [x["tag"] for x in manifest["images"]]

            if not tags:
                raise ValueError("Something is wrong. There is no image in the manifest.")

            if img_path_or_tag == "latest":
                img_path_or_tag = tags[0]

            if img_path_or_tag in tags:
                # a value equal to a tag is a str
                image_path = ensure_image(cast(str, img_path_or_tag))
            else:
                image_path = img_path_or_tag

        V, E, meta = load_cwn_image(image_path)
        # CwnImage rather than cls: see Returns above
        inst = CwnImage(V, E, meta)
        return inst

    @classmethod
    def latest(cls) -> CwnImage:
        return cls.load("latest")
    
    @classmethod
    def beta(cls) -> CwnImage:
        return cls.load("beta")
        
    def save(self, fpath: _PathT) -> _PathT:
        with open(fpath, "wb") as fout:
            pickle.dump((self.V, self.E, self.meta), fout)
        return fpath

    def statistics(self, include_all: bool = True) -> Dict[str, int]:
        return cwn_stat.simple_statistics(self, include_all)
    
    def to_graphviz(self, 
            highlight: Optional[str]=None, force_large: bool=False,
            layout_engine: str="sfdp") -> graphviz.Graph:
        drawn_nodes = [nid 
            for nid, ndata in self.V.items() if
            ndata.get("node_type") != "lemma"]

        if len(drawn_nodes) > 80 and not force_large:
            raise ValueError(f"The image contains too many nodes ({len(drawn_nodes)}>50). " 
                             "The resulting graph will be too complicated. "
                             "Set `force_large=True` to override")
        
        import graphviz
        f = graphviz.Graph('graph', engine=layout_engine)        
        f.attr(overlap="False")
        f.attr('node', margin="0.01", height="0.1", width="0.1")
        undirected_edges: Set[Tuple[str, ...]] = set()
        for nid, ndata in self.V.items():
            ntype: Any = ndata.get("node_type")
            if ntype=="lemma": continue

            color: Optional[str] = {"sense": "gray", "facet": "gray",
                     "synset": "blue"}.get(ntype, "red")

            if ntype == "sense":
                sense = CwnSense(nid, self)
                node_tooltip = str(sense)
                node_label = sense.head_word
                node_shape = "rect"
            elif ntype == "synset":
                synset = CwnSynset(nid, self)
                node_tooltip = str(synset)
                node_label = ""
                node_shape = "point"
            else:
                node_label = nid
                node_tooltip = nid
                node_shape = "point"
            
            if highlight and nid == highlight:
                penwidth = "2"
            else:
                penwidth = "None"

            f.node(nid, label=node_label, shape=node_shape, 
                color=color, penwidth=penwidth,
                tooltip=node_tooltip)

        for eid, edata in self.E.items():    
            node_types = [self.V[x].get("node_type") for x in eid]
            if "lemma" in node_types:
                continue
            sorted_eid = tuple(sorted(eid))
            etype: Any = edata.get("edge_type")
            if sorted_eid not in undirected_edges:
                color = {"hypernym": "red", "hyponym": "red", 
                         "holonym": "green", "meronym": "green",
                         "synonym": "blue", "is_synset": "deepskyblue", 
                         "has_facet": "gray",
                         "has_synset": "blue"}.get(etype)
                f.edge(*sorted_eid, color=color, tooltip=etype)
                undirected_edges.add(sorted_eid)
        
        return f

        
class CwnBase(CwnImage):
    """The base cwn reference data.
    """
    def __init__(self) -> None:
        image_path = ensure_image("base")
        V, E, meta = load_cwn_image(image_path)
        super(CwnBase, self).__init__(V, E, meta)            

    def __repr__(self) -> str:
        return "<CwnBase base-image>"