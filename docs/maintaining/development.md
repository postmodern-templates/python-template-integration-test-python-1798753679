# Development

## Setup

1. Complete the [workstation prerequisites](../getting-started/prerequisites.md#workstation-prerequisites).
1. Clone the repo and, from its root, run:

    ```bash
    mise trust
    mise install
    ```

`mise install` installs every tool this project uses at its pinned version, from the download
and checksum `mise.lock` records for your platform, then installs
[prek](https://prek.j178.dev/)'s Git hooks: linters and formatters run on each commit, and
[committed](https://github.com/crate-ci/committed) checks each commit message. Formatting
fixes (whitespace, line endings, final newlines, and Ruff's and Tombi's formatting) join the
commit that triggered them. Any other fix stops the commit, and then every fix stays unstaged
for you to review and stage. To run every hook against the whole repo:

```bash
mise x -- prek run -c .config/prek.toml --all-files
```

## Branching

This project uses GitHub Flow: one long-lived branch, `main`, plus a short-lived branch for each
change. [Branching](branching.md) covers the workflow, including maintenance lines for older
majors.

## Commits and Pull Requests

Commit messages and PR titles follow [Conventional Commits](https://www.conventionalcommits.org/)
(`type: summary`). The type decides the next version bump; see [Releasing](releasing.md).

PR Validation checks that the PR title is a Conventional Commit, except on Renovate's PRs, whose
titles can run past the length limit. It also runs the prek hooks against every file the PR
changes, or against every file when the PR changes a mise config or anything under `.config/`,
since a new tool version or setting can fail files the PR doesn't touch. The lychee link check
is the exception: it checks every file only when the PR changes lychee's pin or
`.config/lychee.toml`, so an outage on an unrelated linked site can't fail the PR. Monthly
Maintenance checks every link. PRs are squash-merged, so the PR title becomes the
commit message on `main`.

## Tasks

Run any of these with `mise run <task>`.

| Task | What it does |
| ---- | ------------ |
| `copier-update` | Pulls in the latest parent template changes, or with `--within-major` the latest in the parent's current major; see [Updating from the Parent Template](updating-from-template.md) |
| `set-lifecycle` | Changes only the `lifecycle` answer, without pulling in a template update |
| `start-release-line` | Starts a maintenance line for an older major, as in `mise run start-release-line 1`; see [Maintenance Lines](branching.md#maintenance-lines) |
| `docs-server` | Serves these docs locally with live reload |
| `provision-secrets` | Sets the secrets CI needs, via masked prompts; see [Platform Secrets](../secret-management/platform-secrets.md) |
| `renovate-lookup` | Runs Renovate locally in dry-run mode to show what it detects, without pushing anything; see [Adding a Dependency or Tool](#adding-a-dependency-or-tool) |
| `test` | Runs the tests with pytest, in uv's `.venv`; arguments pass through to pytest, as in `mise run test -k version` |
| `test-all` | Runs the tests on each Python version `pyproject.toml`'s classifiers list, as PR Validation does, downloading each through uv |
| `test-dist` | Builds the sdist and wheel into `dist/`, then runs the tests against the installed wheel and each command it installs with `--help` |
| `test-free-threaded` | With a Free Threading classifier in `pyproject.toml`, runs the tests on the free-threaded build of each listed version from 3.14 up, with the GIL off, as PR Validation does |
| `test-lowest` | Runs the tests on the oldest listed Python with each direct dependency at the lowest version `pyproject.toml` allows, as PR Validation does, leaving `uv.lock` alone |
| `type-check` | Type-checks `src/` and `tests/` with ty |

## Command-Line Interface

`src/python_template_integration_test_python_1798753679/cli.py` defines the `python-template-integration-test-python-1798753679` command with
[cyclopts](https://cyclopts.readthedocs.io/), which reads each command's options from its
function's signature and its help from the docstring. Add a command with `@app.command`. To
run it from the clone:

```sh
uv run python-template-integration-test-python-1798753679 --help
```

Installing the package puts the command on `PATH`, and `python -m python_template_integration_test_python_1798753679`
runs it too. `tests/test_cli.py` calls `app` with `result_action="return_value"`, so a
command returns instead of exiting the test.

## Free-Threaded Python

`pyproject.toml`'s `Programming Language :: Python :: Free Threading :: <level>` classifier
declares how far the package supports free-threaded Python, and PR Validation follows it. With
the classifier, PR Validation runs the tests on the free-threaded build of each listed version
from 3.14 up, with `PYTHON_GIL=0`, so an extension that doesn't declare support can't turn the
GIL back on. From `3 - Stable` up, a failure blocks the merge; below that, it shows as a
warning. Without the classifier, the job skips. To change the level, edit the classifier or
remove it. The [Python Free-Threading Guide](https://py-free-threading.github.io/porting/)
defines each level:

| Level | Meaning |
| --- | --- |
| `1 - Unstable` | For experimentation and feedback only |
| `2 - Beta` | Supported, though its constraints and limitations may be documented incompletely |
| `3 - Stable` | Supported for production use, with multithreaded use tested and thread-safety issues documented |
| `4 - Resilient` | Fully supported and fully thread-safe |

The tests run one at a time on one thread, so they catch code that breaks without the GIL, not
a race between threads. Before declaring `3 - Stable`, add tests that call the package from
several threads at once; the guide's
[testing page](https://py-free-threading.github.io/testing/) covers how.

## Adding a Dependency or Tool

Pin every dependency to an exact version, never a range, `latest`, or an unversioned install
script, so every contributor and CI run gets the same one and Renovate can propose each bump.
Where it goes depends on what it is:

- **Command-line tools** (linters, formatters, build and release tools): add them to `mise.toml`,
  or `mise.ci.toml` if only CI needs them, then run `mise run lock` and commit `mise.lock`,
  `mise.ci.lock`, and `.mise/locks/` with the pin: CI installs with `--locked`, which fails on a
  pin they lack. Give a Python tool its extra packages with `with`, not `uvx_args`, which mise
  can't lock.
- **Libraries and packages**: declare them in the language's own manifest or lockfile. Renovate
  detects [many of these](https://docs.renovatebot.com/modules/manager/) natively, but not every
  ecosystem or file format. For this package, run `uv add <package>` for a runtime dependency or
  `uv add --dev <package>==<version>` for a development one, and commit `pyproject.toml` and
  `uv.lock`. A runtime dependency takes a range, such as `>=2.1`, since an exact pin would
  conflict with other packages installed beside this one; `uv.lock` still pins its exact version
  for development and CI.
- **Git hooks**: add a `local` hook to `.config/prek.toml` whose `entry` runs a tool pinned in
  `mise.toml`, not a remote hook repo or `additional_dependencies`. Renovate can't read
  `prek.toml` yet ([renovatebot/renovate#42254](https://github.com/renovatebot/renovate/pull/42254)),
  so it would never update those pins.

Then:

1. **Confirm Renovate detects it.** Run `mise run renovate-lookup` and check that the dependency
   appears, with the right version, in the `packageFiles with updates` log entry. Renovate skips
   an unsupported manifest, and a custom manager regex that captures too much, without an error.
1. **Add a custom manager if it doesn't.** A regex entry under `customManagers` in
   `renovate.json` can track a version Renovate can't find on its own, such as one inside a
   script.
1. **Group duplicates.** If one dependency is pinned under two names (for example, as a mise tool
   and as a CI step), a `packageRules` entry with a shared `groupName` bumps both in one PR.
1. **Join a shared group.** Add a new linter to the `linters` rule in `renovate.json`, so its
   minor and patch updates share one PR with the other linters'.
1. **Explain any gap.** If a dependency has no trackable version source at all, say why in a
   comment next to where it's installed.

### Abandoned Dependencies

Renovate proposes new versions, but an abandoned dependency never has one. On the 1st of each
month, Monthly Maintenance looks up every dependency with Renovate and flags each one that looks
abandoned:

| Finding | Source |
| --- | --- |
| Its GitHub repository is archived | The GitHub API, for the repository Renovate names as its source |
| It's deprecated | The registry's deprecation notice, such as npm's |
| It has had no release for a year | Renovate's `abandonmentThreshold`, set by the `abandonments:recommended` preset in `renovate.json` |

A dependency gets one finding, the first in the table that applies, listing the files that use
it.

Monthly Maintenance's Abandoned Dependencies job opens an issue for each
finding, and closes it once the finding no longer holds or the dependency is gone. Close an issue
yourself to keep a dependency as it is; the job won't open another for the same finding. The job's
summary lists what it checked, and the job fails when it can't check a repository or look up a
dependency, leaving those dependencies' issues open. The Dependency Dashboard lists abandoned
dependencies too.

## Documentation

Docs live in `docs/` and are built with [Zensical](https://zensical.org/). Add every new page to
`nav` in `zensical.toml`.
