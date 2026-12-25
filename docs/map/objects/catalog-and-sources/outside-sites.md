---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The one way the app reaches another site, with its switches and queue
entity: app/sites.py
---

# Outside sites

Every request the app makes to another site goes through `sites.client()`. Product word: the switches under Data sources; module `sites.py`.

## Why this shape

One door means one honest User-Agent, one place to refuse a switched-off site (redirects included), and one queue: background requests take turns per site (at most `PACE` a second, and a pause after a 429 or 503), while pages never wait. TCGplayer and PriceCharting pages are always refused; only TCGplayer's product pictures and PriceCharting's API are allowed.

## Shape

- `client()`, `get()`, `allowed()`, `check()`, `blocked()`; per-site switches in `app_meta` (`set_on`); `wait_turn()` and `answered()` for the queue.

Citations: `app/sites.py:1` (module docstring), `app/sites.py:54` (`blocked`), `app/sites.py:172` (`wait_turn`), `app/sites.py:213` (`client`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** every downloader: TCGdex, TCGCSV, CardTrader, PokéAPI, the ECB, picture lookups.
- **looks-like-but-is-not:** [Jobs](../jobs-and-startup/jobs.md), which pace work, not requests.

## If you change this

- **Hits:** every outside request in both processes. Never add a request that skips `client()`.
- **Does not hit:** [Price quotes](../prices/price-quotes.md): switching a source off deletes nothing.

## Surfaces

| Surface | Role |
|---|---|
| every module that downloads | uses |

## See

- Source: `app/sites.py`
- Spec: [data sources](../../../specs/data-sources.md), [architecture](../../../specs/architecture.md)
