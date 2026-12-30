---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A live trade link and its code, for the other person's phone
entity: app/db.py:622
tables: [trade_invites]
---

# Trade invites

An invite for the other person in a trade to join on their own phone with no login. Product word: live trade link; table `trade_invites`.

## Why this shape

The link token is random and the 6-character code is kept only as a scrypt hash. The first phone with the right code gets a pass for that link alone. Wrong codes are counted in the database so a restart doesn't reset them; at 10 the invite stops. It ends after 4 hours.

## Shape

- `id`, `batch_id`, `token` (unique), `code_hash`, `device`, `can_add`, `wrong`, `seen_at`, `created_at`, `expires_at`, `ended_at`, `ended_why`.

Citations: `app/db.py:622`, `app/trade_link.py:1` (module docstring), `app/trade_link.py:79`

## Connected to

- **owns:** nothing.
- **owned-by:** [Scan batches](../scanning/scan-batches.md) (a trade).
- **joins:** [Trade agreements](trade-agreements.md).
- **looks-like-but-is-not:** [Shared binder codes](../binders/shared-binder-codes.md).

## If you change this

- **Hits:** the trade link pages (`trade_link.py`, `routes/trade_link.py`), deleting or finishing a trade (`scans.py`).
- **Does not hit:** [Logins](../accounts-and-settings/logins.md): a guest never gets a login.

## Surfaces

| Surface | Role |
|---|---|
| `trade_link.py`, `scans.py` | write |
| `trade_link.py` | read |

## See

- Source: `app/trade_link.py`
- Spec: [scanning](../../../specs/scanning.md)
