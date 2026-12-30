"""#137: CardTrader's outlier rule, a price for each condition, and each copy valued at its condition."""
import json

from app import cardtrader, db, main, prices
from test_app import _entry, _setup_with_set, client  # noqa: F401
from test_round15b import LISTINGS, FakeCardTrader, _listing, _priced_setup
from test_round15d import _quote
from conftest import data_pages  # noqa: E402

# The card that started #137: Umbreon VMAX CBB2C #0614 (Chinese) on CardTrader.
UMBREON = [_listing(781, "Slightly Played", "zh-CN"), _listing(1347, "Slightly Played", "zh-CN"),
           _listing(1555, "Near Mint", "zh-CN"), _listing(1223529, "Near Mint", "zh-CN")]


# --- AC1: the outlier rule ----------------------------------------------------------------------------------

def test_a_listing_far_from_the_rest_is_left_out_before_any_price():
    skipped = {}
    by, currency, left_out = cardtrader.condition_prices(UMBREON, "zh-cn", skipped=skipped)
    assert by["NM"] == {"price": 15.55, "listings": 1} and currency == "USD" and left_out == 1
    assert skipped == {"outliers": 1}
    assert cardtrader.near_mint(UMBREON, "zh-cn") == (15.55, "USD", False)  # was $6,125.42, the two averaged


def test_two_listings_far_apart_keep_the_lower_one():
    pair = [_listing(1555), _listing(1223529)]
    assert cardtrader.near_mint(pair, "en") == (15.55, "USD", False)
    assert cardtrader.near_mint([_listing(1223529)], "en") == (12235.29, "USD", False)  # one listing: nothing to judge
    cheap = [_listing(10), _listing(1000), _listing(1100), _listing(1200)]  # a too-cheap one goes too
    assert cardtrader.condition_prices(cheap, "en")[0]["NM"] == {"price": 10.67, "listings": 3}  # ranked: (10 x 3 + 11 x 2 + 12) / 6


def test_cheap_played_copies_dont_knock_out_near_mint_listings():
    # 12 Dec: judged at Near Mint value, so a card whose cheapest listings are mostly played keeps its Near Mint ones.
    played = [_listing(c, "Heavily Played") for c in (100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 210)]
    played += [_listing(c, "Slightly Played") for c in (300, 350, 400)]
    near_mint = [_listing(c) for c in (500, 550, 600, 650, 700, 750, 800, 900)]
    skipped = {}
    by, _, _ = cardtrader.condition_prices(played + near_mint, "en", skipped=skipped)
    assert by["NM"]["listings"] == 8 and skipped == {}  # was 3 of 8, $5.33


# --- AC2: a price per condition, from the listings already sent ----------------------------------------------

def test_each_condition_is_the_ranked_average_of_its_listings():
    by, _, _ = cardtrader.condition_prices(UMBREON, "zh-cn")
    assert by["LP"] == {"price": 9.7, "listings": 2}  # Slightly Played is our Lightly Played: (7.81 x 2 + 13.47) / 3
    names = [_listing(500, "Mint"), _listing(400, "Moderately Played"), _listing(300, "Played"),
             _listing(250, "Heavily Played"), _listing(200, "Poor")]
    by, _, _ = cardtrader.condition_prices(names, "en")
    assert {c: p["price"] for c, p in by.items()} == {"NM": 5.0, "MP": 4.0, "HP": 2.67, "DMG": 2.0}  # HP: (2.50 x 2 + 3) / 3


def test_the_cheapest_listings_count_most():
    lugia = [_listing(15000), _listing(15000), _listing(15000), _listing(15500), _listing(20000)]
    assert cardtrader.ranked_average([150, 150, 150, 155, 200]) == 154.0  # plain average $161, median $150
    assert cardtrader.condition_prices(lugia, "en")[0]["NM"] == {"price": 154.0, "listings": 5}
    assert cardtrader.ranked_average([12.5]) == 12.5


