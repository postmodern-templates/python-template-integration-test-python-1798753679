"""Checks the installed package's metadata."""

import tomllib
from pathlib import Path

import python_template_integration_test_python_1798753679


def test_version_matches_pyproject():
    """__version__ reports the version pyproject.toml declares."""
    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    project = tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]
    assert python_template_integration_test_python_1798753679.__version__ == project["version"]
