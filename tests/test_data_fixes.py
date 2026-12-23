"""#110: data fixes. Files in data-fixes/ (checked here, no network), applied after the backup, after Check for
updates and each night; your own choices win; off puts back the source's data; GitHub's fixes wait a day."""
import json
from datetime import timedelta
from pathlib import Path

import numpy as np

from app import chase, clock, data_fixes, main, tcgcsv
from test_app import _entry, _setup_with_set, client  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "data-fixes"


def _fix(kind, why="The source has it wrong.", **fields):
    return {"format": 1, "type": kind, "why": why, **fields}


def _clear():
    main.conn.execute("DELETE FROM data_fixes")
    main.conn.execute("DELETE FROM app_meta WHERE key = ?", (data_fixes.AUTO_KEY,))
    main.conn.commit()


def _row(fix_id):
    return dict(main.conn.execute("SELECT * FROM data_fixes WHERE id = ?", (fix_id,)).fetchone())


# --- the files -------------------------------------------------------------------------------------------------

def test_every_fix_file_in_the_repository_is_on_the_menu_and_listed():
    """The check a fix's pull request has to pass: every file reads, picks a known type with its fields, and
    index.json lists exactly the files (GitHub is read through it)."""
    files = sorted(p.name for p in FOLDER.glob("*.json") if p.name != data_fixes.INDEX)
    listed = json.loads((FOLDER / data_fixes.INDEX).read_text(encoding="utf-8"))
    assert sorted(listed) == files, "data-fixes/index.json must list every fix file, and only those"
    for name in files:
        body = json.loads((FOLDER / name).read_text(encoding="utf-8"))
        assert data_fixes.problems(name[:-5], body) == [], name
    assert (ROOT / "Dockerfile").read_text().count("COPY data-fixes ./data-fixes") == 1  # the image carries them


def test_the_checker_says_what_is_wrong():
    assert data_fixes.problems("ok-one", _fix("set_name", set="sv03", name="Obsidian Flames")) == []
    assert data_fixes.problems("Bad Name", _fix("set_name", set="sv03", name="x"))[0].startswith("the file name")
    assert "type must be one of" in data_fixes.problems("a", _fix("rename_everything"))[0]
    assert data_fixes.problems("a", _fix("keep_arts_apart", cards=["a-1"])) == ["cards must list two or more different card ids"]
    assert data_fixes.problems("a", _fix("tcgplayer_set_match", set="sv03", group="17")) == ["group must be a whole number"]
    assert data_fixes.problems("a", _fix("cardtrader_set_match", set="sv03", expansion=None)) == []
    assert "why must say why" in data_fixes.problems("a", {"format": 1, "type": "set_name", "set": "a", "name": "b"})[0]
    assert data_fixes.problems("a", {**_fix("set_name", set="a", name="b"), "sql": "DROP"}) == ["unknown fields: sql"]
    assert data_fixes.problems("a", {"format": 2, "type": "from_the_future", "why": "later"}) == []  # skipped, not refused


def test_a_folder_file_that_does_not_check_is_left_out(tmp_path):
    (tmp_path / "good.json").write_text(json.dumps(_fix("set_name", set="t1", name="Fixed")))
    (tmp_path / "bad.json").write_text(json.dumps(_fix("set_name", set="t1")))
    (tmp_path / "broken.json").write_text("{")
    assert list(data_fixes.read_folder(tmp_path)) == ["good"]


# --- applying each type -------------------------------------------------------------------------------------------

def test_a_set_name_fix_applies_comes_back_after_a_download_and_turns_off(client):
    _setup_with_set(client)
    _clear()
    old = main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0]
    data_fixes.sync(main.conn, release={"t1-name": _fix("set_name", set="t1", name="Fixed Name")}, github={})
    assert data_fixes.apply(main.conn) == {"on": 1, "off": 0, "yours": 0}
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] == "Fixed Name"
    main.conn.execute("UPDATE sets SET name = ? WHERE set_id = 't1'", (old,))  # a download brings the mistake back
    data_fixes.apply(main.conn)
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] == "Fixed Name"
    data_fixes.choose(main.conn, {"t1-name": False})
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] == old  # the source's again
    assert _row("t1-name")["status"] == "off" and _row("t1-name")["seen"] == 1


