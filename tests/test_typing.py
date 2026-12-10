import importlib
from pathlib import Path

import pytest

import CwnGraph

# Every module except helper_CwnGraphUtils, a script that reads
# cwn_graph.pyobj from the working directory when it is imported.
MODULES = [
    "CwnGraph.cwnDot",
    "CwnGraph.cwn_base",
    "CwnGraph.cwn_graph",
    "CwnGraph.cwn_graph_utils",
    "CwnGraph.cwn_sql_template",
    "CwnGraph.cwn_stat",
    "CwnGraph.cwnio",
    "CwnGraph.download",
    "CwnGraph.cwn_types.cwn_node_types",
    "CwnGraph.cwn_types.cwn_relation_types",
    "CwnGraph.cwn_types.cwn_types",
    "CwnGraph.cwn_types.labels",
]


@pytest.mark.parametrize("module", MODULES)
def test_module_imports(module):
    # Type aliases, casts and annotations outside functions are evaluated
    # at import time, so they must be valid on every supported version.
    importlib.import_module(module)


def test_package_has_py_typed_marker():
    # PEP 561. Run against the installed wheel by
    # .github/scripts/test-installed-wheel.sh, this checks the wheel.
    assert (Path(CwnGraph.__file__).parent / "py.typed").is_file()
