"""The live trade link (#62): the other person joins a trade on their own phone with a link and a code."""
import io
import logging
import re

from fastapi.testclient import TestClient
from PIL import Image

from app import clock, db, main, scans, trade_link, web
from app.routes import trade_link as link_pages
from test_app import _setup_with_set, client  # noqa: F401
from test_scan_review import _prices, _row, _trade


def _jpeg() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (60, 80), (200, 40, 40)).save(out, "JPEG")
    return out.getvalue()


def _invite(client, monkeypatch):
    """A trade with Brock and an invite; gives back (owner, batch, token, code)."""
    monkeypatch.setattr(link_pages, "code_limit", link_pages.auth.Lockout(limit=1000, address_limit=1000))
    monkeypatch.setattr(web.scan_worker, "start", lambda: None)  # the photo reader isn't run here
    owner, batch = _trade(client)
    client.post(f"/scans/{batch['id']}/invite")
    page = client.get(f"/scans/{batch['id']}?side=theirs&invite=1").text
    code = "".join(re.findall(r'<span>([A-Z0-9])</span>', page[page.index('class="iv-code"'):page.index("</div>", page.index('class="iv-code"'))]))
    token = trade_link.open_for(main.conn, batch["id"])["token"]
    return owner, batch, token, code


def _guest(token, code) -> TestClient:
    """The other person's phone, in with the code."""
    guest = TestClient(main.app)
    r = guest.post(f"/t/{token}/code", data={"code": code}, follow_redirects=False)
    assert r.status_code == 303
    return guest


def test_step_21_adds_invites_agreement_and_guest_photos(tmp_path):
    conn = db.connect(tmp_path / "new.db")
    db.init(conn)
    assert db.version(conn) == db.LATEST and db.LATEST >= 21
    columns = lambda table: {r[1] for r in conn.execute(f"PRAGMA main.table_info({table})")}  # noqa: E731
    assert {"token", "code_hash", "device", "wrong", "expires_at", "ended_why"} <= columns("trade_invites")
    assert {"side", "rev"} <= columns("trade_agreed") and "by_guest" in columns("scans")


def test_invite_sheet_link_code_and_qr(client, monkeypatch):
    """The Invite sheet shows a QR code of the link and a 6-character code (kept only as a hash), when it ends,
    and New invite; the QR code is the owner's only."""
    owner, batch, token, code = _invite(client, monkeypatch)
    assert len(code) == 6 and len(token) >= 22
    invite = trade_link.open_for(main.conn, batch["id"])
    assert code not in invite["code_hash"] and invite["code_hash"].startswith("scrypt$")
    page = client.get(f"/scans/{batch['id']}?side=theirs&invite=1").text
    assert "Invite Brock" in page and "Brock can add to their side" in page and "Not joined yet" in page
    assert f"/t/{token}" in page and "New invite" in page and "data-open" in page
    qr = client.get(f"/scans/{batch['id']}/invite/qr.svg")
    assert qr.status_code == 200 and qr.headers["content-type"].startswith("image/svg")
    assert TestClient(main.app).get(f"/scans/{batch['id']}/invite/qr.svg", follow_redirects=False).status_code != 200
    client.post(f"/scans/{batch['id']}/invite")  # New invite: the old link stops
    assert trade_link.open_for(main.conn, batch["id"])["token"] != token
    r = TestClient(main.app).get(f"/t/{token}")
    assert r.status_code == 410 and "made a new invite" in r.text


def test_wrong_codes_stop_the_invite_even_after_a_restart(client, monkeypatch):
    """Ten wrong codes in all stop the invite; the count is kept in the database, not just in memory."""
    owner, batch, token, code = _invite(client, monkeypatch)
    phone = TestClient(main.app)
    page = phone.get(f"/t/{token}").text
    assert "Trade with Misty" in page and "Join the trade" in page
    for i in range(9):
        r = phone.post(f"/t/{token}/code", data={"code": "AAAAAA"})
        assert r.status_code == 401 and f"{9 - i} tr" in r.text
    monkeypatch.setattr(link_pages, "code_limit", link_pages.auth.Lockout(limit=1000, address_limit=1000))  # a restart
    r = phone.post(f"/t/{token}/code", data={"code": "AAAAAA"})
    assert "Too many wrong codes" in r.text
    r = phone.post(f"/t/{token}/code", data={"code": code})
    assert r.status_code == 410 and "Too many wrong codes" in r.text