def test_with_no_near_mint_listing_it_comes_from_the_best_played_condition(client):
    by, _, _ = cardtrader.condition_prices([_listing(800, "Slightly Played"), _listing(500, "Played")], "en")
    assert by["NM"] == {"price": 10.0, "listings": 0, "from": "LP"}  # Lightly Played $8 / 80%, not Played's $5 / 30%
    assert by["LP"] == {"price": 8.0, "listings": 1}
    assert cardtrader.condition_prices([], "en") is None
    # On the card page: the note says where Near Mint came from, never the math.
    _setup_with_set(client)
    _entry(client, "t1", "2", "normal")
    main.conn.execute("DELETE FROM price_quotes")
    _quote("t1-2", "", "cardtrader", 10.0, basis="nm")
    main.conn.execute("UPDATE price_quotes SET conditions = ? WHERE card_id = 't1-2'", (json.dumps({"by": by}),))
    by_condition = _conditions("t1-2")["normal"]
    assert by_condition["LP"]["price"] == 8.0 and by_condition["NM"]["price"] == 10.0
    assert "Near Mint from Lightly Played listings" in client.get("/cards/t1-2").text


def test_a_listing_with_no_condition_is_left_out_and_counted():
    skipped = {}
    blank = _listing(300, "")
    assert cardtrader.near_mint([blank, _listing(100)], "en", skipped=skipped)[0] == 1.0
    assert skipped == {"no_condition": 1}


def test_a_run_stores_the_condition_prices_and_counts_what_it_left_out(client, monkeypatch):
    _priced_setup(client, monkeypatch)
    listings = dict(LISTINGS[10], **{"501": LISTINGS[10]["501"] + [_listing(15000)]})
    monkeypatch.setitem(LISTINGS, 10, listings)
    get = FakeCardTrader()
    cardtrader.run(main.conn, get=get, sleep=lambda s: None)
    saved = json.loads(main.conn.execute("SELECT conditions FROM price_quotes WHERE source = 'cardtrader' "
                                         "AND card_id = 't1-1' AND variant = ''").fetchone()[0])
    # Bulbasaur: $1.50 Near Mint and $0.90 Played; the $150 listing is left out.
    assert saved == {"by": {"NM": {"price": 1.5, "listings": 1}, "HP": {"price": 0.9, "listings": 1}}, "left_out": 1}
    # AC7: in the run summary. The other one is the $4 Played reverse holo, over 3 times its $1.10 Near Mint.
    assert cardtrader.LAST_RUN["outliers"] == 2
    assert sum(1 for path, _ in get.asked if path == "/marketplace/products") == 2  # one per expansion, as before


# --- AC3 to AC5: shares, TCGCSV and each copy's worth ----------------------------------------------------------

def _conditions(card_id):
    with db.transaction(main.conn):
        prices.resolve(main.conn, card_id)
    return {r["variant"]: r["by_condition"] for r in prices.card_prices(main.conn, card_id)}


def test_tcgcsv_only_conditions_are_a_share_of_near_mint(client):
    _setup_with_set(client)
    _entry(client, "t1", "2", "normal")
    main.conn.execute("DELETE FROM price_quotes")
    _quote("t1-2", "normal", "tcgplayer", 10.0, basis="tcgcsv")
    by = _conditions("t1-2")["normal"]
    assert {c: (p["price"], p["how"]) for c, p in by.items()} == {
        "NM": (10.0, "price"), "LP": (8.0, "share"), "MP": (6.0, "share"), "HP": (3.0, "share"), "DMG": (2.5, "share")}


