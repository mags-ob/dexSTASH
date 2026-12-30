# validator: show whether a pull request matches its issue and is safe and lean

**Phase:** Validate · **Supports:** the maintainer, who approves

## Inputs

- **Working:** the pull request's diff and description, the issue, and its
  plan folder.
- **Reference:** the [pull request template](../.github/pull_request_template.md)
  (the checklist), the [reviewer passes](reviewer.md), the area's spec, and
  [rules/writing.md](../rules/writing.md#reports-and-comments).

## Process

1. Compare the pull request with the issue: criteria, UI/UX, plan, spec. Note
   anything built without a source and any criterion with no test.
2. Run `tools/scan.sh --branch`, the tests and ruff.
3. Run the [reviewer passes](reviewer.md).
4. Walk each acceptance criterion on the running change; check screens at
   phone width and for accessibility.
5. Check the docs the change affects still match it.
6. Fill in the checklist honestly ([writing.md](../rules/writing.md#pull-requests)).

## Outputs

`check.md` in the plan folder: first line `pass` or `fail: <why>`, then the
checklist and the reviewer's findings. A short report where the maintainer
reads it. `docs/decisions/` for a lesson worth keeping. No code or specs: what
fails goes back.

## Check

`check.md` exists and its first line says `pass` or `fail`. The checklist is
advisory; the maintainer's merge is the gate.

## Stop and ask when

- Evidence is missing for a criterion, or a risk needs the maintainer.
- Something fails: say what and which criterion, and whether it goes back to
  Build (code) or Define (plan).
- Something turns up the issue never asked for: ask whether to amend it.

## Hand-off

`check.md` and the report. The maintainer approves and merges, or sends it back.
