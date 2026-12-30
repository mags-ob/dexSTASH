---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Daily currency rates (per euro) used to convert prices
entity: app/schema.sql:114
tables: [fx_rates]
---

# Exchange rates

Each day's exchange rates from the ECB file, per euro. Table `fx_rates`.

## Why this shape

Kept by day, never overwritten, so a price converted on a day can be checked later and history stays in its day's money. Rates are per euro because that's how the ECB publishes them; dollars are worked out from them.

## Shape

- Key (`rate_date`, `currency`); `per_eur`. EUR is stored as 1.0.

Citations: `app/schema.sql:114`, `app/fx.py:65` (`save_days`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Price runs](price-runs.md) by `fx_date`.
- **looks-like-but-is-not:** the install's currency setting, which lives in settings.

## If you change this

- **Hits:** price conversion everywhere (`fx.in_usd`, `fx.local_rate`) and so every price `resolve` writes; Spending totals.
- **Does not hit:** [Prices](prices.md) at once: stored prices change only when `resolve` or the nightly refresh runs.

## Surfaces

| Surface | Role |
|---|---|
| `fx.py` | writes and reads |

## See

- Source: `app/fx.py`
- Spec: [prices](../../../specs/prices.md)