def test_one_phone_per_invite_and_the_pass_reaches_only_this_trade(client, monkeypatch):
    """The right code binds the invite to that phone; another phone is refused. The pass opens nothing behind
    the login, and its cookie is only for the trade's link."""
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    page = guest.get(f"/t/{token}").text
    assert "Trade with Misty" in page and 'id="bt-foot"' in page
    other = TestClient(main.app)
    r = other.post(f"/t/{token}/code", data={"code": code})
    assert r.status_code == 403 and "open on another phone" in r.text
    assert other.get(f"/t/{token}").status_code == 403
    for path in (f"/scans/{batch['id']}", "/scans", "/collection", f"/scans/{batch['id']}/agree"):
        r = guest.get(path, follow_redirects=False)
        assert r.status_code in (303, 307) and "/login" in r.headers["location"], path
    assert guest.cookies.get(trade_link.PASS_COOKIE) is not None
    assert "dexstash_session" not in guest.cookies


def test_the_guest_adds_and_reviews_only_their_own_side(client, monkeypatch):
    """Photos from the guest go on their side; they can review those but nothing of yours, by any form field."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    mine = _row(batch, card="t1-1", side="mine")
    guest = _guest(token, code)
    r = guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))], data={"side": "mine"},
                   follow_redirects=False)
    assert r.status_code == 303 and "error" not in r.headers["location"]
    sent = main.conn.execute("SELECT * FROM scans WHERE batch_id = ? AND by_guest = 1", (batch["id"],)).fetchone()
    assert sent["side"] == "theirs"
    assert guest.get(f"/t/{token}/item/{mine}?open=1").status_code == 404
    r = guest.post(f"/t/{token}/item/{mine}/save", data={"variant": "holo", "condition": "DMG", "quantity": 5})
    assert r.status_code == 404 and scans.get_scan(main.conn, owner, mine)["condition"] != "DMG"
    assert guest.post(f"/t/{token}/item/{mine}/remove").status_code == 404
    assert guest.get(f"/t/{token}/photo/{sent['id']}").status_code == 200
    # The other trade's photos are out of reach.
    other_owner, other = owner, scans.get_batch(main.conn, owner, int(client.post(
        "/scans/trade", data={"trading_with": "Gary"}, follow_redirects=False).headers["location"].split("?")[0].rsplit("/", 1)[1]))
    elsewhere = _row(other, card="t1-2", side="theirs")
    assert guest.get(f"/t/{token}/item/{elsewhere}?open=1").status_code == 404
    assert guest.get(f"/t/{token}/photo/{elsewhere}").status_code == 404


def test_the_guest_review_use_match_and_undo(client, monkeypatch):
    """Their review page: Use match answers and opens their next photo with Undo; Undo puts it back."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-2": 2.0})
    first = _row(batch, card="t1-2", side="theirs", sure=False)
    second = _row(batch, status="nomatch", side="theirs")
    guest = _guest(token, code)
    r = guest.get(f"/t/{token}/review", follow_redirects=False)
    assert r.headers["location"].startswith(f"/t/{token}/item/{first}")
    page = guest.get(r.headers["location"]).text
    assert "Use match" in page and "Skip" in page and "Remove photo" in page and "misty" not in page.lower().split("trade with")[0]
    r = guest.post(f"/t/{token}/item/{first}/save", data={"variant": "normal", "condition": "LP", "quantity": 2,
                                                          "pile": "review", "next": "1"}, follow_redirects=False)
    assert r.headers["location"].startswith(f"/t/{token}/item/{second}") and f"undo={first}" in r.headers["location"]
    scan = scans.get_scan(main.conn, owner, first)
    assert scan["checked"] and scan["condition"] == "LP" and scan["quantity"] == 2 and scan["paid"] is None
    assert "Undo" in guest.get(r.headers["location"]).text
    guest.post(f"/t/{token}/item/{first}/undo")
    assert not scans.get_scan(main.conn, owner, first)["checked"]


def test_the_switch_off_refuses_uploads_and_changes(client, monkeypatch):
    """"Brock can add to their side" off: the server refuses their photos and review changes."""
    owner, batch, token, code = _invite(client, monkeypatch)
    theirs = _row(batch, status="nomatch", side="theirs")
    guest = _guest(token, code)
    client.post(f"/scans/{batch['id']}/invite/add", data={})
    r = guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))])
    assert r.status_code == 403
    assert guest.post(f"/t/{token}/item/{theirs}/remove").status_code == 403
    page = guest.get(f"/t/{token}").text
    cam = page[page.index('id="open-cam"'):]
    assert " hidden" in cam[:cam.index(">")]  # their camera button hides
    assert guest.get(f"/t/{token}/live?since=999999").headers["X-Camera"] == "off"
    client.post(f"/scans/{batch['id']}/invite/add", data={"on": "1"})
    assert guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))],
                      follow_redirects=False).status_code == 303