def test_cardtrader_and_tcgcsv_average_each_condition(client):
    user_id = _setup_with_set(client)
    _entry(client, "t1", "2", "normal", "LP")
    _entry(client, "t1", "2", "normal", "MP")
    main.conn.execute("DELETE FROM price_quotes")
    _quote("t1-2", "normal", "tcgplayer", 10.0, basis="tcgcsv")
    _quote("t1-2", "normal", "cardtrader", 12.0, basis="nm")
    main.conn.execute("UPDATE price_quotes SET conditions = ? WHERE source = 'cardtrader'",
                      (json.dumps({"by": {"NM": {"price": 12.0, "listings": 3}, "LP": {"price": 7.0, "listings": 2}},
                                   "left_out": 1}),))
    by = _conditions("t1-2")["normal"]
    # TCGplayer counts twice: ($10 x 2 + $12) / 3.
    assert by["NM"]["price"] == 10.67
    assert (by["LP"]["price"], by["LP"]["how"], by["LP"]["listings"]) == (7.67, "mixed", 2)  # ($8 x 2 + $7) / 3
    assert (by["MP"]["price"], by["MP"]["how"]) == (6.4, "share")  # ($6 x 2 + $7.20) / 3
    # Each copy counts at its condition's price: $7.67 + $6.40.
    assert round(prices.collection_value(main.conn, user_id)["value"], 2) == 14.07
    page = client.get("/cards/t1-2").text
    assert "By condition, average of sources" in page and "from listings and 80% of Near Mint" in page and "60% of Near Mint" in page
    assert "Near Mint, 3 listings, 1 left out" in page  # counts only, no math (5 Dec)
    assert ">Sales<" in page and ">Listings<" in page and "1 sales price, 1 listing" in page


def test_a_damaged_copy_counts_at_a_quarter(client):
    user_id = _setup_with_set(client)
    _entry(client, "t1", "2", "normal", "DMG")
    main.conn.execute("DELETE FROM price_quotes")
    _quote("t1-2", "normal", "tcgplayer", 10.0, basis="tcgcsv")
    _conditions("t1-2")
    assert prices.collection_value(main.conn, user_id)["value"] == 2.5
    assert prices.set_values(main.conn, user_id)["t1"]["owned_value"] == 2.5


def test_sealed_listings_never_count_toward_a_card():
    assert cardtrader.condition_prices([_listing(100, sealed=True)], "en") is None
    by, _, _ = cardtrader.condition_prices([_listing(100, sealed=True), _listing(5000)], "en")
    assert by == {"NM": {"price": 50.0, "listings": 1}}


# --- the database step ----------------------------------------------------------------------------------------

def test_step_25_adds_the_condition_columns(tmp_path):
    conn = db.connect(tmp_path / "new.db")
    db.init(conn)
    assert db.version(conn) == db.LATEST >= 25
    assert "by_condition" in {r[1] for r in conn.execute("PRAGMA main.table_info(prices)")}
    assert "conditions" in {r[1] for r in conn.execute("PRAGMA catalog.table_info(price_quotes)")}


# --- the listing margin, only where there's no sales price (amended 5 Dec) ------------------------------------------

def _shared_cards(count, tcg, ct):
    """count cards priced by both: TCGplayer at tcg, CardTrader at ct (whole card, Normal on TCGplayer)."""
    for n in range(count):
        _quote(f"g-{n}", "normal", "tcgplayer", tcg, basis="tcgcsv")
        _quote(f"g-{n}", "", "cardtrader", ct, basis="nm")


def test_with_no_sales_price_cardtrader_is_an_estimated_sale(client):
    user_id = _setup_with_set(client)
    _entry(client, "t1", "2", "normal", "LP")
    main.conn.execute("DELETE FROM price_quotes")
    _shared_cards(25, 8.0, 10.0)  # CardTrader asks 25% more than TCGplayer sells for
    assert cardtrader.learn_gap(main.conn)["share"] == 0.8
    _quote("t1-2", "", "cardtrader", 20.0, basis="nm")
    main.conn.execute("UPDATE price_quotes SET conditions = ? WHERE card_id = 't1-2'",
                      (json.dumps({"by": {"NM": {"price": 20.0, "listings": 2}, "LP": {"price": 15.0, "listings": 1}}}),))
    with db.transaction(main.conn):
        prices.resolve(main.conn, "t1-2")
    row = prices.card_prices(main.conn, "t1-2")[0]
    ct = next(f for f in row["sources"] if f["origin"] == "cardtrader")
    assert (row["price"], ct["listed"], ct["estimated"]) == (16.0, 20.0, True)
    assert row["by_condition"]["LP"]["price"] == 12.0  # its own LP listing, lowered too
    assert prices.collection_value(main.conn, user_id)["value"] == 12.0
    page = client.get("/cards/t1-2").text
    assert ">Estimated sale<" in page and "Near Mint, 2 listings" in page and "listed $20" not in page


