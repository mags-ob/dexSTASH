"""#59 PR 4: chase pockets and Arrange pocket by pocket (criteria 8 and 14)."""

import re

from app import binder_pockets, binders, main
from test_app import _entry, client  # noqa: F401  (the client fixture)
from test_binder_pockets import _binder, _cards, _line
from test_round8 import _visitor


def _chase(client, b, pocket, card_id="t1-TG01", variant="normal"):
    return client.post(f"/collection/binders/{b}/pockets/chase", data={"pocket": str(pocket), "pick": f"{card_id}|{variant}"})


# --- criterion 8: chase pockets -----------------------------------------------------------------------------------------

def test_an_empty_pocket_can_be_saved_for_a_chase_and_shows_grey_with_the_star(client):
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    page = client.get(f"/collection/binders/{b}?arrange=1").text
    assert "Save it for a chase" in page and "Pocket by pocket from here" in page
    page = client.get(f"/collection/binders/{b}?arrange=1&chase=4&q=venu").text  # finds cards the app knows
    assert 'id="bp-chase"' in page and 'value="t1-TG01|normal"' in page and 'value="t1-TG01|reverse"' in page
    page = _chase(client, b, 4).text
    assert "Undo" in page and 'data-chase="1"' in page
    spot = binder_pockets.rows(main.conn, b)[4]
    assert spot["inventory_id"] is None and (spot["card_id"], spot["variant"]) == ("t1-TG01", "normal")
    page = client.get(f"/collection/binders/{b}").text
    assert 'class="bp-pocket chase"' in page and "bp-chase-star" in page and "Saved for a chase: Venusaur" in page
    assert "1 card &middot;" in page  # a chase counts toward neither cards nor value
    assert "1 card &middot; 1 chase<" in client.get("/collection/binders").text
    assert "empty any more" in _chase(client, b, 0).text  # a full pocket can't be saved for a chase
    # it's on Chases too, once however many pockets wait for it
    _chase(client, b, 5)
    assert main.conn.execute("SELECT COUNT(*) FROM wants WHERE card_id = 't1-TG01'").fetchone()[0] == 1
    assert "Venusaur" in client.get("/chases/cards").text


def test_adding_the_printing_not_in_a_binder_fills_the_chase_pocket(client):
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    _chase(client, b, 4)
    _entry(client, "t1", "TG01", "reverse")  # another printing: the pocket keeps waiting
    assert binder_pockets.rows(main.conn, b)[4]["inventory_id"] is None
    _entry(client, "t1", "TG01", "normal")
    spot = binder_pockets.rows(main.conn, b)[4]
    line = main.conn.execute("SELECT id FROM inventory WHERE card_id = 't1-TG01' AND variant = 'normal'").fetchone()[0]
    assert spot["inventory_id"] == line and binder_pockets.not_placed(main.conn, b) == {}  # skipped Not placed yet
    assert binders.placement(main.conn, user_id)[line] == {b: 1}
    assert "2 cards &middot;" in client.get(f"/collection/binders/{b}").text


def test_a_copy_added_straight_into_another_binder_leaves_the_chase_pocket(client, monkeypatch):
    from app import inventory, scans
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    _chase(client, b, 4)
    other = binders.create(main.conn, user_id, "Trade box", user_id)
    monkeypatch.setattr(scans, "add_card", lambda conn, scan, by, card_id, variant, condition, qty, origin, note=None:
                        inventory.adjust(conn, user_id, card_id, variant, condition, qty, by=by))
    line = {"scan": {"id": 0}, "card_id": "t1-TG01",
            "variant": "normal", "condition": "NM", "quantity": 1, "paid": None, "paid_currency": None, "in_binder": True}
    scans.add_lines(main.conn, user_id, user_id, [line], None, binder_for=lambda s: other)
    assert binder_pockets.rows(main.conn, b)[4]["inventory_id"] is None
    assert binders.placement(main.conn, user_id)[_line("t1-TG01")] == {other: 1}
    _chase(client, b, 5, variant="reverse")  # a scan left Not in a binder fills it
    scans.add_lines(main.conn, user_id, user_id, [dict(line, variant="reverse", in_binder=False)], None)
    assert binder_pockets.rows(main.conn, b)[5]["inventory_id"] is not None


def test_chase_pockets_move_remove_and_stay_put_when_pushing(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})  # pockets 0, 1
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "3", "from_pocket": "1"})
    _chase(client, b, 1)
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "0", "from_pocket": "3", "how": "push"})
    spots = binder_pockets.rows(main.conn, b)
    assert spots[1]["card_id"] == "t1-TG01" and spots[1]["inventory_id"] is None and spots[2]["inventory_id"]  # skipped
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "2", "from_pocket": "1", "how": "swap"})
    assert binder_pockets.rows(main.conn, b)[2]["card_id"] == "t1-TG01" and binder_pockets.rows(main.conn, b)[1]["inventory_id"]
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "8", "from_pocket": "2"})  # a chase moves too
    assert binder_pockets.rows(main.conn, b)[8]["card_id"] == "t1-TG01"
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "8"})
    assert 8 not in binder_pockets.rows(main.conn, b) and binder_pockets.not_placed(main.conn, b) == {}


