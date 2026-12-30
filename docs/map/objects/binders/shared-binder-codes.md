---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Codes that let a named friend open a shared binder, and their log
entity: app/schema.sql:517
tables: [binder_codes, binder_code_log]
---

# Shared binder codes

A code given to one named person so they can open a shared binder, and the log of codes added and revoked. Tables `binder_codes`, `binder_code_log`.

## Why this shape

Only a salted hash of the code is kept, plus a keyed lookup tag so a code can be found without trying every hash. Revoking keeps the row (with `revoked_at`) so the log stays readable. The link itself is the binder's `share_token`; codes keep working when a new link is made.

## Shape

- `binder_codes`: `id`, `binder_id`, `name`, `code_hash`, `code_tag`, `created_by`, `created_at`, `last_used_at`, `revoked_at`.
- `binder_code_log`: `binder_id`, `name`, `action` (`added` or `revoked`), `by_user`, `at`.

Citations: `app/schema.sql:517`, `app/schema.sql:530`, `app/shared.py:97` (`make_code`), `app/shared.py:156` (`check_code`)

## Connected to

- **owns:** nothing.
- **owned-by:** [Binders](binders.md).
- **joins:** [Logins](../accounts-and-settings/logins.md) by `created_by`.
- **looks-like-but-is-not:** a login: a code opens one binder read-only.

## If you change this

- **Hits:** the share page and codes list (`shared.py`, `routes/shared.py`), `binders.delete` (which deletes a binder's codes).
- **Does not hit:** [Logins](../accounts-and-settings/logins.md).

## Surfaces

| Surface | Role |
|---|---|
| `shared.py`, `binders.py` | write |
| shared binder pages | read |

## See

- Source: `app/shared.py`
- Spec: [sharing](../../../specs/sharing.md)
