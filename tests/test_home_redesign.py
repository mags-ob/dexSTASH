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
    for role in ("--c-dark", "--on-dark", "--c-second", "--c-light"):
        assert f"var({role})" in CSS
    for mode in ("light", "dark"):
        r = themes.with_roles(themes.BULBASAUR, mode)
        dark = themes._rgb(r.get("dark") or "#1f4747")
        on_dark = themes._rgb(r.get("on_dark") or "#ffffff")
        assert themes.contrast(on_dark, dark) >= 4.5
        assert themes.contrast(themes._mix(on_dark, dark, .8), dark) >= 4.5  # the header's softer text (--soft)
        assert themes.contrast(r["on_second"], r["second_bg"]) >= 4.5  # the second colour with its text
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
    assert 'class="vchart"' not in page and "The chart fills in each night" not in page  # #125: her pick, no note either


def test_recently_added_is_a_grid_below_movers(client, monkeypatch):  # AC4
    _moved(client, monkeypatch)
    page = _content(client.get("/").text)
    grid = page.split('<div class="rgrid">', 1)[1].split("</section>", 1)[0]
    assert grid.count('<a href="/cards/') == 2 and "$5.00" in grid and "by misty" in grid  # price and who added it
    assert ".home-cols .movers, .home-cols .review-sec { order:-1; }" in CSS  # on a phone Today's movers sits above Recently added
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


def test_no_new_database_step():  # AC8: #153 added none (28 was dexGRID's); later issues add their own (#110: 29, #59: 30-31)
    assert db.STEPS[27] == (28, db._step_28) and db.LATEST >= 29


def test_history_rows_feed_home_chart(client, monkeypatch):  # AC3: the same history the Value page reads
    _moved(client, monkeypatch)
    _history([("t1-1", 3.0, 20), ("t1-2", 2.5, 20)])
    home_page = client.get("/?range=1m").text
    value_page = client.get("/value?range=1m").text
    points = re.findall(r'<polyline class="line" points="([^"]+)"', home_page)
    assert points and len(points[0].split()) == len(re.findall(r'<polyline class="line" points="([^"]+)"', value_page)[0].split())


# Design-audit fixes that joined #153 (plan file, "Added 14 Dec 2026").

def test_home_links_use_ink_and_update_prices_has_its_own_icon(client, monkeypatch):
    _moved(client, monkeypatch)
    rules = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    for link in (".home-h a {", ".getting-started li a {", ".rn-notice .rn-read {"):  # text links: --ink (4.5:1), not --accent
        assert "color:var(--ink)" in rules.split(link, 1)[1].split("}", 1)[0]
    assert "min-height:24px" in rules.split(".home-h a {", 1)[1].split("}", 1)[0]  # See all is tall enough to tap
    assert "-webkit-line-clamp:2" in rules.split(".tile .one {", 1)[1].split("}", 1)[0]  # tile labels wrap to two lines
    page = client.get("/").text
    button = page.split('<button class="upd"', 1)[1].split("</button>", 1)[0]
    assert "M12 3v18" in button  # the dollar icon, not Refresh this page's arrow


def test_sign_in_and_password_fields_have_labels(client):
    page = client.get("/setup").text
    assert '<label class="fld">Setup code<input name="code"' in page and '<label class="fld">Username<input name="username"' in page
    _setup_with_set(client)
    page = client.get("/account").text
    assert '<label class="fld">Current password<input name="current"' in page
    assert 'placeholder="Username" aria-label="Username"' in page  # the short admin rows keep placeholders, with a label
    client.post("/logout")
    page = client.get("/login").text
    assert '<label class="fld">Password<input name="password"' in page and 'placeholder="Password"' not in page


def test_small_text_and_tap_sizes():
    static = Path(main.__file__).with_name("static") / "css"
    base = (static / "base.css").read_text()
    assert "::placeholder { color:var(--muted); opacity:1; }" in base
    assert "@media (max-width: 419px) { .stash-tabs a { font-size:13px; } }" in base
    assert "font-size:max(.86em, 11px)" in base and "min-height:24px" in base.split(".pkline {", 1)[1].split("}", 1)[0]
    chases = (static / "chases.css").read_text()
    assert ".mv { font-size:12px;" in chases and "min-height:24px" in chases.split(".dl-link {", 1)[1].split("}", 1)[0]
    assert "font-size:11px" not in (Path(main.__file__).with_name("templates") / "chases.html").read_text()


