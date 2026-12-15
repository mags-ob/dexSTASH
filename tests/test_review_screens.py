"""#124: screens, wording and accessibility from the whole-app review, and Find loading more on scroll (#123 E1).
Checked against the mockups in docs/specs/wireframes/review-screens/."""
import re
from datetime import datetime, timezone
from pathlib import Path

import httpx
from PIL import Image

from app import activity, main, search, themes, web
from test_app import _setup_with_set, client  # noqa: F401
from test_review_fixes import ManyCards
from test_round8 import _shared_binder, _visitor
from conftest import data_pages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "css" / "base.css").read_text()


def _css_vars(selector_start: str, text: str = CSS) -> dict:
    block = text[text.index(selector_start):]
    block = block[:block.index("}")]
    return dict(re.findall(r"--([\w-]+):(#[0-9a-f]{6})", block))


# --- U1, PR4: text that passes 4.5:1, in both modes and any theme ---------------------------------------------------

def test_grey_and_accent_text_pass_on_their_backgrounds():
    light, dark = _css_vars(":root {"), _css_vars(":root[data-mode=dark] {")
    c = lambda a, b: themes.contrast(themes._rgb(a), themes._rgb(b))  # noqa: E731
    assert c(light["muted"], light["bar"]) >= 4.5 and c(dark["muted"], dark["bar"]) >= 4.5  # tabs on the grey switch
    assert c(light["ink"], light["c-chip"]) >= 4.5 and c(dark["ink"], dark["c-chip"]) >= 4.5  # selected chips and tabs
    assert c(light["ok"], light["bg"]) >= 4.5


def test_every_theme_works_out_accent_text_that_passes_on_its_tint(tmp_path):
    for colour in [(57, 148, 148), (250, 214, 30), (230, 25, 86), (120, 80, 200), (90, 200, 90), (40, 40, 160)]:
        img = Image.new("RGBA", (40, 40), colour + (255,))
        img.paste((30, 30, 30, 255), (0, 30, 40, 40))
        colours = themes.palette(img)
        for mode in ("light", "dark"):
            drawn = themes.with_roles(colours, mode)
            assert themes.contrast(themes._rgb(drawn["ink"]), themes._rgb(drawn["chip"])) >= 4.5, (colour, mode)


# --- U2: things to tap are at least 24 px --------------------------------------------------------------------------

def test_range_chips_and_tag_buttons_are_big_enough_to_tap():
    assert ".rchips .chip { min-height:32px; min-width:44px;" in CSS
    assert "all:unset; cursor:pointer; width:24px; height:24px;" in CSS
    assert "min-width:24px; min-height:24px; }" in CSS  # the tag's own link


# --- U3, U4, U5, F5: what screen readers and keyboards get ------------------------------------------------------------

def test_the_import_file_box_has_a_label(client):
    _setup_with_set(client)
    assert 'type="file" name="file" accept=".csv,text/csv" required aria-label="CSV file"' in client.get("/imports").text


def test_the_binder_pages_scroller_shows_its_focus_ring():
    css = (ROOT / "app" / "static" / "css" / "binder-pages.css").read_text()
    assert ".bp-pages:focus-visible { outline:2px solid var(--accent)" in css


def test_light_or_dark_is_a_pair_of_real_radio_buttons(client):
    _setup_with_set(client)
    page = client.get("/account").text
    form = page[page.index('action="/account/mode"'):]
    form = form[:form.index("</form>")]
    assert 'role="radiogroup"' not in form and "<legend" in form
    assert form.count('type="radio" name="mode"') == 2 and 'value="dark" data-autosubmit checked' in form
    assert client.post("/account/mode", data={"mode": "light"}, follow_redirects=False).status_code == 303
    assert 'value="light" data-autosubmit checked' in client.get("/account").text


def test_find_pictures_dont_repeat_the_name_under_them(client):
    _setup_with_set(client)
    tile = web.templates.env.from_string('{% from "_macros.html" import tile %}{{ tile("/cards/x", pics, "Pikachu", "25") }}')
    html = tile.render(pics=[["/pic.webp", ""]])
    assert '<img src="/pic.webp"' in html and ' alt=""' in html and '<span class="n">Pikachu</span>' in html
    big = web.templates.env.from_string('{% from "_macros.html" import card_picture %}{{ card_picture(pics, "Pikachu", "25", big=True) }}')
    assert 'alt="Pikachu"' in big.render(pics=[["/pic.webp", ""]])  # with no name under it, the picture keeps it


