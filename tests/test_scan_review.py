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


def _trade(client, name="Brock"):
    """A trade with name; gives back (owner, batch)."""
    owner = _setup_with_set(client)
    r = client.post("/scans/trade", data={"trading_with": name}, follow_redirects=False)
    return owner, scans.get_batch(main.conn, owner, int(r.headers["location"].split("?")[0].rsplit("/", 1)[1]))


def _added(scan_id, card="t1-2", quantity=1):
    main.conn.execute("UPDATE scans SET status = 'added', card_id = ?, guesses_json = NULL, quantity = ? WHERE id = ?",
                      (card, quantity, scan_id))
    main.conn.commit()


def _pile(page: str, cls: str) -> str:
    """One pile's row on the batch screen ('' when the pile is hidden)."""
    at = page.find(f'class="pile {cls}"')
    return page[at:page.index("</a>", at)] if at >= 0 else ""


# --- AC1: the Scan tab -----------------------------------------------------------------------------------------

def test_scan_tab_has_start_scan_and_trade_then_to_review_and_completed(client, monkeypatch):
    """AC1: Start Scan and Start Trade; a batch with something left to review is under To review with "N to review";
    one whose photos are all added or removed is Completed; a trade line shows both people's totals."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 2.0, "t1-2": 3.0})
    scans.set_batch_name(main.conn, batch["id"], "Binder 2 pages")
    _row(batch, status="nomatch")
    _row(batch, card="t1-1", sure=False)
    done = scans.get_batch(main.conn, owner, scans.create_batch(main.conn, owner, owner, None, "auto"))
    _added(_row(done, card="t1-2"))
    _row(done, status="skipped")
    r = client.post("/scans/trade", data={"trading_with": "Brock"}, follow_redirects=False)
    trade = scans.get_batch(main.conn, owner, int(r.headers["location"].split("?")[0].rsplit("/", 1)[1]))
    _row(trade, card="t1-1", side="mine", checked=1)
    _row(trade, card="t1-2", side="theirs", checked=1)
    page = client.get("/scans").text
    assert "Start Scan" in page and "Start Trade" in page and "New batch" not in page
    review, completed = page.index(">To review<"), page.index(">Completed<")
    assert review < page.index("Binder 2 pages") < completed
    assert "2 to review" in page
    assert page.index(f'href="/scans/{done["id"]}"') > completed
    assert "Brock" in page and "$2.00" in page and "$3.00" in page
    # Amended 4 Dec: each batch has a trash button that asks first (a dialog), and no status circle.
    row = page[page.index(f'id="batch-{batch["id"]}"'):page.index("</dialog>", page.index(f'id="batch-{batch["id"]}"'))]
    assert f'data-show="del-{batch["id"]}"' in row and f'action="/scans/{batch["id"]}/delete"' in row
    assert "Delete this batch?" in row and "Cards you already added stay" in row
    assert 'class="st ' not in page
    view = client.get(f"/scans/{batch['id']}").text  # the batch: a trash beside the pencil, no ⋯ menu
    note = view[view.index('class="bt-note"'):view.index("</form>", view.index('class="bt-note"'))]
    assert 'data-edit-note' in note and 'data-show="delete-dialog"' in note and "bt-menu" not in view
    assert 'id="delete-dialog"' in view and f'action="/scans/{batch["id"]}/delete"' in view


def test_untouched_batches_go_under_inactive_until_changed(client, monkeypatch):
    """Amended 4 Dec: a batch with photos left that nothing changed in for 24 hours is under Inactive batches;
    any change (here the note, then a photo answered) brings it back to To review. Completed ones stay Completed."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 2.0})
    scans.set_batch_name(main.conn, batch["id"], "Old binder")
    scan_id = _row(batch, card="t1-1", sure=False)
    old = "2026-01-01T00:00:00Z"
    main.conn.execute("UPDATE scan_batches SET touched_at = ? WHERE id = ?", (old, batch["id"]))
    main.conn.commit()
    page = client.get("/scans").text
    assert page.index(">Inactive batches<") < page.index("Old binder")
    assert ">To review<" not in page
    scans.set_batch_name(main.conn, batch["id"], "Old binder, page 2")
    page = client.get("/scans").text
    assert ">Inactive batches<" not in page and page.index(">To review<") < page.index("Old binder, page 2")
    main.conn.execute("UPDATE scan_batches SET touched_at = ? WHERE id = ?", (old, batch["id"]))
    main.conn.commit()
    assert ">Inactive batches<" in client.get("/scans").text
    main.conn.execute("UPDATE scans SET checked = 1 WHERE id = ?", (scan_id,))
    main.conn.commit()
    assert ">Inactive batches<" not in client.get("/scans").text


# --- AC2, AC3: the batch screen and its piles ------------------------------------------------------------------

