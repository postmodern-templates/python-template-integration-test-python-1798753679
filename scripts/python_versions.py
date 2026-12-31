"""Keep pyproject.toml's supported Python versions in step with python.org's.

pyproject.toml's `Programming Language :: Python :: 3.X` classifiers list the Python
minor versions this package supports, and PR Validation tests each one. A minor version
belongs there while python.org maintains it, per endoflife.date, and requires-python
allows it, and requires-python's lower bound is the oldest listed minor. Monthly
Maintenance runs --update, and opens a PR when either changes: a new minor joins on its
release, and one leaves at its end of life, raising requires-python past it.

Usage:
    python scripts/python_versions.py [--exclude-running] [--free-threaded]
                                      [--format json|github|azdo]
    python scripts/python_versions.py --update [--pr-dir DIR]
    python scripts/python_versions.py --copy
    python scripts/python_versions.py --test [--lowest-direct | --free-threaded]

With no mode, it lists the classifiers' versions, offline: --exclude-running leaves out
the running Python's minor, which PR Validation's main job already tests; --format
github writes the list to $GITHUB_OUTPUT as `versions`, and --format azdo sets an Azure
Pipelines matrix as the `matrix` output variable. --update rewrites the classifiers from
endoflife.date, raises requires-python to the oldest listed minor, and, with --pr-dir,
writes the PR's title.txt and body.md there when they change. --copy, which a new copy
runs, does the same, and leaves pyproject.toml as it is offline. --test runs pytest on
each listed version through uv; with --lowest-direct, it runs them once, on the oldest
listed version, with each direct dependency at the lowest version pyproject.toml
allows, in a throwaway environment that leaves uv.lock alone.

--free-threaded swaps each listed version from 3.14 up for its free-threaded build
(3.14t), tested with the GIL kept off, when a `Programming Language :: Python :: Free
Threading :: N - Level` classifier declares support, and lists none without one. GitHub
gets the list as `free_threaded`, and `free_threaded_required` says whether a failure
fails the build: from level 3 - Stable up, which claims tested production support.
Azure Pipelines' matrix carries that as FREE_THREADING_REQUIRED.

The API is https://endoflife.date/docs/api/v1/.
"""

import argparse
import json
import os
import re
import shutil
import subprocess  # noqa: S404 - runs uv with fixed arguments, no shell
import sys
import time
import tomllib
import urllib.request
from pathlib import Path

API = "https://endoflife.date/api/v1/products/python/"
PYPROJECT = Path("pyproject.toml")
SPECIFIER = re.compile(r"\s*(~=|==|!=|<=|>=|<|>)\s*(\d+(?:\.\d+)*)(\.\*)?\s*")
CLASSIFIER = "Programming Language :: Python :: "
MINOR_CLASSIFIER = re.compile(re.escape(CLASSIFIER) + r"(3\.\d+)")
FREE_THREADING_CLASSIFIER = re.compile(
    re.escape(CLASSIFIER) + r"Free Threading :: ([1-4]) - \w+"
)
# 3 - Stable: "Supported for production use, multithreaded use is tested", per
# https://py-free-threading.github.io/porting/.
REQUIRED_FREE_THREADING_LEVEL = 3
CLASSIFIERS_ARRAY = re.compile(r"(?ms)^classifiers = \[\n(.*?)^\]\n")

Version = tuple[int, ...]


def fetch_releases() -> list[dict]:
    """Read every Python minor version's release cycle from endoflife.date.

    Returns:
        One dict per minor version, with its `name` (such as "3.13") and `isEol`.

    Raises:
        SystemExit: if the API stays unreachable after retries.

    """
    for delay in (5, 10, 20, None):
        try:
            with urllib.request.urlopen(API, timeout=30) as response:
                return json.load(response)["result"]["releases"]
        except (OSError, ValueError, KeyError) as error:
            if delay is None:
                raise SystemExit(f"Couldn't read {API}: {error}") from error
            time.sleep(delay)
    return []


def parse_version(text: str) -> Version:
    """Parse a dotted version, such as "3.13".

    Returns:
        The version as a tuple of ints.

    """
    return tuple(int(part) for part in text.split("."))


def _compare(a: Version, b: Version) -> int:
    width = max(len(a), len(b))
    a, b = a + (0,) * (width - len(a)), b + (0,) * (width - len(b))
    return (a > b) - (a < b)


