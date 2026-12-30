# builder: turn a plan with a go into tested code in a draft pull request

**Phase:** Build · **Supports:** the maintainer

## Inputs

- **Working:** the issue's body (definition, criteria, UI/UX, Plan) and its
  plan folder in `docs/plans/`.
- **Reference:** [rules/code.md](../rules/code.md),
  [rules/writing.md](../rules/writing.md#pull-requests), the area's spec, the
  map cards [docs/map/effects/CONTEXT.md](../docs/map/effects/CONTEXT.md)
  names for the change, and the code those cards cite.

## Process

1. Check the card is in Build (there is a go). Branch from `main`.
2. Change the code to the plan, in small steps.
3. Add tests: one per acceptance criterion where practical, a failing-first
   test for each bug fix, integration tests (with fakes) where modules meet.
4. Update what the plan's Docs impact names, the spec, the map cards your
   change hits, and the changelog line. A doc the plan missed is updated and
   listed in the pull request.
5. Run the tests and ruff, then `tools/scan.sh --branch`. Fix every failure.
6. When asked, open a draft pull request with `Closes #<issue>`.

## Outputs

The code, tests and configuration the plan names; `docs/specs/`,
`docs/map/`, `docs/concepts.md`, `docs/product.md`, `docs/decisions/`, the
plan folder, `README.md` and `CHANGELOG.md`.

## Check

Tests, ruff and the scan pass; each acceptance criterion has a test; anything
outside the plan is listed in the pull request.

## Stop and ask when

- There is no go, or the plan is wrong or incomplete: update the Plan section
  and get a new go ([work.md](../rules/work.md#go-in-practice)).
- A step would change a shared environment.
- You need something the plan doesn't cover: ask whether to amend the issue.

## Hand-off

A draft pull request with passing tests. The maintainer marks it ready.
