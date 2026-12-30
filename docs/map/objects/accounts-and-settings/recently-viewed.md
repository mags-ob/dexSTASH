---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The last cards each login opened, for an empty Find
entity: app/schema.sql:592
tables: [card_views, card_views_by_login]
---

# Recently viewed

The last cards each login opened, shown on an empty Find. Table `card_views`.

## Why this shape

Per login since #120 (it used to be shared); only the last few per login are kept. `user_id` has no foreign key so removing a login isn't blocked. `card_views_by_login` appears only in database step 24, which rebuilt the older table.

## Shape

- Key (`user_id`, `card_id`); `name`, `number`, `image_url`, `href`, `viewed_at`.

Citations: `app/schema.sql:592`, `app/db.py:708`, `app/recent.py:15`

## Connected to

- **owns:** nothing.
- **owned-by:** [Logins](logins.md).
- **joins:** [Cards](../collection/cards.md) by id, loosely.
- **looks-like-but-is-not:** recent searches, kept in [Login preferences](login-preferences.md).

## If you change this

- **Hits:** an empty Find (`recent.py`).
- **Does not hit:** [Login preferences](login-preferences.md).

## Surfaces

| Surface | Role |
|---|---|
| `recent.py`, `auth.py` | write |
| `recent.py` | read |

## See

- Source: `app/recent.py`
- Spec: [sets and search](../../../specs/sets-and-search.md)