def test_english_name_and_card_number_fixes(client):
    _setup_with_set(client)
    _clear()
    data_fixes.sync(main.conn, release={"en": _fix("english_set_name", set="t1", name="Test Set EN"),
                                        "num": _fix("card_number", card="t1-1", number="TG01")}, github={})
    data_fixes.apply(main.conn)
    assert main.conn.execute("SELECT english_name FROM sets WHERE set_id = 't1'").fetchone()[0] == "Test Set EN"
    row = main.conn.execute("SELECT number, is_main_set FROM cards WHERE id = 't1-1'").fetchone()
    assert (row[0], row[1]) == ("TG01", 0)
    data_fixes.choose(main.conn, {"num": False})
    assert main.conn.execute("SELECT number, is_main_set FROM cards WHERE id = 't1-1'").fetchone()[0] == "1"


def test_a_fix_for_something_not_stored_waits(client):
    _setup_with_set(client)
    _clear()
    data_fixes.sync(main.conn, release={"later": _fix("set_name", set="sv99", name="Later")}, github={})
    data_fixes.apply(main.conn)
    assert _row("later")["status"] == "missing"


def test_a_tcgplayer_match_fix_is_kept_and_your_own_pick_wins(client):
    _setup_with_set(client)
    _clear()
    main.conn.execute("INSERT OR REPLACE INTO tcgcsv_groups (category, group_id, name) VALUES (3, 900, 'Test Group')")
    main.conn.execute("INSERT OR REPLACE INTO tcgcsv_groups (category, group_id, name) VALUES (3, 901, 'Other Group')")
    main.conn.execute("DELETE FROM tcgcsv_sets WHERE set_id = 't1'")
    main.conn.commit()
    data_fixes.sync(main.conn, release={"tc": _fix("tcgplayer_set_match", set="t1", group=900)}, github={})
    data_fixes.apply(main.conn)
    assert main.conn.execute("SELECT group_id, matched_by FROM tcgcsv_sets WHERE set_id = 't1'").fetchone()[:] == (900, "fix")
    tcgcsv.match_sets(main.conn)  # the automatic match leaves it
    assert main.conn.execute("SELECT matched_by FROM tcgcsv_sets WHERE set_id = 't1'").fetchone()[0] == "fix"
    client.post("/account/data/tcgcsv/pick", data={"set_id": "t1", "group": "901"})  # yours
    assert main.conn.execute("SELECT group_id, matched_by FROM tcgcsv_sets WHERE set_id = 't1'").fetchone()[:] == (901, "you")
    assert _row("tc")["status"] == "yours"
    page = client.get("/account/data/fixes").text
    assert "Your choice" in page and "You set this yourself, so the fix isn't needed." in page
    data_fixes.choose(main.conn, {"tc": False})
    assert main.conn.execute("SELECT group_id FROM tcgcsv_sets WHERE set_id = 't1'").fetchone()[0] == 901  # still yours


def test_a_cardtrader_match_fix_and_your_pick(client):
    _setup_with_set(client)
    _clear()
    main.conn.execute("DELETE FROM ct_sets WHERE set_id = 't1'")
    main.conn.commit()
    data_fixes.sync(main.conn, release={"ct": _fix("cardtrader_set_match", set="t1", expansion=None)}, github={})
    data_fixes.apply(main.conn)
    assert main.conn.execute("SELECT expansion_id, picked FROM ct_sets WHERE set_id = 't1'").fetchone()[:] == (None, 2)
    data_fixes.choose(main.conn, {"ct": False})
    assert main.conn.execute("SELECT 1 FROM ct_sets WHERE set_id = 't1'").fetchone() is None  # matched again next read
    main.conn.execute("INSERT INTO ct_sets (set_id, expansion_id, picked, checked_at) VALUES ('t1', 5, 1, 'x')")
    data_fixes.choose(main.conn, {"ct": True})
    assert _row("ct")["status"] == "yours"
    assert main.conn.execute("SELECT expansion_id, picked FROM ct_sets WHERE set_id = 't1'").fetchone()[:] == (5, 1)