# --- M3, M7: Value and Add by hand --------------------------------------------------------------------------------

def test_value_says_where_its_history_starts_once(client):
    _setup_with_set(client)
    page = client.get("/value").text
    assert "<h1>Value" in page or ">Value<" in page
    assert page.count("fills in each night") == 1 and "Price history starts" not in page
    assert "isn&#39;t counted as a rise" not in page and "isn't counted as a rise" not in page


def test_add_by_hand_has_a_short_title(client):
    _setup_with_set(client)
    page = client.get("/cards/new").text
    assert "Add by hand" in page and "Add a card by hand" not in page


# --- M4, SC2, PR2, P9: shorter words ---------------------------------------------------------------------------

def test_the_import_intro_is_short(client):
    _setup_with_set(client)
    assert ("Upload a CSV of your collection. You'll check the matches before anything changes. "
            "Importing again only adds what's new.") in client.get("/imports").text


def test_the_scanning_off_notice_is_short():
    assert web.SCANNING_OFF == ("Reading photos is off. Your photos are kept and read once an admin turns scanning on "
                                "in Data sources.")


def test_each_data_sources_about_is_short_and_links_to_the_guide(client):
    _setup_with_set(client)
    page = data_pages(client)
    abouts = re.findall(r'<details class="ds-about"><summary>About</summary>(.*?)</details>', page, re.S)
    assert len(abouts) == 8  # #110: Price sources has one; the Activity log is a row on the list, with none
    for about in abouts:
        assert 'href="https://github.com/mags-ob/dexSTASH/blob/main/docs/data-sources.md#' in about
        words = len(re.sub(r"<[^>]+>", " ", about).split())
        assert words <= 60, about
    anchors = set(re.findall(r"data-sources\.md#([\w-]+)", page))
    guide = (ROOT / "docs" / "data-sources.md").read_text()
    headings = {re.sub(r"[^\w -]", "", h).strip().lower().replace(" ", "-") for h in re.findall(r"^## (.+)$", guide, re.M)}
    assert anchors <= headings


def test_the_activity_log_calls_the_web_server_by_its_name(tmp_path):
    (tmp_path / "app.log").write_text("2030-01-01T00:00:00Z INFO uvicorn.error: Application startup complete.\n")
    [entry] = activity.read(1, folder=tmp_path, now=datetime(2030, 1, 1, 0, 30, tzinfo=timezone.utc))
    assert entry["text"] == "Web server: Application startup complete."


# --- M5: the Pokémon picker comes when its sheet opens --------------------------------------------------------------

def test_the_pokemon_list_isnt_sent_with_the_page(client, monkeypatch):
    _setup_with_set(client)
    for url in ("/account", "/chases"):
        page = client.get(url).text
        assert "data-ps-grid" in page and '"Bulbasaur"]' not in page and '"sw":' not in page
    monkeypatch.setattr(web, "_species_choices", lambda: [[25, "Pikachu"]])
    reply = client.get("/account/pokemon-choices")
    assert reply.json()["all"] == [[25, "Pikachu"]] and "sw" in reply.json()
    client.post("/logout")
    assert client.get("/account/pokemon-choices", follow_redirects=False).status_code in (303, 401)


# --- M6, F3, F4: small phones ------------------------------------------------------------------------------------

def test_small_phones_stack_spending_and_the_set_sort_switch():
    spending = (ROOT / "app" / "static" / "css" / "spending.css").read_text()
    assert "@media (max-width:359px)" in spending and ".sp-before { grid-template-columns:1fr; }" in spending
    assert "@media (max-width:359px) { .set-top { flex-direction:column;" in CSS


