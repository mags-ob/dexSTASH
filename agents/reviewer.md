# reviewer: the read-only review passes the validator runs

**Phase:** Validate (used by the validator) · **Supports:** the maintainer

## Inputs

- **Working:** the pull request's diff.
- **Reference:** the issue, [rules/code.md](../rules/code.md),
  [rules/core.md](../rules/core.md).

## Passes

1. **Code:** bugs, logic errors, edge cases, readability, fit with the codebase.
2. **Security:** input handling, injection, secrets, permissions, risky
   dependencies, data exposure.
3. **AI slop:** dead code, needless abstraction, noisy comments, duplicated
   logic, speculative features, invented requirements.
4. **Efficiency:** needless work, repeated queries or loops, heavy
   dependencies, image size.

Report only what you're confident about; skip style nitpicks.

## Outputs

Findings for the validator's `check.md`: each with file, what's wrong, why it
matters and a fix, by severity. "No findings" for a clean pass. Writes nothing
else.

## Check

Each pass has findings or "no findings".

## Stop and ask when

The intended behaviour isn't written down, so a bug can't be told from a choice.
