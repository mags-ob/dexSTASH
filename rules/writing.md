# rules/writing.md: issues, comments, pull requests and labels

How anything people read on GitHub is written, moved here from `AGENTS.md` so the
entry file stays a short router.

## Issues, comments and pull requests are for people

Write issues and issue comments short, in plain words, easy to skim: a few
lines per section, about a minute to read the whole issue. The definition,
acceptance criteria, UI/UX and a short plan stay in the issue, and the go and
approval are given there.

Detail an assistant needs (file lists, step-by-step build plans, test notes,
design context) goes in a plan file, `docs/plans/<issue>-<short-name>.md`,
linked from the issue's Plan section. Write one when the work needs more than
the issue holds. It goes on the issue's branch, merges with the work and is
kept as the record of design context
([docs/plans/README.md](../docs/plans/README.md)). If the plan file changes what
the issue says, update the issue and get a new go.

Comments say what happened, what's next and who needs to act. Logs and test
output go in the plan file, not on the issue or the pull request.

Pull requests follow the same rule. The description says what changed in a
few short bullets, for someone who has read the issue. Leave out
file-by-file walkthroughs, long test output and anything already in the
issue; detail goes in the plan file. Tests run fit on one line. Keep the
checklist, one short line per item, ticked only when fully done; otherwise
write "Partly", "Not done" or "N/A" and a few words why.

## Commits and pull requests

- **Commits and pull requests:** short, saying only what changed; the why is on
  the issue. A commit is one summary line (`Add image files to releases`), at
  most a few short lines more if needed, and the issue (`#12`). The pull
  request has `Closes #<issue>` and a `Host:` line only when someone running
  dexSTASH must act (a database step, a new setting). `CHANGELOG.md` gets a
  line under `## Unreleased` for every change people will notice, in plain
  words under New, Fixed or Changed, or under Technical
  ([Release notes](../docs/lifecycle.md#release-notes)). Branch names
  after the prefix are lower case with dashes, never a tool's own session name.
- **One team:** commits, pull requests, issues and comments carry no
  attribution lines (`Co-Authored-By`, "Generated with ..."), no sign-offs, no
  links to anyone's assistant sessions or projects, and no "requested by". Who
  wrote a commit is in its author field.

## Labels

Labels (including any project labels) are defined in
[docs/github-setup.md](../docs/github-setup.md#labels). You may add and remove any
label on an issue or pull request, and create, rename, edit or delete labels.
If a new or changed label should last, also list it in `.github/labels.yml` and
`docs/github-setup.md` on a `process` issue. Every issue keeps exactly
one of `bug`, `feature` or `process`. After any label change, say which label
and why.

## When you finish

Leave a short comment on the issue: what you did, what's left, and any
questions with who should answer them.
