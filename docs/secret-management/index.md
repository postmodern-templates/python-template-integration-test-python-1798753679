# Secret Management

CI never keeps credentials in the repo: it reads them at run time from a secret store. This
project's CI reads the secrets below;
[Secrets and Tokens](../reference/token-permissions.md#secrets) says what each one is for and
how to get its value.

| Secret | Read by |
| --- | --- |
| `APPRISE_URL` | Monthly Maintenance, to notify when a template update is available |

## Where CI Reads Them

This project reads them from GitHub Actions secrets: see [Platform Secrets](platform-secrets.md).

## Keeping Secrets Out of the Repo

A [betterleaks](https://github.com/betterleaks/betterleaks) prek hook scans every file a commit
changes and stops the commit if it finds a credential. PR Validation runs the same hook on
every file a PR changes, so it also catches a commit made with `--no-verify`. The hook works
offline: it never sends a finding to a provider to check whether it's live.

To let a finding through, such as a fake key in a test, add `betterleaks:allow` anywhere on its
line, usually in a comment. Never allow a real credential: revoke it and remove it from the file.

GitHub also applies secret scanning with push protection, which blocks a push
containing a credential GitHub recognizes.