def test_guest_photo_limits_and_unreadable_photos(client, monkeypatch):
    """At most 30 a minute and 300 a trade from the guest (your own photos have no limit); a photo the app can't
    re-save, which would keep its location, is refused."""
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    r = guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", b"\xff\xd8\xff\xe0" + b"0" * 100, "image/jpeg"))],
                   follow_redirects=False)
    assert "couldn" in r.headers["location"]
    monkeypatch.setattr(trade_link, "PER_MINUTE", 2)
    files = [("photos", (f"{i}.jpg", _jpeg(), "image/jpeg")) for i in range(3)]
    r = guest.post(f"/t/{token}/photos", files=files, follow_redirects=False)
    assert "in%20a%20minute" in r.headers["location"]
    assert main.conn.execute("SELECT COUNT(*) FROM scans WHERE batch_id = ? AND by_guest = 1", (batch["id"],)).fetchone()[0] == 2
    monkeypatch.setattr(trade_link, "PER_MINUTE", 100)
    monkeypatch.setattr(trade_link, "MAX_PHOTOS", 2)
    r = guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))], follow_redirects=False)
    assert "at%20most%202" in r.headers["location"]


def test_agreement_on_their_phone_and_finish(client, monkeypatch):
    """With the live link the other person agrees on their phone; Finish needs it, and any change since clears it.
    Finish ends the invite."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-2": 2.0})
    theirs = _row(batch, card="t1-2", side="theirs", checked=1)
    guest = _guest(token, code)
    page = client.get(f"/scans/{batch['id']}/agree").text
    assert "On their phone" in page and 'name="agree_theirs"' not in page
    rev = scans.batch_rev(main.conn, batch["id"])
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "agree_theirs": "1", "rev": rev},
                    follow_redirects=False)
    assert "agree?error" in r.headers["location"]  # a tick here doesn't count for them
    assert "I agree to this trade" in guest.get(f"/t/{token}").text
    guest.post(f"/t/{token}/agree", data={"rev": rev})
    assert client.get(f"/scans/{batch['id']}/agree/status").json()["theirs"] is True
    main.conn.execute("UPDATE scans SET quantity = 3 WHERE id = ?", (theirs,))  # a change after they agreed
    main.conn.commit()
    rev = scans.batch_rev(main.conn, batch["id"])
    assert client.get(f"/scans/{batch['id']}/agree/status").json()["theirs"] is False
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "rev": rev}, follow_redirects=False)
    assert "agree?error" in r.headers["location"]
    r = guest.post(f"/t/{token}/agree", data={"rev": rev - 1}, follow_redirects=False)
    assert "changed" in r.headers["location"]
    guest.post(f"/t/{token}/agree", data={"rev": rev})
    r = client.post(f"/scans/{batch['id']}/finish", data={"agree_mine": "1", "rev": rev}, follow_redirects=False)
    assert "finished=1" in r.headers["location"] and scans.get_scan(main.conn, owner, theirs)["status"] == "added"
    r = guest.get(f"/t/{token}")
    assert r.status_code == 410 and "The trade was finished" in r.text


def test_connected_hides_the_camera_on_their_side_then_goes(client, monkeypatch):
    """While their screen asks for the trade they count as connected (your camera hides on their side); 15
    seconds after it last asked, they don't."""
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    guest.get(f"/t/{token}/live?since=0")
    page = client.get(f"/scans/{batch['id']}?side=theirs").text
    assert 'id="open-cam"' in page and "Connected" in page
    cam = page[page.index('id="open-cam"'):page.index(">", page.index('id="open-cam"'))]
    assert "hidden" in cam
    assert client.get(f"/scans/{batch['id']}/piles?since=999999999&side=theirs").headers["X-Guest"] == "adding"
    main.conn.execute("UPDATE trade_invites SET seen_at = ? WHERE batch_id = ?",
                      (clock.since(trade_link.timedelta(seconds=20)), batch["id"]))
    main.conn.commit()
    assert client.get(f"/scans/{batch['id']}/piles?since=999999999&side=theirs").headers["X-Guest"] == "off"
    assert "Joined, not looking now" in client.get(f"/scans/{batch['id']}?side=theirs").text


