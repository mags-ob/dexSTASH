"""Scan batch review (#62) and photos added as they're taken (#63)."""
from app import main, scans
from conftest import template_with_assets, with_assets
from test_app import JPEG, _scan_setup, _setup_with_set, client  # noqa: F401


def _send(client, batch_id, client_id):
    """One camera shot, as the phone sends it: one photo with its own id."""
    return client.post(f"/scans/{batch_id}/photos", files=[("photos", ("photo.jpg", JPEG, "image/jpeg"))],
                       data={"client_id": client_id}, headers={"X-Scan-Upload": "1"})


# --- #63: the camera sends each shot ----------------------------------------------------------------------------

def test_a_shot_is_in_the_batch_with_no_add_step(client, monkeypatch):
    """AC1, AC2: a shot is in the batch as soon as it's sent, waiting to be read; the camera has Done, not Add."""
    owner, batch_id, worker, reader = _scan_setup(client, monkeypatch)
    assert _send(client, batch_id, "shot-1").status_code == 200
    row = main.conn.execute("SELECT status FROM scans WHERE batch_id = ? AND client_id = 'shot-1'", (batch_id,)).fetchone()
    assert row["status"] in ("waiting", "reading", "ready")  # read straight away (the test reader is quick)
    page = with_assets(client.get(f"/scans/{batch_id}").text)
    assert "data-done>Done</button>" in page and "Add to batch" not in page
    assert "Discard" not in page and "data-ask-discard" not in page  # nothing waits on the phone to be discarded
    js = template_with_assets("scan_batch.html")
    keep = js[js.index("function keep(blob)"):js.index("function keep(blob)") + 400]
    assert "send(blob, null, camSide, shot)" in keep  # each shot goes up the moment it's taken


def test_x_on_a_sent_shot_moves_it_to_deleted_scans(client, monkeypatch):
    """AC3, AC5: ✕ on a shot already sent takes it out of the batch, by the phone's id; Put back still works."""
    owner, batch_id, worker, reader = _scan_setup(client, monkeypatch)
    _send(client, batch_id, "shot-1")
    _send(client, batch_id, "shot-2")
    r = client.post(f"/scans/{batch_id}/photos/remove", data={"client_id": "shot-1"})
    assert r.status_code == 204
    status = dict(main.conn.execute("SELECT client_id, status FROM scans WHERE batch_id = ?", (batch_id,)).fetchall())
    assert status["shot-1"] == "skipped" and status["shot-2"] != "skipped"
    scan_id = scans.sent_before(main.conn, batch_id, "shot-1")
    client.post(f"/scans/item/{scan_id}/put-back")
    assert scans.get_scan(main.conn, owner, scan_id)["status"] != "skipped"


def test_x_before_the_shot_arrives_is_asked_again(client, monkeypatch):
    """AC5: a shot still going up isn't in the batch yet (404), so the phone asks again once it has landed;
    one never sent stays off the server."""
    owner, batch_id, worker, reader = _scan_setup(client, monkeypatch)
    assert client.post(f"/scans/{batch_id}/photos/remove", data={"client_id": "not-yet"}).status_code == 404
    js = template_with_assets("scan_batch.html")
    assert 'resp.status === 404 && tries < 3' in js
    assert "if (shot?.removed) {" in js  # taken out while still queued: never sent


def test_remove_is_only_for_your_own_batch(client, monkeypatch):
    owner, batch_id, worker, reader = _scan_setup(client, monkeypatch)
    _send(client, batch_id, "shot-1")
    assert client.post("/scans/99999/photos/remove", data={"client_id": "shot-1"}).status_code == 404
    assert main.conn.execute("SELECT status FROM scans WHERE client_id = 'shot-1'").fetchone()[0] != "skipped"


def test_the_strip_shows_sending_or_sent_never_read(client, monkeypatch):
    """AC4: each shot is marked sending (a spinner) or sent (an upload arrow); nothing about reading."""
    owner, batch_id, worker, reader = _scan_setup(client, monkeypatch)
    page = with_assets(client.get(f"/scans/{batch_id}").text)
    assert 'sentIcon' in page and "in this batch<span data-sending>" in page
    assert "removes it from the batch" in page
    js = template_with_assets("scan_batch.html")
    draw = js[js.index("function drawShots()"):js.index("function drop(i)")]
    assert '"sent"' in draw and "spin" in draw and "ready" not in draw and "check" not in draw


