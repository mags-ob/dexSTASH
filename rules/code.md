# rules/code.md: how dexSTASH's code, tests, specs and plans are built

The one home for building rules. [core.md](core.md) comes first and can never
be loosened. Personal preferences go in `rules/personal.md` (git-ignored; start
from [personal.example.md](personal.example.md)).

## Commands

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements/requirements.lock pytest
python -m pytest -q                              # the whole suite; no network needed
ruff check .                                     # settings in pyproject.toml
DEXSTASH_HTTPS_ONLY=0 uvicorn app.main:app --reload
python tools/demo_data.py                        # a demo collection to click around in
```

On Windows, set `PYTHONUTF8=1` first.

## Code

- **Where things are:** [app/README.md](../app/README.md), and the code map in
  [docs/map/](../docs/map/AGENTS.md) for what a change touches.
- **Stack:** no front-end framework and no JavaScript build step. CSS and
  JavaScript live in `app/static/css` and `app/static/js`, one file per
  template, linked through `asset()`. A new package is pinned in
  `requirements/requirements.lock`, has a reason in the pull request, works on
  a small home server (amd64 and arm64), and passes `pip-audit`.
- **Logic** lives in plain modules in `app/` that take a database connection.
- **Database:** a change is a new numbered `_step_N` in `app/db.py` that raises
  `LATEST`. Never change an existing step. Say so in the pull request's `Host:`
  line: a newer database refuses to start on older code.
- **Prices:** each source writes its quotes to `price_quotes`; `prices.resolve`
  works out the shown price, the average of a printing's sources, and each
  source keeps its own history.
- **Outside sites:** every request goes through `sites.client()`, where
  background requests take turns per site; never add a way around the queue.
- **Speed:** searches and page loads come first; slow work goes to a
  background worker.
- **Scale:** people scan whole binders at once, sometimes over 1,000 photos in
  one batch. Never cap a batch or an upload size without the maintainer's OK.
- **Style:** match the code around you: short functions, plain names, a
  docstring saying what a function gives back. Don't reformat lines you aren't
  changing. Everything the app shows, and every comment, is plain English.

## Tests

Tests sit with their area in `tests/` and never touch the network. Each
acceptance criterion maps to at least one test, and every bug fix gets a test
that fails without it. Never skip, disable or loosen a test to get green;
Linux-only behaviour is skipped on other systems, not removed.

## Specs, product and concepts

- Each part of the app has a spec in [docs/specs/](../docs/specs/README.md),
  started from [the spec template](../docs/specs/_template.md) and written from
  the current code the first time an issue touches that part. Update it in the
  same pull request, or say why it doesn't change.
- [docs/concepts.md](../docs/concepts.md) (terms, rules, assumptions) and
  [docs/product.md](../docs/product.md) (the brief) are living documents,
  updated in the pull request that changes them. Use the terms in
  `concepts.md` exactly. A guess goes under Assumptions, and you ask.
- Don't change what a term, rule or requirement means unless the issue's plan
  says so.
- Decisions worth keeping go in [docs/decisions/](../docs/decisions/README.md).

## Plans and wireframes

Every plan has a wireframe or mockup, at phone width, of each screen it adds or
changes, linked from the issue's Plan section (a linked page must open for
anyone), or "UI/UX: no screen changes". Exceptions are in
[work.md](work.md#go-in-practice). A plan with wireframes is a folder,
`docs/plans/<issue>-<short-name>/`, copied from
[the plan template](../docs/plans/_template/plan.md).

## Versions

`__version__` is in `app/__init__.py`. Only the release pull request changes it:
minor for a feature, patch for fixes only. `tools/release_image.py <tag>`
refuses a tag that differs from the version.

## The test copy

A pull request with the `test` label is built into the maintainer's test copy,
and every push rebuilds it.

- Before it goes there, update the branch from `main` (merge, never rebase)
  and rerun the tests. If it conflicts, tell the maintainer.
- While the maintainer is testing it, ask before pushing anything to it,
  merges from `main` included.

## Before you push

Hooks: `git config core.hooksPath tools/hooks`. `pre-commit` runs the scan
(secrets, personal words, the rules check and the link check); `pre-push` runs
ruff and the rules check, then gitleaks and pip-audit when installed, then the
tests.

Run `tools/scan.sh --branch` too. Fix any hit; never bypass it.

## Subagents

The validator and reviewer are modes of one assistant. Don't start subagents or
multi-agent workflows unless the maintainer asks.
