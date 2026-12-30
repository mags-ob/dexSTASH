"""#59 PR 2: pockets and Arrange (criteria 2 to 6, 9, 10, 15, 16 of docs/plans/59-rearrange-binders.md)."""

import pytest

from app import binder_pages, binder_pockets, binders, db, main
from test_app import _entry, _setup_with_set, client  # noqa: F401  (the client fixture)
from test_round8 import _own, _visitor


def _binder(client, *numbers, copies=None):
    """A binder holding one copy of each card number given (copies: {number: n} for more)."""
    user_id = _setup_with_set(client)
    _own(client, *numbers)
    for number, n in (copies or {}).items():
        _entry(client, "t1", f"{number} x{n - 1}", "normal")
    b = binders.create(main.conn, user_id, "Show binder", user_id)
    for r in main.conn.execute("SELECT id, quantity FROM inventory").fetchall():
        binders.move(main.conn, user_id, r["id"], r["quantity"], b, None)
    return user_id, b


def _line(card_id):
    return main.conn.execute("SELECT id FROM inventory WHERE card_id = ?", (card_id,)).fetchone()[0]


def _cards(b):
    """pocket -> card id."""
    lines = {r[0]: r[1] for r in main.conn.execute("SELECT id, card_id FROM inventory")}
    return {p: lines.get(r["inventory_id"]) for p, r in binder_pockets.rows(main.conn, b).items()}


# --- criterion 2: the first Arrange -------------------------------------------------------------------------------

def test_first_arrange_keeps_todays_order_or_starts_empty_and_no_card_leaves(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    page = client.get(f"/collection/binders/{b}?arrange=1").text
    assert "Keep today's order" in page and "Start with empty pages" in page and "Bring back" not in page
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    assert sorted(_cards(b)) == [0, 1, 2]
    assert main.conn.execute("SELECT sort FROM binders WHERE id = ?", (b,)).fetchone()[0] == "mine"
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    assert _cards(b) == {}
    assert sum(binder_pockets.not_placed(main.conn, b).values()) == 3  # still in the binder
    page = client.get(f"/collection/binders/{b}").text
    assert "3 cards not placed yet." in page and "3 cards &middot;" in page  # one line outside Arrange


def test_keep_puts_each_copy_where_it_showed(client):
    user_id, b = _binder(client, "1", "2", copies={"1": 2})
    before = [r["card_id"] for r in binder_pockets_order(client, b)]
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    assert [_cards(b)[p] for p in sorted(_cards(b))] == before and len(before) == 3  # 2 copies fill 2 pockets


def binder_pockets_order(client, b):
    from app.routes.binders import _today_order
    lines = {r[0]: {"card_id": r[1]} for r in main.conn.execute("SELECT id, card_id FROM inventory")}
    user = {"collection_id": main.conn.execute("SELECT collection_id FROM binders WHERE id = ?", (b,)).fetchone()[0]}
    return [lines[i] for i in _today_order(user, b)]


# --- criterion 3: move, swap, push ---------------------------------------------------------------------------------

def test_move_to_an_empty_pocket_on_another_page(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    first = _cards(b)[0]
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "11", "from_pocket": "0"})
    assert 0 not in _cards(b) and _cards(b)[11] == first  # page 2 of 9, and the gap stays


def test_a_full_pocket_asks_then_swaps(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    was = _cards(b)
    r = client.post(f"/collection/binders/{b}/pockets/move", data={"to": "2", "from_pocket": "0"}, follow_redirects=False)
    assert "ask=2" in r.headers["location"] and "hold=p0" in r.headers["location"]
    assert "Swap them" in client.get(r.headers["location"]).text
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "2", "from_pocket": "0", "how": "swap"})
    assert _cards(b) == {0: was[2], 1: was[1], 2: was[0]}


def test_push_the_rest_along_stops_at_the_next_gap_and_steps_over_a_chase(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, False, [])
    a, c, t = _line("t1-1"), _line("t1-2"), _line("t1-TG01")
    binder_pockets.place(main.conn, user_id, b, 0, line=a)
    binder_pockets.place(main.conn, user_id, b, 2, line=c)
    main.conn.execute("INSERT INTO binder_pockets (binder_id, pocket, card_id, variant) VALUES (?, 1, 't1-3', 'normal')", (b,))
    main.conn.commit()
    binder_pockets.place(main.conn, user_id, b, 0, line=t, how="push")
    assert _cards(b) == {0: "t1-TG01", 1: None, 2: "t1-1", 3: "t1-2"}  # the chase at 1 stayed put
    assert binder_pockets.rows(main.conn, b)[1]["card_id"] == "t1-3"