# --- #62: the batch screen -------------------------------------------------------------------------------------

import json  # noqa: E402

from app.routes import scans as scan_routes  # noqa: E402


def _batch(client):
    """A plain batch (no camera); gives back (owner, batch)."""
    owner = _setup_with_set(client)
    batch_id = int(client.post("/scans", follow_redirects=False).headers["location"].split("?")[0].rsplit("/", 1)[1])
    return owner, scans.get_batch(main.conn, owner, batch_id)


def _row(batch, status="ready", card=None, sure=True, checked=0, variant=None, side=None, quantity=1, by_hand=False):
    """A photo in the batch, as the reader left it. Gives back its id."""
    guesses = []
    if card:
        number = card.rsplit("-", 1)[1]
        guesses = [{"id": card, "number": number, "name": {"1": "Bulbasaur", "2": "Ivysaur"}.get(number, "Venusaur"),
                    "image": None, "set_id": "t1", "set_name": "Test Set", "score": 5, "name_score": 1, "sure": sure,
                    "lang": "en", **({"by_hand": True} if by_hand else {})}]
    scan_id = main.conn.execute(
        "INSERT INTO scans (batch_id, collection_id, created_by, status, guesses_json, language, checked, variant, side, "
        "quantity) VALUES (?, ?, ?, ?, ?, 'en', ?, ?, ?, ?)",
        (batch["id"], batch["collection_id"], batch["collection_id"], status, json.dumps(guesses) if guesses else None,
         checked, variant, side, quantity)).lastrowid
    main.conn.commit()
    return scan_id


def _prices(monkeypatch, by_card):
    """Tiles priced from by_card (card id -> price, None for no price), without looking anything up."""
    def tile(scan, batch):
        if not scans.matched(scan):
            return None
        price = by_card.get(scan["guesses"][0]["id"])
        return {"known": True, "price": price, "variant": scan["variant"] or "normal", "label": "Normal",
                "condition": "NM", "quantity": scan["quantity"] or 1}
    monkeypatch.setattr(scan_routes, "_tile", tile)
    monkeypatch.setitem(scan_routes.templates.env.globals, "scan_tile", tile)


def _group_ids(page: str, key: str) -> list[int]:
    import re
    part = page[page.index(f'id="grid-{key}"'):]
    part = part[:part.index("</details>")]
    return [int(i) for i in re.findall(r'<div id="scan-(\d+)" class="bt', part)]


def test_groups_in_order_with_unsure_first(client, monkeypatch):
    """AC2, AC7: Needs attention, Needs review (unsure first, worded), Being read, Reviewed (folded)."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    sure = _row(batch, card="t1-1")
    possible = _row(batch, card="t1-2", sure=False)
    nomatch = _row(batch, status="nomatch")
    failed = _row(batch, status="failed")
    reading = _row(batch, status="waiting")
    saved = _row(batch, card="t1-TG01", checked=1)
    page = client.get(f"/scans/{batch['id']}").text
    order = [page.index(f'id="group-{k}"') for k in ("attention", "dups", "review", "reading", "reviewed")]
    assert order == sorted(order)
    assert _group_ids(page, "attention") == [nomatch, failed] and "Couldn't read it" in page
    assert _group_ids(page, "review") == [possible, sure]
    assert 'class="tag maybe bt-word">Possible</span>' in page
    assert _group_ids(page, "reading") == [reading] and _group_ids(page, "reviewed") == [saved]
    assert 'id="group-reviewed">' in page and 'id="group-review" open' in page  # Reviewed starts folded
    assert 'id="group-dups" open hidden' in page  # an empty group hides


def test_saving_a_match_moves_it_to_reviewed(client, monkeypatch):
    """AC7: Save in the card view moves the photo to Reviewed straight away (its tile says so)."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    scan_id = _row(batch, card="t1-1")
    assert scans.base_group(scans.get_scan(main.conn, owner, scan_id)) == "review"
    client.post(f"/scans/item/{scan_id}/save", data={"variant": "normal", "condition": "NM", "quantity": 1},
                headers={"HX-Request": "true"})
    changes = client.get(f"/scans/{batch['id']}/changes?since=0").json()
    [row] = [r for r in changes["rows"] if r["id"] == scan_id]
    assert 'data-section="reviewed"' in row["html"]


