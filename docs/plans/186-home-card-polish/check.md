pass

Reviewed by the assistant that built it, so not an independent review.

## Review passes

- **Code:** one finding, fixed. Home decided separately whether to show 1M, 3M, 1Y and All, and could hide them while
  a chart was showing (local time behind UTC, first evening of history). They now show with the chart. Every range
  includes its first day and today, so with two days of history none is empty.
- **Security:** no findings. No new input, route, query, dependency or outside request.
- **AI slop:** the same finding: the separate check wasn't needed and is gone, with its Python change.
- **Efficiency:** no findings. No added queries.

## Checks

- Tests cover every acceptance criterion. The full suite, ruff and the scan run on the push.
- Update prices' text contrast is at least 6.7:1 over 2,880 theme colour cases, light and dark.
- The changed Home styles load only on Home; the changed card page styles are used only there.
- Looked at on the running app at 390px and 1280px, in dark, and Home in light at 390px.
- Not checked: a real phone, or Home with a Pokémon sprite downloaded.