def test_push_with_no_empty_pocket_after_adds_one_at_the_end(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1"), _line("t1-2")])
    binder_pockets.place(main.conn, user_id, b, 0, line=_line("t1-TG01"), how="push")
    assert _cards(b) == {0: "t1-TG01", 1: "t1-1", 2: "t1-2"}


def test_from_not_placed_yet_a_swap_sends_the_other_card_back_there(client):
    user_id, b = _binder(client, "1", "2")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1")])
    binder_pockets.place(main.conn, user_id, b, 0, line=_line("t1-2"), how="swap")
    assert _cards(b) == {0: "t1-2"} and binder_pockets.not_placed(main.conn, b) == {_line("t1-1"): 1}


def test_a_card_from_another_binder_comes_in_and_takes_the_pocket(client):
    user_id, b = _binder(client, "1")
    _own(client, "2")
    other = binders.create(main.conn, user_id, "Other", user_id)
    binders.move(main.conn, user_id, _line("t1-2"), 1, other, None)
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    page = client.get(f"/collection/binders/{b}?arrange=1&pick=5&q=2").text
    assert "In other binders" in page and "In Other</span>" in page
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "5", "from_line": str(_line("t1-2")), "from_binder": str(other)})
    assert _cards(b)[5] == "t1-2" and binders.placement(main.conn, user_id)[_line("t1-2")] == {b: 1}


# --- criterion 4: remove from pocket ---------------------------------------------------------------------------------

def test_remove_from_pocket_keeps_the_card_in_the_binder(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "0"})
    assert 0 not in _cards(b) and sum(binder_pockets.not_placed(main.conn, b).values()) == 1
    assert sum(binders.placement(main.conn, user_id)[i].get(b, 0) for i in (_line("t1-1"), _line("t1-2"))) == 2


# --- criterion 5: a copy joining later, and copies leaving ---------------------------------------------------------

