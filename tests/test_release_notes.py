"""Release notes on Account and Home after an update (#142)."""
from test_app import client  # noqa: F401  (the app with a fresh database)

import pytest

from app import __version__, auth, main, release_notes, web


@pytest.fixture(autouse=True)
def _fresh_notes():
    """Each test reads its own changelog; the real one is read again afterwards."""
    release_notes.all_versions.cache_clear()
    yield
    release_notes.all_versions.cache_clear()

CHANGELOG = """# Changelog

Intro text.

## Unreleased

### New
- **Not released yet** (#999).

## 1.10.0

Ten: something for <collectors>.

### New
- **Trade by link.** Send a friend a link (#62), see [Updating](docs/updating.md) and `DEXSTASH_X`.
  A second line of the same bullet.

### Fixed
- **Quicker scans** (#63).

### Technical
**After updating:** database step 24.

- A code change (#143).

## 1.9.0

Nine.

### Fixed
- Nine fixed.

## 1.0.0

The first public release.

**Before updating:** back up.

### Added
- Old style.
"""


def test_parse_newest_first_and_skips_unreleased():
    versions = release_notes.parse(CHANGELOG)
    assert [v["version"] for v in versions] == ["1.10.0", "1.9.0", "1.0.0"]
    assert all("Not released" not in str(v) for v in versions)


def test_parse_splits_summary_collector_part_and_technical():
    v = release_notes.parse(CHANGELOG)[0]
    assert v["summary"] == "Ten: something for <collectors>."
    assert v["summary_html"] == "Ten: something for &lt;collectors&gt;."  # escaped
    assert [s["title"] for s in v["sections"]] == ["New", "Fixed"]
    new = v["sections"][0]["html"]
    assert "<b>Trade by link.</b>" in new and "A second line of the same bullet." in new
    assert 'href="https://github.com/mags-ob/dexSTASH/issues/62"' in new
    assert 'href="https://github.com/mags-ob/dexSTASH/blob/main/docs/updating.md"' in new
    assert "<code>DEXSTASH_X</code>" in new
    assert "database step 24" in v["technical_html"] and "#143" in v["technical_html"]
    assert "database step" not in new


def test_parse_old_style_version_keeps_its_steps_under_technical():
    old = release_notes.parse(CHANGELOG)[-1]
    assert old["summary"] == "The first public release."
    assert [s["title"] for s in old["sections"]] == ["Added"]
    assert "Before updating" in old["technical_html"]


def test_missing_changelog_shows_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(release_notes, "CHANGELOG", tmp_path / "none.md")
    assert release_notes.for_account()["shown"] == [] and release_notes.running() is None


def test_real_changelog_has_the_running_version():
    assert release_notes.running() is not None


def _use(monkeypatch, tmp_path, running="1.10.0"):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(CHANGELOG, encoding="utf-8")
    monkeypatch.setattr(release_notes, "CHANGELOG", path)
    monkeypatch.setattr(release_notes, "__version__", running)
    monkeypatch.setattr(release_notes, "SHOWN", 2)
    release_notes.all_versions.cache_clear()


def _setup(c):
    c.post("/setup", data={"code": web.setup_code(), "username": "misty", "password": "pikachu123"})
    return main.conn.execute("SELECT id FROM users WHERE username = 'misty'").fetchone()[0]


def test_new_login_gets_no_notice(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path)
    _setup(client)
    assert "rn-notice" not in client.get("/").text


def test_notice_after_update_until_dismissed_per_login(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path)
    misty = _setup(client)
    brock = auth.create_user(main.conn, "brock", "pikachu123", collection_id=misty)
    for user_id in (misty, brock):  # both logins last saw 1.9.0: the app has been updated since
        main.conn.execute("UPDATE app_meta SET value = '1.9.0' WHERE key = ?", (f"notes_seen_{user_id}",))
    main.conn.commit()
    home = client.get("/").text
    assert "rn-notice" in home and "updated to 1.10.0" in home and "something for &lt;collectors&gt;" in home
    client.post("/release-notes/seen")
    assert "rn-notice" not in client.get("/").text
    assert release_notes.notice(main.conn, brock) is not None  # Brock hasn't dismissed it


def test_login_that_never_saw_notes_gets_the_notice(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path)
    misty = _setup(client)
    main.conn.execute("DELETE FROM app_meta WHERE key = ?", (f"notes_seen_{misty}",))  # made before #142
    main.conn.commit()
    assert "rn-notice" in client.get("/").text


def test_reading_the_notes_on_account_dismisses_the_notice(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path)
    misty = _setup(client)
    main.conn.execute("UPDATE app_meta SET value = '1.9.0' WHERE key = ?", (f"notes_seen_{misty}",))
    main.conn.commit()
    home = client.get("/").text
    assert 'name="to" value="notes"' in home and "?notes=read" not in home
    client.get("/account?notes=read")  # a link a phone loads ahead no longer hides it
    assert "rn-notice" in client.get("/").text
    reply = client.post("/release-notes/seen", data={"to": "notes"}, follow_redirects=False)
    assert reply.headers["location"] == "/account#release-notes"
    assert "rn-notice" not in client.get("/").text


def test_changelog_links_keep_dot_folders_whole():
    assert release_notes._link(".github/CONTRIBUTING.md").endswith("/blob/main/.github/CONTRIBUTING.md")
    assert release_notes._link("./docs/updating.md").endswith("/blob/main/docs/updating.md")


def test_no_notice_when_running_version_has_no_notes(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path, running="2.0.0")
    misty = _setup(client)
    main.conn.execute("DELETE FROM app_meta WHERE key = ?", (f"notes_seen_{misty}",))
    main.conn.commit()
    assert "rn-notice" not in client.get("/").text


def test_account_shows_newest_versions_running_one_open(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path, running="1.9.0")
    _setup(client)
    page = client.get("/account").text
    section = page[page.index('id="release-notes"'):page.index('id="about"')]
    assert section.index("1.10.0") < section.index("1.9.0") < section.index("Show older versions") < section.index("1.0.0")
    running = section[section.index("<details class=\"rn-version\" open>"):]
    assert running.startswith('<details class="rn-version" open>\n  <summary>1.9.0<span class="rn-tag">You\'re on this')
    assert "<summary>Technical</summary>" in section


def test_removed_login_forgets_its_seen_version(client, monkeypatch, tmp_path):  # noqa: F811
    _use(monkeypatch, tmp_path)
    misty = _setup(client)
    brock = auth.create_user(main.conn, "brock", "pikachu123", collection_id=misty)
    admin = main.conn.execute("SELECT * FROM users WHERE id = ?", (misty,)).fetchone()
    auth.remove_user(main.conn, admin, brock)
    assert release_notes.seen(main.conn, brock) is None


def test_nothing_is_fetched_from_another_site():
    source = (release_notes.CHANGELOG.parent / "app" / "release_notes.py").read_text(encoding="utf-8")
    assert "sites" not in source and "httpx" not in source
    assert __version__  # the running version comes from the app itself
