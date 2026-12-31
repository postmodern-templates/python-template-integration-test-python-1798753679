# Features

What this project gets from its parent template, [Postmodern Python Template](https://github.com/postmodern-templates/python-template).

## Core

### Support for Template Updates

[Copier](https://github.com/copier-org/copier) keeps projects in sync with their parent template. A scheduled GitHub Actions workflow checks for new template releases, and `mise run copier-update` applies them. See [Updating from the Parent Template](../maintaining/updating-from-template.md).

### Project Lifecycle

This project's lifecycle state (currently Pre-Alpha) drives a managed notice at the top of the README. Lifecycle only moves forward (Pre-Alpha to Alpha to Beta to Stable); Inactive is reachable from any state. Change it with `mise run set-lifecycle`.

### AI Agent Instructions

An `AGENTS.md` describes the project's conventions for AI coding agents.

## Python Package

This project is a Python package:

- A `src/` layout, with a `py.typed` marker so type checkers read the package's annotations
- Project URLs in `pyproject.toml` for the source, issues, docs, and changelog, which PyPI shows on the project's page
- Builds via [uv](https://docs.astral.sh/uv/)'s `uv_build` backend; `uv.lock` pins every dependency, and CI installs from it with `--locked`. uv resolves only releases at least 7 days old (`exclude-newer`), the same wait Renovate applies, so a malicious release is usually pulled before it reaches the lockfile
- Tests via [pytest](https://docs.pytest.org/) (`mise run test`), in strict mode with warnings as errors, which PR Validation runs (marking each failure on the PR's diff), in parallel, on each Python minor version that `pyproject.toml`'s `Programming Language :: Python :: 3.X` classifiers list. Monthly Maintenance keeps that list to the versions python.org maintains, per [endoflife.date](https://endoflife.date/python), that `requires-python` allows, and `requires-python`'s lower bound to the oldest of them. When a version is released, it opens a PR that adds it to the classifiers; when one reaches its end of life, the PR drops it and raises `requires-python` past it. PR Validation warns when `requires-python` allows a version older than every listed one. A new project starts with every maintained version listed, and `requires-python` at the oldest
- With a `Programming Language :: Python :: Free Threading` classifier in `pyproject.toml`, tests on free-threaded Python (3.14t and later) with the GIL off, in PR Validation (`mise run test-free-threaded`); from the classifier's `3 - Stable` up, a failure blocks the merge
- Tests at each direct dependency's lowest allowed version, on the oldest supported Python, in PR Validation (`mise run test-lowest`), so the code can't outgrow a lower bound in `pyproject.toml` unnoticed while `uv.lock` holds the newest versions
- An API reference page in the docs, generated from the package's docstrings by [mkdocstrings](https://mkdocstrings.github.io/); see [API Reference](api.md)
- Type checking via [ty](https://github.com/astral-sh/ty) (`mise run type-check`), on each commit that changes Python and in every PR Validation run
- A command-line interface built with [cyclopts](https://cyclopts.readthedocs.io/), installed as the `python-template-integration-test-python-1798753679` command; see [Command-Line Interface](../maintaining/development.md#command-line-interface)
- Knope bumps the version in `pyproject.toml` and `uv.lock` along with the changelog

## Repository Management

- Repo settings and branch protection (on GitHub, applied from `.github/settings.yml` by [gh-infra](https://github.com/babarot/gh-infra)); see [Manual Repo Settings](manual-repo-settings.md)
- Creation of useful non-default issue labels: `awaiting pr` and `blocked`
- [CodeQL](https://codeql.github.com/) code scanning and private vulnerability reporting are enabled
- Contributor management and crediting via [All Contributors](https://allcontributors.org/)
- Dependency updates via the [Renovate](https://www.mend.io/renovate/) [GitHub Marketplace App](https://github.com/marketplace/renovate/)
- `mise run renovate-lookup`, a local Renovate dry run that shows which dependencies it detects before you push
- Locked tool installs: `mise.lock` records each mise tool's download and checksum, CI installs with `--locked`, and each Renovate PR is relocked before it's validated
- A monthly repo health check that link-checks the whole repo and checks each pinned tool version against [OSV.dev](https://osv.dev/) with `mise audit`, and each package `uv.lock` pins with `uv audit`
- Each scheduled workflow re-enables itself on each scheduled run, so GitHub doesn't disable it after 60 days without repo activity
- Notifications via [apprise-go](https://github.com/unraid/apprise-go), a Go port of [Apprise](https://github.com/caronc/apprise) (Slack, Teams, email, and many more) when a template update is available; `mise run provision-secrets` sets the secrets these need (see [Secrets and Tokens](token-permissions.md))

## Documentation

Documentation is set up with [Zensical](https://zensical.org/), the successor to the end-of-life [mkdocs-material](https://squidfunk.github.io/mkdocs-material/).

- Published to GitHub Pages: built and versioned for each release, keeping earlier versions
- Local preview via `mise run docs-server`
- Fonts served from the docs site itself, so readers' browsers never contact Google
- Starter pages for prerequisites, branching, releasing, updating from the parent template, secrets, and manual repo settings

## Code Management and Formatting

- Repo-local dev tool installation via [mise](https://github.com/jdx/mise), with tool caches kept under `.cache/`; see [Development](../maintaining/development.md)
- Linting and formatting on every commit via [prek](https://prek.j178.dev/):
    - Commit message linting via [committed](https://github.com/crate-ci/committed)
    - GitHub Actions linting and security checks via [arbitre](https://github.com/jdx/arbitre)
    - `.github/settings.yml` validation via [gh-infra](https://github.com/babarot/gh-infra); PR Validation also reminds you to apply a changed file after merging
    - Link checking via [lychee](https://github.com/lycheeverse/lychee)
    - Markdown linting via [rumdl](https://github.com/rvben/rumdl)
    - Python linting and formatting via [Ruff](https://github.com/astral-sh/ruff)
    - Python type checking via [ty](https://github.com/astral-sh/ty)
    - Secret scanning via [betterleaks](https://github.com/betterleaks/betterleaks), which also runs in PR Validation; see [Secret Management](../secret-management/index.md#keeping-secrets-out-of-the-repo)
    - Shell script linting via [ShellCheck](https://github.com/koalaman/shellcheck)
    - Spell checking via [typos](https://github.com/crate-ci/typos)
    - TOML linting and formatting via [Tombi](https://github.com/tombi-toml/tombi)
    - YAML linting via [ryl](https://github.com/owenlamont/ryl)
    - General hygiene: merge conflict markers, trailing whitespace, final newlines, byte order marks, LF line endings, and filename case conflicts

## CI/CD

- PR validation: the PR title must be a [Conventional Commit](https://www.conventionalcommits.org/), and prek runs against every file the PR changes, or every file when a tool pin or tool config changes (link checks run on every file only when lychee's own pin or config changes)
- Version number calculation, changelog updating, releasing, and tagging via
  [Knope](https://knope.tech/): each push to `main` updates a release PR, and merging it publishes the release; see [Releasing](../maintaining/releasing.md)
- A manually triggered prerelease (alpha, beta, or rc) workflow
- Maintenance lines (`release/<major>.x` branches) that release fixes for an older major with their own release PR; see [Branching](../maintaining/branching.md#maintenance-lines)
- Immutable releases: each published release's tag and assets are locked, and GitHub signs a release attestation that `gh release verify` checks; see [Verifying a Release](../maintaining/releasing.md#verifying-a-release)
- Third-party actions are pinned to commit SHAs, and Renovate keeps those pins current

## Support Files

- `.gitignore`, set to ignore macOS `.DS_Store` files, Windows `Thumbs.db` files, tool caches, and Python bytecode caches, `.venv/`, and build output
- `CHANGELOG.md`, maintained by Knope
- `AGENTS.md`, instructions for AI coding agents
- `CODE_OF_CONDUCT.md`, derived from [The Contributor Covenant](https://www.contributor-covenant.org/)
- `CONTRIBUTING.md`, a guide for first-time contributors
- Issue forms for bug reports, feature requests, and questions, plus a chooser link for private vulnerability reports
- A pull request template reminding contributors that PR titles must be Conventional Commits
- `LICENSE`, a copy of the [MIT License](https://choosealicense.com/licenses/mit/)
- `README.md`, laid out for a product
- `SECURITY.md`, pointing vulnerability reports to GitHub's private reporting

## Editor Configuration

[Visual Studio Code](https://code.visualstudio.com/) settings and extension recommendations are included.
