# app/: the dexSTASH application

One job: the running app. Everything here ships in the Docker image.

- `main.py` builds the app; `routes/` has one module of pages per topic, and `web.py` what they share.
- Plain modules beside them hold the logic and take a database connection, so tests can call them
  without the web layer.
- `db.py` holds the numbered database steps; `schema.sql` is your own data, `catalog.sql` data that can be
  downloaded again.
- `prices.py` (`resolve`) is the only place a shown price is worked out; `sites.py` is the only way to reach
  another site.
- `templates/` and `static/` (one CSS and JavaScript file per template) draw the pages.

**Reads:** the spec for the area in [docs/specs/](../docs/specs/README.md).
**Written by:** the builder, after a go ([rules/code.md](../rules/code.md)).
**Checked by:** [tests/](../tests/README.md).
