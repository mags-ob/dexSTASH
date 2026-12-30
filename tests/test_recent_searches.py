"""#120: recent searches on an empty Find, Recently viewed per login, and spelling help for sets and artists."""
import sqlite3

from app import db, main, recent, recent_searches, spelling, tcgdex, web
from app.routes import search as search_pages
from test_app import SAMPLE_NAMES, FakeSearchAPI, _login, _setup_with_set, client  # noqa: F401  (the client fixture)

ARTISTS = ["Mitsuhiro Arita", "Kouki Saitou", "5ban Graphics"]


def _find(monkeypatch, client):
    monkeypatch.setattr(web, "api", FakeSearchAPI())
    monkeypatch.setattr(tcgdex, "artist_names", lambda api=None, max_age=0: ARTISTS)
    uid = _setup_with_set(client)
    recent_searches.clear(main.conn, uid)  # adding the set opened its page, which is a recent search too
    return uid


def _tiles(uid):
    return [(x["label"], x["kind"]) for x in recent_searches.latest(main.conn, uid)]


def _section(page: str) -> str:
    return page.split('class="recent-searches"')[1].split('class="cgrid recent-views"')[0] if "recent-searches" in page else ""


def test_an_empty_find_shows_recent_searches_above_recently_viewed(client, monkeypatch):
    """AC 1 and 6: newest first, three across, above Recently viewed; the same search twice shows once."""
    uid = _find(monkeypatch, client)
    client.get("/cards/t1-1")
    client.get("/search", params={"q": "Bulbasaur"})
    client.get("/search", params={"q": "Venusaur"})
    client.get("/search", params={"q": "bulbasaur"})  # again: back to the front, once
    assert _tiles(uid) == [("bulbasaur", "words"), ("Venusaur", "words")]
    page = client.get("/search").text
    assert page.index("Recent searches") < page.index("Recently viewed")
    assert "Clear all" in page and 'aria-label="Remove bulbasaur"' in page
    assert "Recent searches" not in client.get("/search", params={"q": "Bulbasaur"}).text  # only an empty Find


def test_recent_searches_are_kept_per_login(client, monkeypatch):
    """AC 1: each login has its own."""
    uid = _find(monkeypatch, client)
    client.get("/search", params={"q": "Bulbasaur"})
    client.post("/account/users", data={"username": "sam", "password": "squirtle99"})
    sam = _login("sam", "squirtle99")
    assert "Recent searches" not in sam.get("/search").text
    sam.get("/search", params={"q": "Venusaur"})
    sam_id = main.conn.execute("SELECT id FROM users WHERE username = 'sam'").fetchone()[0]
    assert _tiles(sam_id) == [("Venusaur", "words")] and _tiles(uid) == [("Bulbasaur", "words")]


def test_remove_one_and_clear_all(client, monkeypatch):
    """AC 2."""
    uid = _find(monkeypatch, client)
    for q in ("Bulbasaur", "Venusaur", "Alakazam"):
        client.get("/search", params={"q": q})
    gone = next(x["href"] for x in recent_searches.latest(main.conn, uid) if x["label"] == "Venusaur")
    client.post("/search/recent/remove", data={"href": gone})
    assert _tiles(uid) == [("Alakazam", "words"), ("Bulbasaur", "words")]
    client.post("/search/recent/clear")
    assert _tiles(uid) == [] and "Recent searches" not in client.get("/search").text


def test_a_tile_runs_the_same_search_again(client, monkeypatch):
    """AC 3: words, language, filters, sort and tag come back; the language is the one Find used."""
    uid = _find(monkeypatch, client)
    client.get("/search", params={"q": "Bulbasaur", "rarity": "Common", "sort": "number"})
    [tile] = recent_searches.latest(main.conn, uid)
    assert tile["href"].startswith("/search?q=Bulbasaur&lang=all&rarity=Common")
    assert tile["href"].replace("&", "&amp;") in client.get("/search").text
    assert "Common" in tile["sub"]


def test_only_searches_that_found_something_are_kept(client, monkeypatch):
    """AC 4: a misspelt search that finds nothing isn't kept, nor a search made to fix a scan or import, nor a
    deeper step of a search already shown."""
    uid = _find(monkeypatch, client)
    client.get("/search", params={"q": "Bulbasuar"})
    client.get("/search", params={"q": "Bulbasaur", "scan": "999"})
    client.get("/search", params={"q": "Bulbasaur", "deeper": 2})
    assert _tiles(uid) == []


