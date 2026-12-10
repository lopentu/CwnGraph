from .cwn_base import CwnBase, CwnImage
from .cwn_graph import CWN_Graph
from . import cwnio as io
from .cwn_graph_utils import CwnGraphUtils
from .cwn_types import *
from .download import update_manifest, list_images

#
# The manifest is downloaded on first use (see download.get_manifest),
# not on import, so that importing the package has no side effects.
#
from pathlib import Path
cache_dir = Path("~/.cwn_graph").expanduser()
manifest_path = cache_dir / "manifest.json"