def test_each_group_shows_its_count(client, monkeypatch):
    """AC8: every group's count on the page; the page counts again from its tiles as they change."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    for _ in range(3):
        _row(batch, status="nomatch")
    page = client.get(f"/scans/{batch['id']}").text
    assert 'Needs attention</span> <span class="n" data-n>3</span>' in page
    js = template_with_assets("scan_batch.html")
    assert 'box.querySelector("[data-n]").textContent = n' in js and "box.hidden = !n" in js


def test_no_count_line_set_for_all_or_banners(client, monkeypatch):
    """AC5: the count line and Set for all are gone; 2 Dec: no banners at the top of the batch screen."""
    owner, batch = _batch(client)
    page = client.get(f"/scans/{batch['id']}?added=1").text
    assert 'class="bt-sum"' not in page and "Set for all" not in page and "all-sheet" not in page
    assert "Added to your cards" not in page and "ok-banner" not in page
    assert client.post(f"/scans/{batch['id']}/set-all", data={"condition": "MP"}).status_code in (404, 405)
    assert not hasattr(scans, "set_all")


def test_batch_value_counts_matched_and_added_cards(client, monkeypatch):
    """AC6: the Batch value adds every matched card's price times quantity, added ones too, and counts no price."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.5, "t1-2": 10.0, "t1-TG01": None})
    _row(batch, card="t1-1", quantity=2)
    _row(batch, card="t1-TG01")
    _row(batch, status="nomatch")
    added = _row(batch, card="t1-2")
    main.conn.execute("UPDATE scans SET status = 'added', card_id = 't1-2', guesses_json = NULL WHERE id = ?", (added,))
    main.conn.commit()
    value = scan_routes._batch_value(batch)
    assert value == {"total": 13.0, "cards": 3, "no_price": 1}
    page = client.get(f"/scans/{batch['id']}").text
    assert "Batch value" in page and "$13.00" in page and "Cards matched: 3" in page and "No pricing: 1" in page
    # The changes feed sends it again when something changed, so it keeps up as scans are matched or removed.
    changes = client.get(f"/scans/{batch['id']}/changes?since=0").json()
    assert "$13.00" in changes["value_html"] and changes["no_price"] == 1


def test_the_add_sheet_warns_about_cards_with_no_price(client, monkeypatch):
    """2 Dec: Add asks first when cards still have no price, even if every card is checked."""
    js = template_with_assets("scan_batch.html")
    assert "if (!state.unchecked.length && !state.no_price) return;" in js
    assert 'no price yet. ' in js


# --- Possible duplicates ---------------------------------------------------------------------------------------

def test_the_same_card_and_printing_twice_is_a_possible_duplicate(client, monkeypatch):
    """AC9: two unsaved photos of the same card and printing; another printing or a saved photo isn't counted."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    a = _row(batch, card="t1-1")
    b = _row(batch, card="t1-1")
    holo = _row(batch, card="t1-1", variant="holo")
    saved = _row(batch, card="t1-2", checked=1)
    other = _row(batch, card="t1-2")
    assert scans.duplicates(main.conn, batch) == {a, b}
    page = client.get(f"/scans/{batch['id']}").text
    assert _group_ids(page, "dups") == [a, b] and set(_group_ids(page, "review")) == {holo, other}
    assert _group_ids(page, "reviewed") == [saved]
    assert client.get(f"/scans/{batch['id']}/changes?since=0").json()["dups"] == [a, b]


def test_saving_or_removing_one_duplicate_moves_the_other_on(client, monkeypatch):
    """Saving one moves it to Reviewed and the other to Needs review: the feed's list changes, and the page moves
    every matched tile by it (a tile's group depends on the other tile, whose own row didn't change)."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    a = _row(batch, card="t1-1")
    b = _row(batch, card="t1-1")
    client.post(f"/scans/item/{a}/save", data={"variant": "normal", "condition": "NM", "quantity": 1},
                headers={"HX-Request": "true"})
    # Saved with a printing: the other (no printing picked yet) isn't the same printing any more either way.
    assert scans.duplicates(main.conn, batch) == set()
    c = _row(batch, card="t1-2")
    d = _row(batch, card="t1-2")
    client.post(f"/scans/item/{c}/skip")
    assert scans.duplicates(main.conn, batch) == set() and scans.base_group(scans.get_scan(main.conn, owner, d)) == "review"
    js = template_with_assets("scan_batch.html")
    assert 'for (const g of ["review", "dups"]) [...homes[g].children].forEach(place);' in js