def _clause_allows(operator: str, bound: Version, wildcard: bool, v: Version) -> bool:
    if wildcard:
        matches = v[: len(bound)] == bound
        if operator == "==":
            return matches
        if operator == "!=":
            return not matches
        raise ValueError(f"'{operator}' doesn't take a '.*' version")
    order = _compare(v, bound)
    if operator == "~=":
        if len(bound) < 2:
            raise ValueError("'~=' needs a version with at least two parts")
        return order >= 0 and v[: len(bound) - 1] == bound[:-1]
    return {
        "==": order == 0,
        "!=": order != 0,
        "<=": order <= 0,
        ">=": order >= 0,
        "<": order < 0,
        ">": order > 0,
    }[operator]


def allows(requires_python: str, minor: Version) -> bool:
    """Check whether requires-python allows any patch release of a minor version.

    Supports clauses joined by commas, each one of ~=, ==, !=, <=, >=, <, and > with a
    release version, and == and != with a `.*` wildcard.

    Returns:
        True when the minor's first or a late patch release satisfies every clause.

    Raises:
        ValueError: if a clause isn't in a supported form.

    """
    clauses = []
    for text in requires_python.split(","):
        match = SPECIFIER.fullmatch(text)
        if not match:
            raise ValueError(f"Unsupported requires-python clause: {text.strip()!r}")
        clauses.append((match[1], parse_version(match[2]), bool(match[3])))
    return any(
        all(
            _clause_allows(op, bound, wild, (*minor, patch))
            for op, bound, wild in clauses
        )
        for patch in (0, 99)
    )


def maintained(releases: list[dict], requires_python: str) -> list[str]:
    """Choose the maintained Python 3 minors that requires-python allows.

    Returns:
        Their names, oldest first.

    """
    names = [
        r["name"]
        for r in releases
        if not r["isEol"]
        and parse_version(r["name"])[0] == 3
        and allows(requires_python, parse_version(r["name"]))
    ]
    return sorted(names, key=parse_version)


def listed_versions(text: str) -> list[str]:
    """Read the minor versions pyproject.toml's classifiers list.

    Returns:
        Their names, oldest first.

    """
    classifiers = tomllib.loads(text)["project"].get("classifiers", [])
    names = [m[1] for c in classifiers if (m := MINOR_CLASSIFIER.fullmatch(c))]
    return sorted(names, key=parse_version)


def _classifier_order(entry: str) -> tuple:
    # tombi's order: version-aware, so 3.9 sorts before 3.10.
    return tuple(
        (0, int(part), "") if part.isdigit() else (1, 0, part)
        for part in re.split(r"(\d+)", json.loads(entry))
    )


def with_versions(text: str, versions: list[str]) -> str:
    """Rewrite the classifiers array to list exactly these minor versions.

    Other classifiers stay. The array comes out as tombi formats it: one entry per
    line, "3 :: Only" before the minors, and the minors in version order.

    Returns:
        pyproject.toml's new text.

    Raises:
        SystemExit: if pyproject.toml has no multi-line classifiers array.

    """
    match = CLASSIFIERS_ARRAY.search(text)
    if not match:
        raise SystemExit("pyproject.toml has no multi-line `classifiers = [` array.")
    entries = [
        line.strip().rstrip(",")
        for line in match[1].splitlines()
        if line.strip() and not MINOR_CLASSIFIER.fullmatch(line.strip().strip('",'))
    ]
    entries += [json.dumps(CLASSIFIER + v) for v in versions]
    entries.sort(key=_classifier_order)
    body = "".join(f"  {entry},\n" for entry in entries)
    return text[: match.start()] + f"classifiers = [\n{body}]\n" + text[match.end() :]


def raise_floor(requires_python: str, oldest: str) -> str:
    """Raise requires-python's lower bound to the oldest listed minor.

    A `>=` or `>` clause gives way to `>={oldest}`, and a two-part `~=` clause to
    `~={oldest}`, which keeps its upper bound; other clauses stay. With no lower bound,
    `>={oldest}` comes first.

    Returns:
        The new requires-python, or the same one when it allows no older Python 3 minor.

    """
    floor = parse_version(oldest)
    if not any(allows(requires_python, (3, minor)) for minor in range(floor[1])):
        return requires_python
    clauses, bounded = [], False
    for text in requires_python.split(","):
        match = SPECIFIER.fullmatch(text)
        if match and match[1] in {">=", ">"}:
            continue
        if match and match[1] == "~=" and match[2].count(".") == 1 and not bounded:
            clauses.append(f"~={oldest}")
            bounded = True
            continue
        clauses.append(text.strip())
    if not bounded:
        clauses.insert(0, f">={oldest}")
    return (", " if ", " in requires_python else ",").join(clauses)