def test_a_copy_added_later_waits_and_no_pocket_changes(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    was = _cards(b)
    _own(client, "TG01")
    binders.move_all(main.conn, user_id, [_line("t1-TG01")], b)
    assert _cards(b) == was and binder_pockets.not_placed(main.conn, b) == {_line("t1-TG01"): 1}


def test_a_copy_leaving_frees_its_latest_pocket(client):
    user_id, b = _binder(client, "1", "2", copies={"1": 2})
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    ones = sorted(p for p, c in _cards(b).items() if c == "t1-1")
    binders.move(main.conn, user_id, _line("t1-1"), 1, None, b)
    assert sorted(p for p, c in _cards(b).items() if c == "t1-1") == ones[:1]  # the later pocket emptied


def test_a_waiting_copy_leaves_first_and_pockets_stay(client):
    user_id, b = _binder(client, "1", copies={"1": 2})
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1")])  # one placed, one waiting
    binders.move(main.conn, user_id, _line("t1-1"), 1, None, b)
    assert _cards(b) == {0: "t1-1"}


def test_deleting_a_copy_or_the_binder_drops_its_pockets(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    _entry(client, "t1", "-1", "normal")
    assert "t1-1" not in _cards(b).values()
    binders.delete(main.conn, user_id, b)
    assert main.conn.execute("SELECT COUNT(*) FROM binder_pockets").fetchone()[0] == 0


# --- criterion 6: Place all --------------------------------------------------------------------------------------------

def test_place_all_fills_gaps_from_page_one_or_adds_after_the_last(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, False, [])
    binder_pockets.place(main.conn, user_id, b, 1, line=_line("t1-1"))
    client.post(f"/collection/binders/{b}/pockets/fill", data={"where": "gaps"})
    assert sorted(_cards(b)) == [0, 1, 2] and _cards(b)[1] == "t1-1"
    binder_pockets.start(main.conn, user_id, b, False, [])
    binder_pockets.place(main.conn, user_id, b, 4, line=_line("t1-1"))
    client.post(f"/collection/binders/{b}/pockets/fill", data={"where": "end"})
    assert sorted(_cards(b)) == [4, 5, 6]


# --- criterion 9: Undo -------------------------------------------------------------------------------------------------

def test_undo_puts_the_pockets_back_and_is_refused_after_another_change(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    was = _cards(b)
    page = client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "0"}).text
    assert "Took" in page and "out of its pocket" in page and f'action="/collection/binders/{b}/undo"' in page
    client.post(f"/collection/binders/{b}/undo")
    assert _cards(b) == was
    binder_pockets.remove(main.conn, user_id, b, 0)
    main.conn.execute("DELETE FROM binder_pockets WHERE binder_id = ? AND pocket = 1", (b,))  # changed since
    main.conn.commit()
    page = client.post(f"/collection/binders/{b}/undo").text
    assert "be undone now" in page


# --- criterion 10: sides, sheets and spreads ---------------------------------------------------------------------------

@pytest.mark.parametrize("first, page, want", [
    ("right", 1, ("right", 1, 1)), ("right", 2, ("left", 1, 2)), ("right", 3, ("right", 2, 2)), ("right", 8, ("left", 4, 5)),
    ("left", 1, ("left", 1, 1)), ("left", 2, ("right", 2, 1)), ("left", 3, ("left", 2, 2)), ("left", 8, ("right", 5, 4)),
])
def test_page_sides(first, page, want):
    s = binder_pockets.side(page, 8, first)
    assert (s["side"], s["sheet"], s["spread"]) == want
    assert s["spreads"] == (5 if first == "right" else 4)


def test_pages_say_their_side_and_the_gear_sets_page_one(client):
    user_id, b = _binder(client, "1")
    assert 'Page 1<span class="bp-sideicon right" role="img" aria-label="Right side"' in client.get(f"/collection/binders/{b}").text
    client.post(f"/collection/binders/{b}/settings", data={"layout": "9", "first_side": "left"})
    assert 'Page 1<span class="bp-sideicon left"' in client.get(f"/collection/binders/{b}").text
    assert "bp-sideicon" not in client.get("/collection/binders/none").text  # Not in a binder isn't a real binder


# --- criterion 15: visitors ---------------------------------------------------------------------------------------------

def test_visitors_see_the_laid_out_pages_and_also_in_this_binder(client):
    user_id, b = _binder(client, "1", "2")
    binder_pockets.start(main.conn, user_id, b, False, [])
    binder_pockets.place(main.conn, user_id, b, 4, line=_line("t1-1"))
    client.post(f"/collection/binders/{b}/share", data={"on": "1"})
    import re
    page = client.post(f"/collection/binders/{b}/codes", data={"name": "Mike"}).text
    code = re.search(r'id="new-code"[^>]*>([A-Z0-9]{4}-[A-Z0-9]{4})<', page).group(1)
    token = main.conn.execute("SELECT share_token FROM binders WHERE id = ?", (b,)).fetchone()[0]
    v = _visitor()
    v.post(f"/b/{token}/code", data={"code": code})
    page = v.get(f"/b/{token}").text
    pockets = page.split('<section class="bp-page l')[1]
    assert pockets.count('class="bp-pocket empty"') == 8 and "/b/" + token + "/card/t1-1" in pockets
    assert "Also in this binder &middot; 1" in page and "in your order" in page
    assert "inventory_id" not in page


# --- criterion 16: leaving My order and coming back ----------------------------------------------------------------------

def test_order_is_gone_and_a_binder_sorted_another_way_keeps_that_order_as_pockets(client):
    """#59 round 2, #28 and F3: no Order in the gear; a binder shown by name keeps that order when it's next opened."""
    user_id, b = _binder(client, "1", "2", "TG01")
    main.conn.execute("UPDATE binders SET sort = 'name' WHERE id = ?", (b,))
    main.conn.commit()
    by_name = [r["card_id"] for r in binder_pockets_order(client, b)]
    page = client.get(f"/collection/binders/{b}").text
    assert 'name="sort"' not in page and "Order</b>" not in page
    assert binder_pages.settings(main.conn, user_id, b)["sort"] == "mine"
    assert [_cards(b)[p] for p in sorted(_cards(b))] == by_name
    client.post(f"/collection/binders/{b}/settings", data={"layout": "12"})  # the gear's Save keeps My order
    assert binder_pages.settings(main.conn, user_id, b)["sort"] == "mine"
    assert "Each card keeps its pocket number" in client.get(f"/collection/binders/{b}").text


def test_an_arrangement_kept_under_another_order_comes_back_from_any_view(client):
    """#59 round 2 review: a hand-made arrangement kept while sorted by name is My order again, not replaced, and the
    Map (a remembered view) moves it too."""
    user_id, b = _binder(client, "1", "2", "TG01")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    for pocket, uid in ((7, "t1-2"), (2, "t1-1")):
        client.post(f"/collection/binders/{b}/pockets/move", data={"to": pocket, "from_line": _line(uid)})
    arranged = _cards(b)
    main.conn.execute("UPDATE binders SET sort = 'name' WHERE id = ?", (b,))
    main.conn.commit()
    client.get(f"/collection/binders/{b}", params={"view": "map"})
    assert binder_pages.settings(main.conn, user_id, b)["sort"] == "mine" and _cards(b) == arranged


def test_an_address_can_open_the_empty_spread(client):
    """#59 round 2 review: ?page= reaches the empty spread after the last card, not just the last card's page."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}", params={"page": 3}).text
    assert 'data-start="3" data-count="3"' in page


def test_settings_never_change_the_order(client):
    """There's no Order setting: an order sent by an old form is ignored, for a binder and for Not in a binder."""
    user_id, b = _binder(client, "1")
    r = client.post(f"/collection/binders/{b}/settings", data={"layout": "9", "sort": "mine"}, follow_redirects=False)
    assert "arrange" not in r.headers["location"] and binder_pages.settings(main.conn, user_id, b)["sort"] == "set"
    assert client.post("/collection/binders/none/settings", data={"layout": "9", "sort": "mine"}).status_code == 200
    assert 'value="mine"' not in client.get("/collection/binders/none").text


# --- the Arrange page --------------------------------------------------------------------------------------------------

def test_arrange_page_holds_a_card_and_hides_the_tabs(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    page = client.get(f"/collection/binders/{b}?arrange=1").text
    assert "Not placed yet &middot; 2" in page and "Place all" in page and "binder-arrange.js" in page
    assert f"hold=l{_line('t1-1')}" in page and 'data-pocket="0"' in page
    # The hint sits in the bottom bar, above Not placed yet; Done takes Arrange's place in the binder's row
    bar = page[page.index('<div class="bp-wait-bar">'):]
    assert bar.index("Tap a pocket") < bar.index("Not placed yet &middot; 2")
    assert 'class="bh-arrange"' in page and ">Done</a>" in page and "stash-tabs" not in page
    held = client.get(f"/collection/binders/{b}?arrange=1&hold=l{_line('t1-1')}").text
    assert "Holding" in held and 'form="bp-hold" name="to" value="0"' in held
    # The card picked up from Not placed yet is marked; the other one isn't
    assert held.count("bp-wait-card art held") == 1 and 'aria-label="Holding ' in held
    assert held.count('<section class="bp-page l') == 3  # page 1, then one empty spread (pages 2 and 3)


def test_another_collections_binder_isnt_found(client):
    user_id, b = _binder(client, "1")
    main.conn.execute("UPDATE binders SET collection_id = 999 WHERE id = ?", (b,))
    main.conn.commit()
    assert client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "0"}).status_code == 404
    with pytest.raises(ValueError):
        binder_pockets.place(main.conn, user_id, b, 0, line=_line("t1-1"))


