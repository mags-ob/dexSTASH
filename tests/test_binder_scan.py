"""#59: Scan a card into a binder, pocket by pocket."""

from app import binder_pockets, binder_scan, binders, main, scans, web
from test_app import IVYSAUR, JPEG, FakeReader, client  # noqa: F401  (the client fixture)
from test_binder_pockets import _binder, _cards, _line


def _scanning(client, monkeypatch, *numbers):
    user_id, b = _binder(client, *numbers)
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    worker = scans.Worker(lambda lang: web.api, reader=FakeReader(IVYSAUR))
    monkeypatch.setattr(web, "scan_worker", worker)
    return user_id, b, worker


def _photo(client, b, worker):
    client.post(f"/collection/binders/{b}/scan/photo", files={"photo": ("a.jpg", JPEG, "image/jpeg")})
    worker.start(wait=True)
    return client.get(f"/collection/binders/{b}/scan").text


def test_a_card_not_in_the_stash_is_added_and_placed_then_the_next_pocket_waits(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "3"})
    page = client.get(f"/collection/binders/{b}/scan").text
    assert "Pocket 4" in page and "Take a photo of the card" in page and "0 placed" in page
    page = _photo(client, b, worker)
    assert "Not in your stash yet" in page and "Ivysaur" in page and "Add it and put it here" in page
    client.post(f"/collection/binders/{b}/scan", data={"action": "place"})
    assert _cards(b)[3] == "t1-2" and binder_scan.state(main.conn, b)["at"] == 4
    page = client.get(f"/collection/binders/{b}/scan").text
    assert "Pocket 5" in page and "1 placed" in page and "1 added" in page and "Added to your stash" in page
    # the same card again is the copy already here: it moves to this pocket, nothing is added
    page = _photo(client, b, worker)
    assert "Already in this binder" in page
    client.post(f"/collection/binders/{b}/scan", data={"action": "place"})
    assert _cards(b).get(4) == "t1-2" and 3 not in _cards(b)
    assert main.conn.execute("SELECT SUM(quantity) FROM inventory WHERE card_id = 't1-2'").fetchone()[0] == 1


def test_a_copy_in_another_binder_asks_and_skip_and_done_work(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1", "2")
    other = binders.create(main.conn, user_id, "Trade box", user_id)
    binders.move(main.conn, user_id, _line("t1-2"), 1, other, b)
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "5"})
    client.post(f"/collection/binders/{b}/scan", data={"action": "skip"})
    assert binder_scan.state(main.conn, b)["at"] == 6
    page = _photo(client, b, worker)
    assert "is in Trade box" in page and "That copy: move it here" in page and "A new copy" in page
    client.post(f"/collection/binders/{b}/scan", data={"action": "place", "how": "copy"})
    assert _cards(b)[6] == "t1-2" and binders.placement(main.conn, user_id)[_line("t1-2")] == {b: 1}
    page = _photo(client, b, worker)
    client.post(f"/collection/binders/{b}/scan", data={"action": "discard"})  # Not this card
    assert binder_scan.state(main.conn, b)["scan"] is None and binder_scan.state(main.conn, b)["at"] == 7
    r = client.post(f"/collection/binders/{b}/scan", data={"action": "done"}, follow_redirects=False)
    assert binder_scan.state(main.conn, b) is None and "arrange=1" in r.headers["location"]
    assert binder_pockets.rows(main.conn, b)  # the arrangement stays


def test_a_photo_that_arrives_empty_says_so_on_the_scan_page(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "0"})
    for files in ({"photo": ("", b"", "application/octet-stream")}, None):
        r = client.post(f"/collection/binders/{b}/scan/photo", files=files, data={} if files else {"x": "1"})
        assert r.status_code == 200 and "photo didn&#39;t come through" in r.text


def test_a_new_copy_takes_the_printing_and_condition_from_change(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "3"})
    page = _photo(client, b, worker)
    assert "Change printing or condition" in page and 'name="condition"' in page
    client.post(f"/collection/binders/{b}/scan", data={"action": "place", "variant": "reverse", "condition": "LP"})
    line = main.conn.execute("SELECT variant, condition FROM inventory WHERE card_id = 't1-2'").fetchone()
    assert (line["variant"], line["condition"]) == ("reverse", "LP") and _cards(b)[3] == "t1-2"


def test_scanning_stops_at_a_chase_pocket_and_fills_it_only_with_its_card(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1", "2")
    binder_pockets.save_chase(main.conn, user_id, b, 4, "t1-TG01", "normal")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "3"})
    client.post(f"/collection/binders/{b}/scan", data={"action": "skip"})
    assert binder_scan.state(main.conn, b)["at"] == 4  # the chase pocket isn't stepped over
    _photo(client, b, worker)  # Ivysaur, not the chased card
    page = client.post(f"/collection/binders/{b}/scan", data={"action": "place"}).text
    assert "saved for a chase of" in page and binder_pockets.is_chase(binder_pockets.rows(main.conn, b)[4])
    binder_pockets.remove(main.conn, user_id, b, 4)
    binder_pockets.save_chase(main.conn, user_id, b, 4, "t1-2", "normal")
    client.post(f"/collection/binders/{b}/scan", data={"action": "place"})
    assert _cards(b)[4] == "t1-2"  # its own card fills it


def test_a_card_scanned_over_another_says_where_that_one_went(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1", "2")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "0"})  # t1-1 is there
    page = _photo(client, b, worker)
    client.post(f"/collection/binders/{b}/scan", data={"action": "place"})
    page = client.get(f"/collection/binders/{b}/scan").text
    assert _cards(b)[0] == "t1-2" and "was in this pocket" in page


def test_the_scan_batch_is_named_for_the_binder_and_goes_on_done(client, monkeypatch):
    user_id, b, worker = _scanning(client, monkeypatch, "1")
    client.post(f"/collection/binders/{b}/scan", data={"action": "start", "pocket": "3"})
    assert [x["name"] for x in scans.batches(main.conn, user_id)] == ["Scanned into Show binder"]
    _photo(client, b, worker)
    client.post(f"/collection/binders/{b}/scan", data={"action": "place"})
    client.post(f"/collection/binders/{b}/scan", data={"action": "done"})
    assert scans.batches(main.conn, user_id) == [] and _cards(b)[3] == "t1-2"  # the added card stays