def test_batch_screen_note_title_and_figures(client, monkeypatch):
    """AC2: the note is the title, editable in place; one panel with Batch value, Matched and No price, then
    From · Binder. Batch value counts every matched card, added ones too, price times quantity."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.5, "t1-2": 10.0, "t1-TG01": None})
    _row(batch, card="t1-1", quantity=2)
    _row(batch, card="t1-TG01")
    _row(batch, status="nomatch")
    _added(_row(batch, card="t1-2"))
    assert scan_routes._batch_value(batch) == {"total": 13.0, "cards": 3, "no_price": 1}
    client.post(f"/scans/{batch['id']}/name", data={"name": "Holo pages"})
    page = client.get(f"/scans/{batch['id']}").text
    assert 'class="bt-note"' in page and 'value="Holo pages"' in page
    figs = page[page.index('class="panel bt-figs"'):]
    figs = figs[:figs.index("</button>")]
    assert figs.index("Batch value") < figs.index("Matched") < figs.index("No price") < figs.index("From")
    assert "$13.00" in figs and "<b>3</b>" in figs and "<b>1</b>" in figs


def test_piles_sort_each_photo_and_empty_ones_hide(client, monkeypatch):
    """AC3: no match or an unsure match is To review; a sure match is Matched; then Added, Reading (with a bar) and
    Removed with Put back. Piles with nothing in them aren't shown."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    nomatch = _row(batch, status="nomatch")
    unsure = _row(batch, card="t1-2", sure=False)
    sure = _row(batch, card="t1-1")
    checked_unsure = _row(batch, card="t1-2", sure=False, checked=1)
    reading = _row(batch, status="waiting")
    removed = _row(batch, status="skipped")
    get = lambda i: scans.get_scan(main.conn, owner, i)  # noqa: E731
    assert [scans.pile_of(get(i)) for i in (nomatch, unsure, sure, checked_unsure, reading, removed)] == \
        ["review", "review", "matched", "matched", "reading", "removed"]
    page = client.get(f"/scans/{batch['id']}").text
    assert "To review" in _pile(page, "p-review") and "Review" in _pile(page, "p-review")
    assert "$3.00" in _pile(page, "p-matched")
    assert _pile(page, "p-added") == "" and _pile(page, "p-dups") == ""  # nothing added, still reading
    assert "1 of 5 read" not in page and 'class="panel bt-reading"' in page and "5 of 6 read" not in page
    assert "Removed" in page and "Put back" in page
    main.conn.execute("UPDATE scans SET photo = 'x.jpg', prev_status = 'nomatch' WHERE id = ?", (removed,))
    main.conn.commit()
    lst = client.get(f"/scans/{batch['id']}/pile/removed").text
    assert f"/scans/item/{removed}/put-back" in lst
    client.post(f"/scans/item/{removed}/put-back")
    main.conn.execute("UPDATE scans SET status = 'nomatch' WHERE id = ?", (reading,))
    main.conn.commit()
    page = client.get(f"/scans/{batch['id']}").text
    assert 'class="panel bt-reading"' not in page and 'class="bt-removed"' not in page


def test_matched_and_added_lists(client, monkeypatch):
    """AC3: Matched opens a list of its cards with printing, condition and price, each opening its review page;
    Added lists the cards added, each opening its card page."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.25, "t1-2": 4.0})
    sure = _row(batch, card="t1-1")
    added = _row(batch, card="t1-2")
    _added(added)
    page = client.get(f"/scans/{batch['id']}").text
    assert "$4.00" in _pile(page, "p-added")
    lst = client.get(f"/scans/{batch['id']}/pile/matched").text
    assert f"/scans/item/{sure}/details?open=1&pile=matched" in lst and "$1.25" in lst and "NM" in lst
    lst = client.get(f"/scans/{batch['id']}/pile/added").text
    assert 'href="/cards/t1-2"' in lst


def test_the_live_piles_are_sent_only_when_something_changed(client, monkeypatch):
    """The batch screen asks every few seconds: nothing when no photo changed, else the piles and footer again."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    _row(batch, card="t1-1")
    data = client.get(f"/scans/{batch['id']}/piles?since=0").json()
    assert "Matched" in data["html"] and "Add 1 to My Stash" in data["foot"] and data["to_add"] == 1
    assert client.get(f"/scans/{batch['id']}/piles?since={data['rev']}").status_code == 204
    js = template_with_assets("scan_batch.html")
    assert "/piles`" in js and "?since=${live.dataset.rev}" in js and "setInterval(refresh, 3000)" in js


def test_the_add_sheet_warns_about_cards_with_no_price(client, monkeypatch):
    """2 Dec: Add asks first when cards still have no price, even if every card is checked."""
    js = template_with_assets("scan_batch.html")
    assert "if (!state.unchecked.length && !state.no_price) return;" in js
    assert 'no price yet. ' in js


# --- AC4: Duplicates ------------------------------------------------------------------------------------------