def test_home_and_my_stash_have_their_styles_and_tab_bar_before_any_script(client):
    """#125 L4: on a phone, content jumped and showed through the tab bar while Home and My Stash loaded, because
    their stylesheets sat in the page and the tab bar after the scripts. Now every style is in the head, before any
    script, with the page's colour from the first byte, and the tab bar comes before the content."""
    _setup_with_set(client)
    for path, own in (("/", "css/home.css"), ("/collection", "css/collection.css")):
        page = client.get(path).text
        head, body = page.split("</head>", 1)
        assert '<meta name="color-scheme" content="dark">' in head and "html { background:var(--bg, #111113)" in head
        assert own in head and own not in body
        assert head.index("css/base.css") < head.index(own) < head.index("<script")
        assert body.index('<nav class="tabs"') < body.index("<main") < body.index("js/base-2.js")  # bar before content


def test_chases_dexgrid_and_find_have_their_styles_in_the_head(client):
    """Chases, its See all pages, dexGRID and Find load their own stylesheet in the head too, like Home and My Stash,
    so they don't paint before their styles."""
    _setup_with_set(client)
    for path, own in (("/chases", "css/chases.css"), ("/chases/cards", "css/chases.css"), ("/grid", "css/grid.css"),
                      ("/search", "css/search.css")):
        head, body = client.get(path).text.split("</head>", 1)
        assert own in head and own not in body, path
        assert head.index("css/base.css") < head.index(own) < head.index("<script"), path


def test_scan_tab_is_marked_on_scan_pages(client, monkeypatch):
    """#125 L5: the Scan tab's own class and the current-tab class were two class attributes, so the browser dropped
    the second and Scan never looked selected. Now it has one class attribute, and the circle takes the theme's second
    colour (same size)."""
    monkeypatch.setattr(web, "SCANNER_MODE", "inside")
    _setup_with_set(client)
    assert re.search(r'<a href="/scans" class="scan-tab on" aria-current="page">', client.get("/scans").text)
    home = client.get("/").text
    assert '<a href="/scans" class="scan-tab">' in home and 'class="scan-tab" class=' not in home
    css = (Path(main.__file__).parent / "static/css/base.css").read_text()
    assert ".tabs > a.scan-tab.on .scan-fab { background:var(--own); color:var(--own-on);" in css


def test_every_tap_shows_a_pressed_look():
    """#125 L6: taps react at once. iPhone only shows :active on pages that listen for touches, so base-2.js listens,
    and marks what you touch (ds-pressed) for a beat, in the theme colour: buttons, chips and tiles press in under a
    theme wash and ring, tabs get the theme pill, links and rows the theme tint."""
    static = Path(main.__file__).parent / "static"
    js = (static / "js/base-2.js").read_text()
    assert 'addEventListener("touchstart"' in js and 'classList.add("ds-pressed")' in js and '"pointercancel"' in js
    css = (static / "css/base.css").read_text()
    assert "button.ds-pressed" in css and ".tile.ds-pressed" in css and "outline:2px solid var(--accent)" in css
    assert ".tabs a.ds-pressed" in css and "a.ds-pressed, summary.ds-pressed" in css


def test_theme_sprite_is_bigger_with_its_colours_and_review_comes_first():
    """#125 L7, L8: a 96 px theme sprite with its colour swatches and no "today's Pokémon" label; on a phone Cards to
    review sits with Today's movers, above Recently added."""
    root = Path(main.__file__).parent
    home = (root / "templates/home.html").read_text()
    tile = home.split('<a class="poke-tile"', 1)[1].split("</a>", 1)[0]
    assert 'width="96" height="96"' in tile and "home_theme.swatches" in tile and "today's Pokémon" not in tile
    assert 'class="review-sec" aria-label="Cards to review"' in home
    css = (root / "static/css/home.css").read_text()
    assert ".home-cols .movers, .home-cols .review-sec { order:-1; }" in css and ".poke-tile img { width:96px" in css


def test_tab_bar_is_put_back_on_the_bottom():
    """#125 L14: iOS 26 (Safari and apps on its engine, such as DuckDuckGo) can leave the tab bar stuck part way up
    after its own bar hides or the keyboard closes. base-2.js measures the visible screen after scrolls and resizes
    and moves the bar back down, never up, and leaves it alone while typing or zoomed in."""
    js = (Path(main.__file__).parent / "static/js/base-2.js").read_text()
    assert 'document.querySelector("nav.tabs")' in js and "Math.max(vv.offsetTop + vv.height, window.innerHeight)" in js
    assert "gap < 2 || gap > 240 || vv.scale > 1.01 || typing()" in js and "translateY(${gap}px)" in js
    assert 'vv.addEventListener(t, soon)' in js and '"focusout"' in js