def test_the_invite_ends_after_4_hours_and_when_the_trade_is_deleted(client, monkeypatch):
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    main.conn.execute("UPDATE trade_invites SET expires_at = ? WHERE token = ?", (clock.since(trade_link.timedelta(seconds=1)), token))
    main.conn.commit()
    r = guest.get(f"/t/{token}")
    assert r.status_code == 410 and "It lasts 4 hours" in r.text
    assert trade_link.open_for(main.conn, batch["id"]) is None
    client.post(f"/scans/{batch['id']}/invite")
    token = trade_link.open_for(main.conn, batch["id"])["token"]
    client.post(f"/scans/{batch['id']}/delete")
    assert TestClient(main.app).get(f"/t/{token}").status_code == 404
    assert main.conn.execute("SELECT COUNT(*) FROM trade_invites WHERE batch_id = ?", (batch["id"],)).fetchone()[0] == 0


def test_guest_actions_are_logged_without_an_address(client, monkeypatch, caplog):
    owner, batch, token, code = _invite(client, monkeypatch)
    with caplog.at_level(logging.INFO):
        guest = _guest(token, code)
        guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))])
    text = "\n".join(r.getMessage() for r in caplog.records if r.name == "dexstash")
    assert "the other person joined" in text and "the other person added 1 photo" in text
    assert "testclient" not in text and token not in text and code not in text


