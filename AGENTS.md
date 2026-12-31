# Notes for AI Agents

## Git workflow

- Write commit messages as `type: summary` (Conventional Commits, enforced by
  `.config/committed.toml`), with the subject at most 72 characters. Add a short body only
  when it explains rationale the diff doesn't show.

## Renovate `schedule` cron syntax is not standard cron

Renovate's `schedule` option (in `renovate.json`)
looks like 5-field cron, but Renovate reads it differently on every platform:

- The minutes field **must** be `*`. Renovate has no minute-level granularity, and a schedule
  that restricts minutes is invalid.
- A schedule defines an allowed **time window**, not a trigger time. Renovate runs on its own
  polling cadence, outside this project, and acts only inside the window. The Mend-hosted app
  runs every few hours, so it can skip a one-hour window entirely; keep the window a full day.

So `"* * 1 * *"` is the correct form for "once a month, on the 1st". Don't change it to
`"0 0 1 * *"`: that restricts the minutes field, which Renovate rejects.

Reference: <https://docs.renovatebot.com/key-concepts/scheduling/>

## Tooling

`mise.toml` pins every dev tool; run them as `mise x -- <tool>`, not from `PATH`. prek's Git
hooks (`.config/prek.toml`) run the linters and formatters on every commit and check the commit
message. Fix what they report instead of bypassing them with `--no-verify`.

## Python

uv manages the package's environment and dependencies. Run the tests with `mise run test` and
the type checker with `mise run type-check`; both run in `.venv` through `uv run --locked`.
pytest runs in strict mode with warnings as errors: register each custom marker under
`markers`, and fix a warning instead of hiding it; if a dependency's warning can't be fixed
yet, add a targeted `ignore:` entry after `"error"` in `filterwarnings`.
Add a dependency with `uv add`, never by editing `pyproject.toml` alone, and commit `uv.lock`
with it: CI installs with `--locked`, which fails on a stale lockfile. Pin a development
dependency exactly (`uv add --dev <package>==<version>`); give a runtime one a range, whose
lower bound is the oldest version the code works with, which `mise run test-lowest` checks. `[tool.uv]`'s `exclude-newer` hides
releases younger than 7 days, so a release that new needs an `exclude-newer-package`
exemption; never remove the setting. PR Validation tests on each Python version that
`pyproject.toml`'s classifiers list (`Programming Language :: Python :: 3.X`), as
`mise run test-all` does locally, so code must run on the oldest of them. Monthly Maintenance's PR keeps those classifiers to the versions python.org
maintains, and `requires-python`'s lower bound at the oldest; don't edit either by hand.

`docs/reference/api.md` renders the package's public API from its docstrings with
mkdocstrings, so write a Google-style docstring (`Args:`, `Returns:`, `Raises:`) for each
public module, class, and function.

The command-line interface is in `src/python_template_integration_test_python_1798753679/cli.py`, built with cyclopts: add a
command as a function decorated with `@app.command`, with type-annotated parameters and a
docstring with an `Args:` section, which cyclopts turns into its options and help. Test it by
calling `app([...], result_action="return_value")`, which returns instead of exiting.

## Managed files

Tooling writes these; don't edit them by hand:

- `.config/copier-answers.yml`: Copier's record of this project's answers.
- `CHANGELOG.md` and `.config/knope-current-version.json`: Knope updates both when it prepares
  a release, along with the version in `pyproject.toml` and `uv.lock`.
- The README's lifecycle notice: set by the `lifecycle` answer; change it with
  `mise run set-lifecycle`.

Files from the parent template change through `mise run copier-update`, which never overwrites
a local edit. It diffs renders of the old and new template versions and merges that diff three
ways with this project's local changes. A local edit survives every update; only a parent
change to the same or adjacent lines touches it, and that surfaces as a conflict to resolve,
not a silent loss. Check Copier's docs before asserting how an update treats a file; don't
reason from memory.

An update can add questions. **Ask the user to answer each one; never accept a default for
them.** Don't pass `--defaults` to an update. Before committing one, treat each answer it added
to `.config/copier-answers.yml` as a new question: show the user its help text and default
from the parent template's `copier.yml`, and confirm it. If they choose differently, rerun the
update with `-d <question>=<answer>`.

When an update changes `.github/settings.yml`, tell the user to run `mise run
sync-repo-settings` once it's merged to `main`, and repeat it in your summary of the update.
Applying the file needs their admin access and shows them the changes to approve, so leave it to
them.

## Documentation

Docs live in `docs/` and are built with Zensical. Add every new page to `nav` in
`zensical.toml`.