def test_a_set_name_read_from_the_words_is_kept_spelt_right(client, monkeypatch):
    """AC 4 and 9: 'bulbasaur test sett' finds the set's card, and is kept as Find read it."""
    uid = _find(monkeypatch, client)
    page = client.get("/search", params={"q": "bulbasaur test sett"}).text
    assert "/preview/en/t1-1" in page
    assert _tiles(uid) == [("bulbasaur Test Set", "words")]


def test_opening_a_set_page_adds_a_set_tile(client, monkeypatch):
    """AC 5: tapping it opens the set page again."""
    uid = _find(monkeypatch, client)
    client.get("/sets/t1")
    [tile] = recent_searches.latest(main.conn, uid)
    assert (tile["label"], tile["kind"], tile["href"], tile["sub"]) == ("Test Set", "set", "/sets/t1", "Set")
    assert client.get(tile["href"]).status_code == 200


def test_recently_viewed_is_per_login(client, monkeypatch):
    """AC 7."""
    uid = _find(monkeypatch, client)
    client.get("/cards/t1-1")
    client.post("/account/users", data={"username": "sam", "password": "squirtle99"})
    sam = _login("sam", "squirtle99")
    assert "Recently viewed" not in sam.get("/search").text
    sam.get("/cards/t1-2")
    sam_id = main.conn.execute("SELECT id FROM users WHERE username = 'sam'").fetchone()[0]
    assert [r["card_id"] for r in recent.latest(main.conn, uid)] == ["t1-1"]
    assert [r["card_id"] for r in recent.latest(main.conn, sam_id)] == ["t1-2"]


def test_removing_a_login_removes_its_recent_lists(client, monkeypatch):
    """A new account given the same id must not see the old one's searches and views."""
    _find(monkeypatch, client)
    client.post("/account/users", data={"username": "sam", "password": "squirtle99"})
    sam = _login("sam", "squirtle99")
    sam.get("/cards/t1-2")
    sam.get("/search", params={"q": "Venusaur"})
    sam_id = main.conn.execute("SELECT id FROM users WHERE username = 'sam'").fetchone()[0]
    client.post(f"/account/users/{sam_id}/remove")
    assert main.conn.execute("SELECT COUNT(*) FROM card_views WHERE user_id = ?", (sam_id,)).fetchone()[0] == 0
    assert main.conn.execute("SELECT COUNT(*) FROM user_prefs WHERE user_id = ?", (sam_id,)).fetchone()[0] == 0


def test_step_24_copies_old_views_to_every_login_and_adds_the_scan_index():
    """AC 7: the shared list from before becomes each login's own, in the same order."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY);
        INSERT INTO users (id) VALUES (1), (2);
        CREATE TABLE card_views (card_id TEXT PRIMARY KEY, name TEXT NOT NULL DEFAULT '', number TEXT NOT NULL DEFAULT '',
                                 image_url TEXT, href TEXT NOT NULL, viewed_at TEXT NOT NULL);
        INSERT INTO card_views VALUES ('a', 'A', '1', NULL, '/cards/a', '2026-12-01T00:00:00Z'),
                                      ('b', 'B', '2', NULL, '/cards/b', '2026-12-02T00:00:00Z');
        CREATE TABLE scan_matches (scan_id INTEGER NOT NULL, card_id TEXT NOT NULL, PRIMARY KEY (scan_id, card_id));
    """)
    db._step_24(conn)
    assert [r["card_id"] for r in recent.latest(conn, 1)] == ["b", "a"] == [r["card_id"] for r in recent.latest(conn, 2)]
    indexes = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert {"scan_matches_card", "card_views_newest"} <= indexes
    db._step_24(conn)  # a new database (schema.sql's table already has user_id): nothing to rebuild
    assert conn.execute("SELECT COUNT(*) FROM card_views").fetchone()[0] == 4


def test_a_misspelt_set_or_words_in_another_order_still_find_the_set(client, monkeypatch):
    """AC 9: no set name has what was typed, so a close spelling is offered at the top, and kept as the set."""
    uid = _find(monkeypatch, client)
    for q in ("Dotted Sett", "Set Dotted"):
        page = client.get("/search", params={"q": q}).text
        assert 'class="set-hits"' in page and "Dotted Set" in page.split('class="set-hits"')[1]
    assert _tiles(uid) == [("Dotted Set", "set")]
    assert 'class="set-hits"' not in client.get("/search", params={"q": "Bulbasaur"}).text


def test_did_you_mean_offers_an_artist(client, monkeypatch):
    """AC 8: a misspelt artist finds nothing, and Find offers the artist."""
    _find(monkeypatch, client)
    page = client.get("/search", params={"q": "Mitsuhiro Arrita"}).text
    assert "Did you mean" in page and "Mitsuhiro Arita</strong></a> (artist)?" in page


