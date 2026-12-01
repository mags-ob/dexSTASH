Closes #<!-- issue number -->

## What changed
<!-- A few short bullets, for someone who has read the issue. No file-by-file walkthrough. -->

## Outside the plan
<!-- Anything not in the issue's Plan, or "None". -->

Host:
<!-- Only if someone running dexSTASH must act (a database step, a new setting). Otherwise delete this line. -->

Tests run: <!-- one line: which ran and the result, e.g. "full suite and ruff pass". Detail goes in the plan file. -->

## Checklist (advisory; tick only what was fully done, otherwise "Partly", "Not done" or "N/A" and why)
- [ ] `tools/scan.sh --branch` is clean
- [ ] Tests pass and lint is clean; each acceptance criterion is covered
- [ ] Code review
- [ ] Security review
- [ ] AI-slop reduction (dead code, needless abstraction, noisy comments)
- [ ] Efficiency review
- [ ] Acceptance criteria walked through on the running change
- [ ] UI checked at smallest width, and accessibility (or no screen changes)
- [ ] Docs aligned: README, product.md, concepts.md, specs and other docs match this change; changelog added