def test_duplicates_wait_until_every_photo_is_read(client, monkeypatch):
    """AC4: no Duplicates while a photo is being read; then the same card and printing twice is a set, a card
    already added from this batch included; another printing isn't."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.0})
    a = _row(batch, card="t1-1", variant="normal")
    reading = _row(batch, status="reading")
    _row(batch, card="t1-1", variant="holo")
    added = _row(batch, card="t1-1", variant="normal")
    _added(added, card="t1-1")
    assert scans.duplicate_sets(main.conn, batch) == []
    assert _pile(client.get(f"/scans/{batch['id']}").text, "p-dups") == ""
    main.conn.execute("UPDATE scans SET status = 'nomatch' WHERE id = ?", (reading,))
    main.conn.commit()
    [members] = scans.duplicate_sets(main.conn, batch)
    assert {s["id"] for s in members} == {a, added}
    assert "Compare" in _pile(client.get(f"/scans/{batch['id']}").text, "p-dups")


def test_compare_drops_a_repeat_snap_then_keeps_n(client, monkeypatch):
    """AC4: three photos of one card; ✕ drops one (and the arrow puts it back); Keep 2 makes it 2 copies."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.5})
    a, b, c = (_row(batch, card="t1-1") for _ in range(3))
    page = client.get(f"/scans/{batch['id']}/duplicates").text
    assert "Same card, 3 photos" in page and "Keep 3" in page and "$4.50" in page and "Not this card" in page
    here = f"/scans/{batch['id']}/duplicates?n=0"
    r = client.post(f"/scans/item/{c}/skip", data={"back": here}, follow_redirects=False)
    assert r.headers["location"] == here
    page = client.get(here).text
    assert "dropped" in page and f"/scans/item/{c}/put-back" in page and "Keep 2" in page
    client.post(f"/scans/{batch['id']}/duplicates/keep", data={"ids": f"{a},{b}", "keep": 2})
    rows = {i: scans.get_scan(main.conn, owner, i) for i in (a, b, c)}
    assert rows[a]["quantity"] == 2 and rows[a]["checked"] and rows[b]["status"] == "skipped" and rows[c]["status"] == "skipped"
    assert scans.duplicate_sets(main.conn, batch) == []
    assert client.get(f"/scans/{batch['id']}/duplicates", follow_redirects=False).status_code == 303


def test_keep_counts_copies_already_added(client, monkeypatch):
    """AC4: one copy already added and one new photo; Keep 2 leaves the new photo as one more copy."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    added = _row(batch, card="t1-1")
    _added(added, card="t1-1")
    new = _row(batch, card="t1-1")
    page = client.get(f"/scans/{batch['id']}/duplicates").text
    assert "Added" in page and "Keep 2" in page
    client.post(f"/scans/{batch['id']}/duplicates/keep", data={"ids": f"{added},{new}", "keep": 2})
    assert scans.get_scan(main.conn, owner, new)["quantity"] == 1


def test_not_this_card_sends_the_photo_to_review(client, monkeypatch):
    """AC4: Not this card on a photo in a set: it goes to To review and leaves the set."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    a, b = _row(batch, card="t1-1"), _row(batch, card="t1-1")
    client.post(f"/scans/{batch['id']}/duplicates/doubt", data={"scan": b})
    assert scans.pile_of(scans.get_scan(main.conn, owner, b)) == "review"
    assert scans.pile_of(scans.get_scan(main.conn, owner, a)) == "matched"
    assert scans.duplicate_sets(main.conn, batch) == []
    assert client.post("/scans/999999/duplicates/doubt", data={"scan": a}).status_code == 404


# --- AC5: Add ---------------------------------------------------------------------------------------------------