def test_art_fixes_keep_apart_and_join_under_your_own_fixes():
    """The Snorlax case: two same-artist cards that score as one art are kept apart; a missed pair is joined."""
    v = np.array([1.0, 0.0])
    cards = [{"card_id": c, "lang": lang, "illustrator": "GOSSAN", "release_date": "2025", "rarity": "Rare"}
             for c, lang in (("sv09-117", "en"), ("ja:SV2a-181", "ja"), ("ja:SV9-075", "ja"))]
    art = {c["card_id"]: v for c in cards}
    together = chase.group(cards, {}, [], art=art)
    assert len(together) == 1
    apart = ({frozenset(("sv09-117", "ja:SV2a-181"))}, [])
    split = chase.group(cards, {}, [], art=art, rules=apart)
    assert {frozenset(a["cards"]) for a in split} == {frozenset({"sv09-117", "ja:SV9-075"}), frozenset({"ja:SV2a-181"})}
    # your own fix wins over the data fix
    yours = [{"card_id": "ja:SV2a-181", "join_card_id": "sv09-117"}]
    assert len(chase.group(cards, {}, yours, art=art, rules=apart)) == 1
    far = {"sv09-117": v, "ja:SV2a-181": np.array([0.0, 1.0]), "ja:SV9-075": np.array([0.6, -0.8])}
    joined = chase.group(cards, {}, [], art=far, rules=(set(), [("sv09-117", "ja:SV2a-181")]))
    assert frozenset({"sv09-117", "ja:SV2a-181"}) in {frozenset(a["cards"]) for a in joined}


def test_art_rules_read_only_fixes_that_are_on(client):
    _setup_with_set(client)
    _clear()
    data_fixes.sync(main.conn, release={"apart": _fix("keep_arts_apart", cards=["t1-1", "t1-2"]),
                                        "join": _fix("join_arts", cards=["t1-2", "t1-3"])}, github={})
    data_fixes.apply(main.conn)
    assert data_fixes.art_rules(main.conn) == ({frozenset(("t1-1", "t1-2"))}, [("t1-2", "t1-3")])
    data_fixes.choose(main.conn, {"apart": False})
    assert data_fixes.art_rules(main.conn)[0] == set()


# --- arriving: release, GitHub, auto apply ---------------------------------------------------------------------

def test_github_fixes_wait_a_day_and_go_when_removed(client, monkeypatch):
    _setup_with_set(client)
    _clear()
    asked = []

    def get(url):
        asked.append(url)
        if url.endswith("index.json"):
            return ["t1-name.json", "broken.json"]
        if url.endswith("broken.json"):
            return {"format": 1, "type": "set_name"}
        return _fix("set_name", set="t1", name="From GitHub")
    github = data_fixes.fetch_github(get)
    assert list(github) == ["t1-name"]
    assert asked[0] == "https://raw.githubusercontent.com/mags-ob/dexSTASH/main/data-fixes/index.json"
    data_fixes.sync(main.conn, release={}, github=github)
    data_fixes.apply(main.conn)
    assert _row("t1-name")["status"] == "waiting"
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] != "From GitHub"
    main.conn.execute("UPDATE data_fixes SET first_seen = ?", (clock.since(timedelta(days=1, minutes=1)),))
    data_fixes.apply(main.conn)
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] == "From GitHub"
    assert data_fixes.sync(main.conn, release={}, github=None) == []  # GitHub not reached: kept
    assert _row("t1-name")
    data_fixes.sync(main.conn, release={}, github={})  # gone from main: undone and forgotten
    assert main.conn.execute("SELECT COUNT(*) FROM data_fixes").fetchone()[0] == 0
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] != "From GitHub"
    assert data_fixes.fetch_github(lambda url: (_ for _ in ()).throw(OSError("offline"))) is None


