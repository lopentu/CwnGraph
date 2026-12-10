# The redundant "X as X" aliases mark the names as re-exported for type
# checkers (PEP 484); they do not change what the package exports.
from .cwn_base import CwnBase as CwnBase, CwnImage as CwnImage
from .cwn_graph import CWN_Graph as CWN_Graph
from . import cwnio as io
from .cwn_graph_utils import CwnGraphUtils as CwnGraphUtils
from .cwn_types import *
from .download import update_manifest as update_manifest, list_images as list_images

#
# The manifest is downloaded on first use (see download.get_manifest),
# not on import, so that importing the package has no side effects.
#
from pathlib import Path
cache_dir: Path = Path("~/.cwn_graph").expanduser()
manifest_path: Path = cache_dir / "manifest.json"
