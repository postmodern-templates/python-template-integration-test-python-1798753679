# Secrets and Tokens

This page lists the credentials this project needs and why. No workflow needs a
Personal Access Token: CI runs as GitHub's built-in `GITHUB_TOKEN`, and repo setup uses your own CLI session.

## CLI Session

=== "GitHub"

    Repo setup (and, in Template projects, the integration test scripts) runs as whoever is
    logged in via `gh auth login`. That session needs the `repo` and `workflow` scopes, which
    `gh auth login` grants by default. Check with `gh auth status`.

## Secrets

CI reads each secret below. Store them as [Secret Management](../secret-management/index.md)
describes.

### APPRISE_URL

The Copier update check needs a secret named **APPRISE_URL**.
It's an [Apprise](https://github.com/caronc/apprise) URL for wherever the notifications should go:
email, Slack, Discord, ntfy, Pushover, or one of 80+ other services. Apprise's docs give each
service's URL format.
