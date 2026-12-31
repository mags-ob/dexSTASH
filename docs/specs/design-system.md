# Design system: how every dexSTASH screen looks and feels

## Purpose

One look across every page, on a phone first: the same colours, type, sizes and controls, in light and dark,
coloured by the Pokémon each person picks. This spec records what the code does today, so a screen change can
be planned and checked against it, and so the style clean-up (#125 S2) has a target.

## Behaviour

1. **Phone first.** Every page works at 320 px wide and up. Below 820 px a tab bar sits on the bottom of the
   screen (Home, Find, Scan, dexGRID, My Stash) and the header shows the page's title and its actions. From
   820 px (iPad and computer) a top bar shows the logo and the places as pills instead.
2. **Light and dark.** Each login picks a look under Account › Theme; every colour has a light and a dark value.
   Dark mode uses a lighter surface and a hairline in place of shadows.
3. **The theme Pokémon colours the app.** Each login keeps one Pokémon or gets a new one each day. Its sprite's
   palette gives five roles, each with a text colour that passes 4.5:1 on it (`themes.roles`): **dark** (the
   header and Home banner), **main** (buttons, the current tab), **second** (value and price boxes, active
   chips), **light** (page tint, chips) and **pop** (Add, Update prices, spinners). Everything else stays
   neutral grey.
4. **Text is readable.** Body text is 16 px, and every text colour passes 4.5:1 on its background in both looks
   (U1 from the app review). With the default theme, grey text is about 6:1 in light and 7:1 in dark, and theme
   text on a tinted chip is above 5:1.
5. **Everything you can tap is big enough and answers at once.** Buttons, fields and chips are at least 44 px
   (40 px for chips and link buttons) high. Every tap shows a pressed look straight away, on iPhone too: a
   shrink and a wash of the theme colour on buttons, chips, tiles and tabs, and a tint on links and rows.
6. **Keyboard and screen readers.** Every control shows a 2 px theme outline when focused from a keyboard, and
   every page with the tab bar starts with a Skip to content link.
7. **Calm motion.** Transitions use one easing curve and are short; with Reduce Motion on, the Filters panel
   doesn't slide.

## Rules and limits

- **Colours** are CSS variables on `:root` in `base.css`, never hard-coded in a page: `--bg`, `--surface`,
  `--surface-2`, `--fg`, `--muted`, `--line`, `--accent`, `--accent-tint`, `--ink` (theme-coloured text),
  `--on` (text on the accent), `--danger`, `--ok`, `--own` (cards you have), `--chase`, `--pic`, the theme
  roles `--c-dark`, `--c-second`, `--c-light`, `--c-chip`, `--c-pop` with their `--on-*` text colours, and
  `--lang-en`, `--lang-ja`, `--lang-zh` for language marks. `base.html` sets the theme's values per login.
- **Type.** Nunito, shipped with the app (no font is fetched from Google), weights 400, 500 and 600 only.
  IBM Plex Mono only for collector numbers and set codes (`.cno`). Japanese and Chinese fall back to the
  phone's own fonts. Page title 26 px (22 px in the header, 20 px on 320 px phones), section title 16 px,
  body and form fields 16 px (so phones don't zoom into a field), small text 12 to 14 px.
- **Shape.** Panels and sheets 16 px corners, buttons and fields 12 px, chips 8 px, card pictures 4 px at the
  card's 63 × 88 shape. The tab bar is 56 px plus the phone's safe area.
- **Widths.** Three breakpoints: 359 px and below (smallest phones), 600 px (two-column forms) and 820 px
  (phone layout below, top bar above).
- **Controls.** A button is the theme's main colour; `quiet` is a plain outlined button and `dark` a deep one.
  A chip is a tappable label that fills with the theme tint when picked. A sheet slides up from the bottom on a
  phone, with its title and close button pinned at its top. A missing card picture shows a placeholder with
  the card's number and name in the card's shape.
- **Files.** `base.css` holds everything shared; each page has its own file in `app/static/css/` named after
  its template, linked through `asset()` so an update never shows old styles. No CSS framework, no build step.
- **Pictures.** Card art, sprites and logos are never stretched; pixel sprites keep hard edges.

## Where it drifts today (#125 S2)

- The templates hold about 485 inline `style="…"` attributes, so sizes drift page to page. Across the CSS and
  templates there are about 20 different font sizes; 12, 13 and 14 px make up most of them, and odd ones (10.5,
  12.5, 19, 21 px) appear a few times each.
- The range pickers (1M, 3M, 1Y, All) are styled separately on each page that has one (#186).
- The clean-up adds a few text and layout classes to `base.css` (a small, a caption and a number size, and the
  common stacks and rows) and swaps them in page by page, with before and after screenshots.

## Interfaces

- Code: `app/static/css/base.css`, the page files beside it, `app/templates/base.html` (theme variables, tab
  bar, header), `app/themes.py` (palettes and roles), `app/static/fonts/`.
- Settings: Account › Theme (look and Pokémon), stored in `user_theme` and `theme_settings`.
- Relies on: [overview.md](overview.md) (phone header and tab bar behaviour), [architecture.md](architecture.md).

## Open questions

- The exact set of text sizes after the clean-up (S2) is decided in that pull request's plan, with the
  maintainer.
