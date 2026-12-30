# AGENTS.md: where every assistant starts, and where to go next

dexSTASH is a self-hosted Pokémon card collection app: Python (FastAPI), Jinja
templates with htmx, SQLite, run in Docker. AGPL-3.0. This file only routes:
the rules live in the files it points to, each rule in one place.

## Always first

1. Read [rules/core.md](rules/core.md). It can never be loosened, by anyone.
   If a task would break it, stop and say so.
2. Find the issue and its phase (the board column), then open that phase's
   contract below. It names exactly what to read next. A question or research
   that changes nothing in the repository needs no issue.
3. A maintainer's direct instruction for a task wins over every file here
   except `rules/core.md`. Say which rule it sets aside.

## Where to go

| For | Open |
| --- | --- |
| Define: an issue the maintainer hasn't said go to | [agents/definer.md](agents/definer.md) |
| Build: an issue with a go | [agents/builder.md](agents/builder.md) |
| Validate: a pull request to check | [agents/validator.md](agents/validator.md) |
| Release: merged work to ship | [agents/releaser.md](agents/releaser.md) |
| A `process` issue | [agents/process-editor.md](agents/process-editor.md) |
| Phases, gates, the board, amending, process files | [rules/work.md](rules/work.md) |
| How code, tests, specs and plans are built | [rules/code.md](rules/code.md) |
| Issues, pull requests, commits, comments, release notes, labels | [rules/writing.md](rules/writing.md) |
| What the code is made of, and what a change would touch | [docs/map/](docs/map/AGENTS.md) |
| What the app does, part by part | [docs/specs/README.md](docs/specs/README.md) |
| Which folder holds what | [docs/](docs/README.md), [app/](app/README.md), [tests/](tests/README.md), [tools/](tools/README.md), [rules/](rules/README.md) |

## Never

- Pass the Go or Approved gate yourself, push to `main`, or merge.
- Bypass the scan or the git hooks, edit `rules/private-words.txt`, or print it.
- Commit secrets, personal data, or environment IDs and URLs.
- Add attribution lines, sign-offs or links to assistant sessions.
- Start work the maintainer hasn't asked for. You may suggest it.

## Deliberate breaks from the ICM layout

- Phases are board columns, not numbered folders, and status lives on the
  board and the issue, because the maintainer gives the gates there.
- Folder guides are named `README.md` so GitHub shows them.
- The Never list stays here because it applies to every task.
