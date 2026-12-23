"""#59 PR 3: Lay out, sections, the Map and the list's order (criteria 7, 11, 12, 13)."""

from pathlib import Path

from app import binder_pages, binder_pockets, binders, main
from test_app import client  # noqa: F401  (the client fixture)
from test_binder_pockets import _binder, _cards, _line


# --- criterion 7: Lay out -----------------------------------------------------------------------------------------------

def test_lay_out_fills_every_pocket_once_in_the_order_and_keeps_chases(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    page = client.get(f"/collection/binders/{b}/layout").text
    assert "Oldest set first" in page and "All 3 cards, from page 1" in page and "Only Not placed yet" not in page
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "empty"})
    main.conn.execute("INSERT INTO binder_pockets (binder_id, pocket, card_id, variant) VALUES (?, 1, 't1-3', 'normal')", (b,))
    main.conn.commit()
    client.post(f"/collection/binders/{b}/layout", data={"order": "name", "scope": "all", "keep_chases": "1"})
    names = {r[0]: r[1] for r in main.conn.execute("SELECT id, card_id FROM inventory")}
    want = [r[0] for r in sorted(main.conn.execute("SELECT c.id, c.name FROM cards c JOIN inventory i ON i.card_id = c.id"),
                                 key=lambda r: r[1].lower())]
    got = _cards(b)
    assert got[1] is None and binder_pockets.rows(main.conn, b)[1]["card_id"] == "t1-3"  # the chase stayed put
    assert [got[p] for p in (0, 2, 3)] == want and set(names.values()) == set(want)
    assert main.conn.execute("SELECT sort FROM binders WHERE id = ?", (b,)).fetchone()[0] == "mine"
    client.post(f"/collection/binders/{b}/layout", data={"order": "name", "scope": "all"})  # chases unticked go
    assert 1 not in binder_pockets.rows(main.conn, b) or binder_pockets.rows(main.conn, b)[1]["inventory_id"]


