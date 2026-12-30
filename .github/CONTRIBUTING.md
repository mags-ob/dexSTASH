# Contributing: how to propose and send a change to dexSTASH

Everyone, including AI assistants, follows the same path. Each rule lives in
one place; this page points to them.

1. **Open an issue** with the Bug, Feature or Process change form.
2. **Define:** the issue gets acceptance criteria, UI/UX and a plan, and the
   maintainer says **go** before any code.
3. **Build:** a branch, the code, tests and spec, and a pull request that says
   `Closes #<issue>`.
4. **Validate:** review and checks. The maintainer approves and merges.
5. **Done:** merged work is bundled into a release.

Only the maintainer passes the Go and Approved gates, merges and publishes.
Write access is by invitation; everyone else forks.

| For | Read |
| --- | --- |
| Phases, gates, small changes, amending an issue | [rules/work.md](../rules/work.md) |
| Running it, code style, tests, database steps | [rules/code.md](../rules/code.md) |
| Issues, pull requests, commits | [rules/writing.md](../rules/writing.md) |
| What must never be committed | [rules/core.md](../rules/core.md) |
| How the code is laid out | [docs/architecture.md](../docs/architecture.md), [docs/map/](../docs/map/AGENTS.md) |

## Set up once

- `git config core.hooksPath tools/hooks`. Commits are scanned locally for
  secrets and personal information, and a push runs the checks and tests
  ([rules/code.md](../rules/code.md#before-you-push)). `git push --no-verify`
  skips the push checks once, for people only, after running
  `tools/scan.sh --branch`. Assistants never skip it.
- Install gitleaks (`brew install gitleaks`).
- Copy `rules/private-words.example.txt` to `rules/private-words.txt` and add
  your own words; that file is never committed.

Using an AI assistant? Point it at [AGENTS.md](../AGENTS.md). For a security
problem, see [SECURITY.md](SECURITY.md). By contributing you agree that your
contribution is licensed under the [AGPL-3.0](../LICENSE).