def test_guest_screen_is_the_trade_screen_with_their_camera(client, monkeypatch):
    """Wireframe 11 "Brock's phone": the totals bar, both sides, the piles with their own To review, Live, the
    footer and the live camera with the card outline (not a file picker), sending to their link."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _row(batch, card="t1-1", side="mine")
    _row(batch, card="t1-2", side="theirs", sure=False)
    guest = _guest(token, code)
    page = guest.get(f"/t/{token}").text
    assert 'class="panel tr-bar"' in page and 'class="seg tr-switch"' in page and "Live" in page
    assert f'href="/t/{token}/review"' in page and "To review" in page
    assert 'id="cam"' in page and 'class="cam-guide"' in page and 'data-tg-photos' not in page
    assert f"/t/{token}/photos" in page and "/scans/" not in page.split('id="bt-live"')[1].split("</div>\n<div class=\"review-bar")[0]
    mine = guest.get(f"/t/{token}?side=mine").text
    assert "Add price" not in mine and f'href="/t/{token}/pile/matched?side=mine"' in mine
    data = guest.get(f"/t/{token}/live?since=0&side=theirs").json()
    assert "To review" in data["html"] and "to review" in data["foot"] and data["photos"] == 1
    pile = guest.get(f"/t/{token}/pile/matched?side=mine")
    assert pile.status_code == 200 and "Bulbasaur" in pile.text


def test_guest_camera_shots_send_once_and_can_be_taken_back(client, monkeypatch):
    """Each shot carries the phone's own id: a repeat is ignored, ✕ takes it back out, and an empty send says so
    plainly instead of an error page. A lot at once is kept on the phone to send in a minute (429)."""
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    shot = {"client_id": "shot-1"}
    head = {"X-Scan-Upload": "1"}
    assert guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))], data=shot,
                      headers=head).status_code == 200
    again = guest.post(f"/t/{token}/photos", files=[("photos", ("a.jpg", _jpeg(), "image/jpeg"))], data=shot, headers=head)
    assert again.headers.get("X-Scan-Repeat") == "1"
    assert main.conn.execute("SELECT COUNT(*) FROM scans WHERE batch_id = ? AND by_guest = 1", (batch["id"],)).fetchone()[0] == 1
    assert guest.post(f"/t/{token}/photos/remove", data=shot).status_code == 204
    assert main.conn.execute("SELECT status FROM scans WHERE client_id = 'shot-1'").fetchone()[0] == "skipped"
    r = guest.post(f"/t/{token}/photos", data={}, follow_redirects=False)
    assert r.status_code == 303 and "No%20photo%20came%20through" in r.headers["location"]
    monkeypatch.setattr(trade_link, "PER_MINUTE", 1)
    r = guest.post(f"/t/{token}/photos", files=[("photos", ("b.jpg", _jpeg(), "image/jpeg"))], data={"client_id": "shot-2"},
                   headers=head)
    assert r.status_code == 429


def test_code_page_shows_six_boxes_with_the_dash(client, monkeypatch):
    """The code is typed into six boxes with a dash between, like the owner's sheet; the dash isn't needed."""
    owner, batch, token, code = _invite(client, monkeypatch)
    page = TestClient(main.app).get(f"/t/{token}").text
    assert page.count("<span></span>") == 6 and 'class="tg-dash"' in page and "trade-guest-code.js" in page
    assert _guest(token, code.replace("-", "").lower())


def test_step_22_adds_the_trade_price(tmp_path):
    conn = db.connect(tmp_path / "new.db")
    db.init(conn)
    assert db.LATEST >= 22 and "trade_price" in {r[1] for r in conn.execute("PRAGMA main.table_info(scans)")}


def test_guest_adds_a_trade_price_for_their_own_cards_only(client, monkeypatch):
    """Amended 4 Dec: the other person can add a price for one of their cards with no price, as a trade price."""
    owner, batch, token, code = _invite(client, monkeypatch)
    monkeypatch.setattr(link_pages.scan_pages.tile_prices, "get", lambda lang, card_id, b: {"default": "normal"})
    monkeypatch.setattr(link_pages.scan_pages, "_offer_price", lambda offer, variant, condition: None)
    theirs = _row(batch, card="t1-2", side="theirs", checked=1)
    mine = _row(batch, card="t1-1", side="mine", checked=1)
    guest = _guest(token, code)
    page = guest.get(f"/t/{token}/pile/no_price?side=theirs").text
    assert f"/t/{token}/item/{theirs}/price" in page
    assert "/price" not in guest.get(f"/t/{token}/pile/no_price?side=mine").text
    r = guest.post(f"/t/{token}/item/{theirs}/price", data={"price": "2.50"}, follow_redirects=False)
    assert r.status_code == 303
    assert main.conn.execute("SELECT trade_price FROM scans WHERE id = ?", (theirs,)).fetchone()[0] == 2.5
    assert guest.post(f"/t/{token}/item/{mine}/price", data={"price": "1"}).status_code == 404
    assert main.conn.execute("SELECT COUNT(*) FROM typed_prices").fetchone()[0] == 0


def test_clearing_completed_batches_ends_an_empty_trades_invite(client, monkeypatch):
    """Security review: Clear completed removes an empty trade, so its invite and agreements go too. A new trade can
    get the same number, and the old link must never open it."""
    owner, batch, token, code = _invite(client, monkeypatch)
    guest = _guest(token, code)
    trade_link.agree(main.conn, batch["id"], "theirs", scans.batch_rev(main.conn, batch["id"]))
    client.post("/scans-finished/clear")
    assert scans.get_batch(main.conn, owner, batch["id"]) is None
    for table in ("trade_invites", "trade_agreed"):
        assert main.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE batch_id = ?", (batch["id"],)).fetchone()[0] == 0
    main.conn.execute("INSERT INTO scan_batches (id, collection_id, created_by, trade_with) VALUES (?, ?, ?, 'Gary')",
                      (batch["id"], owner, owner))
    main.conn.commit()
    r = guest.get(f"/t/{token}")
    assert r.status_code == 404 and "Gary" not in r.text


def test_picking_a_find_result_counts_as_a_search(client, monkeypatch):
    """Security review: each pick can load a set from TCGdex, so picks share the 30 a minute with searches."""
    owner, batch, token, code = _invite(client, monkeypatch)
    scan_id = _row(batch, status="nomatch", side="theirs")
    guest = _guest(token, code)
    monkeypatch.setattr(link_pages, "SEARCHES_PER_MINUTE", 1)
    link_pages._searches.clear()
    assert guest.post(f"/t/{token}/item/{scan_id}/found", data={"card_id": "t1-1", "set_id": "t1"},
                      follow_redirects=False).status_code == 303
    r = guest.post(f"/t/{token}/item/{scan_id}/found", data={"card_id": "t1-2", "set_id": "t1"}, follow_redirects=False)
    assert r.status_code == 429
    link_pages._searches.clear()


def test_the_guest_sees_card_pictures_saved_on_the_server(client, monkeypatch, tmp_path):
    """A card picture saved here reaches the guest through their own link; your photos and other paths never do."""
    owner, batch, token, code = _invite(client, monkeypatch)
    name = "ab" * 16 + ".jpg"
    monkeypatch.setattr(link_pages.card_pictures, "FOLDER", tmp_path)
    (tmp_path / name).write_bytes(_jpeg())
    pics = link_pages._guest_pics([(f"/card-pictures/{name}", ""), ("/card-photos/x.jpg", ""),
                                   ("https://assets.tcgdex.net/a.webp", ""), ("https://x/p.jpg", "Your photo")], token)
    assert pics == [(f"/t/{token}/card-picture/{name}", ""), ("https://assets.tcgdex.net/a.webp", "")]
    guest = _guest(token, code)
    assert guest.get(f"/t/{token}/card-picture/{name}").status_code == 200
    assert TestClient(main.app).get(f"/t/{token}/card-picture/{name}").status_code == 404  # no pass
    assert guest.get(f"/t/{token}/card-picture/..%2Fsecret.jpg").status_code == 404


def test_a_trade_price_goes_when_the_match_changes_and_comes_back_on_undo(client, monkeypatch):
    """Code review: a trade price belongs to the card it was typed for, so a new match drops it, and Undo or Back
    (restore) brings it back with the old match."""
    owner, batch, token, code = _invite(client, monkeypatch)
    scan_id = _row(batch, card="t1-1", side="theirs")
    scan = scans.get_scan(main.conn, owner, scan_id)
    scans.set_trade_price(main.conn, scan, 3.1)
    scans.snapshot(main.conn, scans.get_scan(main.conn, owner, scan_id))
    scan = scans.get_scan(main.conn, owner, scan_id)
    scans.use_card(main.conn, scan, {**scan["guesses"][0], "id": "t1-2", "number": "2"})
    assert scans.get_scan(main.conn, owner, scan_id)["trade_price"] is None
    scans.restore(main.conn, scans.get_scan(main.conn, owner, scan_id))
    scan = scans.get_scan(main.conn, owner, scan_id)
    assert scan["trade_price"] == 3.1 and scan["guesses"][0]["id"] == "t1-1"
    scans.use_guess(main.conn, {**scan, "guesses": scan["guesses"] + [{**scan["guesses"][0], "id": "t1-2"}]}, 1)
    assert scans.get_scan(main.conn, owner, scan_id)["trade_price"] is None


def test_a_trade_price_can_be_changed_or_removed_on_either_phone(client, monkeypatch):
    """Code review: a card priced in the trade stays on the No price list with Change and Remove."""
    owner, batch, token, code = _invite(client, monkeypatch)
    monkeypatch.setattr(link_pages.scan_pages.tile_prices, "get", lambda lang, card_id, b: {"default": "normal"})
    monkeypatch.setattr(link_pages.scan_pages, "_offer_price", lambda offer, variant, condition: None)
    theirs = _row(batch, card="t1-2", side="theirs", checked=1)
    mine = _row(batch, card="t1-1", side="mine", checked=1)
    guest = _guest(token, code)
    guest.post(f"/t/{token}/item/{theirs}/price", data={"price": "2.50"})
    page = guest.get(f"/t/{token}/pile/no_price?side=theirs").text
    assert "Change" in page and 'name="remove"' in page
    guest.post(f"/t/{token}/item/{theirs}/price", data={"remove": "1"})
    assert main.conn.execute("SELECT trade_price FROM scans WHERE id = ?", (theirs,)).fetchone()[0] is None
    client.post(f"/scans/item/{mine}/price", data={"price": "4"})
    page = client.get(f"/scans/{batch['id']}/pile/no_price?side=mine").text
    assert "Change" in page and 'name="remove"' in page
    client.post(f"/scans/item/{mine}/price", data={"remove": "1"})
    assert main.conn.execute("SELECT trade_price FROM scans WHERE id = ?", (mine,)).fetchone()[0] is None


def test_the_guest_views_your_cards_to_look_only(client, monkeypatch):
    """Amended 4 Dec: on their phone, your cards open View: the photo and match, price and links, printing and
    condition as text, Back and Next, and nothing to change. Their pages end with the logo and the app's name."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    first = _row(batch, card="t1-1", side="mine", checked=1)
    second = _row(batch, card="t1-2", side="mine", checked=1)
    theirs = _row(batch, card="t1-2", side="theirs", checked=1)
    guest = _guest(token, code)
    pile = guest.get(f"/t/{token}/pile/matched?side=mine").text
    assert f"/t/{token}/view/{first}?pile=matched" in pile and 'class="tg-brand"' in pile and "Only this trade" not in pile
    view = guest.get(f"/t/{token}/view/{first}?pile=matched").text
    assert "<h1>View</h1>" in view and "1 of 2" in view and "Bulbasaur" in view
    assert f"/t/{token}/view/{second}?pile=matched" in view and "TCGplayer &#8599;" in view.replace("Search ", "")
    assert "<form" not in view.split("<main>")[1] and "In your stash" not in view
    assert guest.get(f"/t/{token}/view/{theirs}").status_code == 404  # their own cards are reviewed, not viewed
    assert 'class="tg-brand"' in guest.get(f"/t/{token}").text


