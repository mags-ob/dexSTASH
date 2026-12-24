# docs/lifecycle.md

Every change moves through four phases: **Define, Build, Validate, Done**.
It works for one developer and stays consistent when others contribute.
Rules for AI assistants are in [AGENTS.md](../AGENTS.md); each phase's
playbook is in [agents/](../agents/).

Two gates need a maintainer's decision. An assistant never passes them.

1. **Go** (Define to Build): the definition and plan are right.
2. **Approved** (Validate to Done): the pull request is right, and the
   maintainer decides to merge it.

Nothing else blocks a merge. There are no required status checks. The
checklists below are advisory: they keep work consistent, and the maintainer's
judgment decides. The one check that always runs is the local
[secrets and personal-words scan](#local-scan).

## Small changes

A typo, a doc fix or a tiny bug can skip a long Define (label it `small`): the
issue is one sentence, the plan is "fix X in Y", and the maintainer's go is
still required before Build. Once it is given, the card moves to Build (the
maintainer or an assistant may move it).
It still gets a branch, a pull request and the local scan.

## Where state lives

- The **issue** is the single source of truth for what was agreed:
  definition, acceptance criteria, wireframe and a short plan all live in its
  body (the plan in a "Plan" section, never in a comment). It is written for
  people: short, plain words, about a minute to read. An amendment goes in the
  body too, marked "Added <date>:" (see [Amending an issue](#amending-an-issue)).
- A **plan file** in [plans/](plans/) holds the detail an assistant needs
  (file lists, build steps, test notes, design context), linked from the
  issue's Plan section. It is kept after merge as the record of design context.
  See [Plan files](#plan-files).
- The **project board column** is the phase (Define, Build, Validate, Done).
  The maintainer's go and approval are the gate decisions; the card follows
  them. Assistants may move cards, but only after the gate is passed.
- **Labels** describe the issue, not the phase. See
  [github-setup.md](github-setup.md#labels).
- Behaviour that outlives the issue goes in [specs/](specs/); decisions worth
  keeping go in [decisions/](decisions/).

## Phases

### 1. Define

**Question:** What are we changing, and how will we know it works?

Scale this to the size of the change.

| Kind | Define needs |
| --- | --- |
| Bug | Steps to reproduce, expected vs actual, a one-line plan |
| Feature | User story, acceptance criteria, UI/UX, development plan |

There are three issue types: Bug, Feature and Process change. Docs, chores,
refactors and tests are filed as a Feature (`small` when tiny, `docs` only when
nothing but documentation changes) or as a Bug if something is broken. A change
to how the process itself works is a Process change. See [github-setup.md](github-setup.md#labels).

Write down:

- **Definition:** the issue, feature or bug in plain words.
- **Changes:** what the app does now, what will change, and anything that
  contradicts an earlier decision.
- **Acceptance criteria:** each one testable.
- **UI/UX:** a wireframe or mockup at the smallest screen width, or
  "UI/UX: no screen changes".
- **Development plan:** in a few lines, what changes and the tests to add,
  and a **Docs impact** list: which of `README.md`, `docs/product.md`,
  `docs/concepts.md`, the specs and other docs the change touches, or "none".
  It must match the UI/UX. File lists and step-by-step detail go in the plan
  file, when there is one.

**Exit (Go):**
- [ ] Definition and acceptance criteria are written
- [ ] UI/UX is attached, or says no screen changes
- [ ] A development plan exists and matches the UI/UX
- [ ] Open questions are answered or listed with who decides
- [ ] A maintainer has said go (the card is in Build)

### 2. Build

**Question:** Is it built to the plan?

- Review the plan, the UI/UX and the affected code before editing.
- Work on a branch named `feature/`, `fix/`, `docs/`, `chore/`, `refactor/` or
  `test/` plus a short name. Never work on `main`.
- Change the code, add unit tests (one per acceptance criterion where
  practical), and update the spec in the same change.
- When asked, open a draft pull request that says `Closes #<issue>`. Keep
  commits and the pull request short and readable: a few bullets on what
  changed; the why is on the issue and detail in the plan file (see
  [rules/writing.md](../rules/writing.md)).

**If the plan turns out wrong:** stop, update the issue's Plan section (and
the wireframe and plan file if they change), and get a new go before changing
more code.

**Exit:**
- [ ] Code, tests and the docs named in the plan's Docs impact are in the
      pull request
- [ ] The tests and lint pass locally
- [ ] Anything outside the plan is listed in the pull request
- [ ] The pull request is marked Ready for review

### 3. Validate

**Question:** Is it right, safe and no bigger than it needs to be?

Work through the checklist. It is advisory, not a merge blocker. Mark an item
N/A with a reason. For a small change, one honest self-review of the diff is
enough.

- [ ] Local scan is clean (`tools/scan.sh --branch`)
- [ ] Tests pass and lint is clean (see [Tests](#tests)), and each acceptance
      criterion is covered
- [ ] Code review: correctness, readability, consistency with the codebase
- [ ] Security review: input handling, secrets, permissions, dependencies
- [ ] AI-slop reduction: dead code, needless abstraction, noisy comments,
      duplicated logic, invented requirements
- [ ] Efficiency review: needless work, queries, loops, bundle or image size
- [ ] Walk through the acceptance criteria against the running change
- [ ] UI checked at the smallest width (if screens changed)
- [ ] Docs aligned: `README.md`, `docs/product.md`, `docs/concepts.md`, the
      specs and other docs still match what the pull request does, including
      anything the plan's Docs impact missed. Changelog line added, in
      plain words under New, Fixed or Changed, or under Technical

The pull request template carries this same list. Keep the two in step.

#### Tests

Tests are suggested, scaled to the change. Say which ones you ran, and mark
the rest N/A with a reason.

| Test | When | Who |
| --- | --- | --- |
| Unit | Every code change: one per acceptance criterion where practical | Builder |
| Regression | Every bug fix: a test that fails without the fix | Builder |
| Integration | Changes that cross modules, storage or an external service (use fakes, not the network) | Builder |
| Lint and format | Every code change | Builder |
| Acceptance walkthrough | Every feature: step through each criterion on the running change | Validator |
| UI / responsive | Any screen change: smallest width and the usual one | Validator |
| Accessibility | Any screen change: keyboard use, labels, contrast | Validator |
| Security | Input, auth, files or dependencies change: see the review pass | Reviewer |
| Performance | Hot paths, large data, startup or image size | Reviewer |
| Manual exploratory | Anything the automated tests can't judge | Validator |

The project's actual commands live in [rules/code.md](../rules/code.md#project).

**If it fails:** comment briefly what failed and which criterion it breaks. A code
fix goes back to Build on the same pull request. If the plan was wrong, go back
to Define and get a new go.

**Exit (Approved):** a maintainer reviews the pull request and decides to
merge it. Unticked items are fine if the maintainer accepts the risk.

### 4. Done

**Question:** Is it in `main`, and is it released?

Done has two states.

- **Merged:** the pull request is merged and the issue closes. `main` always
  holds code that could be packaged.
- **Released:** merged work is bundled into a release. Many issues can ride in
  one release.

**Release steps (maintainer):** the first three arrive in the releaser's
release pull request (release notes and version only). Review the release
notes as part of approving it, merge it, then tag.
- [ ] `CHANGELOG.md` has a line for each noticeable change, then the section
      is renamed to the new version
- [ ] The release notes follow [Release notes](#release-notes): a collector
      part in plain words first, then Technical
- [ ] The version is bumped (minor for a feature, patch for fixes only)
- [ ] The tag matches the version (for example `v0.2.0`) and the package or
      image is built and published from it
- [ ] The release notes link the issues included

#### Release notes

Each version in `CHANGELOG.md` is its release notes. The app shows them on
Account, and on Home after an update, so the first part is for the people who
collect cards:

- A one-line summary of what they get.
- `### New`, `### Fixed` and `### Changed`: what people see or can now do,
  in plain words. A bold start, one or two short sentences, the issue number.
  No code names, file names or jargon.
- `### Technical` last: before and after updating steps, database steps,
  settings, and code or process changes.

Every pull request adds its line under `## Unreleased` in the same layout.
The releaser tidies it into the release notes, and the maintainer reviews them
in the release pull request.

## Rework

A failed Validate goes back to Build for a code fix, or to Define when the
plan or wireframe was wrong. Never patch around a bad plan in code.

## Amending an issue

New work can join an open issue instead of becoming a new one, when the
maintainer says so.

- Only the maintainer decides that new work joins an existing issue. If an
  assistant finds something new, it suggests it and asks: amend this issue, or
  open a new one.
- An open issue can be amended in any phase until its pull request is merged.
  A merged or closed issue is never reopened for new work; that is a new issue.
- Add the change to the issue body, in each section it touches (definition,
  acceptance criteria, UI/UX, plan, Docs impact), under "Added <date>:". Keep
  the earlier text so the history stays readable, and keep it short. Put the
  detail in the plan file, if there is one, under the same "Added <date>:".
- The amendment needs a go before any code for it. Work already covered by the
  earlier go may continue meanwhile.
- If the card is in Validate, it moves back to Build once the maintainer says
  go on the amendment.
- Keep the same branch and pull request. Update the pull request description
  and the `CHANGELOG.md` line to cover the amendment. Amended work is part of
  the plan, so it does not go under "Outside the plan".
- The same applies to process issues.

## Plan files

Issues stay short for people. When an assistant needs more than the issue
holds, the detail goes in `docs/plans/<issue>-<short-name>.md` (for example
`docs/plans/106-short-readable-issues.md`), linked from the issue's Plan
section.

- It holds file lists, step-by-step build plans, test notes and design
  context: whatever the next person or assistant would otherwise have to dig
  out of old issues.
- It is written in Define, on the issue's branch, and updated in Build if the
  plan changes. It merges with the work and is kept.
- It never decides anything the issue doesn't say. If it changes what the
  issue says, the issue is updated and needs a new go.
- Before planning, read earlier plan files for the same area.
- A plan with wireframes is a folder: `docs/plans/<issue>-<short-name>/plan.md`
  with the pictures in `wireframes/` beside it.

See [plans/README.md](plans/README.md).

## Local scan

`tools/scan.sh` checks added lines for secrets (with
[gitleaks](https://github.com/gitleaks/gitleaks), if installed) and for
personal words listed in `rules/private-words.txt`. That file is git-ignored,
so the words never reach the repository; start from
`rules/private-words.example.txt`. It runs locally, so it needs no GitHub
Actions.

- `tools/scan.sh`: staged changes (also runs on every commit via the
  pre-commit hook).
- `tools/scan.sh --branch`: everything the branch adds compared with `main`.
- `tools/scan.sh --all`: every tracked file.

Set the hook up once: `git config core.hooksPath tools/hooks`. Assistants run
`tools/scan.sh --branch` before asking to push or open a pull request. A hit is
fixed, not bypassed.

## Repository settings

Branch protection, access, labels and the project board are set up once. See
[github-setup.md](github-setup.md). In short: `main` is protected with no
required checks, only invited collaborators can push branches, and everyone
else forks.

## Process changes

These files define the process: `AGENTS.md`, `agents/`, `docs/lifecycle.md`,
`docs/github-setup.md`, `.github/CONTRIBUTING.md`, `.github/` (forms, PR template,
labels, CODEOWNERS), `tools/` and `rules/`.

`docs/product.md` and `docs/concepts.md` are not process files. They are living
documents that any issue updates as the solution changes, in the same pull
request as the work, with no extra approval step.

- Only an issue labelled `process` may change the process files.
- Bugs and Features don't edit them. If one needs a process change, open a
  Process change issue and link it.
- A process issue follows the [process-editor](../agents/process-editor.md)
  playbook. It still needs a go before editing and the maintainer's approval
  to merge, and it takes effect only once merged.
- It may not weaken the gates: assistants still never pass Go or Approved,
  merge, or skip the local scan.

## Docs-only changes

A change with the `docs` label touches only documentation. Use the `small`
shortcut when it is tiny. It still uses a branch and a pull request. It may
not change what a requirement, a concept or a decision means; that
needs a full Define.