# --- the database step -----------------------------------------------------------------------------------------------------

def test_step_30_keeps_every_binder_and_lists_them_in_name_order(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    db.init(conn)
    conn.execute("DROP TABLE binder_pockets")
    conn.execute("DROP TABLE binder_sections")
    for name in ("Zapdos", "abra", "Moltres"):
        conn.execute("INSERT INTO binders (collection_id, name, position) VALUES (1, ?, NULL)", (name,))
    conn.execute("PRAGMA user_version = 28")
    conn.commit()
    db.init(conn)
    assert db.version(conn) == db.LATEST
    assert [r[0] for r in conn.execute("SELECT name FROM binders ORDER BY position")] == ["abra", "Moltres", "Zapdos"]
    assert conn.execute("SELECT COUNT(*) FROM binder_pockets").fetchone()[0] == 0
    assert conn.execute("SELECT sort FROM binders").fetchone()[0] == "set"


def test_changing_a_placed_cards_condition_or_printing_keeps_its_binder_and_pocket(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    assert _cards(b) == {0: "t1-1", 1: "t1-2"}
    client.post("/cards/t1-2/move", data={"variant": "normal", "condition": "NM", "to_variant": "normal",
                                          "to_condition": "LP"})
    assert _cards(b) == {0: "t1-1", 1: "t1-2"}  # same pocket, the copy is now LP
    line = main.conn.execute("SELECT id, condition FROM inventory WHERE card_id = 't1-2'").fetchone()
    assert line["condition"] == "LP" and binder_pockets.held(main.conn, b).get(line["id"]) == 1
    assert binder_pockets.not_placed(main.conn, b) == {}
    client.post("/cards/t1-2/move", data={"variant": "normal", "condition": "LP", "to_variant": "reverse"})
    assert _cards(b) == {0: "t1-1", 1: "t1-2"}


def test_starting_again_keeps_chase_and_picture_pockets_asks_first_and_can_be_undone(client):
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    chased = main.conn.execute("SELECT id FROM cards WHERE id NOT IN (SELECT card_id FROM inventory)").fetchone()[0]
    binder_pockets.save_chase(main.conn, user_id, b, 5, chased, "normal")
    binder_pockets.place(main.conn, user_id, b, 3, pocket=0)  # card 1 moved to pocket 3
    binder_pages.save(main.conn, user_id, b, 9, "set")  # left My order before there was no Order setting
    page = client.get(f"/collection/binders/{b}?arrange=1").text
    assert "Bring back your arrangement" in page and "data-confirm-click" in page
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    after = binder_pockets.rows(main.conn, b)
    assert list(after) == [5] and binder_pockets.is_chase(after[5])  # the chase stays, every card waits
    assert binder_pockets.undo(main.conn, user_id, b)
    assert _cards(b)[3] == "t1-1" and binder_pockets.is_chase(binder_pockets.rows(main.conn, b)[5])


def test_a_pocket_far_past_the_last_page_is_refused(client):
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": 11000, "from_pocket": "0", "page": 1})
    assert _cards(b) == {0: "t1-1"}
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": 17, "from_pocket": "0", "page": 1})
    assert _cards(b) == {17: "t1-1"}  # the empty page after the last one is fine


# --- #59 round 2: the card picker, English names, the list and settings ------------------------------------------------

def test_picker_groups_cards_and_a_card_already_here_asks_what_to_do(client):
    """#14 and #15: Not placed yet and Not in a binder before typing; a card already in a pocket asks first."""
    user_id, b = _binder(client, "1", "2")
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})  # pockets 0 and 1
    _entry(client, "t1", "TG01", "normal")  # Not in a binder
    page = client.get(f"/collection/binders/{b}?arrange=1&pick=5").text
    assert "Choose a card" in page and "Not in a binder <span" in page and "Search your entire stash" in page
    assert "Already in a pocket here" not in page  # only once you type
    page = client.get(f"/collection/binders/{b}?arrange=1&pick=5&q=1").text
    assert "Already in a pocket here" in page and "Page 1, pocket 1" in page and "&amp;confirm=0" in page
    asked = client.get(f"/collection/binders/{b}?arrange=1&pick=5&q=1&confirm=0").text
    assert "Move it here" in asked and "Go to its pocket" in asked and "<b>Back</b>" in asked
    assert "open=0&back=5" in asked
    went = client.get(f"/collection/binders/{b}?arrange=1&page=1&open=0&back=5").text
    assert "Back to pocket 6" in went and 'class="bp-pocket hit"' not in went  # ringed by the script, menu opened
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "5", "from_pocket": "0"})
    assert 5 in _cards(b) and 0 not in _cards(b)
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    strip = client.get(f"/collection/binders/{b}?arrange=1&pick=-2").text  # Search on the Not placed yet strip
    assert f"hold=l{_line('t1-1')}" in strip and "Not in a binder <span" not in strip