def test_visitors_see_chase_pockets_without_a_link(client):
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    _chase(client, b, 1)
    client.post(f"/collection/binders/{b}/share", data={"on": "1"})
    page = client.post(f"/collection/binders/{b}/codes", data={"name": "Mike"}).text
    code = re.search(r'id="new-code"[^>]*>([A-Z0-9]{4}-[A-Z0-9]{4})<', page).group(1)
    token = main.conn.execute("SELECT share_token FROM binders WHERE id = ?", (b,)).fetchone()[0]
    v = _visitor()
    v.post(f"/b/{token}/code", data={"code": code})
    page = v.get(f"/b/{token}").text
    assert 'class="bp-pocket chase"' in page and "Saved for a chase: Venusaur" in page
    assert f"/b/{token}/card/t1-TG01" not in page
    assert v.get(f"/b/{token}/card/t1-TG01").status_code == 404  # the chase card isn't in the binder


# --- criterion 14: Arrange pocket by pocket -----------------------------------------------------------------------------

def test_pocket_by_pocket_places_a_copy_and_goes_on(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    page = client.get(f"/collection/binders/{b}/guide").text
    assert "Pocket 1</h2>" in page and "Row 1, left" in page and "Not placed yet: <b>" in page and "Not placed yet" in page and "Leave empty" in page
    client.post(f"/collection/binders/{b}/guide", data={"at": "0", "from_line": str(_line("t1-2"))})
    assert _cards(b) == {0: "t1-2"}
    assert "Row 1, middle" in client.get(f"/collection/binders/{b}/guide").text
    client.post(f"/collection/binders/{b}/guide", data={"at": "1", "step": "next"})  # Leave empty
    assert "Row 1, right" in client.get(f"/collection/binders/{b}/guide").text
    client.post(f"/collection/binders/{b}/guide", data={"at": "2", "from_line": str(_line("t1-1"))})
    assert _cards(b) == {0: "t1-2", 2: "t1-1"}
    client.post(f"/collection/binders/{b}/guide", data={"at": "3", "step": "back"})
    assert "Row 1, right" in client.get(f"/collection/binders/{b}/guide").text  # Back


def test_pocket_by_pocket_resumes_where_it_stopped_and_names_where_a_card_comes_from(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})  # pockets 0, 1
    page = client.get(f"/collection/binders/{b}/guide").text
    assert "Row 1, right" in page  # starts at the first empty pocket
    client.get(f"/collection/binders/{b}/guide?at=10")
    resumed = client.get(f"/collection/binders/{b}/guide").text
    assert "Page 2<span" in resumed and "Pocket 2</h2>" in resumed and "Row 1, middle" in resumed  # kept per binder
    _entry(client, "t1", "TG01", "normal")  # Not in a binder
    other = binders.create(main.conn, user_id, "Trade box", user_id)
    page = client.get(f"/collection/binders/{b}/guide?q=1").text
    assert "Already in a pocket here" in page and "Page 1, moves here" in page  # this binder's other pocket
    page = client.get(f"/collection/binders/{b}/guide").text
    assert "Not in a binder <span" in page and "Search your entire stash" in page  # before typing (option 2)
    client.post(f"/collection/binders/{b}/guide", data={"at": "10", "from_line": str(_line("t1-TG01")), "from_binder": "none"})
    assert _cards(b)[10] == "t1-TG01"
    # a card in another arranged binder says it leaves a gap there
    binder_pockets.remove(main.conn, user_id, b, 10)
    binders.move(main.conn, user_id, _line("t1-TG01"), 1, other, b)
    binder_pockets.start(main.conn, user_id, other, True, [_line("t1-TG01")])
    assert "In Trade box, leaves a gap" in client.get(f"/collection/binders/{b}/guide?q=venu").text
    client.post(f"/collection/binders/{b}/guide", data={"at": "11", "from_line": str(_line("t1-TG01")), "from_binder": str(other)})
    assert _cards(b)[11] == "t1-TG01" and binder_pockets.rows(main.conn, other) == {}


def test_pocket_by_pocket_on_a_full_pocket_swaps(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    first = _cards(b)[0]
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "1"})
    waiting = next(iter(binder_pockets.not_placed(main.conn, b)))
    page = client.get(f"/collection/binders/{b}/guide?at=0").text
    assert "A card you pick swaps with it" in page
    client.post(f"/collection/binders/{b}/guide", data={"at": "0", "from_line": str(waiting)})
    assert _cards(b)[0] != first and list(binder_pockets.not_placed(main.conn, b)) == [_line(first)]


