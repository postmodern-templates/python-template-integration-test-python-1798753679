"""The Integration Test command-line interface."""

from cyclopts import App

from python_template_integration_test_python_1798753679 import __version__

app = App(
    name="python-template-integration-test-python-1798753679",
    help="Integration Test - NOT FOR PUBLIC USE, safe to delete",
    version=__version__,
)


@app.command
def hello(name: str = "world") -> None:
    """Print a greeting.

    Args:
        name: Who to greet.

    """
    print(f"Hello, {name}!")