def test_completed_once_every_photo_is_added_or_removed(client, monkeypatch):
    """AC5: a batch is Completed when every photo is added or removed; a photo with no match keeps it To review."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    _added(_row(batch, card="t1-2"))
    nomatch = _row(batch, status="nomatch")
    assert ">Completed<" not in client.get("/scans").text
    client.post(f"/scans/item/{nomatch}/skip")
    page = client.get("/scans").text
    assert page.index(">Completed<") < page.index(f'href="/scans/{batch["id"]}"')


# --- AC6: the review page -------------------------------------------------------------------------------------

def _two_guesses(batch, sure=False):
    scan_id = _row(batch, card="t1-1", sure=sure)
    guesses = json.loads(main.conn.execute("SELECT guesses_json FROM scans WHERE id = ?", (scan_id,)).fetchone()[0])
    for n, (cid, name) in enumerate((("t1-2", "Ivysaur"), ("t1-TG01", "Venusaur"), ("t1-3", "Venusaur"),
                                     ("t1-4", "Venusaur"), ("t1-5", "Venusaur"))):
        guesses.append(dict(guesses[0], id=cid, number=cid.split("-")[1], name=name, sure=False))
    main.conn.execute("UPDATE scans SET guesses_json = ? WHERE id = ?", (json.dumps(guesses), scan_id))
    main.conn.commit()
    return scan_id


def test_review_page_order_and_footer(client, monkeypatch):
    """AC6 (amended 4 Dec): photo and match, the card and its price, prices and links, at most 4 other matches plus
    Search, Not there?, then printing, condition as text, quantity, paid, Remove photo (a button). ✕ at the top;
    the footer is Back, then Skip / Use match from To review, or Save and Save & next from Matched (#184)."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    scan_id = _two_guesses(batch)
    page = client.get(f"/scans/{batch['id']}/review?pile=review")
    assert page.url.path == f"/scans/item/{scan_id}/details"
    view = page.text
    steps = [view.index(k) for k in ('class="rv-mat"', 'class="rv-who"', 'class="rv-prices"', "Not this card? Other matches",
                                     'class="sd-not rv-not"', ">Printing<", 'name="condition" value="NM"', 'name="quantity"',
                                     'name="paid"', 'class="rv-remove"')]
    assert steps == sorted(steps)
    page_not = view[view.index('class="sd-not rv-not"'):view.index(">Printing<")]
    assert "Read again" in page_not and "Add by hand" in page_not and 'class="rv-danger"' in view
    top = view[view.index('class="rv-top"'):view.index('class="rv-prog"')]
    assert 'form="rv-close"' in top and 'form="rv-back"' not in top
    foot = view[view.index('class="rv-foot"'):]
    assert foot.index('form="rv-back"') < foot.index(">Skip</button>") < foot.index(">Use match</button>")
    assert "Review" in view and "To review &middot; 1 of 1" in view
    assert all(f'>{c}</label>' in view for c in ("NM", "LP", "MP", "HP", "DMG"))
    others = view[view.index('class="rv-others"'):view.index('class="rv-remove"')]
    assert others.count('class="rv-other"') == 4 and "data-open-find" in others  # 5 others: 4 shown, then Search
    assert ">Skip</button>" in view and 'class="rv-go">Use match</button>' in view and 'class="rv-go">Save' not in view
    client.post(f"/scans/item/{scan_id}/save", data={"variant": "normal", "condition": "NM", "quantity": 1})
    view = client.get(f"/scans/item/{scan_id}/details?open=1&pile=matched").text
    foot = view[view.index('class="rv-foot"'):]
    assert foot.index("Back</button>") < foot.index(">Save</button>") < foot.index('class="rv-go">Save &amp; next</button>')
    assert ">Skip</button>" not in view


def test_use_match_answers_moves_on_and_undo_puts_it_back(client, monkeypatch):
    """AC6: tapping another match doesn't answer; Use match answers it, opens the next photo with Undo; Undo puts
    the photo back as it was; Skip leaves it in To review; back returns to the previous photo."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    first = _two_guesses(batch)
    second = _row(batch, status="nomatch")
    client.get(f"/scans/item/{first}/details?open=1&pile=review")
    client.post(f"/scans/item/{first}/match", data={"src": "guess", "pick": 1, "pile": "review"})
    scan = scans.get_scan(main.conn, owner, first)
    assert scan["guesses"][0]["id"] == "t1-2" and not scan["checked"]
    r = client.post(f"/scans/item/{first}/save", data={"variant": "normal", "condition": "LP", "quantity": 1,
                                                       "next": "1", "pile": "review"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/item/{second}/details?open=1&pile=review&undo={first}&via=step"
    assert scans.get_scan(main.conn, owner, first)["checked"]
    view = client.get(r.headers["location"]).text
    assert "Ivysaur #2 matched" in view and f'/scans/item/{first}/undo' in view
    r = client.post(f"/scans/item/{first}/undo", follow_redirects=False)
    scan = scans.get_scan(main.conn, owner, first)
    assert not scan["checked"] and scan["guesses"][0]["id"] == "t1-1" and scans.pile_of(scan) == "review"
    # Skip: unchanged, on to the next; back from there returns to the first.
    client.get(f"/scans/item/{first}/details?open=1&pile=review")
    r = client.post(f"/scans/item/{first}/pass", data={"pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{second}/details")
    assert scans.pile_of(scans.get_scan(main.conn, owner, first)) == "review"
    r = client.post(f"/scans/item/{second}/cancel", data={"to": "prev", "pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{first}/details")
    r = client.post(f"/scans/item/{second}/cancel", data={"pile": "review"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}"


def test_back_retraces_the_photos_you_answered(client, monkeypatch):
    """Back goes to the photo you were on before, even once Use match has moved it out of To review; from the
    first photo, back and ✕ go to where review was opened: the batch, or the Matched list."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    first, second, third = _two_guesses(batch), _row(batch, status="nomatch"), _row(batch, status="nomatch")
    r = client.get(f"/scans/{batch['id']}/review?pile=review", follow_redirects=False)
    client.get(r.headers["location"])
    r = client.post(f"/scans/item/{first}/save", data={"variant": "normal", "condition": "NM", "quantity": 1,
                                                       "next": "1", "pile": "review"}, follow_redirects=False)
    client.get(r.headers["location"])
    r = client.post(f"/scans/item/{second}/pass", data={"pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{third}/details")
    view = client.get(r.headers["location"]).text
    assert 'aria-label="Previous photo"' in view
    r = client.post(f"/scans/item/{third}/cancel", data={"to": "prev", "pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{second}/details")
    client.get(r.headers["location"])
    r = client.post(f"/scans/item/{second}/cancel", data={"to": "prev", "pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{first}/details")  # answered, no longer in To review
    view = client.get(r.headers["location"]).text
    assert 'aria-label="Back to the batch"' in view
    r = client.post(f"/scans/item/{first}/cancel", data={"to": "prev", "pile": "review"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}"
    # Opened from the Matched list: back and ✕ return to that list.
    client.get(f"/scans/item/{first}/details?open=1&pile=matched")
    r = client.post(f"/scans/item/{first}/cancel", data={"pile": "matched"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}/pile/matched"
    r = client.post(f"/scans/item/{first}/cancel", data={"to": "prev", "pile": "matched"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}/pile/matched"


def test_the_session_cookie_stays_small_with_undo_and_back(client, monkeypatch):
    """Undo's snapshot (five Chinese guesses) and a long walk back stay in a session cookie under 4 KB, which
    browsers would otherwise drop."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    g = {"id": "CSV5C-120", "number": "120", "name": "超梦ex", "image": "/chs-img/123/45678", "set_id": "CSV5C",
         "set_name": "利刃猛醒 强化扩充包", "score": 5.2, "name_score": 0.93, "sure": False, "lang": "zh-cn"}
    ids = [_row(batch, status="nomatch") for _ in range(40)]
    main.conn.execute("UPDATE scans SET guesses_json = ?, status = 'ready' WHERE id = ?", (json.dumps([g] * 5), ids[0]))
    main.conn.commit()
    client.get(f"/scans/item/{ids[0]}/details?open=1&pile=review")
    r = client.post(f"/scans/item/{ids[0]}/save", data={"variant": "normal", "condition": "NM", "quantity": 1,
                                                        "next": "1", "pile": "review"}, follow_redirects=False)
    for scan_id in ids[1:]:
        client.get(f"/scans/item/{scan_id}/details?open=1&pile=review&via=step")
    assert "超梦ex" in client.get(r.headers["location"]).text  # the Undo bar: the snapshot is in the session
    assert 3000 < len(client.cookies.get("dexstash_session")) < 3900


def test_the_batch_note_has_an_edit_button_and_no_contact_fill(client, monkeypatch):
    """The note's pencil is a button (Done while typing), and the box isn't called name, so the phone doesn't
    offer a contact; the note saves under either field name."""
    owner, batch = _batch(client)
    page = client.get(f"/scans/{batch['id']}").text
    note = page[page.index('class="bt-note"'):page.index("</form>", page.index('class="bt-note"'))]
    assert 'name="note"' in note and 'name="name"' not in note and "data-edit-note" in note and "data-done-note" in note
    client.post(f"/scans/{batch['id']}/name", data={"note": "Binder 2"})
    assert scans.get_batch(main.conn, owner, batch["id"])["name"] == "Binder 2"


def test_remove_photo_moves_it_to_removed_and_opens_the_next(client, monkeypatch):
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    first, second = _row(batch, status="nomatch"), _row(batch, status="nomatch")
    r = client.post(f"/scans/item/{first}/skip", data={"pile": "review"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{second}/details")
    assert scans.pile_of(scans.get_scan(main.conn, owner, first)) == "removed"


# --- AC7: Find this card ----------------------------------------------------------------------------------------

def test_find_this_card_selects_then_use_confirms(client, monkeypatch):
    """AC7: a sheet with Name, Number and Set and one results list; tapping a card only selects it (Use confirms)."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    scan_id = _row(batch, status="nomatch")
    monkeypatch.setattr(scan_routes, "_scan_lookup", lambda: _Lookup())
    view = client.get(f"/scans/item/{scan_id}/details?open=1&pile=review").text
    sheet = view[view.index('id="find-sheet"'):view.index("</dialog>", view.index('id="find-sheet"'))]
    assert all(f">{k} <input" in sheet for k in ("Name", "Number", "Set")) and 'id="sd-sets"' in sheet
    assert "data-find-use disabled" in sheet
    found = client.get(f"/scans/item/{scan_id}/found", params={"name": "Nosepass", "pile": "review"}).text
    assert found.count("data-find-pick") == 3 and 'type="button" class="ts-card"' in found
    assert '<input type="hidden" name="pile" value="review">' in found
    js = template_with_assets("_scan_details.html")
    assert "picked.requestSubmit()" in js and 'use.textContent = `Use ${button.dataset.name}`' in js


# --- AC8: trades ------------------------------------------------------------------------------------------------

def test_trade_screen_totals_named_sides_and_invite_opens(client, monkeypatch):
    """AC8: a totals bar for both people with who's ahead, named sides with counts, the camera in that person's
    colour; Invite opens the invite sheet (#62's live link)."""
    owner, batch = _trade(client)
    _prices(monkeypatch, {"t1-1": 5.0, "t1-2": 3.0})
    _row(batch, card="t1-1", side="mine")
    _row(batch, card="t1-2", side="theirs")
    page = client.get(f"/scans/{batch['id']}").text
    bar = page[page.index('class="panel tr-bar"'):page.index("</nav>", page.index('class="panel tr-bar"'))]
    assert "misty" in bar and "Brock" in bar and "$5.00" in bar and "$3.00" in bar and "misty +$2.00" in bar
    assert "you give" not in page.lower() and "you get" not in page.lower()
    assert 'href="?side=theirs"' in bar
    invite = page[page.index('class="head-btn bt-invite'):]
    invite = invite[:invite.index(">")]
    assert 'data-open-sheet="invite-sheet"' in invite and 'aria-label="Invite Brock"' in invite and "disabled" not in invite
    assert 'id="invite-sheet"' in page
    assert 'class="bt-cam s-mine"' in page
    assert 'class="bt-cam s-theirs"' in client.get(f"/scans/{batch['id']}?side=theirs").text


def _source_price(monkeypatch, price):
    """The real tile, with every card known to the price sources at price (None: known, but no price yet)."""
    monkeypatch.setattr(scan_routes.tile_prices, "get", lambda lang, card_id, batch_id: {"default": "normal"})
    monkeypatch.setattr(scan_routes, "_offer_price", lambda offer, variant, condition: price)


def test_no_price_on_a_trade_takes_a_trade_price_until_a_source_has_one(client, monkeypatch):
    """AC8 as amended 4 Dec: a matched card with no price is in No price; Add price keeps a price for that card in
    this trade only (no typed price for the printing). It counts in the total until a source has a price, which then
    takes over."""
    owner, batch = _trade(client)
    scan_id = _row(batch, card="t1-1", side="theirs", checked=1)
    _source_price(monkeypatch, None)
    page = client.get(f"/scans/{batch['id']}?side=theirs").text
    assert "Add price" in _pile(page, "p-noprice")
    lst = client.get(f"/scans/{batch['id']}/pile/no_price?side=theirs").text
    assert f'/scans/item/{scan_id}/price' in lst and "counts in this trade only" in lst
    r = client.post(f"/scans/item/{scan_id}/price", data={"price": "7.50"}, follow_redirects=False)
    assert r.status_code == 303
    assert scan_routes._trade_totals(batch)["theirs"]["total"] == 7.5
    assert main.conn.execute("SELECT COUNT(*) FROM typed_prices").fetchone()[0] == 0
    assert _pile(client.get(f"/scans/{batch['id']}?side=theirs").text, "p-noprice") == ""
    assert "trade price" in client.get(f"/scans/{batch['id']}/pile/matched?side=theirs").text
    _source_price(monkeypatch, 9.0)  # a source's price came in: it takes over
    assert scan_routes._trade_totals(batch)["theirs"]["total"] == 9.0


def test_review_and_agree_waits_for_reading_and_review(client, monkeypatch):
    """AC8: Review and agree is off and says what it waits for while a card is read or left to review."""
    owner, batch = _trade(client)
    _prices(monkeypatch, {"t1-1": 1.0})
    reading = _row(batch, status="reading", side="theirs")
    unsure = _row(batch, card="t1-1", sure=False, side="mine")
    page = client.get(f"/scans/{batch['id']}").text
    assert "1 card still reading" in page and "Review and agree" not in page
    assert client.get(f"/scans/{batch['id']}/agree", follow_redirects=False).status_code == 303
    main.conn.execute("UPDATE scans SET status = 'skipped' WHERE id = ?", (reading,))
    main.conn.commit()
    assert "1 to review" in client.get(f"/scans/{batch['id']}").text
    main.conn.execute("UPDATE scans SET checked = 1 WHERE id = ?", (unsure,))
    main.conn.commit()
    page = client.get(f"/scans/{batch['id']}").text
    assert f'href="/scans/{batch["id"]}/agree">Review and agree' in page


def test_agree_and_finish_needs_both_and_is_cleared_by_a_change(client, monkeypatch):
    """AC8: Finish trade needs both people's Agreed; a change to the cards since the page opened clears it."""
    owner, batch = _trade(client)
    _prices(monkeypatch, {"t1-2": 2.0})
    theirs = _row(batch, card="t1-2", side="theirs", checked=1)
    page = client.get(f"/scans/{batch['id']}/agree").text
    assert "misty gives 0 cards" in page and "Brock gives 1 card" in page
    assert 'name="agree_mine"' in page and 'name="agree_theirs"' in page and "Leaving your stash" in page
    rev = int(page.split('name="rev" value="')[1].split('"')[0])
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "rev": rev}, follow_redirects=False)
    assert "agree" in r.headers["location"] and scans.get_scan(main.conn, owner, theirs)["status"] != "added"
    main.conn.execute("UPDATE scans SET quantity = 2 WHERE id = ?", (theirs,))
    main.conn.commit()
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "agree_theirs": "1", "rev": rev},
                    follow_redirects=False)
    assert "changed" in r.headers["location"] and scans.get_scan(main.conn, owner, theirs)["status"] != "added"
    rev = scans.batch_rev(main.conn, batch["id"])
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "agree_theirs": "1", "rev": rev},
                    follow_redirects=False)
    assert "finished=1" in r.headers["location"] and scans.get_scan(main.conn, owner, theirs)["status"] == "added"


# --- AC9: prices before Add; one trade side ---------------------------------------------------------------------

def test_use_match_and_counts_keep_to_one_trade_side(client, monkeypatch):
    """AC9: on a trade, the next photo and "2 of 2" keep to the side of the card you're on."""
    owner, batch = _trade(client)
    _prices(monkeypatch, {})
    mine1 = _row(batch, status="nomatch", side="mine")
    theirs1 = _row(batch, status="nomatch", side="theirs")
    mine2 = _row(batch, status="nomatch", side="mine")
    get = lambda i: scans.get_scan(main.conn, owner, i)  # noqa: E731
    assert scans.step(main.conn, get(mine1), batch, "review") == mine2
    assert scans.position(main.conn, get(mine2), batch, "review") == (2, 2)
    assert scans.step(main.conn, get(theirs1), batch, "review") is None
    assert "To review &middot; 1 of 2" in client.get(f"/scans/item/{mine1}/details?open=1&pile=review").text


# --- AC10: a big batch stays quick --------------------------------------------------------------------------------

def test_a_batch_of_1000_photos_stays_quick(client, monkeypatch):
    """AC10: 1000 photos (one person added 1000+ at once): the batch screen, its live piles and the Scan tab each
    answer in well under a few seconds."""
    import time
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    rows = []
    for i in range(1000):
        status, guesses = ("nomatch", None) if i % 10 == 0 else ("ready", json.dumps([{
            "id": "t1-1" if i % 3 else "t1-2", "number": "1", "name": "Bulbasaur", "image": None, "set_id": "t1",
            "set_name": "Test Set", "score": 5, "name_score": 1, "sure": bool(i % 4), "lang": "en"}]))
        rows.append((batch["id"], owner, owner, status, guesses))
    main.conn.executemany("INSERT INTO scans (batch_id, collection_id, created_by, status, guesses_json, language) "
                          "VALUES (?, ?, ?, ?, ?, 'en')", rows)
    main.conn.commit()
    for url in (f"/scans/{batch['id']}", f"/scans/{batch['id']}/piles?since=0", "/scans",
                f"/scans/{batch['id']}/pile/matched", f"/scans/{batch['id']}/duplicates"):
        start = time.perf_counter()
        assert client.get(url).status_code == 200, url
        assert time.perf_counter() - start < 4, url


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
    """AC7: "base" lists Base Set and Base Set 2, each with what goes in the box; a code works too."""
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


# --- prices before Add ------------------------------------------------------------------------------------------

def test_tiles_redraw_when_the_background_prices_come_in(client, monkeypatch):
    """AC9: a batch's matches are priced before Add; when that job ends, their tiles (and so the Batch value and a
    trade's totals) are drawn again on the next look, not only after a reload."""
    from app import sync, web
    owner, batch = _batch(client)
    scan_id = _row(batch, card="t1-2")
    monkeypatch.setattr(web.background, "start", lambda key, label, fn, **kw: fn(main.conn, None) or True)
    monkeypatch.setattr(sync, "refresh_sets", lambda conn, api_for, set_ids, **kw: (0, []))
    scan_routes._asked_prices.clear()
    rev = scans.batch_rev(main.conn, batch["id"])
    client.get(f"/scans/{batch['id']}/piles?since={rev}")  # the job runs here
    after = main.conn.execute("SELECT rev FROM scans WHERE id = ?", (scan_id,)).fetchone()[0]
    assert after > rev and scans.batch_rev(main.conn, batch["id"]) >= after
    changed = client.get(f"/scans/{batch['id']}/piles?since={rev}")
    assert changed.status_code == 200 and "Batch value" in changed.json()["html"]


def test_a_chinese_match_is_kept_and_priced_before_add(client, monkeypatch):
    """AC9: a mainland Chinese match whose set is stored here is kept and its set priced (CardTrader is asked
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
    client.get(f"/scans/{batch['id']}/piles?since=0")
    assert refreshed == [{"zh-cn:CBB4C"}]
    assert "zh-cn:CBB4C-005" in {r[0] for r in main.conn.execute(prices.KEPT_SQL)}
    assert main.conn.execute("SELECT rev FROM scans WHERE id = ?", (scan_id,)).fetchone()[0] > rev


# --- #184: matched card review ----------------------------------------------------------------------------------

import io  # noqa: E402

from PIL import Image  # noqa: E402


def _real_jpeg(w=1600, h=1200) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (w, h), (120, 80, 60)).save(out, "JPEG")
    return out.getvalue()


def _with_photo(scan_id, data=None, preview=True) -> str:
    """Gives scan_id a photo on disk (and its small copy unless preview=False); gives back the photo's name."""
    scans.FOLDER.mkdir(parents=True, exist_ok=True)
    name = f"t184-{scan_id}.jpg"
    (scans.FOLDER / name).write_bytes(data or _real_jpeg())
    if preview:
        scans._preview_file(scans.FOLDER / name).write_bytes(scans._preview(data or _real_jpeg()))
    main.conn.execute("UPDATE scans SET photo = ? WHERE id = ?", (name, scan_id))
    main.conn.commit()
    return name


def test_a_new_photo_gets_a_small_copy_that_goes_with_it(client, monkeypatch):
    """AC1: a photo saved to a batch gets a small copy beside it; size=small serves it, plain serves the photo;
    deleting the batch takes both."""
    owner, batch = _batch(client)
    scan_id = scans.add_photo(main.conn, batch, owner, _real_jpeg())
    full = scans.photo_path(scans.get_scan(main.conn, owner, scan_id))
    small = scans._preview_file(full)
    assert small.exists()
    with Image.open(small) as im:
        assert max(im.size) == scans.PREVIEW_SIDE
    assert client.get(f"/scans/photo/{scan_id}?size=small").content == small.read_bytes()
    assert client.get(f"/scans/photo/{scan_id}").content == full.read_bytes()
    scans.delete_batch(main.conn, owner, batch["id"])
    assert not full.exists() and not small.exists()


def test_an_older_photo_gets_its_small_copy_when_first_shown(client, monkeypatch):
    """AC2: a photo saved before small copies existed gets one the first time it's asked for."""
    owner, batch = _batch(client)
    scan_id = _row(batch, card="t1-1", checked=1)
    name = _with_photo(scan_id, preview=False)
    small = scans._preview_file(scans.FOLDER / name)
    assert not small.exists()
    r = client.get(f"/scans/photo/{scan_id}?size=small")
    assert r.status_code == 200 and small.exists() and r.content == small.read_bytes()
    assert not list(scans.FOLDER.glob("*.part"))  # written whole, then put in place


def test_review_page_shows_the_small_photo_and_enlarges_the_full_one(client, monkeypatch):
    """AC1: the review page's photo is the small copy; tapping it opens the full photo."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    scan_id = _row(batch, card="t1-1", checked=1)
    name = _with_photo(scan_id)
    view = client.get(f"/scans/item/{scan_id}/details?open=1&pile=matched").text
    v = name[:12]
    assert f'data-lightbox="/scans/photo/{scan_id}?v={v}"' in view
    assert f'<img src="/scans/photo/{scan_id}?size=small&amp;v={v}" alt="Your photo"' in view


def test_matched_list_shows_your_photo_before_the_match(client, monkeypatch):
    """AC3: each Matched row shows your photo's small copy, then the card picture, then name and price."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {"t1-1": 2.0})
    scan_id = _row(batch, card="t1-1", checked=1)
    _with_photo(scan_id)
    no_photo = _row(batch, card="t1-1", checked=1)
    page = client.get(f"/scans/{batch['id']}/pile/matched").text
    row = page[page.index(f'href="/scans/item/{scan_id}/details'):]
    row = row[:row.index("</a>")]
    assert row.index('class="pl-pic pl-photo"') < row.index(f"/scans/photo/{scan_id}?size=small") < row.index("Bulbasaur")
    other = page[page.index(f'href="/scans/item/{no_photo}/details'):]
    assert "/scans/photo/" not in other[:other.index("</a>")]  # no photo, no broken picture
    assert "/scans/photo/" not in client.get(f"/scans/{batch['id']}/pile/removed").text


def test_save_and_next_from_matched_opens_the_next_card_then_the_list(client, monkeypatch):
    """AC4: Save goes back to the list; Save & next saves and opens the next matched card with Undo; after the
    last card it goes back to the Matched list."""
    owner, batch = _batch(client)
    _prices(monkeypatch, {})
    first = _row(batch, card="t1-1", checked=1)
    second = _row(batch, card="t1-2", checked=1)
    form = {"variant": "normal", "condition": "LP", "quantity": 2, "pile": "matched"}
    client.get(f"/scans/item/{first}/details?open=1&pile=matched")
    r = client.post(f"/scans/item/{first}/save", data={**form, "next": "1"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/item/{second}/details?open=1&pile=matched&undo={first}&via=step"
    scan = scans.get_scan(main.conn, owner, first)
    assert scan["condition"] == "LP" and scan["quantity"] == 2
    view = client.get(r.headers["location"]).text
    assert f"/scans/item/{first}/undo" in view and "Matched &middot; 2 of 2" in view
    r = client.post(f"/scans/item/{second}/save", data={**form, "next": "1"}, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}/pile/matched"
    r = client.post(f"/scans/item/{first}/save", data=form, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}/pile/matched"


def test_save_and_next_on_a_trade_stays_on_that_side(client, monkeypatch):
    """AC5: on a trade, Save & next steps through that side's Matched cards, then back to that side's list."""
    owner, batch = _trade(client)
    _prices(monkeypatch, {})
    mine = _row(batch, card="t1-1", checked=1, side="mine")
    _row(batch, card="t1-2", checked=1, side="theirs")
    mine2 = _row(batch, card="t1-3", checked=1, side="mine")
    form = {"variant": "normal", "condition": "NM", "quantity": 1, "pile": "matched", "next": "1"}
    client.get(f"/scans/item/{mine}/details?open=1&pile=matched")
    r = client.post(f"/scans/item/{mine}/save", data=form, follow_redirects=False)
    assert r.headers["location"].startswith(f"/scans/item/{mine2}/details")
    r = client.post(f"/scans/item/{mine2}/save", data=form, follow_redirects=False)
    assert r.headers["location"] == f"/scans/{batch['id']}/pile/matched?side=mine"