def test_with_a_sales_price_cardtrader_counts_as_listed(client):
    _setup_with_set(client)
    _entry(client, "t1", "2", "normal")
    main.conn.execute("DELETE FROM price_quotes")
    _shared_cards(25, 8.0, 10.0)
    cardtrader.learn_gap(main.conn)
    _quote("t1-2", "", "cardtrader", 20.0, basis="nm")
    _quote("t1-2", "normal", "tcgplayer", 14.0, basis="tcgcsv")
    with db.transaction(main.conn):
        prices.resolve(main.conn, "t1-2")
    row = prices.card_prices(main.conn, "t1-2")[0]
    ct = next(f for f in row["sources"] if f["origin"] == "cardtrader")
    assert ct["price"] == 20.0 and not ct.get("estimated") and row["price"] == 16.0  # (14 x 2 + 20) / 3


def test_no_margin_with_too_few_shared_cards_and_never_raised(client):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    _shared_cards(cardtrader.GAP_MIN_CARDS - 1, 8.0, 10.0)
    assert cardtrader.learn_gap(main.conn) is None and cardtrader.gap(main.conn) is None
    _shared_cards(30, 12.0, 10.0)  # CardTrader cheaper: left as it is
    assert cardtrader.learn_gap(main.conn)["share"] == 1.0
    _shared_cards(30, 1.0, 10.0)  # never lowered by more than half
    assert cardtrader.learn_gap(main.conn)["share"] == 0.5


# --- CardTrader on a card you open but don't keep (amended 12 Dec) -------------------------------------------------

def _fake_cardtrader(monkeypatch, get):
    from test_round15b import TOKEN
    monkeypatch.setenv(cardtrader.TOKEN_ENV, TOKEN)
    real = cardtrader.run
    monkeypatch.setattr(cardtrader, "run", lambda conn, **kw: real(conn, **dict(kw, get=get, sleep=lambda s: None)))


def test_opening_a_card_nobody_keeps_reads_cardtrader_once_a_day(client, monkeypatch):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("DELETE FROM prices")
    get = FakeCardTrader()
    _fake_cardtrader(monkeypatch, get)
    main.conn.execute("UPDATE cards SET source = 'chs' WHERE id = 't1-2'")  # as a mainland Chinese card is (12 Dec)
    page = client.get("/cards/t1-2").text  # Ivysaur, not kept: Lightly Played $3.00 is its only Near Mint guide
    assert "Near Mint from Lightly Played listings" in page and "Checking CardTrader" not in page
    assert main.conn.execute("SELECT checked_at IS NOT NULL FROM opened_cards WHERE card_id = 't1-2'").fetchone()[0]
    asked = len(get.asked)
    client.get("/cards/t1-2")
    assert len(get.asked) == asked  # once a day
    # Kept for a day, then dropped like any card nobody keeps.
    main.conn.execute("UPDATE opened_cards SET opened_at = '2000-01-01T00:00:00Z'")
    prices.prune(main.conn)
    assert not main.conn.execute("SELECT 1 FROM prices WHERE card_id = 't1-2'").fetchone()


def test_while_the_read_waits_the_price_box_refreshes_and_nothing_found_says_so(client, monkeypatch):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("DELETE FROM prices")
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: True)  # queued, not run yet
    page = client.get("/cards/t1-1").text
    assert "Checking CardTrader…" in page and 'hx-trigger="every 4s"' in page
    main.conn.execute("UPDATE opened_cards SET checked_at = '2026-12-12T00:00:00Z'")  # read, nothing found
    page = client.get("/cards/t1-1").text
    assert "No price found" in page and 'hx-trigger="every 4s"' not in page


def test_checking_gives_up_after_ten_minutes_if_the_read_never_says_done(client, monkeypatch):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("DELETE FROM prices")
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: True)  # queued, then the run broke
    assert "Checking CardTrader…" in client.get("/cards/t1-1").text
    main.conn.execute("UPDATE opened_cards SET opened_at = ?", (main.web.clock.since(main.web.CHECK_LIMIT * 2),))
    page = client.get("/cards/t1-1").text
    assert "No price found" in page and 'hx-trigger="every 4s"' not in page


