"""#59 PR 5: covers and picture pockets (criteria 17 to 21)."""

import io
import re

import pytest

from app import binder_pictures, binder_pockets, db, handmade, main, sites
from test_app import client  # noqa: F401  (the client fixture)
from test_binder_pockets import _binder, _cards, _line
from test_round8 import _visitor


@pytest.fixture(autouse=True)
def _photos(tmp_path, monkeypatch):
    monkeypatch.setattr(handmade, "FOLDER", tmp_path / "card-photos")

    def no_network(*a, **k):
        raise AssertionError("nothing here may reach another site")
    monkeypatch.setattr(sites, "get", no_network)


def _png(clear=False, size=(40, 56)):
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGBA" if clear else "RGB", size, (200, 40, 40, 0) if clear else (200, 40, 40)).save(out, "PNG")
    return out.getvalue()


def _upload(client, b, data=None, **form):
    fields = {"pocket": "0", "size": "1x1", **{k: str(v) for k, v in form.items()}}
    return client.post(f"/collection/binders/{b}/pictures", data=fields, files={"photo": ("art.png", data or _png(), "image/png")})


def _arranged(client, *numbers):
    user_id, b = _binder(client, *numbers)
    client.post(f"/collection/binders/{b}/arrange/start", data={"start": "keep"})
    return user_id, b


def _files():
    return sorted(p.name for p in handmade.FOLDER.glob("*")) if handmade.FOLDER.exists() else []


# --- the database step --------------------------------------------------------------------------------------------------

def test_step_31_adds_pictures_to_a_step_30_database(tmp_path):
    conn = db.connect(tmp_path / "old.db")
    db.init(conn)
    conn.execute("DROP TABLE binder_pictures")
    conn.execute("PRAGMA user_version = 30")
    conn.commit()
    db.init(conn)
    assert db.version(conn) == db.LATEST == 31
    assert {"picture_id", "cols", "rows"} <= {r[1] for r in conn.execute("PRAGMA table_info(binder_pockets)")}
    assert {"cover_picture", "colour"} <= {r[1] for r in conn.execute("PRAGMA table_info(binders)")}
    assert conn.execute("SELECT COUNT(*) FROM binder_pictures").fetchone()[0] == 0


# --- criterion 17: covers -------------------------------------------------------------------------------------------------

def test_a_cover_can_be_a_card_or_your_picture_and_without_one_the_list_is_as_before(client):
    user_id, b = _arranged(client, "1")
    page = client.get("/collection/binders").text
    assert "binder-cover-pic" not in page  # the most valuable card, as today
    page = client.get(f"/collection/binders/{b}/pictures?cover=1&tab=cards&q=venu").text
    assert "Venusaur" in page and "not in your stash" in page and 'name="size"' not in page  # no size for a cover
    client.post(f"/collection/binders/{b}/pictures", data={"cover": "1", "card_id": "t1-TG01"})
    assert "binder-cover-pic" in client.get("/collection/binders").text
    page = _upload(client, b, cover="1")
    assert page.status_code == 200 and len(_files()) == 1
    assert "/binder-pictures/" in client.get("/collection/binders").text
    client.post(f"/collection/binders/{b}/cover")
    assert _files() == [] and "binder-cover-pic" not in client.get("/collection/binders").text  # the file went too
    client.post(f"/collection/binders/{b}/colour", data={"colour": "teal"})
    assert "--binder-colour:#2a9d8f" in client.get("/collection/binders").text


def test_pokemon_art_is_fetched_once_through_the_sites_queue(client, monkeypatch):
    user_id, b = _arranged(client, "1")
    asked = []

    class Reply:
        status_code, content = 200, _png(clear=True)
    monkeypatch.setattr(sites, "get", lambda url, **k: asked.append(url) or Reply())
    client.post(f"/collection/binders/{b}/pictures", data={"cover": "1", "species": "25", "art": "artwork"})
    assert asked == ["https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/25.png"]
    assert _files()[0].endswith(".png")  # the see-through background is kept


