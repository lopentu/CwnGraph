#!/usr/bin/env bash
# Install dist/*.whl into a fresh venv and run the test suite against it from
# a directory without the CwnGraph/ source folder, so that the tests exercise
# the installed package.
set -euo pipefail

repo="$(pwd)"
work="$(mktemp -d)"
cp -r tests pytest.ini "$work/"
cd "$work"

uv venv --quiet .venv
uv pip install --quiet --python .venv "$repo"/dist/*.whl pytest
.venv/bin/python - <<'PY'
import pathlib
import CwnGraph
assert "site-packages" in pathlib.Path(CwnGraph.__file__).parts, CwnGraph.__file__
# PEP 561 marker; the wheel is built from the sdist, so this covers both
assert (pathlib.Path(CwnGraph.__file__).parent / "py.typed").is_file(), "py.typed is missing"
print("testing", CwnGraph.__file__)
PY
.venv/bin/python -m pytest -p no:cacheprovider