def test_a_short_run_that_breaks_still_marks_opened_cards_done(client, monkeypatch):
    from app import sync
    _setup_with_set(client)
    main.conn.execute("INSERT INTO opened_cards (card_id, opened_at) VALUES ('t1-1', ?)", (main.web.clock.now(),))
    main.conn.commit()

    def broken(*args, **kwargs):
        raise RuntimeError("TCGdex down")
    monkeypatch.setattr(sync, "refresh_cards", broken)
    monkeypatch.setattr(cardtrader, "run", lambda conn, **kw: (0, []))
    try:
        sync.refresh_sets(main.conn, main.web.api_for, ["t1"])
    except RuntimeError:
        pass
    assert main.conn.execute("SELECT checked_at IS NOT NULL FROM opened_cards WHERE card_id = 't1-1'").fetchone()[0]


def test_the_price_box_refresh_doesnt_save_recently_viewed_again(client, monkeypatch):
    from app import recent
    user_id = _setup_with_set(client)
    main.conn.execute("DELETE FROM prices")
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: True)
    calls = []
    monkeypatch.setattr(recent, "record", lambda *a, **kw: calls.append(a))
    client.get("/cards/t1-1")
    client.get("/cards/t1-1", headers={"HX-Request": "true"})
    client.get("/cards/t1-1", headers={"HX-Request": "true"})
    assert len(calls) == 1 and user_id


def test_no_worse_condition_is_priced_above_near_mint(client):
    dear_played = [_listing(1000), _listing(1100), _listing(1500, "Slightly Played"), _listing(2000, "Slightly Played")]
    by, _, _ = cardtrader.condition_prices(dear_played, "en")
    assert by["NM"]["price"] == 10.33 and by["LP"]["price"] == 10.33  # LP's own listings average $16.67
    _setup_with_set(client)
    _entry(client, "t1", "2", "normal", "LP")
    main.conn.execute("DELETE FROM price_quotes")
    _quote("t1-2", "normal", "cardtrader", 10.0, basis="nm")
    main.conn.execute("UPDATE price_quotes SET conditions = ? WHERE source = 'cardtrader'",
                      (json.dumps({"by": {"NM": {"price": 10.0, "listings": 2}, "LP": {"price": 16.0, "listings": 2}}}),))
    by = _conditions("t1-2")["normal"]
    assert by["NM"]["price"] == 10.0 and by["LP"]["price"] == 10.0


def test_no_cardtrader_read_for_a_set_it_doesnt_have(client, monkeypatch):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM prices")
    get = FakeCardTrader()
    _fake_cardtrader(monkeypatch, get)
    main.conn.execute("INSERT OR REPLACE INTO ct_sets (set_id, expansion_id, picked, checked_at) "
                      "VALUES ('t1', NULL, 1, '2026-12-12T00:00:00Z')")
    assert "No price found" in client.get("/cards/t1-1").text and get.asked == []


def test_a_preview_with_no_price_loads_its_set_then_reads_cardtrader(client, monkeypatch):
    from app import web
    from app.routes import search as search_routes
    from test_app import FakeDetailAPI
    monkeypatch.setattr(web, "api", FakeDetailAPI())
    client.post("/setup", data={"code": web.setup_code(), "username": "misty", "password": "pikachu123"})
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    real = search_routes._prices_for
    monkeypatch.setattr(search_routes, "_prices_for", lambda *a: ([], None))  # a card no source prices yet
    r = client.get("/preview/en/old-1", follow_redirects=False)
    # Its set is loaded (at once in tests; in the background otherwise), so it opens as the card's own page.
    assert r.headers["location"] == "/cards/old-1?from=find"
    assert main.conn.execute("SELECT 1 FROM opened_cards WHERE card_id = 'old-1'").fetchone()
    monkeypatch.setattr(search_routes, "_prices_for", real)
    # A set TCGdex can't give: the preview says so instead of checking for ever.
    web._preview_loads.clear()
    monkeypatch.setattr(search_routes, "_prices_for", lambda *a: ([], None))
    monkeypatch.setattr(web, "_ensure_card", lambda *a: (_ for _ in ()).throw(RuntimeError("TCGdex down")))
    page = client.get("/preview/en/new-1").text
    assert "No price found" in page and "Checking CardTrader" not in page
    web._preview_loads.clear()