def test_one_misspelt_word_of_an_artist_finds_the_artist(client, monkeypatch):
    """AC 8: a misspelt surname alone ("Arrita") gets Did you mean and a suggestion as you type."""
    _find(monkeypatch, client)
    page = client.get("/search", params={"q": "Arrita"}).text
    assert "Did you mean" in page and "Mitsuhiro Arita</strong></a> (artist)?" in page
    assert "Mitsuhiro Arita · Artist" in client.get("/search/suggest", params={"q": "Arrita"}).text


def test_did_you_mean_picks_the_closest_kind_and_a_pokemon_wins_a_tie(monkeypatch):
    """AC 8: one suggestion; an exact name gives none."""
    monkeypatch.setattr(web, "names", SAMPLE_NAMES)
    monkeypatch.setattr(tcgdex, "artist_names", lambda api=None, max_age=0: ["Porygon", "Kouki Saitou"])
    sets = [({"id": "pe", "plain_name": "Paldea Evolved", "set_id": "pe", "lang": "en"}, None)]
    assert search_pages._did_you_mean("Porygun", "Porygun", "all", sets)["kind"] == "pokemon"  # tie
    found = search_pages._did_you_mean("Paldea Evolvd", "Paldea Evolvd", "all", sets)
    assert (found["name"], found["kind"], found["href"]) == ("Paldea Evolved", "set", "/set-preview/en/pe")
    assert search_pages._did_you_mean("Charizard", "Charizard", "all", sets) is None  # spelt right


def test_suggestions_as_you_type_offer_sets_and_artists_without_asking_another_site(client, monkeypatch):
    """AC 8: only the lists already kept here (the artist list is read without the api, so never fetched)."""
    _find(monkeypatch, client)
    asked = []
    monkeypatch.setattr(tcgdex, "artist_names", lambda api=None, max_age=0: asked.append(api) or ARTISTS)
    assert "Test Set · Set" in client.get("/search/suggest", params={"q": "test s"}).text
    assert "Mitsuhiro Arita · Artist" in client.get("/search/suggest", params={"q": "mitsu"}).text
    assert asked and all(a is None for a in asked)


def test_words_in_any_order_score_alike():
    assert spelling._score("Evolved Paldea", "Paldea Evolved", any_order=True) == 1.0
    assert spelling._score("Evolved Paldea", "Paldea Evolved") < 0.85  # Pokémon names keep the old scoring


def test_spelling_help_stays_quick_with_long_lists():
    """The suggestions as you type check every Pokémon, set and artist name on each key, so they must stay quick
    (thousands of artists). Generous, so a slow machine still passes; before the quick bound this took ~0.25 s."""
    import random
    import string
    import time
    random.seed(1)
    word = lambda: "".join(random.choice(string.ascii_lowercase) for _ in range(random.randint(4, 9))).capitalize()
    artists = [f"{word()} {word()}" for _ in range(3000)] + ["Mitsuhiro Arita"]
    start = time.perf_counter()
    for typed in ("Mitsuhiro Arrita", "Arita Mitsuhiro", "pikachoo"):
        found = spelling.suggest(typed, artists, n=2, any_order=True)
    assert spelling.suggest("Arita Mitsuhiro", artists, n=2, any_order=True) == ["Mitsuhiro Arita"]
    assert time.perf_counter() - start < 1.0, found


def test_a_close_set_spelling_uses_the_quick_check_and_finds_the_same_sets(monkeypatch):
    """#152 AC1: no full comparison against every set on each search, and the same closest sets come back."""
    sets = [({"id": f"s{n}", "plain_name": f"Made Up Set {n}", "set_id": f"s{n}", "lang": "en"}, None) for n in range(300)]
    sets.append(({"id": "pe", "plain_name": "Paldea Evolved", "set_id": "pe", "lang": "en"}, None))
    sets.append(({"id": "ja-pe", "plain_name": "Clay Burst", "set_id": "ja:sv2d", "lang": "ja"}, "Paldea Evolved"))
    full = []
    real = spelling._score
    monkeypatch.setattr(spelling, "_score", lambda *a, **kw: full.append(a) or real(*a, **kw))
    found = search_pages._close_sets("Evolved Paldae", sets)
    assert [x["id"] for x in found] == ["pe", "ja-pe"]  # by its own name and by its English name
    assert full == []  # never the slow comparison per set
    assert search_pages._close_sets("Charizard", sets) == []
