import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import CwnGraph
from CwnGraph import CwnImage
from CwnGraph import cwn_base


def test_import_has_no_side_effects(tmp_path):
    """Importing CwnGraph neither touches ~/.cwn_graph nor uses the network."""
    code = textwrap.dedent("""
        import socket
        def no_network(*args, **kwargs):
            raise AssertionError("network access during import")
        socket.socket.connect = no_network
        socket.socket.connect_ex = no_network
        socket.create_connection = no_network
        socket.getaddrinfo = no_network
        import CwnGraph
        from pathlib import Path
        assert not Path("~/.cwn_graph").expanduser().exists()
        print("ok")
    """)
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", code], env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         universal_newlines=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "ok"
    assert not (tmp_path / ".cwn_graph").exists()


@pytest.fixture
def image_file(tmp_path, graph_data):
    V, E = graph_data
    path = tmp_path / "test-image.pyobj"
    CwnImage(V, E, {"label": "test"}).save(str(path))
    return path


@pytest.fixture
def no_manifest(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the manifest must not be consulted")
    monkeypatch.setattr(cwn_base, "get_manifest", fail)
    monkeypatch.setattr(cwn_base, "ensure_image", fail)


def test_load_path_does_not_use_manifest(image_file, no_manifest):
    img = CwnImage.load(str(image_file))
    assert img.meta == {"label": "test"}
    assert len(img.find_all_senses("電腦")) == 4


def test_load_path_object_does_not_use_manifest(image_file, no_manifest):
    img = CwnImage.load(Path(str(image_file)))
    assert img.meta == {"label": "test"}


def test_load_existing_file_wins_over_tag(image_file, no_manifest,
                                          monkeypatch):
    monkeypatch.chdir(str(image_file.parent))
    for name in ("latest", "beta"):
        shutil.copyfile(image_file.name, name)
        assert CwnImage.load(name).meta == {"label": "test"}


def test_load_missing_path_object(tmp_path, no_manifest):
    with pytest.raises(FileNotFoundError):
        CwnImage.load(tmp_path / "missing.pyobj")


def test_load_tag_uses_manifest(image_file, monkeypatch):
    manifest = {"images": [{"tag": "v.test", "file": "x.pyobj"},
                           {"tag": "other", "file": "y.pyobj"}]}
    requested = []

    def ensure_image(tag):
        requested.append(tag)
        return image_file

    monkeypatch.setattr(cwn_base, "get_manifest", lambda: manifest)
    monkeypatch.setattr(cwn_base, "ensure_image", ensure_image)
    assert CwnImage.load("other").meta == {"label": "test"}
    assert CwnImage.load("latest").meta == {"label": "test"}
    assert requested == ["other", "v.test"]


def test_module_attributes_kept():
    assert CwnGraph.manifest_path == CwnGraph.cache_dir / "manifest.json"


def test_manifest_url_reads_main():
    from CwnGraph import download
    assert download.MANIFEST_URL == (
        "https://raw.githubusercontent.com/lopentu/CwnGraph/main/etc/manifest.json")


def test_cwn_types_attribute_is_the_subpackage():
    import sys
    # the star import of CwnGraph.cwn_types used to replace this attribute
    # with the submodule CwnGraph.cwn_types.cwn_types
    assert CwnGraph.cwn_types is sys.modules["CwnGraph.cwn_types"]
    assert CwnGraph.cwn_types.CwnSense is CwnGraph.CwnSense
    namespace = {}
    exec("from CwnGraph import *", namespace)
    assert namespace["cwn_types"] is sys.modules["CwnGraph.cwn_types"]
    # the star import exports the same names as before the fix
    del namespace["__builtins__"]
    assert sorted(namespace) == [
        "CWN_Graph", "CwnBase", "CwnCheckerSuggestion", "CwnFacet",
        "CwnGlyph", "CwnGraphUtils", "CwnIdNotFoundError", "CwnImage",
        "CwnLemma", "CwnNode", "CwnRelation", "CwnRelationType", "CwnSense",
        "CwnSynset", "GraphStructure", "Path", "PwnSynset", "SuggestionData",
        "cache_dir", "csg", "cwn_base", "cwn_graph", "cwn_graph_utils",
        "cwn_node_types", "cwn_pos_labels", "cwn_relation_labels",
        "cwn_relation_types", "cwn_sql_template", "cwn_stat", "cwn_types",
        "cwnio", "download", "io", "labels", "list_images", "manifest_path",
        "update_manifest"]


def test_load_returns_a_cwn_image_also_on_cwn_base(image_file, no_manifest):
    # CwnBase holds only the base image and its constructor takes no
    # arguments, so other images loaded through it are plain CwnImages
    img = cwn_base.CwnBase.load(str(image_file))
    assert type(img) is CwnImage
    assert img.meta == {"label": "test"}


def test_to_graphviz_reports_its_node_limit():
    V = {"%08d" % i: {"node_type": "sense", "def": "d"} for i in range(81)}
    # the message used to give the limit as 50
    with pytest.raises(ValueError, match=r"\(81>80\)"):
        CwnImage(V, {}, {}).to_graphviz()


def test_export_names_the_file_and_how_to_load_it(graph_data, tmp_path,
                                                 monkeypatch, capsys,
                                                 no_manifest):
    from CwnGraph.cwn_types import GraphStructure
    V, E = graph_data
    graph = GraphStructure()
    graph.V, graph.E = V, E
    monkeypatch.chdir(str(tmp_path))
    (tmp_path / "data").mkdir()
    graph.export()
    out = capsys.readouterr().out
    # the message used to refer to CwnBase.install_cwn(), which does not exist
    assert "install_cwn" not in out
    assert 'CwnImage.load("data/cwn_graph.pyobj")' in out
    assert CwnImage.load("data/cwn_graph.pyobj").V == V
