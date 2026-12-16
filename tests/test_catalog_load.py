"""#125: the whole card catalog, kept in the catalog file; sets copied into the main file from it."""
import json

import pytest

from app import catalog, catalog_load, card_index, db, main
from test_app import _entry, _setup_with_set, client  # noqa: F401
from conftest import data_pages  # noqa: E402


@pytest.fixture(autouse=True)
def _empty_catalog():
    """Each test starts with no catalog sets (the test database is reused between tests)."""
    yield
    for sql in ("DELETE FROM index_sets", "DELETE FROM index_cards",
                "DELETE FROM app_meta WHERE key LIKE 'catalog_%'"):
        main.conn.execute(sql)
    main.conn.commit()


class NoNetwork:
    """TCGdex that must not be asked: copying a set from the catalog downloads nothing (but kept cards' details)."""
    lang = "en"

    def __init__(self):
        self.asked = []

    def get_card(self, card_id):
        self.asked.append(card_id)
        return {"id": card_id, "name": "Kept", "variants": {"holo": True}, "rarity": "Rare"}

    def get_set(self, set_id):
        raise AssertionError("no download")


def _index_set(set_id="nx1", cards=3):
    with db.transaction(main.conn):
        main.conn.execute("INSERT OR REPLACE INTO index_sets (lang, set_id, cards, listed, fetched_at, name, series, "
                          "release_date, printed_total, total, logo, symbol) VALUES ('en', ?, ?, ?, '2026-12-12T00:00:00Z', "
                          "'Neo Example', 'Neo', '2000-06-01', ?, ?, 'https://assets.example/logo', NULL)",
                          (set_id, cards, cards, cards, cards))
        for n in range(1, cards + 1):
            detail = {"id": f"{set_id}-{n}", "localId": str(n), "name": f"Card {n}", "rarity": "Common",
                      "variants": {"normal": n != 1, "holo": n == 1, "reverse": False, "firstEdition": True},
                      "category": "Pokemon", "types": ["Psychic"], "stage": "Basic"}
            main.conn.execute("INSERT OR REPLACE INTO index_cards (lang, id, set_id, local_id, name, folded, image, "
                              "rarity, illustrator, kind, dex_ids, detail) VALUES ('en', ?, ?, ?, ?, ?, NULL, 'Common', "
                              "'Ken Sugimori', 'pokemon', NULL, ?)",
                              (f"{set_id}-{n}", set_id, str(n), f"Card {n}", f"card {n}", json.dumps(detail)))


def test_a_set_is_copied_from_the_catalog_with_no_download(client):
    _setup_with_set(client)
    _index_set()
    api = NoNetwork()
    assert catalog.copy_set(main.conn, api, "nx1") == 3 and api.asked == []
    row = main.conn.execute("SELECT s.name, s.series, s.release_date, s.printed_total, c.has_holo, c.has_normal, "
                            "c.has_first_ed, c.types FROM cards c JOIN sets s ON s.set_id = c.set_id "
                            "WHERE c.id = 'nx1-1'").fetchone()
    assert tuple(row) == ("Neo Example", "Neo", "2000-06-01", 3, 1, 0, 1, "Psychic")
    assert catalog.copy_set(main.conn, api, "not-there") is None  # then load_set asks TCGdex, as before


def test_a_kept_card_still_gets_its_full_details_for_its_prices(client):
    _setup_with_set(client)
    _index_set()
    main.conn.execute("INSERT INTO opened_cards (card_id, opened_at) VALUES ('nx1-2', '2026-12-12T00:00:00Z')")
    api = NoNetwork()
    catalog.copy_set(main.conn, api, "nx1")
    assert api.asked == ["nx1-2"]


def test_opening_a_card_whose_set_left_the_main_file_brings_it_back(client, monkeypatch):
    _setup_with_set(client)
    _index_set()
    monkeypatch.setattr(main.web, "api_for", lambda lang: NoNetwork())
    assert client.get("/cards/nx1-2").status_code == 200
    assert main.conn.execute("SELECT 1 FROM cards WHERE id = 'nx1-2'").fetchone()
    assert client.get("/cards/nope-1").status_code == 404


def test_a_preview_of_a_card_in_the_catalog_opens_as_its_page(client, monkeypatch):
    _setup_with_set(client)
    _index_set()
    monkeypatch.setattr(main.web, "api_for", lambda lang: NoNetwork())
    reply = client.get("/preview/en/nx1-3", follow_redirects=False)
    assert reply.status_code == 303 and reply.headers["location"] == "/cards/nx1-3?from=find"