def test_lay_out_only_not_placed_yet_and_undo(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1")])
    binder_pockets.place(main.conn, user_id, b, 5, pocket=0)
    assert "Only Not placed yet" in client.get(f"/collection/binders/{b}/layout").text
    page = client.post(f"/collection/binders/{b}/layout", data={"order": "set", "scope": "waiting", "keep_chases": "1"}).text
    assert _cards(b)[5] == "t1-1" and sorted(_cards(b)) == [0, 1, 5] and "Undo" in page
    client.post(f"/collection/binders/{b}/undo")
    assert _cards(b) == {5: "t1-1"}


def test_lay_out_one_section_reorders_only_its_pockets(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-2"), _line("t1-1")])
    binder_pockets.place(main.conn, user_id, b, 9, line=_line("t1-TG01"))  # page 2
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 1, 1, 9)
    sec = binder_pockets.sections(main.conn, b)[0]
    assert "One section: Kanto" in client.get(f"/collection/binders/{b}/layout").text
    client.post(f"/collection/binders/{b}/layout", data={"order": "set", "scope": "section", "section": str(sec["id"])})
    got = _cards(b)
    assert got[9] == "t1-TG01" and {got[0], got[1]} == {"t1-1", "t1-2"}  # page 2 untouched


# --- criterion 12: sections ---------------------------------------------------------------------------------------------

def test_sections_start_on_a_spread_can_be_planned_resized_and_refuse_overlap(client):
    """#59 round 2: #25 always a new spread, #26 planned and resized, F6 never into another section."""
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/sections", data={"name": "Kanto starters", "first_page": "2", "pages": "2"})
    secs = binder_pockets.sections(main.conn, b)
    assert [(s["name"], s["first_pocket"], s["pockets"]) for s in secs] == [("Kanto starters", 9, 18)]  # page 2, a left page
    page = client.post(f"/collection/binders/{b}/sections", data={"name": "Johto", "first_page": "2", "pages": "1"}).text
    assert "already in Kanto starters" in page and "bsx-map" in page  # back on the Sections screen (#177)
    client.post(f"/collection/binders/{b}/sections", data={"name": "Water", "first_page": "4", "pages": "1"})  # no cards there yet
    page = client.post(f"/collection/binders/{b}/sections/{secs[0]['id']}/edit",
                       data={"name": "Starters", "first_page": "2", "pages": "3"}).text
    assert "Page 4 is already in Water." in page and binder_pockets.sections(main.conn, b)[0]["pockets"] == 18  # asks; nothing moved yet
    client.post(f"/collection/binders/{b}/sections/{secs[0]['id']}/edit", data={"name": "Starters", "first_page": "2", "pages": "1"})
    assert [(s["name"], s["first_pocket"], s["pockets"]) for s in binder_pockets.sections(main.conn, b)] == \
        [("Starters", 9, 9), ("Water", 27, 9)]
    page = client.get(f"/collection/binders/{b}").text
    assert 'data-bp-go="2">Starters' in page and 'data-bp-go="4">Water' in page
    assert page.count('<section class="bp-page l') == 7  # through Water (page 4, a left page) and page 5, then one empty spread (6 and 7)
    client.post(f"/collection/binders/{b}/sections/{secs[0]['id']}/delete")
    assert [s["name"] for s in binder_pockets.sections(main.conn, b)] == ["Water"]


def test_a_section_may_start_on_page_1_on_either_first_side(client):
    """#176: page 1 is a right page when the binder opens on the right, but a section asked for there starts
    there, on add and on edit, instead of quietly moving to page 2. Other pages still go to the next left page."""
    user_id, b = _binder(client, "1")
    for first_side in ("right", "left"):
        client.post(f"/collection/binders/{b}/settings", data={"name": "Show binder", "first_side": first_side})
        assert binder_pages.settings(main.conn, user_id, b)["first_side"] == first_side
        client.post(f"/collection/binders/{b}/sections", data={"name": "Starters", "first_page": "1", "pages": "2"})
        sec = binder_pockets.sections(main.conn, b)[0]
        assert (sec["first_pocket"], sec["pockets"]) == (0, 18)
        client.post(f"/collection/binders/{b}/sections/{sec['id']}/edit", data={"name": "Starters", "first_page": "2", "pages": "1"})
        assert binder_pockets.sections(main.conn, b)[0]["first_pocket"] == (9 if first_side == "right" else 18)  # next left page
        client.post(f"/collection/binders/{b}/sections/{sec['id']}/edit", data={"name": "Starters", "first_page": "1", "pages": "1"})
        assert binder_pockets.sections(main.conn, b)[0]["first_pocket"] == 0
        client.post(f"/collection/binders/{b}/sections/{sec['id']}/delete")
    assert binder_pockets.spread_start(1, "right") == 1 and binder_pockets.spread_start(3, "right") == 4
    assert binder_pockets.spread_start(2, "left") == 3


def test_a_section_starts_by_the_empty_spread_and_covers_at_most_100_pages(client):
    """Review item 3: a typo like page 990 can't make the binder draw a thousand pages."""
    user_id, b = _binder(client, "1")  # cards on page 1, so the owner sees pages 1 to 3
    page = client.post(f"/collection/binders/{b}/sections", data={"name": "Far", "first_page": "990", "pages": "5"}).text
    assert "Start it on page 2 or before" in page and binder_pockets.sections(main.conn, b) == []
    page = client.post(f"/collection/binders/{b}/sections", data={"name": "Long", "first_page": "2", "pages": "101"}).text
    assert "up to 100 pages" in page and binder_pockets.sections(main.conn, b) == []
    client.post(f"/collection/binders/{b}/sections", data={"name": "Water", "first_page": "2", "pages": "3"})
    sec = binder_pockets.sections(main.conn, b)[0]
    assert (sec["first_pocket"], sec["pockets"]) == (9, 27)
    page = client.get(f"/collection/binders/{b}").text
    assert page.count('<section class="bp-page l') == 7  # through Water (page 4), then the empty spread (6 and 7)...
    page = client.post(f"/collection/binders/{b}/sections/{sec['id']}/edit",
                       data={"name": "Water", "first_page": "6", "pages": "1"}).text
    assert "Start it on page 2 or before" in page  # ...but an edit can't use its own pages to creep further
    client.post(f"/collection/binders/{b}/sections", data={"name": "Fire", "first_page": "6", "pages": "1"})
    assert [s["name"] for s in binder_pockets.sections(main.conn, b)] == ["Water", "Fire"]


def test_moving_a_section_moves_its_pages_and_undo_brings_it_back(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, False, [])
    binder_pockets.place(main.conn, user_id, b, 0, line=_line("t1-1"))      # page 1: section A
    binder_pockets.place(main.conn, user_id, b, 9, line=_line("t1-2"))      # page 2: between
    binder_pockets.place(main.conn, user_id, b, 18, line=_line("t1-TG01"))  # page 3: section B
    binder_pockets.add_section(main.conn, user_id, b, "A", 1, 1, 9)
    binder_pockets.add_section(main.conn, user_id, b, "B", 3, 1, 9)
    sec_b = binder_pockets.sections(main.conn, b)[1]
    client.post(f"/collection/binders/{b}/sections/{sec_b['id']}/up")
    assert _cards(b) == {0: "t1-TG01", 9: "t1-2", 18: "t1-1"}
    assert [(s["name"], s["first_pocket"]) for s in binder_pockets.sections(main.conn, b)] == [("B", 0), ("A", 18)]
    client.post(f"/collection/binders/{b}/undo")
    assert _cards(b) == {0: "t1-1", 9: "t1-2", 18: "t1-TG01"}
    assert [(s["name"], s["first_pocket"]) for s in binder_pockets.sections(main.conn, b)] == [("A", 0), ("B", 18)]


def test_sections_keep_their_cards_when_pockets_a_page_change(client):
    user_id, b = _binder(client, "1")
    binder_pockets.add_section(main.conn, user_id, b, "A", 2, 1, 9)
    client.post(f"/collection/binders/{b}/settings", data={"layout": "12"})
    assert binder_pockets.sections(main.conn, b)[0]["first_pocket"] == 9  # same pockets, now on page 1


# --- criterion 11: the Map --------------------------------------------------------------------------------------------------

def test_map_shows_every_spread_sections_and_the_middle(client):
    user_id, b = _binder(client, "1", "2", "TG01")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1"), _line("t1-2"), _line("t1-TG01")])
    binder_pockets.place(main.conn, user_id, b, 40, pocket=0)  # page 5
    main.conn.execute("INSERT INTO binder_pockets (binder_id, pocket, card_id, variant) VALUES (?, 3, 't1-3', 'normal')", (b,))
    main.conn.commit()
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 1, 2, 9)
    page = client.get(f"/collection/binders/{b}?view=map").text
    assert page.count('class="bmap-spread') == 4  # [cover, 1] [2, 3] [4, 5], then the empty spread [6, 7] (#27)
    assert "1 sheet" not in page and "3 sheets, 5 pages" in page  # the empty spread isn't counted (F5)
    assert "Middle of the binder" in page and '<span class="bmap-head"><b>Kanto</b>' in page and "Tap a spread to open it" in page
    assert page.count('bmap-cell card"') == 3 + 1 and page.count('bmap-cell chase"') == 1 + 1  # + the key
    assert f'/collection/binders/{b}?view=pages&page=2' in page
    assert "?view=map" not in client.get("/collection/binders/none").text


