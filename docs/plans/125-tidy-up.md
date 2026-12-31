# #125: the rest of the code tidy-up, in two pull requests

Order agreed 31 Dec 2026 for 1.3.0. The other 1.3.0 work (#184, #131 with #167, #173) edits tests, templates
and scripts, so the moves that touch those wait for it.

## Pull request 1 (now)

- **P3.** Forwarded addresses are trusted from 127.0.0.1 and the networks the container is on (read from
  `/proc/net/route` at start), not every private address. `DEXSTASH_PROXY_IPS` still sets the list by hand.
  The Activity log names the trusted networks at start. Release note under Technical.
- **F1.** Find's `search_view` becomes steps: read the search (`_read_search`), each language
  (`_search_mainland`, `_search_tcgdex`, `_search_hand_added`, `_match_sets`), filter and sort (`_narrow`),
  and build the page (`_find_page`). No change in behaviour; the test suite is the check.
- **PR3.** The empty `stored` price dict in Find and its two helpers goes; those prices were always empty and
  are filled by `_price_results`.
- **S4.** `docs/specs/data-model.md` and `docs/specs/design-system.md`, written from the code. The design system
  spec records U1 (contrast) and S2 (inline styles).

UI/UX: no screen changes.

## Pull request 2 (after #184, #131/#167 and #173 merge)

- **S1.** Tests filed by area instead of by round, with the same number of tests before and after.
- **S3.** Scripts named by what they do; the four every page loads merged into one.
- **S2.** Text and layout classes in `base.css` swapped in for inline styles page by page, one range picker
  style, fewer font sizes. Before and after screenshots at 375 px, light and dark.
- **P6.** Comments keep their reason and lose "round 23" and "(E6)" labels.