def test_header_curve_shows_when_scrolling_and_nothing_peeks_around_it():
    """#125: the top bar is curved on Home too (the header fills in behind it at the top of the page), and sticky
    bars under it (Find's search, a set's filters) carry their background up behind its curve."""
    static = Path(main.__file__).parent / "static/css"
    home = (static / "home.css").read_text()
    assert "body:has(.home-field) .top { border-radius:0; }" not in home and ".home-field::before" in home
    assert ".find-bar::before" in (static / "search.css").read_text()
    assert ".sticky-block::before" in (static / "base.css").read_text()


def test_room_between_the_pokemon_and_the_price():
    """#125: the theme Pokémon's tile keeps clear space above the collection's value."""
    css = (Path(main.__file__).parent / "static/css/home.css").read_text()
    assert "padding-top:4px; margin-bottom:18px;" in css


def test_theme_sprite_stands_on_a_pixel_shadow():
    """#125: the theme Pokémon's sprite stands on a small pixel-art shadow."""
    css = (Path(main.__file__).parent / "static/css/home.css").read_text()
    assert ".pk-stage::before" in css and "shape-rendering='crispEdges'" in css
    assert '<span class="pk-stage"><img src="{{ home_theme.sprite }}"' in (Path(main.__file__).parent / "templates/home.html").read_text()


def test_scan_circle_stays_centred_when_pressed():
    """#172: tapping the raised Scan circle didn't keep it in place on iPhone. It is centred without a transform, the
    Scan tab doesn't shrink as a whole when pressed, and only the circle presses in, in place."""
    css = (Path(main.__file__).parent / "static/css/base.css").read_text()
    fab = re.search(r"\.tabs \.scan-fab \{([^}]*)\}", css).group(1)
    assert "left:calc(50% - 26px)" in fab and "translate" not in fab
    assert ".tabs > a.scan-tab:active, .tabs > a.scan-tab.ds-pressed { transform:none; background:none; }" in css
    assert ".tabs > a.scan-tab.ds-pressed .scan-fab { transform:scale(.94);" in css


# #186: Home and the card page polished.

def _rule(css: str, selector: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S).split(selector + " {", 1)[1].split("}", 1)[0]


def test_empty_movers_message_and_titles_line_up():  # #186 AC1, AC3
    assert "display:flow-root" in _rule(CSS, "\n.rows")  # without it the message's margins fall outside the panel
    assert "margin:24px 0 8px" in _rule(CSS, ".home-h")


def test_range_buttons_show_with_the_chart(client, monkeypatch):  # #186 AC2
    _moved(client, monkeypatch)
    buttons = 'aria-label="Chart range"'
    for key in web.worth.RANGE_LABELS:  # two days of history: every range has a chart and the buttons
        page = client.get(f"/?range={key}").text
        assert buttons in page and 'class="vchart"' in page, key
    for days_ago, shown in ((0, False), (-1, True)):  # one day: neither; -1: saved after midnight UTC, still today here
        main.conn.execute("DELETE FROM price_snapshots")
        _history([("t1-1", 5.0, days_ago)])
        page = client.get("/").text
        assert (buttons in page) is ('class="vchart"' in page) is shown, days_ago


def test_home_text_is_no_heavier_than_700():  # #186 AC4
    assert max(int(w) for w in re.findall(r"font-weight:(\d+)", CSS)) <= 700


def test_update_prices_is_quiet_and_reads_well():  # #186 AC5
    rule = _rule(CSS, "\n.upd")
    assert "color-mix(in srgb, var(--on-dark) 12%, var(--c-dark))" in rule and "color:var(--on-dark)" in rule
    for accent in ("#399494", "#f8d030", "#ffffff", "#e61956", "#2f63c9", "#1d1d1f"):
        for dark_mode in (False, True):
            r = themes.roles({"accent": accent}, [], dark_mode)
            dark, on_dark = themes._rgb(r["dark"]), themes._rgb(r["on_dark"])
            assert themes.contrast(on_dark, themes._mix(on_dark, dark, .12)) >= 4.5, accent


def test_card_price_has_no_box_and_its_buttons_match():  # #186 AC6
    base = (Path(main.__file__).with_name("static") / "css" / "base.css").read_text()
    box = _rule(base, ".cv-pricebox")
    assert "border" not in box and "background" not in box
    assert "justify-content:center" in _rule(base, ".cv-more > summary")
    assert "font-weight:600" in _rule(base, ".cv-acts button")
