"""#123: fixes from the whole-app review (outside sites, scan prices, safety, speed), with #121 (TCG Pocket cards on
Pokémon pages)."""
import ast
import os
import subprocess
import threading
from pathlib import Path

import httpx
import pytest

from app import backup, chase, db, extras, jobs, main, prices, scans, search, tcgdex, upgrades, web
from app.routes import scans as scan_routes
from app.routes import shared as shared_pages
from test_app import JPEG, _login, _setup_with_set, client  # noqa: F401
from test_round8 import _shared_binder, _visitor
from test_trade_scan import _photo, _trade

ROOT = Path(__file__).resolve().parent.parent


# --- E1: Find's filtered searches ----------------------------------------------------------------------------

def test_a_pages_pool_keeps_the_pages_quick_try():
    seen = []
    with tcgdex.page_wait():
        with jobs.pool(2) as pool:
            seen += list(pool.map(lambda _: tcgdex.in_page(), range(4)))
    with jobs.pool(2) as pool:  # outside a page, nothing is carried
        seen_after = list(pool.map(lambda _: tcgdex.in_page(), range(4)))
    assert seen == [True] * 4 and seen_after == [False] * 4


class ManyCards:
    """TCGdex with 300 'Pikachu' cards in one set, none stored here; counts card lookups."""

    def __init__(self):
        self.asked = []
        self.lock = threading.Lock()

    def list_sets(self):
        return [{"id": "big", "name": "Big", "cardCount": {"official": 300}}]

    def search_cards(self, **kwargs):
        return [{"id": f"big-{n}", "localId": str(n), "name": "Pikachu"} for n in range(1, 301)]

    def get_card_cached(self, card_id):
        with self.lock:
            self.asked.append(card_id)
        return {"rarity": "Rare" if int(card_id.split("-")[1]) % 2 else "Common", "hp": 60}

    get_card = get_card_cached


def test_a_filtered_search_asks_tcgdex_about_at_most_96_cards_a_step():
    api, capped = ManyCards(), []
    found = search.find_cards(api, "pikachu", rarity="Rare", capped=capped)
    assert len(api.asked) == search.MAX_DETAILS == 96 and capped == [True]
    assert found and all(r["rarity"] == "Rare" for r in found)
    # Looking further asks about the next 96; the first 96 come from the saved replies in the real client.
    api2 = ManyCards()
    search.find_cards(api2, "pikachu", rarity="Rare", deeper=2)
    assert len(api2.asked) == 192
    # Cards whose details are stored here cost no request, so they don't count.
    api3, capped3 = ManyCards(), []
    search.find_cards(api3, "pikachu", rarity="Rare", capped=capped3,
                      stored=lambda cid: {"rarity": "Rare", "types": ["Lightning"]} if int(cid.split("-")[1]) <= 250 else None)
    assert len(api3.asked) == 50 and capped3 == []


def test_find_shows_a_plain_message_when_tcgdex_fails(client, monkeypatch, caplog):
    _setup_with_set(client)

    class Refusing:
        def __getattr__(self, name):
            def fail(*args, **kwargs):
                raise httpx.HTTPStatusError("403 Forbidden (proxy says no)", request=httpx.Request("GET", "https://x"),
                                            response=httpx.Response(403))
            return fail
    monkeypatch.setattr(web, "api_for", lambda lang: Refusing())
    monkeypatch.setattr(web, "api", Refusing())
    page = client.get("/search?q=pikachu&lang=en").text
    assert "Couldn&#39;t reach TCGdex. Try again in a minute." in page and "403 Forbidden" not in page
    assert "403 Forbidden" in caplog.text  # the detail is in the Activity log


# --- E2: every thread that can reach another site takes turns --------------------------------------------------

