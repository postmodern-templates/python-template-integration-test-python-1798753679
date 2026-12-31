"""Checks the command-line interface."""

from python_template_integration_test_python_1798753679 import __version__
from python_template_integration_test_python_1798753679.cli import app


def test_hello(capsys):
    """Hello greets the name it's given."""
    app(["hello", "--name", "Ada"], result_action="return_value")
    assert capsys.readouterr().out == "Hello, Ada!\n"


def test_version(capsys):
    """--version prints the package's version."""
    app(["--version"], result_action="return_value")
    assert capsys.readouterr().out.strip() == __version__
