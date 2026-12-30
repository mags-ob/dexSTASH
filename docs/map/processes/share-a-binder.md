---
type: process
status: verified
verified: 2026-12-30 74afc43
description: The owner turns sharing on and makes codes; a visitor opens the link with a code or a device pass
consumes: [../objects/binders/binders.md, ../objects/collection/copies.md, ../objects/prices/prices.md]
produces: [../objects/binders/shared-binder-codes.md]
---

# Share a binder

Sharing a binder with friends: a link, a code per person, and a remembered device.

## Input → Movement → Output

Input: the owner's Share sheet. Movement: sharing on makes the link token, each code is made once and kept only as a hash, and a visitor with the right code gets a signed pass cookie for that binder. Output: a read-only page of the binder's cards, with only public price sources shown.

## Why this shape

Each person gets their own code so one can be revoked without touching the others, and a lookup tag means a wrong guess costs one scrypt at most. The visitor side never writes the collection; a lockout from wrong codes never stops a device that already has a pass.

## Steps

1. `shared.share` sets `share_token` and `share_on` on the binder (`app/shared.py:38`).
2. `make_code` saves a salted scrypt hash and a lookup tag, logs it, and shows the code once (`app/shared.py:97`).
3. A visitor's `/b/<token>` checks the link, then the pass cookie, then the lockout (`app/routes/shared.py:84`).
4. `check_code` finds the matching code; `make_pass` signs a pass for that binder (`app/shared.py:156`, `:177`).
5. Rows go through `public_rows`, which shows only public sources (`app/shared.py:216`).
6. `revoke` stops a code at once; `new_link` stops the old link (`app/shared.py:137`, `:50`).

## If you change this

- **Hits:** [Shared binder codes](../objects/binders/shared-binder-codes.md), [Binders](../objects/binders/binders.md) (`share_token`, `share_on`), the public page template. `SECRET_KEY` changing ends every pass and lookup tag.
- **Does not hit:** [Trade invites](../objects/imports-trade-grid/trade-invites.md): a different link with its own codes; [Logins](../objects/accounts-and-settings/logins.md): a visitor never gets one.

## Surfaces

| Surface | Role |
|---|---|
| Binder Share sheet | owner side |
| `/b/<token>` | visitor side, read only |

## See

- Objects: [Binders](../objects/binders/binders.md), [Copies](../objects/collection/copies.md), [Prices](../objects/prices/prices.md), [Shared binder codes](../objects/binders/shared-binder-codes.md)
- Source: [app/shared.py](../../../app/shared.py)
- Spec: [sharing.md](../../specs/sharing.md)
