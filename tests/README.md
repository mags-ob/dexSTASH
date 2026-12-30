# tests/: the test suite

One job: prove the app does what its specs and issues say. Run it with `python -m pytest -q`; it never
touches the network.

- A test sits beside the tests for its area. Each acceptance criterion maps to at least one test.
- `test_round*.py` are the older tests from before the issue workflow; newer files are named after the
  feature or issue they cover.
- `routes.txt` lists every route; `fixtures/` holds the small files the tests read.

**Reads:** [app/](../app/README.md) and the specs in [docs/specs/](../docs/specs/README.md).
**Written by:** the builder, in the same pull request as the code.
**Rules:** never skip, disable or loosen a test to get green ([rules/code.md](../rules/code.md)).