def test_wide_screens_pair_spreads_from_the_inside_cover(client):
    user_id, b = _binder(client, "1")
    assert "data-bp-cover" in client.get(f"/collection/binders/{b}").text
    client.post(f"/collection/binders/{b}/settings", data={"layout": "9", "first_side": "left"})
    assert 'aria-label="Inside cover"' not in client.get(f"/collection/binders/{b}").text


# --- criterion 13: the Binders list's order -------------------------------------------------------------------------------

def test_reorder_the_list_new_binders_last_not_in_a_binder_always_last(client):
    user_id, b = _binder(client, "1")
    c = binders.create(main.conn, user_id, "Another", user_id)
    assert [x["id"] for x in binders.all_for(main.conn, user_id)] == [b, c]  # new goes last, not by name
    page = client.get("/collection/binders?reorder=1").text
    assert f'action="/collection/binders/{c}/up"' in page and "Always last" in page
    client.post(f"/collection/binders/{c}/up")
    assert [x["id"] for x in binders.all_for(main.conn, user_id)] == [c, b]
    client.post(f"/collection/binders/{c}/up")  # already first
    assert [x["id"] for x in binders.all_for(main.conn, user_id)] == [c, b]
    list_page = client.get("/collection/binders").text
    assert list_page.index("Another") < list_page.index("Show binder") < list_page.index("Not in a binder")