def test_with_auto_apply_off_new_fixes_wait_marked_new(client):
    _setup_with_set(client)
    _clear()
    client.post("/account/data/fixes/auto", data={})
    assert not data_fixes.auto(main.conn)
    data_fixes.sync(main.conn, release={"t1-name": _fix("set_name", set="t1", name="Waits")}, github={})
    data_fixes.apply(main.conn)
    assert _row("t1-name")["wanted"] == 0 and _row("t1-name")["status"] == "off"
    page = client.get("/account/data/fixes").text
    assert '<span class="ds-new">New</span>' in page
    assert "1 new" in client.get("/account/data").text
    client.get("/account/data/fixes/t1-name")  # opened once: no longer New
    assert '<span class="ds-new">New</span>' not in client.get("/account/data/fixes").text
    client.post("/account/data/fixes/auto", data={"on": "1"})
    assert data_fixes.auto(main.conn)


# --- the pages ----------------------------------------------------------------------------------------------

def test_the_data_fixes_page_turn_all_and_one_fix(client):
    _setup_with_set(client)
    _clear()
    data_fixes.sync(main.conn, release={"a-name": _fix("set_name", set="t1", name="Fixed"),
                                        "b-en": _fix("english_set_name", set="t1", name="EN")}, github={})
    data_fixes.apply(main.conn)
    page = client.get("/account/data/fixes").text
    assert "2 fixes &middot; 2 on, 0 off" in page and 'id="site-fixes"' in page and 'id="fixes-auto"' in page
    assert 'name="all" value="on"' in page and 'name="all" value="off"' in page and 'data-heavy="Applying fixes…"' in page
    assert 'type="checkbox" role="switch" name="on"' not in page.split('class="ds-list ds-fixes"')[1]  # rows: status only
    r = client.post("/account/data/fixes/apply", data={"all": "off"})
    assert "0 fixes on, 2 off." in r.text and "Turned off, so the source" in r.text and "<dialog open" in r.text
    assert not any(f["on"] for f in data_fixes.listing(main.conn))
    one = client.get("/account/data/fixes/a-name").text
    assert "Use this fix" in one and "data-apply" in one and "See it on GitHub" in one
    assert "/data-fixes/a-name.json" in one and 'href="/sets/t1"' in one
    r = client.post("/account/data/fixes/a-name", data={"on": "1"})
    assert "Turned on: Set name." in r.text
    assert main.conn.execute("SELECT name FROM sets WHERE set_id = 't1'").fetchone()[0] == "Fixed"
    assert client.get("/account/data/fixes/nope").status_code == 404


def test_no_fixes_yet_and_the_list_row(client):
    _setup_with_set(client)
    _clear()
    data_fixes.set_github(main.conn, False)
    page = client.get("/account/data/fixes").text
    assert "No data fixes yet" in page and "Get newer fixes from GitHub" in page
    assert 'name="all"' not in page
    listing = client.get("/account/data").text
    row = listing.split('href="/account/data/fixes"', 1)[1].split("</a>", 1)[0]
    assert "<b>Data fixes</b>" in row and "None yet" in row and "newer fixes from GitHub off" in row