# --- Save & next ----------------------------------------------------------------------------------------------

def test_save_and_next_follows_the_groups(client, monkeypatch):
    """Save & next opens Needs attention first, then Possible duplicates, then Needs review; saved and reading skipped."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    review = _row(batch, card="t1-2")
    dup1, dup2 = _row(batch, card="t1-1"), _row(batch, card="t1-1")
    _row(batch, status="waiting")
    attention = _row(batch, status="nomatch")
    scan = scans.get_scan(main.conn, owner, review)
    assert [i for i, _ in scans.ordered(main.conn, batch)][:4] == [attention, dup1, dup2, review]
    assert scans.next_open(main.conn, scan, batch) == attention
    assert scans.next_open(main.conn, scans.get_scan(main.conn, owner, attention), batch) == dup1
    assert scans.position(main.conn, scans.get_scan(main.conn, owner, attention), batch) == (1, 5)


def test_save_and_next_stays_on_the_trade_side(client, monkeypatch):
    """AC13: on a trade, Save & next and "5 of 15" keep to the side of the card you're on."""
    owner = _setup_with_set(client)
    r = client.post("/scans/trade", data={"trading_with": "Brock"}, follow_redirects=False)
    batch = scans.get_batch(main.conn, owner, int(r.headers["location"].split("?")[0].rsplit("/", 1)[1]))
    _prices(monkeypatch, {})
    mine1 = _row(batch, card="t1-1", side="mine")
    theirs1 = _row(batch, card="t1-2", side="theirs")
    mine2 = _row(batch, card="t1-TG01", side="mine")
    theirs2 = _row(batch, status="nomatch", side="theirs")
    scan = scans.get_scan(main.conn, owner, mine1)
    assert scans.next_open(main.conn, scan, batch) == mine2
    assert scans.position(main.conn, scans.get_scan(main.conn, owner, mine2), batch) == (2, 2)
    assert scans.next_open(main.conn, scans.get_scan(main.conn, owner, theirs1), batch) == theirs2
    view = client.get(f"/scans/item/{mine1}/details?open=1", headers={"HX-Request": "true"}).text
    assert "1 of 2" in view


# --- the card view ----------------------------------------------------------------------------------------------

from app import scanner  # noqa: E402

_SETS = [{"id": "base1", "name": "Base Set", "cardCount": {"official": 102}},
         {"id": "base4", "name": "Base Set 2", "cardCount": {"official": 130}},
         {"id": "me03", "name": "Perfect Order", "cardCount": {"official": 88}}]
_CARDS = {
    "me03": [{"id": "me03-037", "number": "037", "name": "Nosepass", "image": None},
             {"id": "me03-099", "number": "099", "name": "Nosepass", "image": None},
             {"id": "me03-001", "number": "001", "name": "Bulbasaur", "image": None}],
    "base1": [{"id": "base1-37", "number": "37", "name": "Nosepass", "image": None},
              {"id": "base1-38", "number": "38", "name": "Pikachu", "image": None}],
    "base4": [],
}


class _Lookup:
    def sets(self, lang="en"): return _SETS
    def codes(self, lang="en"): return {"POR": ["me03"], "BS": ["base1"]}
    def cards_of(self, set_id, lang="en"): return _CARDS.get(set_id, [])
    def search_name(self, name, lang="en"):
        return [dict(c, set_id=s) for s, cs in _CARDS.items() for c in cs if name.lower() in c["name"].lower()]
    def search_number(self, number, lang="en"):
        return [dict(c, set_id=s) for s, cs in _CARDS.items() for c in cs if scanner.same_number(c["number"], number)]