def test_the_picture_sheet_remembers_its_tab_and_links_out_for_a_pokemon(client):
    user_id, b = _arranged(client, "1")
    client.get(f"/collection/binders/{b}/pictures?pocket=3&tab=yours")
    page = client.get(f"/collection/binders/{b}/pictures?pocket=3&q=Pikachu").text
    assert "Paste picture" in page and "Upload from Photos" in page and "Paste a link" not in page
    assert "https://www.pokeos.com/archive/art/search?q=PIKACHU" in page and "https://pokemondb.net/artwork/pikachu" in page
    assert binder_pictures.links("")[0][1] == "https://www.pokeos.com/archive/art"  # no search string without one


# --- criterion 18: a block of pockets on one page -------------------------------------------------------------------------

def test_a_picture_fills_a_block_and_cards_in_the_way_wait_under_not_placed_yet(client):
    user_id, b = _arranged(client, "1", "2", "TG01")  # pockets 0, 1, 2
    page = _upload(client, b, pocket=0, size="2x2").text
    assert "1 card moved to Not placed yet" in page or "2 cards moved to Not placed yet" in page
    spots = binder_pockets.rows(main.conn, b)
    pid = spots[0]["picture_id"]
    assert (spots[0]["cols"], spots[0]["rows"]) == (2, 2) and all(spots[p]["picture_id"] == pid for p in (1, 3, 4))
    assert spots[2]["inventory_id"] and sum(binder_pockets.not_placed(main.conn, b).values()) == 2
    page = client.get(f"/collection/binders/{b}").text
    assert "grid-column:span 2;grid-row:span 2" in page and page.count('class="bp-pocket picture"') == 1
    client.post(f"/collection/binders/{b}/undo")
    assert _cards(b) == {0: "t1-1", 1: "t1-2", 2: "t1-TG01"} or sorted(_cards(b)) == [0, 1, 2]


def test_a_picture_never_crosses_the_page_and_stops_at_a_chase_or_another_picture(client):
    user_id, b = _arranged(client, "1")
    assert "fit on the page from this pocket" in _upload(client, b, pocket=2, size="2x1").text  # the right edge
    assert "fit on the page from this pocket" in _upload(client, b, pocket=7, size="1x2").text  # the bottom row
    client.post(f"/collection/binders/{b}/pockets/chase", data={"pocket": "4", "pick": "t1-TG01|normal"})
    assert "chase pocket is in the way" in _upload(client, b, pocket=3, size="2x1").text
    _upload(client, b, pocket=5, size="1x1")
    assert "Another picture is in the way" in _upload(client, b, pocket=2, size="1x2").text
    _upload(client, b, pocket=6, size="row")  # a whole row starts at its left edge
    spots = binder_pockets.rows(main.conn, b)
    assert spots[6]["cols"] == 3 and spots[8]["picture_id"] == spots[6]["picture_id"]


def test_change_size_remove_and_cards_step_around_pictures(client):
    user_id, b = _arranged(client, "1", "2")  # pockets 0, 1
    _upload(client, b, pocket=2, size="1x1")
    client.post(f"/collection/binders/{b}/pictures/size", data={"pocket": "2", "size": "1x2"})
    spots = binder_pockets.rows(main.conn, b)
    assert spots[2]["rows"] == 2 and spots[5]["picture_id"] == spots[2]["picture_id"]
    page = client.post(f"/collection/binders/{b}/pockets/move", data={"to": "5", "from_pocket": "0"}).text
    assert "A picture is in that pocket" in page and _cards(b)[0] == "t1-1"
    assert "A picture stays where it is" in client.post(f"/collection/binders/{b}/pockets/move", data={"to": "7", "from_pocket": "2"}).text
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "1", "from_pocket": "0", "how": "push"})
    assert _cards(b)[1] == "t1-1" and _cards(b)[3] == "t1-2"  # pushed over the picture's pockets
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "5"})  # any of its pockets
    assert all(r["picture_id"] is None for r in binder_pockets.rows(main.conn, b).values())


def test_changing_pockets_a_page_turns_a_block_back_into_one_pocket(client):
    user_id, b = _arranged(client, "1")
    _upload(client, b, pocket=3, size="2x2")
    page = client.get(f"/collection/binders/{b}").text
    assert "go back to one pocket each" in page
    client.post(f"/collection/binders/{b}/settings", data={"layout": "12", "sort": "mine"})
    pics = {p: r for p, r in binder_pockets.rows(main.conn, b).items() if r["picture_id"]}
    assert list(pics) == [3] and (pics[3]["cols"], pics[3]["rows"]) == (1, 1)


