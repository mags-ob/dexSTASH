"""#177: the Sections screen. Sections are made and changed by tapping pages on a map of the binder."""

import html
import re
from pathlib import Path

from app import binder_pockets, main
from app.routes import binders as binder_routes
from test_app import client  # noqa: F401  (the client fixture)
from test_binder_pockets import _binder


def _secs(b):
    return [(s["name"], s["first_pocket"] // 9 + 1, (s["first_pocket"] + s["pockets"] - 1) // 9 + 1)
            for s in binder_pockets.sections(main.conn, b)]


def _tap_url(page: str, n: int) -> str:
    """Where tapping page n on the Sections screen goes."""
    m = re.search(rf'<a class="bsx-page[^"]*" href="([^"]+)" data-bsx-tap[^>]*aria-label="Page {n}[,"]', page)
    assert m, f"page {n} has no tap link"
    return html.unescape(m.group(1))


def test_gear_sheet_has_one_sections_row_and_the_map_opens_the_same_screen(client):
    """Criteria 1 and 2: one row in the gear (names, or Add a section), and the Map's button, open Sections."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}?view=pages").text
    gear = page.split('id="binder-gear"')[1]
    assert f'class="bgear-sections" href="/collection/binders/{b}/sections"' in gear and "Add a section" in gear
    assert 'name="first_page"' not in gear  # the old section forms are gone from the gear
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 2, 1, 9, "right")
    binder_pockets.add_section(main.conn, user_id, b, "Johto", 4, 1, 9, "right")
    gear = client.get(f"/collection/binders/{b}?view=pages").text.split('id="binder-gear"')[1]
    assert "Kanto, Johto" in gear
    assert f'href="/collection/binders/{b}/sections">Sections</a>' in client.get(f"/collection/binders/{b}?view=map").text
    shown = client.get(f"/collection/binders/{b}/sections").text
    assert f'href="/collection/binders/{b}">Done</a>' in shown  # Done goes back to the binder


def test_sections_screen_shows_spreads_tabs_and_the_list(client):
    """Criterion 3: each section's name on a tab over its first page, and a list with pages and cards."""
    user_id, b = _binder(client, "1", "2")
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 2, 2, 9, "right")
    page = client.get(f"/collection/binders/{b}/sections").text
    assert page.count('class="bsx-spread"') >= 2 and 'class="bsx-tab"' in page
    assert "Kanto" in page and "Pages 2 and 3 &middot; 0 cards" in page
    assert 'aria-label="Page 2, in Kanto"' in page and 'aria-label="Page 3, in Kanto"' in page
    assert "Tap a page to start a section" in page and "bsx-sheet" not in page


def test_tapping_pages_picks_them_and_adds_a_section(client):
    """Criterion 4: tap a first page, then a last; a page before grows it, a page inside shrinks the end."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}/sections").text
    url = _tap_url(page, 2)
    assert url.endswith("?first=2&last=2")
    page = client.get(url).text
    assert "New section" in page and "Page 2 &middot; 0 cards there now" in page and "Add section" in page
    page = client.get(_tap_url(page, 3)).text  # a later page: the end moves there
    assert "Pages 2 and 3" in page and 'aria-label="Page 3, picked"' in page and ">last</span>" in page
    assert _tap_url(page, 2).endswith("first=2&last=2")  # a page inside shrinks the end back to it
    assert binder_routes._tap(4, 5, 2) == (2, 5) and binder_routes._tap(0, 0, 3) == (3, 3)
    assert binder_routes._tap(2, 5, 3) == (2, 3)
    form = page.split('class="bsx-form"')[1].split("</form>")[0]
    assert 'name="first_page" value="2"' in form and 'name="last_page" value="3"' in form
    r = client.post(f"/collection/binders/{b}/sections", data={"name": "Kanto", "first_page": "2", "last_page": "3"},
                    follow_redirects=False)
    assert r.headers["location"] == f"/collection/binders/{b}/sections"
    assert _secs(b) == [("Kanto", 2, 3)]


def test_a_section_starts_on_a_left_page_as_it_did(client):
    """Tapping a right page first picks from the next left page, the same rule a saved section follows."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}/sections?first=3&last=3").text  # page 3 is the last page shown
    assert "New section" not in page and "starts on a left page" in page
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 4, 1, 9, "right")  # now pages up to 7 show
    page = client.get(f"/collection/binders/{b}/sections?first=5&last=5").text
    assert "Page 6 &middot;" in page  # page 5 is a right page; 6 opens a spread


