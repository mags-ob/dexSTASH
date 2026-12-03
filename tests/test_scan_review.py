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