# --- criterion 19: saved within the limit, never fetched from where it was found -------------------------------------

def test_a_pasted_or_uploaded_picture_is_checked_and_found_on_is_never_fetched(client, monkeypatch):
    user_id, b = _arranged(client, "1")
    assert "a picture." in _upload(client, b, data=b"not a picture at all").text
    monkeypatch.setattr(handmade, "MAX_BYTES", 10)
    assert "too big" in _upload(client, b).text
    monkeypatch.undo()
    monkeypatch.setattr(handmade, "FOLDER", handmade.FOLDER)
    assert "should be a web address" in _upload(client, b, pocket=4, found_on="javascript:alert(1)").text
    _upload(client, b, pocket=4, art_by="Misty", found_on="https://www.pokeos.com/archive/art/123")  # sites.get would fail
    pic = main.conn.execute("SELECT * FROM binder_pictures").fetchone()
    assert pic["kind"] == "file" and pic["found_on"] == "https://www.pokeos.com/archive/art/123" and pic["art_by"] == "Misty"
    from PIL import Image
    big = io.BytesIO()
    Image.new("RGB", (3000, 3000), (1, 2, 3)).save(big, "JPEG")
    name = binder_pictures.save_file(big.getvalue())
    with Image.open(binder_pictures.path_of(name)) as im:
        assert max(im.size) <= binder_pictures.SIDE  # re-saved by the app, never stored as sent
    webp = io.BytesIO()
    Image.new("RGB", (40, 56), (9, 9, 9)).save(webp, "WEBP")  # what a picture copied from a web page often is
    with Image.open(binder_pictures.path_of(binder_pictures.save_file(webp.getvalue()))) as im:
        assert im.format == "JPEG"


# --- criterion 20: files go when nothing uses them -------------------------------------------------------------------------

def test_removing_a_picture_deletes_its_file_once_undo_cant_bring_it_back(client):
    user_id, b = _arranged(client, "1", "2")
    _upload(client, b, pocket=4)
    assert len(_files()) == 1
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "4"})
    assert len(_files()) == 1  # Undo can still bring it back
    client.post(f"/collection/binders/{b}/undo")
    assert binder_pockets.rows(main.conn, b)[4]["picture_id"] and len(_files()) == 1
    client.post(f"/collection/binders/{b}/pockets/remove", data={"pocket": "4"})
    client.post(f"/collection/binders/{b}/pockets/move", data={"to": "7", "from_pocket": "0"})  # a newer change
    assert _files() == [] and main.conn.execute("SELECT COUNT(*) FROM binder_pictures").fetchone()[0] == 0


# --- criterion 21: visitors -------------------------------------------------------------------------------------------------

def _share(client, b):
    client.post(f"/collection/binders/{b}/share", data={"on": "1"})
    page = client.post(f"/collection/binders/{b}/codes", data={"name": "Mike"}).text
    code = re.search(r'id="new-code"[^>]*>([A-Z0-9]{4}-[A-Z0-9]{4})<', page).group(1)
    token = main.conn.execute("SELECT share_token FROM binders WHERE id = ?", (b,)).fetchone()[0]
    v = _visitor()
    v.post(f"/b/{token}/code", data={"code": code})
    return v, token


def test_visitors_see_pictures_and_covers_with_their_credit_only_when_filled_in(client):
    user_id, b = _arranged(client, "1")
    _upload(client, b, pocket=3, art_by="Ken Sugimori", found_on="https://www.pokeos.com/archive/art/1")
    _upload(client, b, pocket=5)
    _upload(client, b, cover="1", art_by="Misty")
    v, token = _share(client, b)
    page = v.get(f"/b/{token}").text
    assert page.count('class="bp-pocket picture"') == 2 and page.count('class="bp-credit muted"') == 1
    assert "art by Ken Sugimori" in page and 'href="https://www.pokeos.com/archive/art/1"' in page and "www.pokeos.com</a>" in page
    assert "Cover of Show binder" in page and "Art by Misty" in page
    ids = [r[0] for r in main.conn.execute("SELECT id FROM binder_pictures ORDER BY id")]
    assert all(v.get(f"/b/{token}/binder-picture/{i}").status_code == 200 for i in ids)
    other = binder_pictures.create(main.conn, user_id, card_id="t1-1")
    assert v.get(f"/b/{token}/binder-picture/{other}").status_code == 404  # not shown in this binder
    assert "/binder-pictures/" not in page  # the owner's address isn't used