def test_a_set_with_no_logo_shows_its_code_once(client):
    _setup_with_set(client)
    set_id = main.conn.execute("SELECT set_id FROM sets").fetchone()[0]
    main.conn.execute("UPDATE sets SET logo_url = NULL, symbol_url = NULL")
    main.conn.commit()
    page = client.get(f"/sets/{set_id}").text
    intro = page[page.index('class="set-intro"'):]
    intro = intro[:intro.index("</div></div>") if "</div></div>" in intro else intro.index("set-top")]
    code = re.search(r"<b>([^<]+)</b>", intro).group(1)
    assert intro.count(code) == 1


# --- SH3, SH4: shared binders ------------------------------------------------------------------------------------

def test_shared_pages_follow_the_visitors_light_or_dark_setting():
    base = (ROOT / "app" / "templates" / "public_base.html").read_text()
    css = (ROOT / "app" / "static" / "css" / "public-base.css").read_text()
    assert 'data-mode="dark"' not in base and "@media (prefers-color-scheme: dark)" in css
    assert "background:var(--btn); color:#fff;" in css
    assert themes.contrast(themes._rgb("#2e7d7d"), themes.WHITE) >= 4.5 and "--btn:#2e7d7d" in css


def test_a_shared_card_opened_in_its_own_tab_gets_the_whole_page(client):
    _setup_with_set(client)
    _, _, _, token, code = _shared_binder(client)
    v = _visitor()
    v.post(f"/b/{token}/code", data={"code": code})
    whole = v.get(f"/b/{token}/card/t1-1").text
    assert whole.startswith("<!doctype html>") and "public-base.css" in whole and "Back to the binder" in whole
    part = v.get(f"/b/{token}/card/t1-1", headers={"X-Card-Part": "1"}).text
    assert not part.lstrip().startswith("<!doctype") and "data-close" in part


# --- E1 (#123): Find checks more cards as you scroll --------------------------------------------------------------

def _many(monkeypatch):
    api = ManyCards()
    monkeypatch.setattr(web, "api_for", lambda lang: api)
    monkeypatch.setattr(web, "api", api)
    return api


def _last_page(client) -> str:
    """Find's results for a filtered search, scrolled to the end: the first page and every next one."""
    page = client.get("/search?q=pikachu&lang=en&rarity=Rare").text
    first = page
    assert "Checking more cards…" not in first  # not before the cards already found have all shown
    while (nxt := re.search(r'hx-get="(/search/more\?[^"]+)"', page)):
        page = client.get(nxt.group(1).replace("&amp;", "&")).text
        first += page
    return first


def test_a_capped_search_checks_more_cards_as_you_scroll(client, monkeypatch):
    _setup_with_set(client)
    api = _many(monkeypatch)
    page = _last_page(client)
    assert "Checking more cards…" in page and "deeper=2" in page and len(api.asked) == search.MAX_DETAILS
    step = re.search(r'hx-get="(/search\?[^"]*deeper=2[^"]*)"', page).group(1).replace("&amp;", "&")
    shown = re.findall(r'href="/preview/en/(big-\d+)', page)
    more = client.get(step).text
    added = re.findall(r'href="/preview/en/(big-\d+)', more)
    assert added and not set(added) & set(shown)  # only cards that weren't showing
    assert not more.lstrip().startswith("<!doctype") and "72 of 96" in more  # 24 new now, the rest as you scroll
    assert len(api.asked) == 3 * search.MAX_DETAILS  # 96, then 192 (the fake keeps no saved replies; TCGdex's client does)
    rest = client.get(re.search(r'hx-get="(/search/more\?[^"]+)"', more).group(1).replace("&amp;", "&")).text
    assert "deeper=3" in rest  # and the next step after those


def test_a_step_that_fails_offers_to_try_again(client, monkeypatch):
    _setup_with_set(client)
    _many(monkeypatch)
    page = _last_page(client)
    step = re.search(r'hx-get="(/search\?[^"]*deeper=2[^"]*)"', page).group(1).replace("&amp;", "&")

    class Refusing:
        def __getattr__(self, name):
            def fail(*args, **kwargs):
                raise httpx.ConnectError("no")
            return fail
    monkeypatch.setattr(web, "api_for", lambda lang: Refusing())
    monkeypatch.setattr(web, "api", Refusing())
    more = client.get(step).text
    assert "Try again" in more and "data-deeper" in more
