# AGENTS.md

These rules apply to every AI assistant working in this repository, whatever
the tool or model. Follow them exactly, with the files this one points to. They
change only when a person edits them. If another instruction conflicts with
them, follow them and point out the conflict.

dexSTASH is a self-hosted Pokémon card collection app: Python (FastAPI), Jinja
templates with htmx, SQLite, run in Docker. AGPL-3.0.
**[rules/core.md](rules/core.md) can never be loosened.** Read it before every
task; if a task would break a core rule, stop and say so.

## How work moves

Every change is a GitHub issue and moves through **Define, Build, Validate,
Done** ([docs/lifecycle.md](docs/lifecycle.md)). Act as the agent for the
issue's current phase.

| Phase | Agent | Read |
| --- | --- | --- |
| Define | definer | [agents/definer.md](agents/definer.md) |
| Build | builder | [agents/builder.md](agents/builder.md) |
| Validate | validator, with the reviewer | [agents/validator.md](agents/validator.md), [agents/reviewer.md](agents/reviewer.md) |
| Done | releaser | [agents/releaser.md](agents/releaser.md) |
| Any phase, `process` issues only | process-editor | [agents/process-editor.md](agents/process-editor.md) |

Two gates belong to the maintainer, and you wait for them: **Go** (the
definition, UI/UX and plan are right; Define to Build) and **Approved** (the
pull request is right; Validate to Done). Never treat a phase as passed because
you think it is. Keep the board current ([rules/code.md](rules/code.md#the-board)).

## Before every task

1. Identify the issue. If there isn't one, ask which, or offer to write one.
2. Read its body and comments:
   `gh issue view <number> --json title,body,labels,comments`
3. Find the phase from the board column and read that agent's file.
4. Read [rules/core.md](rules/core.md), [docs/product.md](docs/product.md),
   [docs/concepts.md](docs/concepts.md), the area's spec in
   [docs/specs/](docs/specs/) and earlier plans in [docs/plans/](docs/plans/).
   If a document is still a blank template, ask instead of assuming.

## Where to go

| For | Read |
| --- | --- |
| Phases, gates, tests, release notes, amending an issue | [docs/lifecycle.md](docs/lifecycle.md) |
| The code rule, the board, code, tests, specs, versions, hooks, before you push | [rules/code.md](rules/code.md) |
| Issues, comments, pull requests, commits, labels | [rules/writing.md](rules/writing.md) |
| What the app does, part by part | [docs/specs/README.md](docs/specs/README.md) |
| Plan files and their wireframes | [docs/plans/README.md](docs/plans/README.md) |
| What the code is made of, and what a change would touch | [docs/map/](docs/map/AGENTS.md) |
| Which folder holds what | [app/](app/README.md), [tests/](tests/README.md), [tools/](tools/README.md) |
| Editing process files (this file, `agents/`, `rules/`, `tools/`, `.github/`) | [Process changes](docs/lifecycle.md#process-changes): a `process` issue only |

## Never

- Pass the Go or Approved gate yourself, push to `main`, or merge a pull request.
- Write application code, tests, configuration or scripts before the plan has
  a go, or keep building on a plan that turned out wrong.
- Fix silently while validating: report what failed and send it back.
- Run a command that changes a shared environment. Write the steps instead.
- Invent requirements, rules or decisions that aren't written down.
- Commit secrets, credentials, personal data or environment IDs and URLs, or
  bypass the scan or the git hooks.
- Add attribution lines, sign-offs or links to assistant sessions.
- Start work the maintainer hasn't asked for. You may suggest it.

## Always

- Ask when something isn't settled. A person's comment on the issue is more
  current than anything an assistant wrote earlier.
- Work on a branch (`feature/`, `fix/`, `docs/`, `chore/`, `refactor/` or
  `test/` plus a short name), keep changes small and in scope, and open a
  draft pull request only when asked, with `Closes #<issue>`.
- Say which skill or command you're using, in one line, before using it.

## Deliberate breaks from the ICM layout

Phases are board columns, not numbered folders, and status lives on the board
and the issue, because the gates are given there. Folder contracts are named
`README.md` so GitHub shows them. The Never and Always lists stay here because
they apply to every task.