def test_place_all_offers_lay_out_as_one_of_three_equal_rows(client):
    user_id, b = _binder(client, "1", "2")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1"), _line("t1-2")])
    page = client.get(f"/collection/binders/{b}?view=pages").text
    assert "Start each section on a new spread" not in page and "Add a section" in page  # no setting (#25)
    binder_pockets.remove(main.conn, user_id, b, 0)
    arranged = client.get(f"/collection/binders/{b}?arrange=1").text
    assert f'<a href="/collection/binders/{b}/layout" class="btn quiet bp-choice"><b>Lay out the whole binder</b>' in arranged
    lay = client.get(f"/collection/binders/{b}/layout").text
    assert "Lay out 2 cards" in lay and 'data-count="1"' in lay  # the button and each choice's count


def test_owner_always_gets_one_empty_spread_and_visitors_stop_at_the_last_card(client):
    """#27, F5: arranging and browsing end with a whole empty spread; pockets there can be filled."""
    user_id, b = _binder(client, "1")
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1")])
    page = client.get(f"/collection/binders/{b}").text
    assert page.count('<section class="bp-page l') == 3 and 'data-count="3"' in page  # page 1, then 2 and 3
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "26", "from_pocket": "0"})  # last pocket of page 3
    assert binder_pockets.rows(main.conn, b).keys() == {26}
    assert client.get(f"/collection/binders/{b}?arrange=1").text.count('<section class="bp-page l') == 5
    r = client.post(f"/collection/binders/{b}/pockets/move", data={"to": "60", "from_pocket": "26"}, follow_redirects=False)
    assert "isn%27t%20in%20this%20binder" in r.headers["location"] or "isn't in this binder" in r.headers["location"]


def test_phone_spread_is_remembered_for_each_binder_and_12_pockets_go_four_across(client):
    """#29 with F1, and #24."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}").text
    assert 'seg bp-mode"' in page and 'class="bp spread"' not in page
    assert 'class="bp spread"' in client.get(f"/collection/binders/{b}?spread=1").text
    assert 'class="bp spread"' in client.get(f"/collection/binders/{b}").text  # remembered
    client.post(f"/collection/binders/{b}/settings", data={"layout": "12"})
    page = client.get(f"/collection/binders/{b}").text
    assert 'seg bp-mode"' not in page and 'class="bp spread"' not in page  # 12 a page: Spread only sideways
    css = (Path(main.__file__).parent / "static/css/binder-pages.css").read_text(encoding="utf-8")
    assert ".l12 > .bp-grid { --c:4; --r:3; }" in css and ".bmap-grid.l12 { grid-template-columns:repeat(4, 1fr); }" in css


def test_map_colors_each_card_by_its_type(client):
    """#6: blocks take the card's type color instead of one teal."""
    user_id, b = _binder(client, "1")
    main.conn.execute("UPDATE cards SET types = 'Fire' WHERE id = 't1-1'")
    main.conn.commit()
    binder_pockets.start(main.conn, user_id, b, True, [_line("t1-1")])
    assert 'bmap-cell card" style="background:#e2502c"' in client.get(f"/collection/binders/{b}?view=map").text