def test_binder_screens_show_english_names(client):
    """#16: a card printed in another language shows its English name, as the rest of the app does."""
    shown = main.web.templates.env.get_template("_binder_pages.html").module.shown_name(
        {"name": "リザードン", "card_id": "ja:SV3-006", "twin_name": "Charizard"})
    assert str(shown) == "Charizard"


def test_binders_list_frames_the_picture_shows_shared_as_an_icon_and_reorder_below(client):
    """#13."""
    user_id, b = _binder(client, "1")
    binders.create(main.conn, user_id, "Trade box", user_id)
    client.post(f"/collection/binders/{b}/share", data={"on": "1"})
    page = client.get("/collection/binders").text
    assert 'class="badge-shared" role="img" aria-label="Shared"' in page
    assert page.index("binder-shelf") < page.index("?reorder=1")


def test_settings_put_cover_first_and_have_one_save(client):
    """#4: cover and color first, then name, pockets and page 1's side with their Save right under them (review
    item 7), then sections, then Lay out."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}").text
    gear = page[page.index('id="binder-gear"'):]
    assert gear.index("Cover</b>") < gear.index("Color <span") < gear.index("Name <input") < gear.index("Page 1 is on the") \
        < gear.index('class="bgear-save">Save') < gear.index("</form>", gear.index("Page 1 is on the")) < gear.index("Sections") \
        < gear.index("Lay out pockets") < gear.index("Delete binder")
    assert "colour" not in gear.split("<form")[0].lower() and "Colour" not in gear
