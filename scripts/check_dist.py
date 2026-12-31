"""Build the package and test the distributions that would be published.

Builds the sdist, and the wheel from it, with `uv build --no-sources`, so the build
uses only what pyproject.toml declares. Then it runs the tests against the installed
wheel instead of src/, beside the locked dependencies, so a file the wheel leaves out
fails here rather than for users, and runs each command the wheel installs with --help.
The publish workflows run this before they upload; `mise run test-dist` runs it here.

Usage:
    python scripts/check_dist.py
"""

import configparser
import shutil
import subprocess  # noqa: S404 - runs uv with fixed arguments, no shell
import sys
import tempfile
import zipfile
from pathlib import Path

DIST = Path("dist")


def run(command: list[str]) -> None:
    """Run a command, echoing it first.

    Raises:
        SystemExit: with the command's exit code, if it fails.

    """
    print("$", *command[1:], flush=True)
    # S603: uv with fixed arguments and paths this script chose, no shell.
    returncode = subprocess.run(command, check=False).returncode  # noqa: S603
    if returncode:
        raise SystemExit(returncode)


def console_scripts(wheel: Path) -> list[str]:
    """Read the commands a wheel installs.

    Returns:
        The names in its entry_points.txt's console_scripts section.

    """
    with zipfile.ZipFile(wheel) as archive:
        names = [
            n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt")
        ]
        if not names:
            return []
        parser = configparser.ConfigParser()
        parser.read_string(archive.read(names[0]).decode("utf-8"))
    if not parser.has_section("console_scripts"):
        return []
    return list(parser["console_scripts"])


def main() -> int:
    """Build, then test the wheel and its commands.

    Returns:
        The process exit code.

    Raises:
        SystemExit: if uv isn't on PATH, or the build makes other than one wheel.

    """
    uv = shutil.which("uv")
    if not uv:
        raise SystemExit("uv isn't on PATH; run this through `mise run test-dist`.")
    run([uv, "build", "--no-sources", "--clear"])
    wheels = list(DIST.glob("*.whl"))
    if len(wheels) != 1:
        raise SystemExit(f"Expected one wheel in {DIST}/, found {len(wheels)}.")
    with tempfile.TemporaryDirectory() as tmp:
        # The locked runtime and dev dependencies, without the project itself, which
        # comes from the wheel instead.
        requirements = Path(tmp) / "requirements.txt"
        run(
            [
                uv,
                "export",
                "--locked",
                "--no-emit-project",
                "--no-hashes",
                "--quiet",
                "--output-file",
                str(requirements),
            ]
        )
        isolated = [
            *(uv, "run", "--isolated", "--no-project"),
            *("--with", str(wheels[0]), "--with-requirements", str(requirements)),
        ]
        run([*isolated, "pytest"])
        for command in console_scripts(wheels[0]):
            run([*isolated, command, "--help"])
    print(f"{wheels[0].name} passed its tests.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