def test_sets_nobody_keeps_a_card_from_leave_the_main_file_each_night(client):
    _setup_with_set(client)  # t1 is in the main file; not in the catalog
    _index_set()
    catalog.copy_set(main.conn, NoNetwork(), "nx1")
    _index_set("nx2")
    catalog.copy_set(main.conn, NoNetwork(), "nx2")
    _entry(client, "nx2", "1", "holo")  # you have a card of nx2
    assert catalog_load.drop_unkept_sets(main.conn) == 1
    stored = {r[0] for r in main.conn.execute("SELECT set_id FROM sets")}
    assert "nx1" not in stored and {"nx2", "t1"} <= stored  # t1 isn't in the catalog, so it stays


def test_the_download_covers_english_and_the_languages_you_use(client):
    _setup_with_set(client)
    main.conn.execute("INSERT INTO sets (set_id, language, name, printed_total, total) VALUES ('ja:SV1a', 'ja', 'x', 1, 1)")
    main.conn.execute("INSERT INTO sets (set_id, language, name, printed_total, total) VALUES ('zh-cn:CBB1C', 'zh-cn', 'x', 1, 1)")
    assert catalog_load.languages(main.conn) == ["en", "ja"]  # mainland Chinese comes from its own list


def test_pause_stops_the_download_and_data_sources_shows_it(client, monkeypatch):
    _setup_with_set(client)
    monkeypatch.setattr(card_index, "enabled", lambda: True)
    started = []
    monkeypatch.setattr(card_index, "start", lambda api, priority=0, wait=False: started.append(api.lang) or True)
    monkeypatch.setattr(main.web, "api_for", lambda lang: type("A", (), {"lang": lang})())
    _index_set()
    main.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('catalog_listed:en', '4')")
    main.conn.commit()
    page = data_pages(client)
    assert "Loading every set" in page and "1 of 4 sets" in page and "/account/data/catalog-load/pause" in page
    client.post("/account/data/catalog-load/pause")
    assert card_index.paused(main.conn) and catalog_load.start_all(main.conn, main.web.api_for) == []
    assert "Paused loading every set" in data_pages(client)
    client.post("/account/data/catalog-load/resume")
    assert not card_index.paused(main.conn) and started[-1] == "en"


def test_a_whole_language_says_so(client, monkeypatch):
    _setup_with_set(client)
    monkeypatch.setattr(card_index, "enabled", lambda: True)
    _index_set()
    main.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('catalog_listed:en', '1')")
    main.conn.commit()
    assert catalog_load.whole(main.conn, "en")
    page = data_pages(client)
    assert "All 1 sets" in page and "Loading every set" not in page


def test_details_are_kept_and_cards_without_them_are_asked_again():
    assert card_index._detail({"id": "x", "name": "n"}) is None  # a set list without details
    kept = json.loads(card_index._detail({"id": "x", "variants": {"holo": True}, "attacks": [1], "stage": "Basic"}))
    assert kept == {"id": "x", "variants": {"holo": True}, "stage": "Basic"}  # attacks and prices aren't kept
    assert card_index._detail({"id": "x"}, full=True) == '{"id": "x"}'
    assert "detail IS NULL" in card_index.TO_FILL


def test_step_27_adds_the_catalog_columns(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    db.init(conn)
    conn.execute("DROP TABLE catalog.index_sets")
    conn.execute("CREATE TABLE catalog.index_sets (lang TEXT, set_id TEXT, cards INTEGER, listed INTEGER, fetched_at TEXT)")
    db._step_27(conn)
    db._step_27(conn)  # runs safely again
    columns = {r[1] for r in conn.execute("PRAGMA catalog.table_info(index_sets)")}
    assert {"name", "release_date", "printed_total", "logo"} <= columns
    conn.close()


def test_a_set_with_a_note_on_one_of_its_cards_stays_overnight(client):
    _setup_with_set(client)
    _index_set()
    catalog.copy_set(main.conn, NoNetwork(), "nx1")
    assert client.post("/cards/nx1-2/notes", data={"text": "seen at the show"}).status_code == 200
    assert catalog_load.drop_unkept_sets(main.conn) == 0
    assert main.conn.execute("SELECT text FROM notes WHERE card_id = 'nx1-2'").fetchone()[0] == "seen at the show"