def test_a_preview_with_a_price_stores_its_set_too(client, monkeypatch):
    from app import web
    from test_app import FakeDetailAPI
    monkeypatch.setattr(web, "api", FakeDetailAPI())
    client.post("/setup", data={"code": web.setup_code(), "username": "misty", "password": "pikachu123"})
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    # TCGdex's TCGplayer price shows, and the set is stored anyway (her pick, 12 Dec): it opens as a card page.
    assert client.get("/preview/en/old-1", follow_redirects=False).headers["location"] == "/cards/old-1?from=find"
    web._preview_loads.clear()


def test_data_sources_explains_how_card_prices_are_calculated(client):
    _setup_with_set(client)
    page = data_pages(client)
    assert "How card prices are calculated" in page and "the cheapest listings count most" in page
    assert "docs/how-prices-work.md" in page


def test_adding_a_mainland_chinese_card_reads_its_set_straight_away(client, monkeypatch):
    # 12 Dec (her CBB2C-0605): an added mainland Chinese card wasn't priced until Update prices was run.
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("UPDATE cards SET source = 'chs' WHERE id = 't1-2'")
    main.conn.commit()
    asked = []
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: asked.append(list(set_ids)) or True)
    _entry(client, "t1", "2", "normal")
    main.web._store_price("t1-2")
    assert ["t1"] in asked


def test_a_card_added_shows_the_tcgcsv_price_the_batch_showed_in_my_stash(client, monkeypatch):
    # 12 Dec (her neo2-1): the batch and the card page showed TCGCSV's product price, My Stash said No price until
    # Update prices, as its set wasn't matched to TCGplayer's yet.
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("DELETE FROM prices")
    main.conn.execute("DELETE FROM tcgcsv_sets")
    main.conn.execute("UPDATE cards SET tcgplayer_id = 4242 WHERE id = 't1-2'")
    main.conn.execute("INSERT INTO tcgcsv_product_prices (group_id, product_id, subtype, market, low) "
                      "VALUES (77, 4242, 'Holofoil', 12.5, 10.0)")
    main.conn.commit()
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: True)
    _entry(client, "t1", "2", "holo")
    main.web._store_price("t1-2")
    row = main.conn.execute("SELECT price FROM prices WHERE card_id = 't1-2' AND variant = 'holo'").fetchone()
    assert row is not None and row[0] == 12.5
    assert "$12.50" in client.get("/collection").text


# --- #152: the gap per language group, and the price box's small check ----------------------------------------------

def _language_cards(lang, count, tcg, ct, played=False):
    """count stored cards of a set in lang, priced by both TCGplayer (tcg) and CardTrader (ct)."""
    set_id = f"{lang}:gap"
    main.conn.execute("INSERT OR IGNORE INTO sets (set_id, name, language, printed_total, total) VALUES (?, 'Gap', ?, 99, 99)",
                      (set_id, lang))
    for n in range(count):
        card_id = f"{set_id}-{n}"
        main.conn.execute("INSERT OR IGNORE INTO cards (id, set_id, number, sort_number, is_main_set, name, has_normal) "
                          "VALUES (?, ?, ?, ?, 1, 'Gap card', 1)", (card_id, set_id, str(n), n))
        _quote(card_id, "normal", "tcgplayer", tcg, basis="tcgcsv")
        _quote(card_id, "", "cardtrader", ct, basis="nm")
        if played:  # no Near Mint listing: Near Mint worked out from Lightly Played ones
            main.conn.execute("UPDATE price_quotes SET conditions = ? WHERE card_id = ? AND source = 'cardtrader'",
                              (json.dumps({"by": {"NM": {"price": ct, "from": "LP"}}}), card_id))