def test_pictures_and_their_credits_download_apart_from_the_cards(client):
    user_id, b = _arranged(client, "1")
    _upload(client, b, pocket=4, art_by="Misty", found_on="https://www.pokeos.com/archive/art/123")
    got = client.get(f"/collection/binders/{b}/pictures.csv")
    assert got.status_code == 200 and "Art by" in got.text
    assert "Page,1,5,1 pocket,Picture file,,Misty,https://www.pokeos.com/archive/art/123" in got.text
    assert "Misty" not in client.get(f"/collection/binders/{b}/export.csv").text.split("\n", 1)[1]
    assert client.get("/collection/binders/999/pictures.csv").status_code == 404


def test_size_comes_from_tapping_the_far_corner_and_a_picture_can_be_cropped(client):
    user_id, b = _arranged(client, "1", "2")
    sheet = client.get(f"/collection/binders/{b}/pictures?pocket=4&tab=yours").text
    assert 'data-bpic-corner' in sheet and 'value="2x2"' in sheet and 'value="1x1" checked' in sheet
    assert 'data-bpic-crop' in sheet and 'name="crop"' in sheet
    _upload(client, b, pocket=4, size="2x2", crop="0.25,0,0.5,1")  # far corner: the pocket right of and below
    top = binder_pockets.rows(main.conn, b)[4]
    assert (top["cols"], top["rows"]) == (2, 2) and binder_pockets.rows(main.conn, b)[8]["picture_id"] == top["picture_id"]
    from PIL import Image
    name = main.conn.execute("SELECT file FROM binder_pictures").fetchone()[0]
    with Image.open(binder_pictures.path_of(name)) as im:
        assert im.size == (20, 56)  # half the width of the 40 x 56 picture, all of its height
    assert binder_pictures.crop_box("nonsense") is None and binder_pictures.crop_box("0.9,0,0.5,1") is None
    page = client.get(f"/collection/binders/{b}/pictures/size?pocket=8").text  # any pocket of it opens its top-left
    assert 'value="2x2" checked' in page and 'name="pocket" value="4"' in page
    client.post(f"/collection/binders/{b}/pictures/size", data={"pocket": "4", "size": "1x2"})
    top = binder_pockets.rows(main.conn, b)[4]
    assert (top["cols"], top["rows"]) == (1, 2)
    r = client.get(f"/collection/binders/{b}/pictures/size?pocket=0")  # no picture there: back to Arrange, said plainly
    assert r.status_code == 200 and "Not Found" not in r.text and "isn&#39;t there any more" in r.text


def test_a_lost_pocket_goes_back_to_arrange_not_a_bare_not_found(client):
    user_id, b = _arranged(client, "1")
    r = client.get(f"/collection/binders/{b}/pictures?pocket=-1&tab=yours&error=Paste+or+upload+a+picture+first.")
    assert r.status_code == 200 and "Not Found" not in r.text and "Paste or upload a picture first." in r.text
    r = client.post(f"/collection/binders/{b}/pictures", data={"size": "1x1"})  # no pocket, no photo
    assert r.status_code == 200 and "Not Found" not in r.text


def test_deleting_a_binder_deletes_its_picture_files(client):
    user_id, b = _arranged(client, "1")
    client.post(f"/collection/binders/{b}/pictures", data={"cover": "1"}, files={"photo": ("a.png", _png(), "image/png")})
    files = [r[0] for r in main.conn.execute("SELECT file FROM binder_pictures")]
    assert files and binder_pictures.path_of(files[0])
    client.post(f"/collection/binders/{b}/delete")
    assert not main.conn.execute("SELECT 1 FROM binder_pictures").fetchone() and binder_pictures.path_of(files[0]) is None