def test_a_chase_can_be_any_card_in_the_whole_catalog_copied_in_with_no_download(client):
    import json
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    main.conn.execute("INSERT INTO index_sets (lang, set_id, fetched_at, name, release_date, printed_total, total) "
                      "VALUES ('en', 'old1', '2026-01-01', 'Old Set', '1999-01-09', 102, 102)")
    main.conn.execute("INSERT INTO index_cards (lang, id, set_id, local_id, name, folded, detail) VALUES "
                      "('en', 'old1-4', 'old1', '4', 'Charizard', 'charizard', ?)",
                      (json.dumps({"id": "old1-4", "localId": "4", "name": "Charizard", "variants": {"holo": True}}),))
    main.conn.commit()
    page = client.get(f"/collection/binders/{b}?arrange=1&chase=4&q=chariz").text
    assert 'value="old1-4|holo"' in page and "Old Set" in page
    client.post(f"/collection/binders/{b}/pockets/chase", data={"pocket": "4", "pick": "old1-4|holo"})
    spot = binder_pockets.rows(main.conn, b)[4]
    assert (spot["card_id"], spot["variant"]) == ("old1-4", "holo")
    assert main.conn.execute("SELECT name FROM cards WHERE id = 'old1-4'").fetchone()[0] == "Charizard"


def test_a_waiting_card_put_on_a_chase_pocket_never_deletes_the_chase(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    binder_pockets.save_chase(main.conn, user_id, b, 0, "t1-TG01", "normal")
    one = main.conn.execute("SELECT id FROM inventory WHERE card_id = 't1-1'").fetchone()[0]
    page = client.post(f"/collection/binders/{b}/pockets/move", data={"to": 0, "from_line": one, "page": 1}).text
    assert "saved for a chase" in page and 'value="swap"' not in page and 'value="push"' in page
    page = client.post(f"/collection/binders/{b}/pockets/move", data={"to": 0, "from_line": one, "page": 1, "how": "swap"}).text
    assert binder_pockets.is_chase(binder_pockets.rows(main.conn, b)[0])  # refused: the chase is still there
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": 0, "from_line": one, "page": 1, "how": "push"})
    spots = binder_pockets.rows(main.conn, b)
    assert spots[0]["inventory_id"] == one and binder_pockets.is_chase(spots[1])  # pushed along, not lost


def test_an_import_that_adds_the_printing_fills_the_chase_pocket(client, monkeypatch):
    from app import importer, web
    from test_app import FakeImportAPI, _csv, _row
    monkeypatch.setattr(web, "api", FakeImportAPI())
    monkeypatch.setattr(web.matcher, "start", lambda b, wait=False: importer.Matcher.start(web.matcher, b, wait=True))
    user_id, b = _binder(client, "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    binder_pockets.save_chase(main.conn, user_id, b, 3, "t1-1", "normal")
    client.post("/imports", files={"file": ("export.csv", _csv(_row("Test Set", "Bulbasaur", "001/002", qty="1")), "text/csv")})
    batch = main.conn.execute("SELECT MAX(id) FROM import_batches").fetchone()[0]
    client.post(f"/imports/{batch}/apply", data={"lower": ""})
    spot = binder_pockets.rows(main.conn, b)[3]
    assert spot["inventory_id"] is not None and not binder_pockets.is_chase(spot)


def test_pocket_by_pocket_asks_where_to_start(client):
    """Round 3 testing: Pocket by pocket asks where to start: where it stopped (once used), the first empty
    pocket, this page or page 1."""
    user_id, b = _binder(client, "1", "2", "TG01")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    page = client.get(f"/collection/binders/{b}?arrange=1").text
    sheet = page[page.index('id="bp-guide-start"'):]
    assert 'data-show="bp-guide-start"' in page and "Where you stopped" not in sheet
    assert "The first empty pocket" in sheet and "Page 1, pocket 4." in sheet and "This page" in sheet
    client.get(f"/collection/binders/{b}/guide", params={"at": "7"})
    sheet = client.get(f"/collection/binders/{b}?arrange=1").text.split('id="bp-guide-start"')[1]
    assert "Where you stopped" in sheet and "Page 1, pocket 8." in sheet
    # This page: its first pocket
    client.post(f"/collection/binders/{b}/settings", data={"layout": "4"})
    assert "Page 2" in client.get(f"/collection/binders/{b}/guide", params={"page": "2"}).text
    assert binder_pockets.guide_stopped(main.conn, b) == 4


def test_not_placed_yet_strip_keeps_its_cards_one_size():
    """Round 3 testing: many cards waiting scroll sideways instead of shrinking."""
    from pathlib import Path
    css = (Path(main.__file__).parent / "static/css/binder-pages.css").read_text(encoding="utf-8")
    assert ".bp-wait-card.art { flex:none;" in css and ".bp-pocket.ds-working::before" in css