def test_needs_a_fix_holds_the_unmatched_sets(client, monkeypatch):
    _setup_with_set(client)
    from app.routes import data_sources
    real = data_sources._data_context

    def unmatched(*a, **k):
        context = real(*a, **k)
        context.update(tcgcsv_on=True, tcgcsv_unmatched=[{"set_id": "t1", "language": "en", "name": "Test Set"}],
                       tcgcsv={**context["tcgcsv"], "groups_at": "2026-12-01"})
        return context
    monkeypatch.setattr(data_sources, "_data_context", unmatched)
    fixes = client.get("/account/data/fixes").text
    box = fixes[fixes.index('id="needs-fix"'):]
    assert "Needs a fix" in box and 'action="/account/data/tcgcsv/pick"' in box
    keys = client.get("/account/data/keys").text
    assert 'action="/account/data/tcgcsv/pick"' not in keys and 'href="/account/data/fixes#needs-fix"' in keys
    r = client.post("/account/data/tcgcsv/pick", data={"set_id": "t1", "group": "x"}, follow_redirects=False)
    # What happened shows just above Needs a fix, so the page lands there
    assert r.headers["location"].startswith("/account/data/fixes?") and r.headers["location"].endswith("#fix-said")
    said = client.get(r.headers["location"]).text
    assert said.count('class="ds-said"') == 1 and said.index('id="fix-said"') < said.index('id="needs-fix"')
    assert "1 of your sets isn&#39;t matched on TCGplayer" in said or "1 of your sets isn't matched on TCGplayer" in said


def test_find_a_match_years_only_for_english_sets(client):
    """TCGplayer's date on a Japanese set is when it was listed, so those show no year and come in name order."""
    from app.routes import data_sources
    main.conn.executemany("INSERT OR REPLACE INTO tcgcsv_groups (category, group_id, name, abbreviation, published_on) VALUES (?, ?, ?, '', ?)",
                    [(3, 9001, "Base Set", "1999-01-09T00:00:00"), (85, 9002, "Gym Challenge", "2026-05-01T00:00:00"),
                     (85, 9003, "Battle Road", "2026-06-01T00:00:00")])
    en = {c[0]: c for c in data_sources._match_choices("tcgcsv", "en")}
    assert en[9001][2] == "1999"
    ja = [c for c in data_sources._match_choices("tcgcsv", "ja") if c[0] in (9002, 9003)]
    assert [c[1] for c in ja] == ["Battle Road", "Gym Challenge"] and all(c[2] == "" for c in ja)


def test_setup_suggests_github_fixes_and_home_hints_until_on(client):
    from app import welcome
    client.post("/setup", data={"code": main.web.setup_code(), "username": "misty", "password": "pikachu123"})
    # Step 3 lists it unticked under Extra sites, marked Suggested (the tests skip the wizard, so: its template)
    text = (ROOT / "app/templates/welcome.html").read_text()
    part = text.split('name="site-fixes"', 1)[1].split("</label>", 1)[0]
    assert "Data fixes from GitHub" in part and 'class="wz-suggested">Suggested' in part
    assert 'data_fixes.set_github(conn, form.get("site-fixes") == "1")' in (ROOT / "app/routes/welcome.py").read_text()
    user = dict(main.conn.execute("SELECT id, 1 AS owner, id AS collection_id FROM users").fetchone())
    main.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('getting_started', 'show')")
    data_fixes.set_github(main.conn, False)
    assert welcome.getting_started(main.conn, user, False)["fixes_hint"]
    r = client.post("/account/data/fixes/github", data={"on": "1"})
    assert "Newer fixes come from GitHub each night." in r.text and data_fixes.github_on(main.conn)
    assert not welcome.getting_started(main.conn, user, False)["fixes_hint"]
    data_fixes.set_github(main.conn, False)


