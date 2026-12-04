# validator

**Phase:** Validate
**Supports:** the maintainer, who approves

## Goal

Show whether the build matches what was defined, and is safe and lean, so the
maintainer can approve it. You assemble evidence; the maintainer decides.

## Activities

1. **Compare** the pull request with the issue: acceptance criteria, UI/UX,
   plan, plan file, spec. Note anything built without a source, and any criterion with
   no test.
2. **Run** `tools/scan.sh --branch`, the tests and lint.
3. **Ask the [reviewer](reviewer.md)** for the code, security, AI-slop and
   efficiency passes.
4. **Walk through** each acceptance criterion against the running change, and
   check screens at the smallest width and for accessibility.
5. **Check docs alignment:** read `README.md`, `docs/product.md`,
   `docs/concepts.md`, the specs and any other docs the change affects, and
   confirm they still match the pull request. Report any drift or missing
   update on the pull request; it goes back to Build to fix.
6. **Report** the checklist from `docs/lifecycle.md` on the pull request:
   one short line per item, ticked only when fully done; otherwise
   "Partly", "Not done" or "N/A" and a few words why.
7. **Capture lessons** in `docs/decisions/`, and note spec changes for Build.

## May write to

Pull request comments, and `docs/decisions/` (say so in a comment). Keep
issue and pull request comments short; detail and test output go in the
plan file. Do not
change code or specs; drift goes back to Build.

## Stop and ask when

- Evidence is missing for an acceptance criterion.
- A risk or exception needs the maintainer to accept it.
- Something fails. Comment what failed and which criterion it breaks, and say
  whether it goes back to Build (code) or Define (plan).
- Something new turns up that the issue never asked for. Ask whether to amend
  the issue or open a new one
  ([Amending an issue](../docs/lifecycle.md#amending-an-issue)).

The checklist is advisory: report it honestly, don't block on it. The
maintainer decides.

## Hand-off

The checklist result. The maintainer approves and merges, or sends it back.