# Threads that never send a request to another site, so they don't need to take turns.
ALLOWED = {
    ("app/jobs.py", "run"),             # jobs.thread itself: marks the thread first
    ("app/jobs.py", "self._loop"),      # the job runner: marks itself (mark_background in _loop)
    ("app/pictures.py", "watch"),       # unloads the picture model when idle
    ("app/scanning.py", "self._keep_running"),  # watches the scanner process
    ("app/web.py", "child.stop"),       # stops the scanner process
}


def test_every_thread_that_can_reach_another_site_takes_turns():
    found = set()
    for path in sorted((ROOT / "app").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and ast.unparse(node.func) == "threading.Thread":
                target = next((ast.unparse(k.value) for k in node.keywords if k.arg == "target"), "?")
                found.add((path.relative_to(ROOT).as_posix(), target))
    assert found <= ALLOWED, found - ALLOWED


def test_jobs_thread_marks_its_thread_as_background():
    seen = []
    jobs.thread(lambda: seen.append(jobs.in_background()), "test").join()
    assert seen == [True] and not jobs.in_background()


# --- SC3, P8, T1: scan tile prices ------------------------------------------------------------------------------

def test_tile_prices_stop_after_a_few_failures(monkeypatch):
    tiles = scan_routes.TilePrices()
    tries = []

    def failing(lang, card_id, quiet=True):
        tries.append(card_id)
        raise httpx.ConnectError("TCGdex is down")
    monkeypatch.setattr(scan_routes, "_offer", failing)
    for n in range(6):
        tiles.waiting[f"en:c-{n}"] = ("en", f"c-{n}", 1)
    tiles.run()
    assert len(tries) == tiles.FAILURES == 3 and not tiles.waiting
    assert tiles.get("en", "c-9", 1) is None and not tiles.waiting  # resting: nothing new is queued



def test_a_failed_tile_price_isnt_asked_again_at_once(monkeypatch):
    tiles = scan_routes.TilePrices()
    tries = []

    def failing(lang, card_id, quiet=True):
        tries.append(card_id)
        raise httpx.ConnectError("TCGdex is down")
    monkeypatch.setattr(scan_routes, "_offer", failing)
    our = scan_routes.catalog.local_id("en", "c-1")
    tiles.waiting[our] = ("en", "c-1", 1)
    tiles.run()
    assert tiles.get("en", "c-1", 1)["price_map"] == {} and not tiles.waiting and tries == ["c-1"]

def test_a_batch_opens_when_a_cards_price_lookup_fails(client, monkeypatch):
    """#162: a card TCGdex doesn't have keeps a "no price" placeholder; its tile reads that, with no error."""
    _setup_with_set(client)
    monkeypatch.setattr(scan_routes, "tile_prices", scan_routes.TilePrices())

    def not_found(lang, card_id, quiet=True):
        raise httpx.HTTPStatusError("not found", request=httpx.Request("GET", "https://tcgdex"),
                                    response=httpx.Response(404))
    monkeypatch.setattr(scan_routes, "_offer", not_found)
    batch_id = _trade(client)
    _photo(batch_id, "t1-9", "mine")  # a card no source has a price for
    assert client.get(f"/scans/{batch_id}").status_code == 200
    scan_routes.tile_prices.wait()  # the lookup failed and left its placeholder
    assert client.get(f"/scans/{batch_id}").status_code == 200
    assert scan_routes.tile_prices.get("en", "t1-9", batch_id)["rows"] == []  # the placeholder is what the tile read
    for condition in ("NM", "LP", "Damaged"):  # each copy's own condition reads the empty price list
        main.conn.execute("UPDATE scans SET condition = ? WHERE batch_id = ?", (condition, batch_id))
        main.conn.commit()
        assert client.get(f"/scans/{batch_id}").status_code == 200


def test_tile_prices_forget_old_entries(monkeypatch):
    tiles = scan_routes.TilePrices()
    tiles.offers["old"] = (-10_000.0, {})
    tiles._keep("new", {"price_map": {}})
    assert set(tiles.offers) == {"new"}


def test_a_typed_price_reaches_the_scan_tile_and_the_trade_total(client):
    _setup_with_set(client)
    batch_id = _trade(client)
    _photo(batch_id, "t1-2", "theirs")
    client.get(f"/scans/{batch_id}")
    scan_routes.tile_prices.wait()
    assert "$7.00" not in client.get(f"/scans/{batch_id}").text
    extras.save(main.conn, "t1-2", None, manual_price=7.0, variant="normal")
    main.conn.commit()
    assert "$7.00" in client.get(f"/scans/{batch_id}").text


# --- T2: a whole-card price on the scan's printing ---------------------------------------------------------------

def test_a_whole_card_price_goes_on_the_printing_the_scan_shows(client):
    owner = _setup_with_set(client)
    main.conn.execute("UPDATE cards SET has_normal = 1, has_holo = 1 WHERE id = 't1-1'")
    main.conn.execute("INSERT INTO price_quotes (card_id, variant, source, price, currency, basis, updated_at) "
                      "VALUES ('t1-1', '', 'cardtrader', 3.0, 'USD', 'nm', '2026-11-25T00:00:00Z')")
    prices.resolve(main.conn, "t1-1")
    assert not main.conn.execute("SELECT 1 FROM prices WHERE card_id = 't1-1'").fetchone()  # two printings: no guess
    batch_id = _trade(client)
    scan_id = _photo(batch_id, "t1-1", "theirs")
    main.conn.execute("UPDATE scans SET variant = 'holo' WHERE id = ?", (scan_id,))
    scans.keep_matches(main.conn, [{"scan_id": scan_id, "our": "t1-1"}])
    prices.resolve(main.conn, "t1-1")
    assert [tuple(r) for r in main.conn.execute("SELECT variant, price FROM prices WHERE card_id = 't1-1'")] == [("holo", 3.0)]


# --- M1, P4, P5, M2, SC1: safety ----------------------------------------------------------------------------------

def test_clearing_the_collection_makes_a_backup_first(client, monkeypatch, tmp_path):
    monkeypatch.setattr(web, "BACKUPS", tmp_path / "backups")
    _setup_with_set(client)
    page = client.post("/account/clear", data={"confirm": "CLEAR"}).text
    [made] = backup.list_backups(web.BACKUPS)
    assert made["kind"] == "clear" and made["label"] == "Before clearing" and made["name"] in page


def test_only_an_admin_removes_missing_cards_on_import_and_a_backup_comes_first(client, monkeypatch, tmp_path):
    monkeypatch.setattr(web, "BACKUPS", tmp_path / "backups")
    owner = _setup_with_set(client)
    client.post("/account/users", data={"username": "sam", "password": "squirtle99"})
    batch = main.conn.execute("INSERT INTO import_batches (collection_id, created_by, status) VALUES (?, ?, 'ready')",
                              (owner, owner)).lastrowid
    main.conn.commit()
    sam = _login("sam", "squirtle99")
    assert "remove_missing" not in sam.get(f"/imports/{batch}").text
    assert sam.post(f"/imports/{batch}/apply", data={"remove_missing": "1"}).status_code == 403
    assert backup.list_backups(web.BACKUPS) == []
    client.post(f"/imports/{batch}/apply", data={"remove_missing": "1"})
    assert [b["kind"] for b in backup.list_backups(web.BACKUPS)] == ["import"]


def test_wrong_current_passwords_count_towards_the_lockout(client):
    _setup_with_set(client)
    for _ in range(web.lockout.limit):
        assert "isn&#39;t right" in client.post("/account/password", data={"current": "nope", "new": "x" * 10,
                                                                          "again": "x" * 10}).text
    page = client.post("/account/password", data={"current": "pikachu123", "new": "x" * 10, "again": "x" * 10}).text
    assert "Too many wrong passwords" in page


def test_more_than_50_photos_in_one_upload_is_refused(client):
    _setup_with_set(client)
    batch_id = _trade(client)
    files = [("photos", (f"p{n}.jpg", JPEG, "image/jpeg")) for n in range(scans.MAX_PHOTOS + 1)]
    r = client.post(f"/scans/{batch_id}/photos", files=files)
    assert r.status_code == 413 and "at most 50" in r.text
    assert not main.conn.execute("SELECT 1 FROM scans WHERE batch_id = ?", (batch_id,)).fetchone()


def test_a_batch_takes_more_than_50_photos_sent_one_at_a_time(client):
    """The cap is per upload, not per batch: a whole binder sent photo by photo all goes in."""
    _setup_with_set(client)
    batch_id = _trade(client)
    for n in range(scans.MAX_PHOTOS + 10):
        r = client.post(f"/scans/{batch_id}/photos", files=[("photos", (f"p{n}.jpg", JPEG, "image/jpeg"))])
        assert r.status_code == 200
    count = main.conn.execute("SELECT COUNT(*) FROM scans WHERE batch_id = ?", (batch_id,)).fetchone()[0]
    assert count == scans.MAX_PHOTOS + 10


def test_the_card_extras_redirect_escapes_the_card_id(client):
    _setup_with_set(client)
    r = client.post("/cards/t1-1/extras", data={"manual_price": "lots", "variant": "normal"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/cards/t1-1?extra_error=")
    from app.routes import cards as card_pages
    r = card_pages._card_extras_save("a#b", {"id": None}, b"", None, None, "lots", "", "normal")
    assert r.headers["location"].startswith("/cards/a%23b?")


def test_add_to_pokemon_sets_saves_every_tick_or_none(client, monkeypatch):
    owner = _setup_with_set(client)
    for dex in (1, 2):
        main.conn.execute("INSERT INTO followed_pokemon (collection_id, dex_id, name, added_at) VALUES (?, ?, ?, 'now')",
                          (owner, dex, f"Pokémon {dex}"))
    main.conn.commit()
    calls = []

    def add_then_fail(conn, dex, row, by, commit=True):
        calls.append(dex)
        conn.execute("INSERT INTO pokemon_cards (dex_id, card_id, lang, set_id, how) VALUES (?, 't1-1', 'en', 't1', 'manual')",
                     (dex,))
        if len(calls) == 2:
            raise RuntimeError("disk full")
    monkeypatch.setattr(chase, "add_card", add_then_fail)
    with pytest.raises(RuntimeError):
        client.post("/cards/t1-1/pokemon-sets", data={"dex": ["1", "2"]})
    assert calls == [1, 2]
    assert not main.conn.execute("SELECT 1 FROM pokemon_cards WHERE card_id = 't1-1'").fetchone()


# --- F2, #121: Pokémon card lists --------------------------------------------------------------------------------

class Refused:
    """TCGdex answering every request with 403."""
    lang = "en"

    class client:
        @staticmethod
        def get(path, params=None):
            return httpx.Response(403, request=httpx.Request("GET", "https://api.tcgdex.net/v2/en" + path))

    def search_cards(self, **kwargs):
        raise httpx.HTTPStatusError("403", request=httpx.Request("GET", "https://x"), response=httpx.Response(403))


def test_a_refused_pokemon_list_says_tcgdex_couldnt_be_reached():
    try:
        chase.list_briefs(Refused(), 437, ["Bronzong"])
    except httpx.HTTPStatusError:
        pass
    else:
        raise AssertionError("a list TCGdex refused should not look empty")


class WithPocket:
    lang = "en"

    class client:
        @staticmethod
        def get(path, params=None):
            body = [{"id": "dp5-14", "localId": "14", "name": "Bronzong"}, {"id": "A2-108", "localId": "108", "name": "Bronzong"}]
            return httpx.Response(200, json=body, request=httpx.Request("GET", "https://api.tcgdex.net/v2/en" + path))


def test_pokemon_card_lists_leave_out_tcg_pocket_cards():
    assert [b["id"] for b in chase.list_briefs(WithPocket(), 437, ["Bronzong"])] == ["dp5-14"]


def test_the_upgrade_removes_pocket_cards_already_in_pokemon_sets(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    db.init(conn)
    for card_id, set_id in (("dp5-14", "dp5"), ("A2-108", "A2"), ("ja:A1-211", "ja:A1")):
        conn.execute("INSERT INTO pokemon_cards (dex_id, card_id, lang, set_id) VALUES (437, ?, 'en', ?)", (card_id, set_id))
    conn.execute("INSERT INTO art_fixes (dex_id, card_id, join_card_id, at) VALUES (437, 'A2-108', 'dp5-14', 'now')")
    conn.commit()
    upgrades.no_pocket_again(conn)
    assert [r[0] for r in conn.execute("SELECT card_id FROM pokemon_cards")] == ["dp5-14"]
    assert not conn.execute("SELECT 1 FROM art_fixes").fetchone()
    assert [r[0] for r in conn.execute("SELECT card_id FROM art_cards")] == ["dp5-14"]
    assert any(t.number == 13 and t.run is upgrades.no_pocket_again for t in upgrades.TASKS)



def test_the_upgrade_keeps_art_joins_for_pocket_cards_someone_owns(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    db.init(conn)
    conn.execute("PRAGMA foreign_keys = OFF")  # only the rows this needs
    conn.execute("INSERT INTO inventory (user_id, card_id) VALUES (1, 'A2-108')")
    conn.execute("INSERT INTO art_fixes (dex_id, card_id, join_card_id, at) VALUES (437, 'A2-108', 'dp5-14', 'now')")
    conn.execute("INSERT INTO art_fixes (dex_id, card_id, join_card_id, at) VALUES (437, 'A1-50', 'dp5-14', 'now')")
    conn.commit()
    upgrades.no_pocket_again(conn)
    assert [r[0] for r in conn.execute("SELECT card_id FROM art_fixes")] == ["A2-108"]

# --- SH2, SH5: shared binders -----------------------------------------------------------------------------------

def test_shared_pictures_offer_the_sprite_only_when_it_is_there(client, monkeypatch):
    _, _, _, token, _ = _shared_binder(client)
    assert all("sprite=1" not in u for u, _ in shared_pages._public_pictures(token, "t1-1"))
    monkeypatch.setattr(shared_pages, "_sprite_for", lambda name: "/sprites/1.png")
    assert ("/b/" + token + "/picture/t1-1?sprite=1", "") in shared_pages._public_pictures(token, "t1-1")


def test_a_shared_binder_page_builds_the_binder_once(client, monkeypatch):
    from app import collection
    _, _, _, token, code = _shared_binder(client)
    v = _visitor()
    v.post(f"/b/{token}/code", data={"code": code})
    built = []
    real = collection.cards
    monkeypatch.setattr(collection, "cards", lambda *a, **k: built.append(1) or real(*a, **k))
    assert "Bulbasaur" in v.get(f"/b/{token}").text
    assert len(built) == 1
    assert "Bulbasaur" in v.get(f"/b/{token}?view=grid").text
    assert len(built) == 2  # the grid too, unless a search or filter narrows it


# --- P2, P7 -----------------------------------------------------------------------------------------------------

@pytest.mark.skipif(not hasattr(os, "getuid"), reason="file owners are a Linux and macOS thing")
def test_the_data_folder_changes_owner_only_when_it_must(tmp_path):
    entry = (ROOT / "deploy" / "entrypoint.sh").read_text()
    assert "chown -R" not in entry
    line = next(x.strip() for x in entry.splitlines() if x.strip().startswith("find /srv/data"))
    (tmp_path / "pictures").mkdir()
    (tmp_path / "pictures" / "a.webp").write_bytes(b"x")
    found = lambda uid, gid: subprocess.run(  # noqa: E731  the same test, listing instead of changing
        line.split(" -exec")[0].replace("/srv/data", str(tmp_path)).replace('"$PUID"', str(uid)).replace('"$PGID"', str(gid)) + " -print",
        shell=True, capture_output=True, text=True, check=True).stdout.split()
    assert found(os.getuid(), os.getgid()) == []  # all yours: nothing to change, however many files
    assert len(found(os.getuid() + 1, os.getgid())) == 3  # someone else's: the folder, the subfolder and the file



# --- G1 (1 Dec 2026): TCGdex's GraphQL refuses rarity -----------------------------------------------------------

class RarityRefused:
    """TCGdex whose GraphQL fails a set when rarity is asked for (as on 1 Dec 2026) and answers without it; card
    pages still have it. Counts GraphQL queries and card lookups."""

    BRIEFS = [{"id": "t1-1", "localId": "1", "name": "Bulbasaur"}, {"id": "t1-2", "localId": "2", "name": "Ivysaur"},
              {"id": "t1-TG01", "localId": "TG01", "name": "Venusaur"}]

    def __init__(self, lang="en"):
        self.queries, self.cards = [], []

        def handle(request: httpx.Request):
            if request.url.path.endswith("/graphql"):
                query = request.read().decode()
                self.queries.append(query)
                if "rarity" in query:
                    return httpx.Response(200, json={
                        "data": {"set": {"cards": [None] * 3}},
                        "errors": [{"message": "Cannot return null for non-nullable field Card.rarity.",
                                    "path": ["set", "cards", i, "rarity"]} for i in range(3)]})
                return httpx.Response(200, json={"data": {"set": {"cards": [
                    {**b, "illustrator": "Ken Sugimori", "types": ["Grass"], "dexId": [1],
                     "variants": {"normal": True, "holo": False}} for b in self.BRIEFS]}}})
            card_id = request.url.path.rsplit("/", 1)[1]
            self.cards.append(card_id)
            return httpx.Response(200, json={"id": card_id, "rarity": "Rare", "variants": {"normal": True}})

        self.api = tcgdex.TCGdex(lang, client=httpx.Client(transport=httpx.MockTransport(handle),
                                                          base_url=f"https://api.tcgdex.net/v2/{lang}"))

    def data(self):
        return {"id": "t1", "name": "Test Set", "cardCount": {"official": 3, "total": 3}, "cards": self.BRIEFS}


def test_a_stored_set_refreshes_in_two_requests_when_graphql_refuses_rarity(client):
    from app import catalog
    _setup_with_set(client)
    main.conn.execute("UPDATE cards SET rarity = 'Uncommon' WHERE id IN ('t1-1', 't1-2')")
    main.conn.execute("UPDATE cards SET rarity = NULL WHERE id = 't1-TG01'")
    fake = RarityRefused()
    catalog.cache_set(main.conn, fake.api, "t1", data=fake.data())
    assert len(fake.queries) == 2 and "rarity" not in fake.queries[1]  # asked once more, without rarity
    assert fake.cards == ["t1-TG01"]  # only the card with no rarity stored is asked on its own
    rarity = dict(main.conn.execute("SELECT id, rarity FROM cards WHERE set_id = 't1'").fetchall())
    assert rarity == {"t1-1": "Uncommon", "t1-2": "Uncommon", "t1-TG01": "Rare"}
    # Remembered: the next set goes straight to the request that works.
    catalog.cache_set(main.conn, fake.api, "t1", data=fake.data())
    assert len(fake.queries) == 3 and "rarity" not in fake.queries[2]


def test_finds_catalog_keeps_its_rarities_when_graphql_refuses_rarity(client, monkeypatch):
    from app import card_index
    from test_round15d import _index_on
    _setup_with_set(client)
    _index_on(monkeypatch)
    main.conn.execute("INSERT INTO index_cards (lang, id, set_id, local_id, name, folded, rarity, illustrator, kind) "
                      "VALUES ('en', 't1-1', 't1', '1', 'Bulbasaur', 'bulbasaur', 'Common', 'Ken Sugimori', 'pokemon')")
    fake = RarityRefused()
    cards = card_index._fetch_set(fake.api, "t1")
    assert len(fake.queries) == 2 and [c["illustrator"] for c in cards] == [None] * 3  # kept as "no details yet"
    card_index.store_set(main.conn, "en", "t1", cards, 3)
    rows = {r[0]: (r[1], r[2]) for r in main.conn.execute("SELECT id, rarity, illustrator FROM index_cards "
                                                           "WHERE set_id = 't1'")}
    assert rows["t1-1"] == ("Common", "Ken Sugimori") and rows["t1-2"] == (None, None)  # t1-2 is asked later
    assert card_index.fill_details(fake.api, main.conn) == 2 and sorted(fake.cards) == ["t1-2", "t1-TG01"]


def test_a_card_with_no_rarity_kept_is_asked_when_finding_by_rarity():
    briefs = [{"id": "x-1", "localId": "1", "name": "Pikachu", "rarity": None, "_kind": "pokemon"},
              {"id": "x-2", "localId": "2", "name": "Pikachu", "rarity": "Rare", "_kind": "pokemon"}]

    class API:
        asked = []

        def list_sets(self):
            return [{"id": "x"}]

        def search_cards(self, **kw):
            return briefs

        def get_card(self, card_id):
            self.asked.append(card_id)
            return {"id": card_id, "rarity": "Rare", "category": "Pokemon"}

    api = API()
    found = search.find_cards(api, "pikachu", rarity="Rare")
    assert api.asked == ["x-1"] and len(found) == 2


def test_an_import_that_lowers_quantities_makes_a_backup_first(client, monkeypatch, tmp_path):
    from app import importer
    from test_app import FakeImportAPI, _csv, _row
    monkeypatch.setattr(web, "BACKUPS", tmp_path / "backups")
    monkeypatch.setattr(web, "api", FakeImportAPI())
    monkeypatch.setattr(web.matcher, "start", lambda b, wait=False: importer.Matcher.start(web.matcher, b, wait=True))
    _setup_with_set(client)
    client.post("/cards/t1-1/adjust", data={"variant": "normal", "condition": "NM", "delta": 3})

    def import_with(qty, lower):
        client.post("/imports", files={"file": ("export.csv", _csv(_row("Test Set", "Bulbasaur", "001/002", qty=qty)),
                                                "text/csv")})
        batch = main.conn.execute("SELECT MAX(id) FROM import_batches").fetchone()[0]
        return client.get(f"/imports/{batch}").text, client.post(f"/imports/{batch}/apply", data={"lower": lower})

    page, _ = import_with("5", "1")  # only adds: no backup
    assert "add cards. A backup is made first." not in page and backup.list_backups(web.BACKUPS) == []
    page, _ = import_with("2", "")  # would lower, but lowering is unticked: no backup
    assert "add cards. A backup is made first." in page and backup.list_backups(web.BACKUPS) == []
    import_with("2", "1")
    assert [b["kind"] for b in backup.list_backups(web.BACKUPS)] == ["import"]
    assert main.conn.execute("SELECT quantity FROM inventory WHERE card_id = 't1-1' AND variant = 'normal'").fetchone()[0] == 2


def test_a_set_graphql_hasnt_got_is_asked_once_then_read_from_its_list(client, monkeypatch):
    from app import card_index
    queries, lists = [], []

    def handle(request: httpx.Request):
        if request.url.path.endswith("/graphql"):
            queries.append(request.read().decode())
            return httpx.Response(200, json={"data": {"set": None}})  # no Japanese sets in GraphQL
        lists.append(request.url.path)
        return httpx.Response(200, json={"cards": [{"id": "SV4a-001", "localId": "001", "name": "Nanjamo"}]})

    api = tcgdex.TCGdex("ja", client=httpx.Client(transport=httpx.MockTransport(handle),
                                                  base_url="https://api.tcgdex.net/v2/ja"))
    cards = card_index._fetch_set(api, "SV4a")
    assert len(queries) == 1 and len(lists) == 1 and [c["id"] for c in cards] == ["SV4a-001"]
    assert api.set_cards("SV4a") is None and len(queries) == 2
