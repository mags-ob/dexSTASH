---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Per-login settings kept on the server, like filters, sorts and recent searches
entity: app/schema.sql:363
tables: [user_prefs]
---

# Login preferences

A per-login setting kept on the server, by key. Table `user_prefs`.

## Why this shape

A key-value table so a new per-login setting needs no database step. Keeping them on the server means a login's filters follow it to another phone.

## Shape

- Key (`user_id`, `key`); `value`.

Citations: `app/schema.sql:363`, `app/web.py:982`

## Connected to

- **owns:** nothing.
- **owned-by:** [Logins](logins.md).
- **joins:** none.
- **looks-like-but-is-not:** [App settings](app-settings.md), install-wide.

## If you change this

- **Hits:** My Stash filters and sort, binder views, Pokémon pages, recent and saved searches (`recent_searches.py`, `saved_searches.py`).
- **Does not hit:** [App settings](app-settings.md).

## Surfaces

| Surface | Role |
|---|---|
| `web.py`, `auth.py`, `binder_pages.py`, `recent_searches.py`, `saved_searches.py`, routes | write and read |

## See

- Source: `app/web.py`
