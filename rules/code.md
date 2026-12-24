# rules/code.md: how work is built: gates in practice, code, tests and docs

The project rules for building dexSTASH, moved here from `AGENTS.md` so the entry
file stays a short router. They bind every assistant the same way.
[core.md](core.md) comes first and can never be loosened.

## The board

You keep the board current: move the card to Build once the maintainer has said
go, to Validate when the pull request is ready for review, and to Done once the
maintainer has approved or merged. Say in the thread or on the issue which card
you moved.

## The code rule

Write or change application code, tests, configuration or scripts only after
the issue's plan has a **go** from the maintainer (the card is in Build).

If a `small` issue says so, the issue body counts as its plan, and the
maintainer's go is still required.

If the plan turns out wrong while building, stop. Update the issue's Plan
section and get a new go before changing more code.

If the maintainer says a change can join an existing open issue, amend that
issue instead of opening a new one
([docs/lifecycle.md](../docs/lifecycle.md#amending-an-issue)). The amendment
needs a go before its code; keep the same branch and pull request.

## Validate never fixes silently

Validation reports problems; it does not quietly fix them. Comment what
failed, then send a code fix back to Build, or the plan back to Define.

## Scope

- Open a pull request as a draft, only when asked, with `Closes #<issue>`
  (one issue per pull request unless the maintainer groups them).
- Keep changes small and in scope. List anything outside the plan in the pull
  request. To add something, ask whether to amend the issue or open a new one.

## Project

[core.md](core.md) (nothing personal, no secrets, respect data sources,
licence and credit, people's data stays theirs) is edited only by the
maintainer. Personal preferences go in `rules/personal.md` (git-ignored; start
from [personal.example.md](personal.example.md)).

- **Commands:**
  ```sh
  python3 -m venv .venv && . .venv/bin/activate
  pip install -r requirements/requirements.lock pytest
  python -m pytest -q                              # the whole suite; no network needed
  ruff check .                                     # settings in pyproject.toml
  DEXSTASH_HTTPS_ONLY=0 uvicorn app.main:app --reload
  python tools/demo_data.py                        # a demo collection to click around in
  ```
  On Windows, set `PYTHONUTF8=1` first.
- **Where things are:** `app/routes/` pages (one module per topic) and
  `app/web.py` (shared); `app/db.py` numbered database steps; `app/schema.sql`
  your own data; `app/catalog.sql` data that can be downloaded again;
  `app/prices.py` (`resolve`) is the only place a shown price is worked out;
  `app/sites.py` is the only way to reach another site; `docs/specs/` specs;
  `tests/`; `tools/` helper scripts.
- **Stack:** no front-end framework and no JavaScript build step. CSS and
  JavaScript live in `app/static/css` and `app/static/js`, one file per
  template, linked through `asset()`. New packages are pinned in
  `requirements/requirements.lock`, need a reason in the pull request, must work on a
  small home server (amd64 and arm64), and must pass `pip-audit`.
- **Code:** logic lives in plain modules in `app/` that take a database
  connection. A database change is a new numbered `_step_N` in `app/db.py` that
  raises `LATEST`; never change an existing step, and say so at the top of the
  pull request (a newer database refuses to start on older code). Each price
  source writes its quotes to `price_quotes`; the main price is the average of
  a printing's sources, and each source keeps its own history. Searches and
  page loads come first; slow work goes to a background worker. Every request
  to another site goes through `sites.client()`, where background requests
  take turns per site at a rate that never slows the pages down; never add a
  way around the queue. Match the code
  around you: short functions, plain names, a docstring saying what a function
  gives back. Don't reformat lines you aren't changing. Everything the app
  shows is plain English, and comments explain why, in plain English.
- **Tests:** tests sit next to the tests for their area in `tests/` and never
  touch the network. Each acceptance criterion maps to at least one test. Never
  skip, disable or loosen a test to get green; Linux-only behaviour is skipped
  on other systems, not removed.
- **Specs:** each part of the app has a spec in [docs/specs/](../docs/specs/README.md).
  Update it in the same pull request, or say in the pull request why it
  doesn't change. A spec is written from the current code the first time an
  issue touches that part.
- **Plans:** every plan has a wireframe or mockup of each screen it adds or
  changes, at phone width, linked or attached in the issue's Plan section (a
  linked page must open for anyone). No screen changes: "UI/UX: no screen
  changes". A plan with wireframes is a folder,
  `docs/plans/<issue>-<short-name>/plan.md` with its pictures in `wireframes/`
  beside it, so the design work stays with its plan. Older wireframes stay in
  `docs/specs/wireframes/`, because issues link there.
- **Versions:** `__version__` in `app/__init__.py`, at 0.x until the first
  public release (1.0.0). The releaser raises it in a release pull request
  (changelog and version only, on `chore/release-x-y-z`), minor for a feature,
  patch for fixes only. The maintainer merges it and tags `vX.Y.Z`;
  `tools/release_image.py <tag>` refuses a tag that differs from the version.
  No other pull request changes the version.
- **Hooks:** `git config core.hooksPath tools/hooks`. `pre-commit` runs the
  scan; `pre-push` runs ruff and the rules check, then gitleaks and pip-audit when
  installed, then the tests.
- **Project scan:** `tools/project-scan.sh` runs `tools/check_rules.py`
  (personal paths, e-mails, DuckDNS names, files that must never be committed,
  private words, commit authors).
- **Subagents:** the validator and reviewer are modes of the one assistant. Don't
  start subagents or multi-agent workflows unless the maintainer asks.
- **Project labels:** see [docs/github-setup.md](../docs/github-setup.md#project-labels).

## Concepts, product and specs

- [docs/concepts.md](../docs/concepts.md) holds the shared terms, rules,
  constraints and assumptions. [docs/product.md](../docs/product.md) holds the
  product brief. Both are living documents: update them as the solution
  changes, with no approval step beyond the normal pull request review.
- Use the names in `concepts.md` exactly. When something isn't written down
  and you have to guess, record it under Assumptions and ask the maintainer
  rather than treating it as settled.
- Don't rewrite a term, rule or requirement in a way that changes what the
  product does without it being in the issue's plan.
- [docs/specs/](../docs/specs/) holds what the app does. Update the spec in the
  same pull request as the code.
- Put decisions worth keeping in [docs/decisions/](../docs/decisions/).

## Before you push

Run `tools/scan.sh --branch` (secrets and personal words, all local, plus the
project scan if there is one). Fix any hit. Never bypass the scan or the git hooks (no `--no-verify`), edit `rules/private-words.txt`, or print its
contents. There are no other required checks; the Validate checklist is
advisory ([docs/lifecycle.md](../docs/lifecycle.md)).
