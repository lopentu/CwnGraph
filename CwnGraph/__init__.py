# The redundant "X as X" aliases mark the names as re-exported for type
# checkers (PEP 484); they do not change what the package exports.
from .cwn_base import CwnBase as CwnBase, CwnImage as CwnImage
from .cwn_graph import CWN_Graph as CWN_Graph
from . import cwnio as io
from .cwn_graph_utils import CwnGraphUtils as CwnGraphUtils
from . import cwn_types as _cwn_types
from .cwn_types import *
import typing as _typing
if not _typing.TYPE_CHECKING:
    # The star import also copies the name cwn_types, which in the
    # subpackage CwnGraph.cwn_types is its submodule
    # CwnGraph.cwn_types.cwn_types, and so replaces the subpackage
    # attribute. Bind the name to the subpackage again. Type checkers
    # already resolve CwnGraph.cwn_types to the subpackage, and an
    # assignment would make them see a variable instead.
    cwn_types = _cwn_types
from .download import update_manifest as update_manifest, list_images as list_images

#
# The manifest is downloaded on first use (see download.get_manifest),
# not on import, so that importing the package has no side effects.
#
from pathlib import Path
cache_dir: Path = Path("~/.cwn_graph").expanduser()
manifest_path: Path = cache_dir / "manifest.json"