def test_while_the_guest_is_on_their_cards_are_theirs_to_change(client, monkeypatch):
    """Amended 4 Dec: while their screen is open (the Live dot), your phone shows their cards as View and refuses
    changes to them; your own side is as usual. Once they've gone, you can change both sides again."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    theirs = _row(batch, card="t1-2", side="theirs")
    mine = _row(batch, card="t1-1", side="mine")
    guest = _guest(token, code)
    guest.get(f"/t/{token}/live?since=0")
    view = client.get(f"/scans/item/{theirs}/details?open=1&pile=matched").text
    assert "<h1>View</h1>" in view and "is on the trade now" in view and 'id="cv-save"' not in view
    r = client.post(f"/scans/item/{theirs}/save", data={"variant": "normal", "condition": "DMG", "quantity": 1})
    assert r.status_code == 409 and scans.get_scan(main.conn, owner, theirs)["condition"] != "DMG"
    assert client.post(f"/scans/item/{theirs}/price", data={"price": "3"}).status_code == 409
    assert 'id="cv-save"' in client.get(f"/scans/item/{mine}/details?open=1&pile=matched").text
    main.conn.execute("UPDATE trade_invites SET seen_at = ? WHERE batch_id = ?",
                      (clock.since(trade_link.timedelta(seconds=20)), batch["id"]))
    main.conn.commit()
    assert 'id="cv-save"' in client.get(f"/scans/item/{theirs}/details?open=1&pile=matched").text
    r = client.post(f"/scans/item/{theirs}/save", data={"variant": "normal", "condition": "LP", "quantity": 1},
                    follow_redirects=False)
    assert r.status_code == 303 and scans.get_scan(main.conn, owner, theirs)["condition"] == "LP"


def test_the_guest_settles_their_own_duplicates_and_looks_at_yours(client, monkeypatch):
    """Amended 4 Dec: Duplicates shows on their phone. They drop a repeat snap, put it back, say Not this card and
    Keep N on their own side; your side's sets are look only for them and refuse their changes."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-1": 1.0, "t1-2": 2.0})
    a, b, c = (_row(batch, card="t1-2", side="theirs") for _ in range(3))
    m1, m2 = (_row(batch, card="t1-1", side="mine") for _ in range(2))
    main.conn.execute("UPDATE scans SET photo = 'abcdef0123456789.jpg' WHERE batch_id = ?", (batch["id"],))
    main.conn.commit()  # a photo, so a dropped one can be put back
    guest = _guest(token, code)
    live = guest.get(f"/t/{token}/live?since=0").json()["html"]
    assert f'href="/t/{token}/duplicates?side=theirs"' in live and "Duplicates" in live
    page = guest.get(f"/t/{token}/duplicates?side=theirs").text
    assert "Same card, 3 photos" in page and "Keep 3" in page and f"/t/{token}/photo/{a}?v=" in page
    assert "/scans/" not in page.replace(f"/t/{token}", "")
    here = f"/t/{token}/duplicates?n=0&side=theirs"
    assert guest.post(f"/t/{token}/duplicates/drop", data={"scan": c}, follow_redirects=False).headers["location"] == here
    assert scans.get_scan(main.conn, owner, c)["status"] == "skipped"
    guest.post(f"/t/{token}/duplicates/put-back", data={"scan": c})
    assert scans.get_scan(main.conn, owner, c)["status"] != "skipped"
    guest.post(f"/t/{token}/duplicates/doubt", data={"scan": c})
    assert scans.pile_of(scans.get_scan(main.conn, owner, c)) == "review"
    guest.post(f"/t/{token}/duplicates/keep", data={"ids": f"{a},{b}", "keep": 2})
    assert scans.get_scan(main.conn, owner, a)["quantity"] == 2 and scans.get_scan(main.conn, owner, b)["status"] == "skipped"
    mine = guest.get(f"/t/{token}/duplicates?side=mine").text
    assert "Same card, 2 photos" in mine and "Keep 2" not in mine and "duplicates/drop" not in mine
    assert guest.post(f"/t/{token}/duplicates/drop", data={"scan": m1}).status_code == 404
    guest.post(f"/t/{token}/duplicates/keep", data={"ids": f"{m1},{m2}", "keep": 1})
    assert scans.get_scan(main.conn, owner, m2)["status"] != "skipped"


