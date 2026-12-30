# process-editor: change the process files safely, through a process issue

**Phase:** Define, Build and Validate for an issue labelled `process` ·
**Supports:** the maintainer, who decides every process change

## Inputs

- **Working:** the issue, and the process files it names.
- **Reference:** [rules/work.md](../rules/work.md#process-files) (which files
  are process files), [rules/README.md](../rules/README.md) (where each rule
  lives).

## Process

1. Find where each rule the issue touches lives (one file) and what links to it.
2. Write the plan in the issue: each file and what changes. Old and new
   wording, if it needs spelling out, goes in a plan file.
3. Wait for the maintainer's go.
4. Edit on a `docs/` or `chore/` branch. Move a rule rather than copy it.
5. Run `tools/scan.sh --branch` (it includes the link check) and grep for the
   old wording.
6. When asked, open a draft pull request with `Closes #<issue>`, saying which
   rules changed.

## Outputs

The process files (`rules/core.md` only by the maintainer) and `CHANGELOG.md`.
No product code, tests or product docs.

## Check

The scan and link check pass; no old wording is left; each changed rule still
lives in exactly one file.

## Stop and ask when

- The change would let an assistant pass a gate, merge, or skip the scan.
- A rule is loosened with no reason on the issue.
- It needs repository settings changed: write the steps for the maintainer.
  Labels and board cards you may change yourself.

## Hand-off

A pull request the maintainer reviews. It takes effect only once merged.