def test_changing_a_section_on_the_map(client):
    """Criterion 5: tap a section; tap pages to grow or shrink it; rename; Save; Remove keeps its cards."""
    user_id, b = _binder(client, "1")
    binder_pockets.add_section(main.conn, user_id, b, "Kanto", 2, 1, 9, "right")
    sec = binder_pockets.sections(main.conn, b)[0]
    page = client.get(f"/collection/binders/{b}/sections?edit={sec['id']}").text
    assert "Tap pages to change where Kanto starts or ends" in page and 'value="Kanto"' in page
    assert ">Save</button>" in page and 'class="quiet danger">Remove section' in page
    page = client.get(_tap_url(page, 3)).text
    assert "Pages 2 and 3 (was page 2)" in page and f'action="/collection/binders/{b}/sections/{sec["id"]}/edit"' in page
    client.post(f"/collection/binders/{b}/sections/{sec['id']}/edit", data={"name": "Kanto starters", "first_page": "2", "last_page": "3"})
    assert _secs(b) == [("Kanto starters", 2, 3)]
    cards = dict(binder_pockets.rows(main.conn, b))
    client.post(f"/collection/binders/{b}/sections/{sec['id']}/delete")
    assert _secs(b) == [] and dict(binder_pockets.rows(main.conn, b)) == cards


def test_arrows_change_the_order_and_undo_comes_back_to_sections(client):
    """Criterion 6: up and down swap a section with its pages; Undo stays on the Sections screen."""
    user_id, b = _binder(client, "1")
    binder_pockets.add_section(main.conn, user_id, b, "A", 2, 1, 9, "right")
    binder_pockets.add_section(main.conn, user_id, b, "B", 4, 1, 9, "right")
    page = client.get(f"/collection/binders/{b}/sections").text
    assert page.count('class="quiet bsx-arrow"') == 4 and "disabled>&uarr;" in page and "disabled>&darr;" in page
    assert "draggable" not in page
    second = binder_pockets.sections(main.conn, b)[1]
    r = client.post(f"/collection/binders/{b}/sections/{second['id']}/up", follow_redirects=False)
    assert r.headers["location"] == f"/collection/binders/{b}/sections?undo=1"
    assert [n for n, _, _ in _secs(b)] == ["B", "A"]
    page = client.get(r.headers["location"]).text
    assert 'name="to" value="sections"' in page and "Undo" in page
    r = client.post(f"/collection/binders/{b}/undo", data={"to": "sections"}, follow_redirects=False)
    assert r.headers["location"] == f"/collection/binders/{b}/sections"
    assert [n for n, _, _ in _secs(b)] == ["A", "B"]


def test_page_one_can_be_tapped(client):
    """Criterion 7: page 1 is a page like any other on the map (where it may start is #176's rule)."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}/sections").text
    assert _tap_url(page, 1).endswith("?first=1&last=1")


def test_each_sheet_has_one_filled_button(client):
    """Criterion 9: one main button; Cancel is plain; Remove is red words."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}/sections?first=2&last=2").text
    sheet = page.split('class="bsx-sheet"')[1]
    assert sheet.count('class="pop"') == 1 and 'class="btn quiet" href=' in sheet


def test_a_tap_swaps_the_map_in_place(client):
    """PR 181 test: the map, list and sheet sit in one block that a tap swaps in place, so the screen holds still."""
    user_id, b = _binder(client, "1")
    page = client.get(f"/collection/binders/{b}/sections?first=2&last=3").text
    body = page.split('<div id="bsx-body">')[1]
    assert 'class="bsx-map' in body and 'class="bsx-sheet"' in body
    script = (Path(main.__file__).with_name("static") / "js" / "binder-sections.js").read_text()
    assert "bsx-body" in script and "replaceState" in script


def test_tab_bar_hides_while_typing_on_a_phone():
    """PR 181 test: the tab bar doesn't ride up on the keyboard; it hides while a box has focus."""
    static = Path(main.__file__).with_name("static")
    assert "html.kb-up .tabs { display:none; }" in (static / "css" / "base.css").read_text()
    assert 'classList.add("kb-up")' in (static / "js" / "base-2.js").read_text()


def test_pockets_show_card_pictures_and_zoom(client, monkeypatch):
    """PR 181 test: each pocket on the Sections map shows its card's picture; − and + change the size."""
    user_id, b = _binder(client, "1", "2")
    monkeypatch.setattr(main.web.card_pictures, "for_id", lambda conn, card_id, image_url=None: [(f"/p/{card_id}.webp", "")])
    page = client.get(f"/collection/binders/{b}/sections").text
    assert page.count('<span class="bmap-cell card"><img src="/p/') == 2
    assert 'data-bsx-zoom hidden' in page and 'data-zoom="-1"' in page and 'data-zoom="1"' in page
    assert '<img' not in client.get(f"/collection/binders/{b}?view=map").text.split('class="bmap')[1][:200]