def test_view_and_pages_as_live_in_the_gear_sheet(client):
    """#59 round 3: Pages / Map / Grid and One page / Spread sit at the top of the gear sheet, One page first;
    the binder's row is the count and value, then Arrange, Find, Share and the gear."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}").text
    head, gear = page.split('id="binder-gear"')[0], page.split('id="binder-gear"')[1]
    assert 'class="bh-arrange"' in head and ">Arrange</a>" in head and 'aria-label="View"' not in head
    assert gear.index('aria-label="View"') < gear.index('aria-label="Pages on a phone"') < gear.index('name="name"')
    assert 'spread=0" class="on"' in gear  # One page by default
    assert 'spread=1" class="on"' in client.get(f"/collection/binders/{b}?spread=1").text.split('id="binder-gear"')[1]
    for view in ("map", "grid"):
        shown = client.get(f"/collection/binders/{b}?view={view}").text
        assert "stash-tabs" not in shown and f'?view={view}" class="on"' in shown and 'class="bh-arrange"' in shown


def test_sections_take_from_and_to_pages_and_ask_about_overlap(client):
    """Round 3 testing: From page and To page; a clash asks Take them in or Move the other section along, on the
    Sections screen (#177)."""
    user_id, b = _binder(client, "1")
    client.post(f"/collection/binders/{b}/sections", data={"name": "Kanto", "first_page": "2", "last_page": "3"})
    client.post(f"/collection/binders/{b}/sections", data={"name": "Johto", "first_page": "4", "last_page": "5"})
    assert [(s["name"], s["first_pocket"], s["pockets"]) for s in binder_pockets.sections(main.conn, b)] == \
        [("Kanto", 9, 18), ("Johto", 27, 18)]
    r = client.post(f"/collection/binders/{b}/sections", data={"name": "Hoenn", "first_page": "4", "last_page": "5"},
                    follow_redirects=False)
    page = client.get(r.headers["location"]).text
    gear = page.split('class="bsec-clash"')[1]
    assert "bsx-map" in page and "Pages 4 and 5 are already in Johto." in gear
    assert 'value="take"' in gear and 'value="bump"' in gear and "Hoenn" not in [s["name"] for s in binder_pockets.sections(main.conn, b)]
    # Move Johto along: it and its cards go back a spread; Hoenn takes pages 4 and 5
    main.conn.execute("INSERT INTO binder_pockets (binder_id, pocket, inventory_id) VALUES (?, 27, ?)", (b, _line("t1-1")))
    main.conn.commit()
    client.post(f"/collection/binders/{b}/sections", data={"name": "Hoenn", "first_page": "4", "last_page": "5", "overlap": "bump"})
    assert [(s["name"], s["first_pocket"], s["pockets"]) for s in binder_pockets.sections(main.conn, b)] == \
        [("Kanto", 9, 18), ("Hoenn", 27, 18), ("Johto", 45, 18)]
    assert 45 in binder_pockets.rows(main.conn, b)
    # Take it in: Kanto grows over page 4, and Hoenn keeps page 5
    kanto = next(s for s in binder_pockets.sections(main.conn, b) if s["name"] == "Kanto")
    client.post(f"/collection/binders/{b}/sections/{kanto['id']}/edit",
                data={"name": "Kanto", "first_page": "2", "last_page": "4", "overlap": "take"})
    assert [(s["name"], s["first_pocket"], s["pockets"]) for s in binder_pockets.sections(main.conn, b)] == \
        [("Kanto", 9, 27), ("Hoenn", 36, 9), ("Johto", 45, 18)]