def test_one_results_list_ranks_every_combination():
    """AC10: one list; cards matching name, number and set first, then two boxes, then one."""
    found = scans.ranked_cards(_Lookup(), "en", "Nosepass", "037/088", "por")
    assert [(c["id"], c["boxes"]) for c in found] == [
        ("me03-037", 3), ("me03-099", 2), ("base1-37", 2)]  # set+name, then name+number; a set alone isn't listed
    found = scans.ranked_cards(_Lookup(), "en", "Pikachu", "37")  # nothing matches both: each one-box match, newest set first
    assert [(c["id"], c["boxes"]) for c in found] == [("me03-037", 1), ("base1-37", 1), ("base1-38", 1)]
    assert [c["id"] for c in scans.ranked_cards(_Lookup(), "en", code="por")] == ["me03-037", "me03-099", "me03-001"]
    assert scans.ranked_cards(_Lookup(), "en") == []


def test_the_set_box_suggests_sets_by_name_or_code():
    """AC11: "base" lists Base Set and Base Set 2, each with what goes in the box; a code works too."""
    found = scans.set_suggestions(_Lookup(), "en", "base")
    assert [(s["name"], s["code"]) for s in found] == [("Base Set", "BS"), ("Base Set 2", "base4")]
    assert [s["name"] for s in scans.set_suggestions(_Lookup(), "en", "por")] == ["Perfect Order"]
    assert scans.set_suggestions(_Lookup(), "en", "b") == []  # one letter is too little to go on


def test_the_set_suggestions_page(client, monkeypatch):
    owner, batch = _batch(client)
    scan_id = _row(batch, status="nomatch")
    monkeypatch.setattr(scan_routes, "_scan_lookup", lambda: _Lookup())
    page = client.get(f"/scans/item/{scan_id}/sets", params={"code": "base"}).text
    assert 'data-set-code="BS"' in page and "Base Set 2" in page
    details = client.get(f"/scans/item/{scan_id}/details", headers={"HX-Request": "true"}).text
    assert f'hx-get="/scans/item/{scan_id}/sets"' in details and 'id="sd-sets"' in details
    assert 'class="sd-tabs"' not in details and "Name + Number" not in details


def test_card_view_other_matches_and_search_under_the_links(client, monkeypatch):
    """AC1, AC3: prices and links stay at the top; under them the other likely matches and a Search tile;
    Change match is gone; the search starts hidden behind the tile."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    scan_id = _row(batch, card="t1-1")
    guesses = json.loads(main.conn.execute("SELECT guesses_json FROM scans WHERE id = ?", (scan_id,)).fetchone()[0])
    guesses.append(dict(guesses[0], id="t1-2", number="2", name="Ivysaur", sure=False))
    main.conn.execute("UPDATE scans SET guesses_json = ? WHERE id = ?", (json.dumps(guesses), scan_id))
    main.conn.commit()
    view = client.get(f"/scans/item/{scan_id}/details?open=1", headers={"HX-Request": "true"}).text
    links, others, search, choices = (view.index('class="sd-links"'), view.index("Other likely matches"),
                                      view.index('sd-card sd-search'), view.index('id="cv-save"'))
    assert links < others < search < choices
    row = view[others:search]
    assert "Use Ivysaur #2" in row and "Use Bulbasaur #1" not in row  # the match itself isn't among the others
    assert "Change match" not in view and "data-cv-search hidden" in view


def test_not_there_is_three_buttons_and_they_go_back_to_the_batch(client, monkeypatch):
    """AC12: Enhanced Search, Read again and Add by hand are buttons; Enhanced Search and Read again close the
    card view (the tile shows in Being read)."""
    owner, batch = _batch(client)
    scan_id = _row(batch, status="nomatch")
    monkeypatch.setattr(scan_routes, "_pictures_ready", lambda: True)
    main.conn.execute("UPDATE scans SET photo = 'x.jpg' WHERE id = ?", (scan_id,))
    main.conn.commit()
    view = client.get(f"/scans/item/{scan_id}/details?open=1", headers={"HX-Request": "true"}).text
    nots = view[view.index('class="sd-not"'):]
    nots = nots[:nots.index("</div>")]
    assert "Enhanced Search</button>" in nots and "Read again</button>" in nots and "Add by hand</a>" in nots
    assert f'hx-target="#scan-{scan_id}"' in nots and "linkish" not in nots
    monkeypatch.setattr(scan_routes.web.picture_worker, "start", lambda *a, **k: None)
    r = client.post(f"/scans/item/{scan_id}/picture", data={"back": "batch"}, headers={"HX-Request": "true"})
    assert r.headers["HX-Trigger"] == "scan-picked" and 'data-section="reading"' in r.text
    assert "open=" not in r.headers.get("location", "")
    main.conn.execute("UPDATE scans SET status = 'nomatch' WHERE id = ?", (scan_id,))
    main.conn.commit()
    monkeypatch.setattr(scan_routes.web.scan_worker, "start", lambda *a, **k: None)
    r = client.post(f"/scans/item/{scan_id}/retry", data={"back": "batch"}, headers={"HX-Request": "true"})
    assert r.headers["HX-Trigger"] == "scan-picked" and 'data-section="reading"' in r.text
    # Without JavaScript, Enhanced Search goes back to the batch, not into the card view again.
    main.conn.execute("UPDATE scans SET status = 'nomatch' WHERE id = ?", (scan_id,))
    main.conn.commit()
    r = client.post(f"/scans/item/{scan_id}/picture", data={"back": "batch"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}#scan-{scan_id}"


# --- prices before Add ------------------------------------------------------------------------------------------

def test_tiles_redraw_when_the_background_prices_come_in(client, monkeypatch):
    """AC14: a batch's matches are priced before Add; when that job ends, their tiles (and so the Batch value and a
    trade's totals) are drawn again on the next look, not only after a reload."""
    from app import sync, web
    owner, batch = _batch(client)
    scan_id = _row(batch, card="t1-2")
    monkeypatch.setattr(web.background, "start", lambda key, label, fn, **kw: fn(main.conn, None) or True)
    monkeypatch.setattr(sync, "refresh_sets", lambda conn, api_for, set_ids, **kw: (0, []))
    scan_routes._asked_prices.clear()
    rev = scans.batch_rev(main.conn, batch["id"])
    data = client.get(f"/scans/{batch['id']}/changes?since={rev}").json()  # the job runs here
    after = main.conn.execute("SELECT rev FROM scans WHERE id = ?", (scan_id,)).fetchone()[0]
    assert after > rev
    data = client.get(f"/scans/{batch['id']}/changes?since={data['rev']}").json()
    assert data["rev"] >= after
    changed = client.get(f"/scans/{batch['id']}/changes?since={rev}").json()
    assert scan_id in [r["id"] for r in changed["rows"]] and changed["value_html"]


