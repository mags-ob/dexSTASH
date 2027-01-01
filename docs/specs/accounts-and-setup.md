# Accounts and first start

## Purpose

Let a household sign in to its one collection, each person with their own login, and give each login one
place for their own settings, the collection's downloads and backups, and what changed in each version.

## Behaviour

### First start and signing in

1. With no accounts yet, every page goes to Setup. Setup needs the setup code from the server's log (and
   `setup-code.txt` in the data folder); the first account made there is an admin. Setup works only once.
2. Wrong passwords and wrong setup codes count towards a lockout: after 5, that username (or address) waits
   10 minutes. Wrong one-time codes count too.
3. Log in links to First time here, or forgot your password? There, a username and an admin's one-time code let
   someone choose their own password, which signs them in and signs out their other devices. A code works once,
   for 7 days; a new one replaces it, and changing the password cancels it. With no admin to ask, a password is
   reset on the server with `python -m app.auth reset-password <username>`.
   Sign-ins last 14 days. Sign out everywhere ends every sign-in of that login, this one too.

### Account

4. Account shows, in this order: who's signed in and Log out; Change your password; Sign out everywhere; Theme
   (Light or Dark, and the Pokémon whose colours the app takes); People (admins only); Add to your Home Screen;
   Download your stash; Data sources, Backups and Clear collection (admins of the first collection only);
   Release notes; About.
5. **People:** an admin adds a login (with or without admin rights), gets a code for it, makes it admin or
   member, or removes it. Adding one shows its first code. An admin never sets or sees anyone else's password. Everyone shares the one collection. An admin can't remove their own account, take
   away their own admin rights, or remove the account the collection belongs to. Getting a code for
   someone already there asks for the admin's own password too, and wrong tries count towards the sign-in lockout. An admin's own row
   has no password box: your own password only changes under Change your password (#165).
6. **Backups and Clear collection:** see [deploy.md](deploy.md) and [my-stash.md](my-stash.md). A backup is
   made before Clear collection.

### Release notes (#142)

7. Account › Release notes lists each released version from `CHANGELOG.md`, newest first: the newest three,
   then Show older versions for the rest. Unreleased changes never show.
8. The version that's running is open and tagged "You're on this". Each version shows its one-line summary
   and its collector headings (New, Fixed, Changed). Its Technical part is folded. Versions from before
   1.1.0 show as they were written, with any update steps under Technical.
9. Issue numbers link to the issue on GitHub, and links to files in the repository open them on GitHub.
10. After the app updates, Home shows a notice just under its header: "dexSTASH updated to <version>",
    the version's summary (two lines on a phone, ending "…", #125 L2), Read the release notes, and ✕. ✕ hides it; Read the release notes hides it and
    opens Account at Release notes. Either one counts for that login only.
11. A login made on this version, including the first account of a new install, gets no notice for it. A
    login with no seen version yet (everyone, the first time this ships) gets the notice once.
12. No notice shows when the running version isn't in the changelog. Without `CHANGELOG.md` there's no
    section and no notice.

### Home (#153)

13. Home opens with a header in the theme Pokémon's dark colour: its sprite, number and fun fact (tapping goes
    to its set); the collection value with the estimated part; the change since the last update and the card
    count; Update prices, a quiet button in the header's own colours (#186); the value chart with the Value page's
    ranges (1M, 3M default, 1Y, All), which show once there are two days of price history (#186); and when
    prices were last updated. The top bar takes the same colour on every page, rounded at the bottom on every page (#125 L9).
    At the top of Home it runs into the header with no seam; once you scroll past the header, its curve shows over
    the page. Bars that stick under it (Find's search, a set's filters) fill in behind its curve, so nothing scrolling
    underneath shows through. The theme Pokémon shows at 96 px, standing on a small pixel shadow, with its colour swatches.
14. Under the header on a phone: the release notice and Getting started when they show, then tiles on the
    theme's light colour: dexGRID (today's squares and its streak on its own line), the most valuable card and
    the chase that got cheaper most this week. On a wide screen the tiles sit in the header beside the chart.
15. Then Today's movers (Up and Down), Cards to review (on a phone, #125 L8) and Recently added as a grid of card pictures with price and who added it (6 on a phone, 8 on a wide
    screen), Chases that got cheaper and Cards to review. On a wide screen Recently added and Chases that got
    cheaper sit on the left, Today's movers and Cards to review on the right.
16. With no cards the header keeps the Pokémon and Update prices, and one panel offers Find, Scan (when
    scanning is on) and Import from CSV.
17. Every colour on Home is a theme role, a neutral or up/down, so another Pokémon repaints it in light and
    dark.

## Rules and limits

- Passwords have at least 8 characters and are kept as scrypt hashes with the settings in them (N 2^14, r 8, p 5,
  one of OWASP's recommended sets). A hash with older settings still works, and is replaced at the next log in.
- The changelog is read once on start, from the file copied into the image; nothing is fetched from another
  site, so release notes work offline.
- Each login's last-seen version is kept in `app_meta` as `notes_seen_<user id>`: no database step. Removing
  a login removes it.
- How the notes are written is a process rule: [Release notes](../../rules/writing.md#release-notes).

## Interfaces

- Pages: `GET /setup`, `/login`, `/account`; `GET` and `POST /login/code`; `POST /logout`,
  `/logout/everywhere`, `/account/password`, `/account/users…`, `/release-notes/seen` (`to=notes` goes on to Account's Release notes).
- Code: `app/auth.py` (logins, lockout), `app/routes/account.py`, `app/release_notes.py`,
  `app/templates/account.html`, `login_code.html`, `_release_notes.html`.
- Home: `GET /` (`?range=` picks the chart's range), `app/routes/home.py`, `app/home.py`, `app/templates/home.html`,
  `app/static/css/home.css`.
- Wireframes: [release-notes/](wireframes/release-notes/), [home-redesign/](wireframes/home-redesign/), [186-home-card-polish/](../plans/186-home-card-polish/wireframes/).