def test_find_a_match_then_confirm_then_undo(client, monkeypatch):
    """Her ask 16 Dec: no dropdown. Find a match searches a list you tap, a card confirms (only Save match saves,
    Enter never does), and every pick stays under Matched by you with Undo, back to the automatic match."""
    _setup_with_set(client)
    _clear()
    main.conn.execute("INSERT OR REPLACE INTO tcgcsv_groups (category, group_id, name, published_on) "
                      "VALUES (3, 900, 'SV9: Battle Partners', '2025-01-24')")
    main.conn.execute("DELETE FROM tcgcsv_sets WHERE set_id = 't1'")
    main.conn.commit()
    from app.routes import data_sources
    real = data_sources._data_context

    def unmatched(*a, **k):
        context = real(*a, **k)
        context.update(tcgcsv_on=True, tcgcsv_unmatched=[{"set_id": "t1", "language": "en", "name": "Test Set"}],
                       tcgcsv={**context["tcgcsv"], "groups_at": "2026-12-01"})
        return context
    monkeypatch.setattr(data_sources, "_data_context", unmatched)
    page = client.get("/account/data/fixes").text
    row = page[page.index('class="ds-match"'):]
    assert "<select" not in row.split("</details>")[0] and "data-find>Find a match</button>" in row
    assert 'type="search" data-search' in row and "Save match</button>" in row and 'data-change>Change' in row
    assert '<script type="application/json" id="ds-sets-tcgcsv-en">' in page and '[900, "SV9: Battle Partners", "2025"]' in page
    script = (ROOT / "app/static/js/data-sources.js").read_text()
    assert 'if (e.key === "Enter") e.preventDefault()' in script and "includes(w)" in script
    r = client.post("/account/data/tcgcsv/pick", data={"set_id": "t1", "group": "900"}, follow_redirects=False)
    assert "undo=tcgcsv%3At1" in r.headers["location"]
    page = client.get(r.headers["location"]).text
    assert "Saved: Test Set → SV9: Battle Partners." in page and 'action="/account/data/tcgcsv/unpick"' in page
    mine = page[page.index('id="matched-by-you"'):]
    assert "TCGplayer: SV9: Battle Partners" in mine
    r = client.post("/account/data/tcgcsv/unpick", data={"set_id": "t1"})
    assert "Undone." in r.text and 'id="matched-by-you"' not in r.text
    assert main.conn.execute("SELECT matched_by FROM tcgcsv_sets WHERE set_id = 't1' AND matched_by = 'you'").fetchone() is None


def test_a_cardtrader_pick_can_be_undone(client):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM ct_sets WHERE set_id = 't1'")
    main.conn.commit()
    r = client.post("/account/data/cardtrader/pick", data={"set_id": "t1", "expansion": ""}, follow_redirects=False)
    assert "undo=cardtrader%3At1" in r.headers["location"]
    page = client.get(r.headers["location"]).text
    assert "Saved: Test Set → not on CardTrader." in page and "CardTrader: not on CardTrader" in page
    client.post("/account/data/cardtrader/unpick", data={"set_id": "t1"})
    assert main.conn.execute("SELECT 1 FROM ct_sets WHERE set_id = 't1'").fetchone() is None


def test_set_with_no_english_name_shows_what_is_known(client, monkeypatch):
    """PR 181 test: an unmatched set with no English name shows its code, date, cards, series and a look-up link."""
    _setup_with_set(client)
    _entry(client, "t1", "1", "normal")
    main.conn.execute("UPDATE sets SET name = '新たなる試練の向こう', series = 'Neo', release_date = '2001-03-01', "
                      "english_name = NULL WHERE set_id = 't1'")
    main.conn.commit()
    from app.routes import data_sources
    real = data_sources._data_context

    def unmatched(*a, **k):
        context = real(*a, **k)
        context.update(tcgcsv_on=True, tcgcsv_unmatched=[{"set_id": "t1", "language": "ja", "name": "新たなる試練の向こう"}],
                       tcgcsv={**context["tcgcsv"], "groups_at": "2026-12-01"})
        return context
    monkeypatch.setattr(data_sources, "_data_context", unmatched)
    page = client.get("/account/data/fixes").text
    facts = page.split('class="ds-facts"')[1].split("</div>\n")[0]
    assert "no English name yet" in page and "<dd>t1</dd>" in facts and "<dd>2001-03</dd>" in facts and "<dd>Neo</dd>" in facts
    assert "you have 1" in facts and "bulbapedia.bulbagarden.net/w/index.php?search=" in facts and 'href="/sets/t1"' in facts
    main.conn.execute("UPDATE sets SET english_name = 'Beyond' WHERE set_id = 't1'")
    main.conn.commit()
    assert data_sources._set_facts("t1") is None  # a set with an English name needs none of it
