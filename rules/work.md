# rules/work.md: how work moves, from issue to release

The one home for phases, gates, the board, amending and process files. Each
phase's steps are in its contract in [agents/](../agents/README.md).

## Phases and gates

Every change to the repository is a GitHub issue (Bug, Feature or Process
change) and moves through **Define, Build, Validate, Done**. Questions and
research that change nothing need no issue.

Two gates belong to the maintainer. An assistant never passes them:

1. **Go** (Define to Build): the definition, UI/UX and plan are right.
2. **Approved** (Validate to Done): the pull request is right, and the
   maintainer merges it.

Nothing else blocks a merge: there are no required status checks, and the
Validate checklist (the [pull request template](../.github/pull_request_template.md))
is advisory. The local scan always runs ([code.md](code.md#before-you-push)).

## Where state lives

- **The issue** is what was agreed: definition, acceptance criteria, UI/UX and
  a short Plan section, all in its body, never in a comment.
- **A plan file or folder** in [docs/plans/](../docs/plans/README.md) holds the
  detail an assistant needs. It never decides anything the issue doesn't say.
- **The board column** is the phase. Assistants keep it current, only after
  the gate: Build after the go, Validate when the pull request is marked ready,
  Done after the merge. Say which card moved.
- **`check.md`** in the plan folder holds Validate's verdict: first line
  `pass` or `fail: <why>`.

## Small changes

A typo, a doc fix or a tiny bug is labelled `small`: the issue is a sentence,
the plan is "fix X in Y", and it still needs a go, a branch and a pull request.
A small change that touches a screen needs a before and after screenshot
instead of a wireframe.

## Go in practice

- The maintainer may waive the wireframe on an issue. Say so in its UI/UX.
- Fixes the maintainer asks for after testing a pull request count as a go for
  those fixes. Anything beyond them goes back to Define.
- If the plan turns out wrong while building, stop, update the Plan section
  (and the plan file and wireframe), and get a new go.

## Amending an issue

Only the maintainer decides that new work joins an open issue. An assistant
suggests it and asks: amend this issue, or open a new one.

- An open issue can be amended until its pull request merges. A closed issue
  is never reopened for new work.
- The change goes in the issue body, in each section it touches, under
  "Added <date>:", keeping the earlier text.
- The amendment needs a go before its code. A card in Validate moves back to
  Build when it gets one.
- Same branch and pull request. Update the description and the changelog line.

## Rework

A failed Validate goes back to Build for a code fix, or to Define when the plan
or wireframe was wrong. Never patch around a bad plan in code.

## Process files

These define the process, and only an issue labelled `process` changes them,
through [agents/process-editor.md](../agents/process-editor.md):

- `AGENTS.md`, `CLAUDE.md`, `agents/`, `rules/` (`core.md` only by the
  maintainer), `docs/lifecycle.md`, `docs/github-setup.md`
- `.github/`: the forms, the pull request template, `CONTRIBUTING.md`,
  `labels.yml`, `CODEOWNERS`
- the checks: `tools/scan.sh`, `tools/project-scan.sh`, `tools/check_rules.py`,
  `tools/check_links.py`, `tools/hooks/`

Other scripts in `tools/` and workflow changes for a feature's own tests ride
with the feature, named in its plan. A change that weakens a check is a process
change. A process change can't weaken the gates or the scan, and takes effect
only once merged.
