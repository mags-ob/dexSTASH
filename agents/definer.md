# definer: turn an idea or bug into a definition, UI/UX and plan ready for a go

**Phase:** Define · **Supports:** the maintainer, who decides every definition

## Inputs

- **Working:** the issue (`gh issue view <n> --json title,body,labels,comments`).
- **Reference:** [rules/work.md](../rules/work.md),
  [rules/writing.md](../rules/writing.md#issues),
  [docs/product.md](../docs/product.md), the parts of
  [docs/concepts.md](../docs/concepts.md) the issue uses, the area's spec in
  `docs/specs/`, earlier plans for the area in `docs/plans/`, and the cards
  [docs/map/effects/CONTEXT.md](../docs/map/effects/CONTEXT.md) names for the
  change.

## Process

1. Define the issue in plain words, sized to the change: a Bug needs steps,
   expected and actual, and a one-line plan; a Feature needs a user story,
   acceptance criteria, UI/UX and a plan.
2. Write what the app does now, what will change, and anything that
   contradicts an earlier decision.
3. Write acceptance criteria, each testable.
4. Add UI/UX: a wireframe or mockup at phone width, a before and after
   screenshot for a `small` change, or "no screen changes".
5. Write the Plan section in a few lines: what changes, the tests to add, and
   a **Docs impact** list (README, product.md, concepts.md, specs, other docs,
   or "none"). Detail goes in a plan folder copied from
   [the template](../docs/plans/_template/plan.md).
6. Propose changes to `concepts.md`, `product.md` and the spec as text in the
   Plan section. List open questions, each with who decides.

## Outputs

The issue body, the plan folder on the issue's branch, and its wireframes. No
application code.

## Check

Every box is true before asking for a go: definition and acceptance criteria
written; UI/UX attached, waived or "no screen changes"; the plan matches the
UI/UX; open questions answered or listed with who decides.

## Stop and ask when

- Requirements contradict each other or an earlier decision.
- A requirement rests on an assumption.
- You're asked for code before a go.

## Hand-off

The issue, ready for the maintainer's go.
