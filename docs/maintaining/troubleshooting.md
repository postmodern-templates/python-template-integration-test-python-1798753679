# Troubleshooting

## Setup

**mise says the config isn't trusted.** mise won't read a `mise.toml` it hasn't been told to
trust. Run `mise trust` from the repo root, then `mise install`.

**Copier says the destination repository is dirty.** Copier won't copy over or update
uncommitted changes. Commit or stash them, then run it again.

## Releases

**No release PR opens.** In order of likelihood:

- Nothing since the last release bumps the version: `docs:` commits don't, and neither do
  `chore:` commits other than Renovate's. That's expected; see
  [Releasing](releasing.md).
- Actions isn't allowed to open pull requests. Enable **Allow GitHub
  Actions to create and approve pull requests**; see
  [Manual Repo Settings](../reference/manual-repo-settings.md).

**The release PR can't merge because its check never runs.** Each
push a bot makes to the release PR waits for someone to click **Approve and run workflow**; see
[Releasing](releasing.md).

## Dependencies

**Renovate doesn't update a dependency.** Renovate skips a release until it's 7 days old
(`minimumReleaseAge` in `renovate.json`), so a newer one waits for a later monthly window;
vulnerability fixes don't wait. Otherwise, run `mise run renovate-lookup` and check whether the
dependency appears, with the right version, in the `packageFiles with updates` log entry. If it
doesn't, Renovate can't see it; see
[Adding a Dependency or Tool](development.md#adding-a-dependency-or-tool). If it does, check
that the Renovate app has access to this repo.

**uv can't find a version that was just released.** `pyproject.toml`'s
`exclude-newer = "7 days"` hides every release younger than 7 days, so `uv add` and `uv lock`
fail with `filtered by exclude-newer` and name the release they skipped. Renovate raises a
vulnerability fix without waiting, so its `uv.lock` update fails the same way. To take that
release, exempt its package in `pyproject.toml`'s `[tool.uv]` table, with today's date
(`YYYY-MM-DD`), which admits every release uploaded before it:

```toml
exclude-newer-package = { <package> = "<today's date>" }
```

Then run `uv lock`, and remove the exemption once the release is 7 days old.

**CI fails with `<tool>@<version> is not in the lockfile`.** A pin in `mise.toml` or
`mise.ci.toml` changed without its lockfile, and CI installs with `--locked`. Run
`mise run lock`, then commit `mise.lock`, `mise.ci.lock`, and `.mise/locks/`.

## Template updates

**`copier update` fails while rendering your project's old version.** See
[Updating from the Parent Template](updating-from-template.md#troubleshooting).

**`copier update` says mise couldn't update its lockfiles.** The update locks every mise tool
after it merges, which fails while `mise.toml` or `mise.ci.toml` has a conflict, or without
mise installed. Resolve any conflict, then run `mise run lock` and commit the lockfiles with
the update.