def test_while_the_guest_is_on_their_duplicates_are_look_only_for_you(client, monkeypatch):
    """Amended 4 Dec: while they're on, your Compare page for their side is look only and refuses changes."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {"t1-2": 2.0})
    a, b = (_row(batch, card="t1-2", side="theirs") for _ in range(2))
    guest = _guest(token, code)
    guest.get(f"/t/{token}/live?since=0")
    page = client.get(f"/scans/{batch['id']}/duplicates?side=theirs").text
    assert "is on the trade now" in page and "Keep 2" not in page and "/skip" not in page
    r = client.post(f"/scans/{batch['id']}/duplicates/keep", data={"ids": f"{a},{b}", "keep": 1, "side": "theirs"})
    assert r.status_code == 409 and scans.get_scan(main.conn, owner, b)["status"] != "skipped"
    assert client.post(f"/scans/{batch['id']}/duplicates/doubt", data={"scan": a, "side": "theirs"}).status_code == 409
    main.conn.execute("UPDATE trade_invites SET seen_at = ? WHERE batch_id = ?",
                      (clock.since(trade_link.timedelta(seconds=20)), batch["id"]))
    main.conn.commit()
    assert "Keep 2" in client.get(f"/scans/{batch['id']}/duplicates?side=theirs").text


def test_a_chinese_or_japanese_match_shows_its_set_in_english_or_by_code(client, monkeypatch):
    """4 Dec: scan and trade pages show a Japanese or Chinese card's set by its English name (as the names setting
    says) or else its printed code, never its own name alone unless Original only is picked."""
    from app import english
    owner, batch, token, code = _invite(client, monkeypatch)
    main.conn.execute("INSERT OR REPLACE INTO sets (set_id, language, name, printed_total, total, english_name) VALUES ('zh-cn:CS5aC', 'zh-cn', '凤王之羽', 1, 1, 'Ho-Oh Feathers')")
    main.conn.commit()
    monkeypatch.setattr(english, "_labels", None)  # put back afterwards, so later tests start fresh
    assert web._scan_set("CS5aC", "凤王之羽", "zh-cn") == "Ho-Oh Feathers · 凤王之羽"
    english.set_shown(main.conn, "english")
    assert web._scan_set("CS5aC", "凤王之羽", "zh-cn") == "Ho-Oh Feathers"
    assert web._scan_set("SV9a", "熱風のアリーナ", "ja") == "SV9a"
    assert web._scan_set("CSV2C", "无名", "zh-cn") == "Scarlet & Violet 2C"
    english.set_shown(main.conn, "original")
    assert web._scan_set("SV9a", "熱風のアリーナ", "ja") == "熱風のアリーナ"
    english.set_shown(main.conn, "english")
    _prices(monkeypatch, {})
    scan = _row(batch, card="t1-2", side="theirs")
    guesses = [{"id": "CS5aC-001", "number": "001", "name": "凤王", "image": None, "set_id": "CS5aC",
                "set_name": "凤王之羽", "score": 5, "sure": True, "lang": "zh-cn"}]
    main.conn.execute("UPDATE scans SET guesses_json = ? WHERE id = ?", (web.json.dumps(guesses), scan))
    main.conn.commit()
    guest = _guest(token, code)
    page = guest.get(f"/t/{token}/item/{scan}?open=1&pile=matched").text
    assert "Ho-Oh Feathers" in page and "凤王之羽" not in page


def test_the_guest_sees_a_mainland_chinese_match_picture_for_this_trade_only(client, monkeypatch):
    """4 Dec: a mainland Chinese card's picture reaches the guest through their own link, only for a card matched
    to a photo in this trade."""
    owner, batch, token, code = _invite(client, monkeypatch)
    _prices(monkeypatch, {})
    main.conn.execute("INSERT OR REPLACE INTO sets (set_id, language, name, printed_total, total) "
                      "VALUES ('zh-cn:CSV1C', 'zh-cn', '精灵球礼盒', 24, 24)")
    main.conn.execute("INSERT OR REPLACE INTO cards (id, set_id, name, number, image_url, sort_number, is_main_set) "
                      "VALUES ('zh-cn:CSV1C-007', 'zh-cn:CSV1C', '帝牙卢卡', '007', '/chs-img/12/345', 7, 1)")
    main.conn.commit()
    scan = _row(batch, card="t1-2", side="theirs")
    guesses = [{"id": "CSV1C-007", "number": "007", "name": "帝牙卢卡", "image": "/chs-img/12/345", "set_id": "CSV1C",
                "set_name": "精灵球礼盒", "score": 5, "sure": True, "lang": "zh-cn"}]
    main.conn.execute("UPDATE scans SET guesses_json = ? WHERE id = ?", (web.json.dumps(guesses), scan))
    main.conn.commit()
    sent = []

    async def fake(collection_id, number, keep):
        sent.append((collection_id, number))
        return b"\xff\xd8jpeg"
    monkeypatch.setattr(link_pages.picture_pages, "_chs_download", fake)
    guest = _guest(token, code)
    page = guest.get(f"/t/{token}/item/{scan}?open=1&pile=matched").text
    assert f'src="/t/{token}/chs-img/12/345"' in page
    assert guest.get(f"/t/{token}/chs-img/12/345").status_code == 200 and sent == [("12", "345")]
    assert guest.get(f"/t/{token}/chs-img/12/999").status_code == 404