def test_the_gap_is_learned_for_each_language_group_with_enough_cards(client):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    _language_cards("en", 25, 8.0, 10.0)      # English: CardTrader 25% above
    _language_cards("ja", 25, 5.0, 10.0)      # Japanese: twice as high
    _language_cards("zh-tw", 5, 9.0, 10.0)    # too few Chinese cards for their own
    _language_cards("zh-cn", 30, 1.0, 10.0, played=True)  # Near Mint from played listings: not used
    gap = cardtrader.learn_gap(main.conn)
    assert gap["cards"] == 55 and set(gap["groups"]) == {"en", "ja"}
    assert (gap["groups"]["en"]["share"], gap["groups"]["ja"]["share"]) == (0.8, 0.5)
    assert cardtrader.share_for(gap, "ja") == 0.5 and cardtrader.share_for(gap, "en") == 0.8
    assert cardtrader.share_for(gap, "zh-tw") == gap["share"]  # falls back to the overall gap
    assert cardtrader.share_for(None, "ja") == 1.0


def test_only_english_japanese_and_chinese_learn_their_own_gap(client):
    """Other languages count towards the overall gap and use it; they never get a group of their own."""
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    _language_cards("en", 25, 8.0, 10.0)
    _language_cards("fr", 25, 5.0, 10.0)
    gap = cardtrader.learn_gap(main.conn)
    assert gap["cards"] == 50 and set(gap["groups"]) == {"en"}
    assert cardtrader.share_for(gap, "fr") == gap["share"] and cardtrader.share_for(gap, "de") == gap["share"]


def test_a_japanese_card_with_no_sales_price_uses_the_japanese_gap(client):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    _language_cards("en", 25, 8.0, 10.0)
    _language_cards("ja", 25, 5.0, 10.0)
    cardtrader.learn_gap(main.conn)
    main.conn.execute("DELETE FROM price_quotes WHERE card_id = 'ja:gap-0' AND source = 'tcgplayer'")
    with db.transaction(main.conn):
        prices.resolve(main.conn, "ja:gap-0")
    row = prices.card_prices(main.conn, "ja:gap-0")[0]
    assert row["price"] == 5.0  # $10 listed, lowered by Japanese cards' own gap (half), not English cards'


def test_the_price_box_asks_a_small_address_and_reloads_once_when_done(client, monkeypatch):
    _setup_with_set(client)
    main.conn.execute("DELETE FROM price_quotes")
    main.conn.execute("DELETE FROM prices")
    _fake_cardtrader(monkeypatch, FakeCardTrader())
    monkeypatch.setattr(main.web.updater, "start_sets", lambda set_ids: True)  # queued, not run yet
    page = client.get("/cards/t1-1").text
    assert 'hx-get="/cards/t1-1/cardtrader-check" hx-trigger="every 4s" hx-swap="none"' in page
    assert 'hx-trigger="cardtrader-done from:body"' in page  # the price box loads again only when told
    still = client.get("/cards/t1-1/cardtrader-check")
    assert still.status_code == 204 and not still.text  # nothing rendered while it waits
    main.conn.execute("UPDATE opened_cards SET checked_at = '2026-12-12T00:00:00Z'")
    done = client.get("/cards/t1-1/cardtrader-check")
    assert done.status_code == 286 and done.headers["HX-Trigger"] == "cardtrader-done"  # htmx stops asking


def test_previews_from_many_new_sets_load_one_at_a_time_on_one_thread(monkeypatch):
    web = main.web
    threads, ran = [], []
    monkeypatch.setattr(web.jobs, "thread", lambda target, name, *a: threads.append(name))
    monkeypatch.setattr(web, "_preview_queue", [])
    monkeypatch.setattr(web, "_preview_worker", {"on": False})
    for n in range(5):
        web._queue_preview(lambda n=n: ran.append(n))
    assert threads == ["cardtrader-preview"] and len(web._preview_queue) == 5  # one thread, not five

    def broken():
        raise RuntimeError("TCGdex down")
    web._queue_preview(broken)
    web._work_previews()  # what that thread runs
    assert ran == [0, 1, 2, 3, 4] and web._preview_queue == [] and web._preview_worker == {"on": False}


def test_a_previews_check_is_done_once_its_card_is_stored(client):
    _setup_with_set(client)
    done = client.get("/preview/en/t1-1/cardtrader-check", params={"set_id": "t1"})
    assert done.status_code == 286 and done.headers["HX-Trigger"] == "cardtrader-done"
