# rules/writing.md: how issues, pull requests, commits, comments and release notes are written

The one home for anything people read on GitHub or in the app's release notes.

## Issues

- Short and plain, easy to skim: a few lines per section, about a minute to
  read. Definition, acceptance criteria, UI/UX and a short Plan section live in
  the body; the go and approval are given there.
- Detail an assistant needs goes in the plan file
  ([docs/plans/](../docs/plans/README.md)), linked from the Plan section.
- Ask the maintainer before opening any issue. Suggest it; fold related work
  into an open issue when the maintainer agrees
  ([amending](work.md#amending-an-issue)).
- Every issue keeps exactly one of `bug`, `feature` or `process`.

## Reports and comments

Say what happened, what's next and who needs to act, on the issue or pull
request. If your tool adds attribution to comments, report in the maintainer's
chat instead. Logs and test output go in the plan file, never on GitHub.

## Pull requests

- A draft, opened only when asked, with `Closes #<issue>` (one issue per pull
  request unless the maintainer groups them). The builder hands off a draft;
  the maintainer marks it ready, or an assistant does when asked.
- The [template](../.github/pull_request_template.md) is the Validate
  checklist. Tick an item only when fully done; otherwise "Partly", "Not done"
  or "N/A" and a few words why.
- The description says what changed in a few short bullets for someone who
  has read the issue: no file-by-file walkthrough, no long test output. Tests
  run fit on one line. List anything outside the plan.
- A `Host:` line only when someone running dexSTASH must act (a database step,
  a new setting).

## Commits and branches

- A commit is one short line saying what changed (`Add image files to
  releases`), at most a few more short lines, and the issue (`#12`). The why
  is on the issue.
- Branches are `feature/`, `fix/`, `docs/`, `chore/`, `refactor/` or `test/`
  plus a short lower-case name with dashes, never a tool's session name. Never
  work on `main`.
- **One team:** no attribution lines (`Co-Authored-By`, "Generated with ..."),
  no sign-offs, no links to anyone's assistant sessions or projects, no
  "requested by". Who wrote a commit is in its author field.

## Release notes

Each version in `CHANGELOG.md` is its release notes, shown in the app on
Account and on Home after an update, so they're written for collectors:

- A one-line summary of what they get.
- `### New`, `### Fixed`, `### Changed`: what people see or can now do, in
  plain words. A bold start, one or two short sentences, the issue number. No
  code names, file names or jargon.
- `### Technical` last: steps before and after updating, database steps,
  settings, code and process changes.

Every pull request adds its line under `## Unreleased` in the same layout.

## Labels

Labels are defined in [docs/github-setup.md](../docs/github-setup.md#labels).
You may add, remove, create, rename, edit or delete any label; a lasting change
also goes in `.github/labels.yml` and `docs/github-setup.md` on a `process`
issue. After any label change, say which label and why.