def test_a_chinese_match_is_kept_and_priced_before_add(client, monkeypatch):
    """AC14: a mainland Chinese match whose set is stored here is kept and its set priced (CardTrader is asked
    about kept cards only), before Add."""
    from app import prices, sync, web
    owner, batch = _batch(client)
    main.conn.execute("INSERT INTO sets (set_id, language, name, printed_total, total) "
                      "VALUES ('zh-cn:CBB4C', 'zh-cn', '宝石包 第四弹', 10, 10)")
    main.conn.execute("INSERT INTO cards (id, set_id, number, sort_number, is_main_set, name) "
                      "VALUES ('zh-cn:CBB4C-005', 'zh-cn:CBB4C', '005', 5, 1, '皮卡丘')")
    guess = [{"id": "CBB4C-005", "number": "005", "name": "皮卡丘", "image": None, "set_id": "CBB4C",
              "set_name": "宝石包 第四弹", "score": 5, "name_score": 1, "sure": True, "lang": "zh-cn"}]
    scan_id = main.conn.execute(
        "INSERT INTO scans (batch_id, collection_id, created_by, status, guesses_json, language) "
        "VALUES (?, ?, ?, 'ready', ?, 'zh-cn')", (batch["id"], owner, owner, json.dumps(guess))).lastrowid
    main.conn.commit()
    refreshed = []
    monkeypatch.setattr(web.background, "start", lambda key, label, fn, **kw: fn(main.conn, None) or True)
    monkeypatch.setattr(sync, "refresh_sets", lambda conn, api_for, set_ids, **kw: refreshed.append(set(set_ids)) or (0, []))
    scan_routes._asked_prices.clear()
    rev = main.conn.execute("SELECT rev FROM scans WHERE id = ?", (scan_id,)).fetchone()[0]
    client.get(f"/scans/{batch['id']}/changes?since=0")
    assert refreshed == [{"zh-cn:CBB4C"}]
    assert "zh-cn:CBB4C-005" in {r[0] for r in main.conn.execute(prices.KEPT_SQL)}
    assert main.conn.execute("SELECT rev FROM scans WHERE id = ?", (scan_id,)).fetchone()[0] > rev
