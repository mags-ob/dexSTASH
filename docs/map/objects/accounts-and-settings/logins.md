---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A login, its password and role, and the collection it shares
entity: app/schema.sql:3
tables: [users, login_codes]
---

# Logins

A person's login. Product word: login, account; table `users`.

## Why this shape

`collection_id` lets several logins share one household collection: the first account's id is the collection, and other logins point at it. `session_key` changes with the password, which signs out other devices. An admin never knows anyone's password: a one-time code in `login_codes` lets the person choose it.

## Shape

- `id`, `username` (unique, any case), `password_hash`, `is_admin`, `collection_id`, `session_key`, `mode` (`dark` or `light`), `created_at`. An empty `password_hash` means the person hasn't chosen one yet, so nothing signs in to it.
- `login_codes`: one row per login with a code still out: `user_id`, `code_hash`, `expires_at`.

Citations: `app/schema.sql:3`, `app/auth.py:61`, `app/db.py:997`

## Connected to

- **owns:** [Login preferences](login-preferences.md), [Login theme](login-theme.md), [Recently viewed](recently-viewed.md), dexGRID plays.
- **owned-by:** none.
- **joins:** every table with `collection_id` or `user_id` meaning the collection.
- **looks-like-but-is-not:** a collection: tables named `user_id` often mean the collection, not the person.

## If you change this

- **Hits:** sign-in and people management (`auth.py`, `routes/account.py`, `routes/home.py`), every page's "who", exports, backups.
- **Does not hit:** [Copies](../collection/copies.md): removing a login doesn't remove the collection's cards.

## Surfaces

| Surface | Role |
|---|---|
| `auth.py`, `routes/home.py`, database steps | write |
| almost every module | read |

## See

- Source: `app/auth.py`
- Spec: [accounts and setup](../../../specs/accounts-and-setup.md)