def describe(
    old: list[str], new: list[str], old_requires: str, new_requires: str
) -> tuple[str, str]:
    """Write the PR's title and body for a change to the supported versions.

    Returns:
        The title, a Conventional Commit, and the Markdown body.

    """
    added = [v for v in new if v not in old]
    removed = [v for v in old if v not in new]
    parts, lines = [], []
    if added:
        parts.append("support Python " + ", ".join(added))
        lines.append(f"- Adds Python {', '.join(added)}, which python.org maintains.")
    if removed:
        parts.append("drop Python " + ", ".join(removed))
        lines.append(
            f"- Drops Python {', '.join(removed)}, past its end of life, so PR "
            "Validation no longer tests it."
        )
    if new_requires != old_requires:
        if not removed:
            parts.append(f"require Python {new[0]}")
        lines.append(
            f"- Raises requires-python from `{old_requires}` to `{new_requires}`, so "
            f"the next release installs only on Python {new[0]} or newer."
        )
    body = [
        "Updates pyproject.toml's `Programming Language :: Python` classifiers to the "
        "Python versions python.org maintains, per "
        "[endoflife.date](https://endoflife.date/python), that requires-python "
        "allows, and starts requires-python at the oldest one. PR Validation tests "
        "each listed version.",
        "",
        *lines,
    ]
    return f"feat: {', '.join(parts)}", "\n".join(body) + "\n"


def warn(message: str, output_format: str) -> None:
    """Print a warning the CI platform shows as an annotation."""
    if output_format == "github":
        print(f"::warning file=pyproject.toml::{message}")
    elif output_format == "azdo":
        print(f"##vso[task.logissue type=warning]{message}")
    else:
        print(f"Warning: {message}", file=sys.stderr)


def untested_warnings(requires_python: str, versions: list[str]) -> list[str]:
    """Find the Python 3 minors requires-python allows below the oldest listed one.

    Returns:
        A warning for each: installs allow it, but CI doesn't test it.

    """
    oldest = parse_version(versions[0])
    return [
        f"requires-python ({requires_python}) allows Python 3.{minor}, which the "
        "classifiers don't list, so CI doesn't test it. Raise its lower bound."
        for minor in range(oldest[1])
        if allows(requires_python, (3, minor))
    ]


def free_threading_level(text: str) -> int:
    """Read the level pyproject.toml's Free Threading classifier declares.

    Returns:
        1 (Unstable) through 4 (Resilient), or 0 with no such classifier.

    """
    classifiers = tomllib.loads(text)["project"].get("classifiers", [])
    levels = [
        int(m[1]) for c in classifiers if (m := FREE_THREADING_CLASSIFIER.fullmatch(c))
    ]
    return max(levels, default=0)


def free_threaded(versions: list[str]) -> list[str]:
    """Name the free-threaded build of each version that has one.

    CPython supports free-threading from 3.14 (PEP 779); 3.13's build was experimental.

    Returns:
        Each version from 3.14 up, with a "t" suffix, such as "3.14t".

    """
    return [f"{v}t" for v in versions if parse_version(v) >= (3, 14)]


def emit(
    versions: list[str],
    output_format: str,
    name: str = "versions",
    required: bool | None = None,
) -> None:
    """Write the version list in the shape the CI platform reads.

    A free-threaded list passes required, whether its failures fail the build.
    """
    flag = None if required is None else str(required).lower()
    if output_format == "github":
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            output.write(f"{name}={json.dumps(versions)}\n")
            if flag:
                output.write(f"{name}_required={flag}\n")
        print(f"Testing on Python {', '.join(versions) or '(none)'}")
    elif output_format == "azdo":
        extra = {"FREE_THREADING_REQUIRED": flag} if flag else {}
        matrix = {
            "py" + v.replace(".", "_"): {"PYTHON_VERSION": v, **extra} for v in versions
        }
        print(
            f"##vso[task.setvariable variable=matrix;isOutput=true]{json.dumps(matrix)}"
        )
        print(f"Testing on Python {', '.join(versions) or '(none)'}")
    else:
        print(json.dumps(versions))


