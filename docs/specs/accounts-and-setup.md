# Accounts and first start

## Purpose

Let a household sign in to its one collection, each person with their own login, and give each login one
place for their own settings, the collection's downloads and backups, and what changed in each version.

## Behaviour

### First start and signing in

1. With no accounts yet, every page goes to Setup. Setup needs the setup code from the server's log (and
   `setup-code.txt` in the data folder); the first account made there is an admin. Setup works only once.
2. Wrong passwords and wrong setup codes count towards a lockout: after 5, that username (or address) waits
   10 minutes. A forgotten password is reset on the server with `python -m app.auth reset-password <username>`.
3. Sign-ins last 14 days. Sign out everywhere ends every sign-in of that login, this one too.

### Account

4. Account shows, in this order: who's signed in and Log out; Change your password; Sign out everywhere; Theme
   (Light or Dark, and the Pokémon whose colours the app takes); People (admins only); Add to your Home Screen;
   Download your stash; Data sources, Backups and Clear collection (admins of the first collection only);
   Release notes; About.
5. **People:** an admin adds a login (with or without admin rights), resets its password, makes it admin or
   member, or removes it. Everyone shares the one collection. An admin can't remove their own account, take
   away their own admin rights, or remove the account the collection belongs to.
6. **Backups and Clear collection:** see [deploy.md](deploy.md) and [my-stash.md](my-stash.md). A backup is
   made before Clear collection.

### Release notes (#142)

7. Account › Release notes lists each released version from `CHANGELOG.md`, newest first: the newest three,
   then Show older versions for the rest. Unreleased changes never show.
8. The version that's running is open and tagged "You're on this". Each version shows its one-line summary
   and its collector headings (New, Fixed, Changed). Its Technical part is folded. Versions from before
   1.1.0 show as they were written, with any update steps under Technical.
9. Issue numbers link to the issue on GitHub, and links to files in the repository open them on GitHub.
10. After the app updates, Home shows a notice above the collection value: "dexSTASH updated to <version>",
    the version's summary, Read the release notes, and ✕. ✕ hides it; Read the release notes hides it and
    opens Account at Release notes. Either one counts for that login only.
11. A login made on this version, including the first account of a new install, gets no notice for it. A
    login with no seen version yet (everyone, the first time this ships) gets the notice once.
12. No notice shows when the running version isn't in the changelog. Without `CHANGELOG.md` there's no
    section and no notice.

## Rules and limits

- The changelog is read once on start, from the file copied into the image; nothing is fetched from another
  site, so release notes work offline.
- Each login's last-seen version is kept in `app_meta` as `notes_seen_<user id>`: no database step. Removing
  a login removes it.
- How the notes are written is a process rule: [Release notes](../lifecycle.md#release-notes).

## Interfaces

- Pages: `GET /setup`, `/login`, `/account`; `POST /logout`,
  `/logout/everywhere`, `/account/password`, `/account/users…`, `/release-notes/seen` (`to=notes` goes on to Account's Release notes).
- Code: `app/auth.py` (logins, lockout), `app/routes/account.py`, `app/release_notes.py`,
  `app/templates/account.html`, `_release_notes.html`.
- Wireframes: [release-notes/](wireframes/release-notes/).
