"""#153: Home redesigned around the theme Pokémon: a header in its dark colour with the value and a chart, the
newest cards as a grid, and today's things below."""
import re
from pathlib import Path

from app import db, grid, home, main, themes, web
from test_app import _entry, _setup_with_set, client  # noqa: F401
from test_round24 import _history, _moved

CSS = (Path(main.__file__).with_name("static") / "css" / "home.css").read_text()


def _content(page: str) -> str:
    """The page between the top bar and the bottom tab bar."""
    return page.split("</header>", 1)[1].split('<nav class="tabs"', 1)[0]


def test_header_holds_value_change_count_update_and_chart(client, monkeypatch):  # AC1
    _moved(client, monkeypatch)
    page = _content(client.get("/").text)
    field = page.split('<section class="home-field"', 1)[1].split("</section>", 1)[0]
    assert "$6.50" in field and "since " in field and '<span class="card-count">2 cards</span>' in field
    assert 'action="/prices/refresh" class="phone-only"' in field and "Update prices" in field
    assert 'class="vchart"' in field and ("Prices updated" in field or "No price update yet" in field)


def test_colours_come_from_theme_roles_and_read_well():  # AC2
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)  # comments name issues (#153)
    hexes = set(re.findall(r"#[0-9a-fA-F]{3,6}\b", rules))
    assert hexes == {"#8ff0b5", "#ffb4ab"}  # only the header's up and down; everything else is a theme role or neutral
    for role in ("--c-dark", "--on-dark", "--c-second", "--on-second", "--c-light"):
        assert f"var({role})" in CSS
    for mode in ("light", "dark"):
        r = themes.with_roles(themes.BULBASAUR, mode)
        dark = themes._rgb(r.get("dark") or "#1f4747")
        on_dark = themes._rgb(r.get("on_dark") or "#ffffff")
        assert themes.contrast(on_dark, dark) >= 4.5
        assert themes.contrast(themes._mix(on_dark, dark, .8), dark) >= 4.5  # the header's softer text (--soft)
        assert themes.contrast(r["on_second"], r["second_bg"]) >= 4.5  # Update prices
        for up_down in ("#8ff0b5", "#ffb4ab"):
            assert themes.contrast(up_down, dark) >= 4.5


def test_chart_uses_value_history_and_ranges(client, monkeypatch):  # AC3
    _moved(client, monkeypatch)
    page = client.get("/").text
    links = re.findall(r'<a href="/\?range=(\w+)"( aria-current="true")?>(\w+)</a>', page)
    assert [(k, label) for k, _, label in links] == [("1m", "1M"), ("3m", "3M"), ("1y", "1Y"), ("all", "All")]
    assert [k for k, on, _ in links if on] == ["3m"]  # the Value page's default
    page = client.get("/?range=1y").text
    assert 'href="/?range=1y" aria-current="true"' in page and 'class="vchart"' in page
    assert 'href="/?range=3m" aria-current="true"' in client.get("/?range=nonsense").text


def test_chart_waits_for_history(client, monkeypatch):  # AC3
    _moved(client, monkeypatch)
    main.conn.execute("DELETE FROM price_snapshots")
    main.conn.commit()
    page = client.get("/").text
    assert 'class="vchart"' not in page and "The chart fills in each night" in page


def test_recently_added_is_a_grid_below_movers(client, monkeypatch):  # AC4
    _moved(client, monkeypatch)
    page = _content(client.get("/").text)
    grid = page.split('<div class="rgrid">', 1)[1].split("</section>", 1)[0]
    assert grid.count('<a href="/cards/') == 2 and "$5.00" in grid and "by misty" in grid  # price and who added it
    assert ".home-cols .movers { order:-1; }" in CSS  # on a phone Today's movers sits above Recently added
    assert ".rgrid a:nth-child(n+7) { display:none; }" in CSS and "repeat(4, minmax(0, 1fr))" in CSS  # 6 on a phone, 8 wide
    assert len(home.recently_added(main.conn, 1)) <= 8


def test_tiles_show_dexgrid_and_top_card(client, monkeypatch):  # AC5
    _moved(client, monkeypatch)
    monkeypatch.setattr(grid, "ready", lambda folder=None: True)  # the Pokémon list is downloaded
    page = _content(client.get("/").text)
    phone = page.split('<div class="tiles">', 1)[1].split("</div>\n", 1)[0]
    wide = page.split('<div class="hf-side">', 1)[1].split("</div>\n", 1)[0]
    for tiles in (phone, wide):
        assert "Most valuable card" in tiles and 'class="tile dg-tile" href="/grid"' in tiles and "Play today's grid" in tiles
    assert page.index('<div class="tiles">') < page.index("Recently added")  # just under the header on a phone
    grid.set_enabled(main.conn, False)
    assert 'href="/grid"' not in _content(client.get("/").text)  # dexGRID off: no tile
    grid.set_enabled(main.conn, True)


def test_cheaper_chase_tile(client, monkeypatch):  # AC5
    _moved(client, monkeypatch)
    monkeypatch.setattr(web.worth, "cheaper_chases", lambda conn, cid: [
        {"card_id": "t1-2", "name": "Ivysaur", "number": "2", "twin_name": None, "set_name": "Test", "now": 1.5, "percent": -25.0}])
    page = _content(client.get("/").text)
    wide = page.split('<div class="hf-side">', 1)[1].split("</div>\n", 1)[0]
    assert "Chase down 25%" in wide and "$1.50" in wide
    assert "Chases that got cheaper" in page and "down 25%" in page


def test_lists_and_states_keep_what_they_do(client, monkeypatch):  # AC6
    _moved(client, monkeypatch)
    page = client.get("/").text
    assert 'href="/value?moves=1d#movers"' in page and 'class="mlist mv-up"' in page
    assert 'action="/release-notes/seen"' not in page  # no notice without an update


def test_no_cards_offers_ways_to_add(client):  # AC6
    _setup_with_set(client)
    page = _content(client.get("/").text)
    assert "No cards yet." in page and 'href="/search"' in page and 'href="/imports"' in page
    assert 'class="vchart"' not in page and "Recently added" not in page


def test_update_prices_is_one_tap_and_shows_updating(client, monkeypatch):  # AC7
    _moved(client, monkeypatch)
    page = client.get("/").text
    assert page.count('<form method="post" action="/prices/refresh"') == 2  # header on a phone, top bar on a wide screen
    monkeypatch.setattr(type(web.updater), "running", property(lambda self: True))
    page = client.get("/").text
    assert page.count("disabled data-updating") == 2 and "Updating prices…" in page and "js/home.js" in page


def test_no_new_database_step():  # AC8
    assert db.LATEST == 28


def test_history_rows_feed_home_chart(client, monkeypatch):  # AC3: the same history the Value page reads
    _moved(client, monkeypatch)
    _history([("t1-1", 3.0, 20), ("t1-2", 2.5, 20)])
    home_page = client.get("/?range=1m").text
    value_page = client.get("/value?range=1m").text
    points = re.findall(r'<polyline class="line" points="([^"]+)"', home_page)
    assert points and len(points[0].split()) == len(re.findall(r'<polyline class="line" points="([^"]+)"', value_page)[0].split())