def run_tests(
    versions: list[str], *, lowest_direct: bool = False, gil_off: bool = False
) -> int:
    """Run pytest on each version through uv, which downloads any it lacks.

    With lowest_direct, uv resolves each direct dependency to the lowest version
    pyproject.toml allows, in an isolated environment, so uv.lock stays as it is.
    With gil_off, PYTHON_GIL=0 keeps a free-threaded build from re-enabling the GIL
    for an extension that doesn't declare support, which would hide a threading bug.

    Returns:
        0 when every version passes, else 1.

    Raises:
        SystemExit: if uv isn't on PATH.

    """
    uv = shutil.which("uv")
    if not uv:
        raise SystemExit("uv isn't on PATH; run this through `mise run test-all`.")
    env = {**os.environ, "PYTHON_GIL": "0"} if gil_off else None
    failed = []
    for version in versions:
        print(f"--- Python {version} ---", flush=True)
        resolution = (
            ["--isolated", "--resolution", "lowest-direct"]
            if lowest_direct
            else ["--locked"]
        )
        command = [uv, "run", *resolution, "--managed-python", "--python", version]
        # S603: fixed arguments and a version pyproject.toml lists, no shell.
        result = subprocess.run([*command, "pytest"], check=False, env=env)  # noqa: S603
        if result.returncode:
            failed.append(version)
    if failed:
        print(f"Tests failed on Python {', '.join(failed)}.")
        return 1
    print(f"Tests passed on Python {', '.join(versions)}.")
    return 0


def update(releases: list[dict], pr_dir: Path | None) -> None:
    """Rewrite the classifiers and requires-python's lower bound from endoflife.date."""
    text = PYPROJECT.read_text(encoding="utf-8")
    requires_python = tomllib.loads(text)["project"]["requires-python"]
    old, new = listed_versions(text), maintained(releases, requires_python)
    new_requires = raise_floor(requires_python, new[0]) if new else requires_python
    if old == new and new_requires == requires_python:
        print(f"pyproject.toml already lists Python {', '.join(new)}.")
        return
    text = re.sub(
        r'(?m)^requires-python = "[^"]*"$',
        f'requires-python = "{new_requires}"',
        with_versions(text, new),
        count=1,
    )
    PYPROJECT.write_text(text, encoding="utf-8", newline="\n")
    title, body = describe(old, new, requires_python, new_requires)
    print(title)
    if pr_dir:
        pr_dir.mkdir(parents=True, exist_ok=True)
        (pr_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
        (pr_dir / "body.md").write_text(body, encoding="utf-8")


def start_copy() -> None:
    """Update pyproject.toml as --update does, keeping it as it is offline."""
    try:
        releases = fetch_releases()
    except SystemExit as error:
        print(f"{error} Kept pyproject.toml's requires-python and classifiers.")
        return
    update(releases, None)


def free_threaded_mode(text: str, versions: list[str], *, test: bool, fmt: str) -> int:
    """List or test the free-threaded builds the Free Threading classifier calls for.

    Returns:
        The process exit code.

    """
    level = free_threading_level(text)
    builds = free_threaded(versions) if level else []
    if not test:
        emit(builds, fmt, "free_threaded", level >= REQUIRED_FREE_THREADING_LEVEL)
        return 0
    if not builds:
        print(
            "Nothing to test: free-threaded builds start at 3.14, which "
            "pyproject.toml's classifiers don't list."
            if level
            else "Nothing to test: pyproject.toml declares no free-threading "
            f"support with a `{CLASSIFIER}Free Threading :: N - Level` classifier."
        )
        return 0
    return run_tests(builds, gil_off=True)


def main() -> int:
    """Run the command-line interface.

    Returns:
        The process exit code.

    Raises:
        SystemExit: if pyproject.toml lists no Python version to test.

    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--update", action="store_true")
    mode.add_argument("--copy", action="store_true")
    mode.add_argument("--test", action="store_true")
    parser.add_argument("--pr-dir", type=Path)
    parser.add_argument("--exclude-running", action="store_true")
    parser.add_argument("--lowest-direct", action="store_true")
    parser.add_argument("--free-threaded", action="store_true")
    parser.add_argument("--format", choices=["json", "github", "azdo"], default="json")
    args = parser.parse_args()

    if args.update:
        update(fetch_releases(), args.pr_dir)
        return 0
    if args.copy:
        start_copy()
        return 0
    text = PYPROJECT.read_text(encoding="utf-8")
    requires_python = tomllib.loads(text)["project"]["requires-python"]
    versions = listed_versions(text)
    if not versions:
        raise SystemExit(f"pyproject.toml's classifiers list no {CLASSIFIER}3.X.")
    for message in untested_warnings(requires_python, versions):
        warn(message, args.format)
    if args.test and args.lowest_direct:
        return run_tests(versions[:1], lowest_direct=True)
    if args.free_threaded:
        return free_threaded_mode(text, versions, test=args.test, fmt=args.format)
    if args.test:
        return run_tests(versions)
    if args.exclude_running:
        running = "{}.{}".format(*sys.version_info[:2])
        versions = [v for v in versions if v != running]
    emit(versions, args.format)
    return 0


if __name__ == "__main__":
    sys.exit(main())
