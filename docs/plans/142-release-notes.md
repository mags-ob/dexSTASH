# 142: Show release notes on Account and Home after an update

**Issue:** [#142](https://github.com/mags-ob/dexSTASH/issues/142). The issue decides; this file explains.
Process rule for writing the notes: [#143](https://github.com/mags-ob/dexSTASH/issues/143).

## Decisions (maintainer, 5 Dec 2026: "all suggested")

- A dismissal is per login.
- Account shows the last three versions, with "Show older versions" for the rest.
- The Home notice is a short line with the version's one-line summary and a link to Account.
- A new install, or a new login, gets no notice for the version it starts on.

## Wireframes (phone width)

- [Home notice](../specs/wireframes/release-notes/1-home-notice.png): a panel above the value card. Title
  "dexSTASH updated to 1.1.0", the version's summary, "Read the release notes", and ✕.
- [Account › Release notes](../specs/wireframes/release-notes/2-account-release-notes.png): just above About.
  The running version is open and tagged "You're on this"; its Technical part is folded. Older versions are
  folded. "Show older versions" opens the rest.

The wording in the wireframes is made up to show the layout.

## How it works

- **Source:** `CHANGELOG.md`, read once on start and kept in memory. `## Unreleased` is never shown. Each
  version gives its number, one-line summary, the collector headings (New, Fixed, Changed) and a Technical
  part (#143 sets the layout). Versions written before #143 have no Technical heading: they show as they are.
- **Text:** a small converter for what the changelog uses (bold, inline code, links, bullet lists), escaping
  everything else. Issue numbers like (#123) link to the issue on GitHub. Links to `docs/…` point at the file
  on GitHub. No new package.
- **Image:** `CHANGELOG.md` is copied into the Docker image (`.dockerignore` leaves out `*.md` today, so add
  `!CHANGELOG.md` and a `COPY`). A missing file means no section and no notice, never an error.
- **Seen version:** stored per login in `app_meta` (`notes_seen_<user id>`), so there's no database step and
  an older version still starts. Set to the running version when a login is made. A login with nothing stored
  (everyone, the first time this ships) sees the notice once.
- **Notice:** shown on Home when the login's seen version is older than the running one and the running
  version has notes. ✕ posts to `/release-notes/seen`, which stores the running version and reloads Home.
  "Read the release notes" posts there too (`to=notes`) and goes on to `/account#release-notes`. (12 Dec review: it
  was a `?notes=read` link, which a phone loading pages ahead could follow and hide the notice. The form is sent
  the browser's own way, `data-native`, because the app's script-sent forms lose the `#release-notes` part.)
- **No other site:** nothing is fetched; works offline.

## Files

- New `app/release_notes.py` (parse, convert, seen/unseen), `app/templates/_release_notes.html`,
  `app/static/css/release-notes.css`.
- `app/routes/account.py` and `account.html` (section), `app/routes/home.py` and `home.html` (notice), a small
  `POST /release-notes/seen`.
- Where logins are made: set the seen version.
- `Dockerfile`, `.dockerignore`.
- Docs: new spec `docs/specs/accounts-and-setup.md` (written from the current code first, as this is the first
  issue to touch Account), `docs/concepts.md` (term: Release notes), `CHANGELOG.md` line.

## Tests

- Parser: versions in order, Unreleased skipped, summary and Technical split, old-style versions, escaping,
  issue links, missing file.
- Account: section shows the last three, the running one open and tagged, Show older lists the rest.
- Home: notice for a login that hasn't seen the version; gone after ✕; still shown to another login; none for a
  new login; none when the running version has no notes.
- No test touches the network.

## Built (5 Dec 2026)

- As planned, with the change to "Read the release notes" above.
- Two older tests checked that a member's Account doesn't contain the words "Backups" and "Data sources";
  release notes now use those words, so they check the section headings instead.
- `tools/make_diagrams.py` was run again (one more route).
- Full suite and ruff pass in the cloud; gitleaks and private words not checked there.
