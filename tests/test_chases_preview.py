"""#125 L15: Chases shows short previews (2 rows of single cards, 3 rows of Pokémon, 2 rows of artists), each
with a See all page in its own order."""
from datetime import date
from pathlib import Path

from app import chase_pages, chase_preview, main, wants
from app.routes import collection as collection_pages
from test_app import _setup_with_set, client  # noqa: F401

STATIC = Path(main.__file__).with_name("static")


def _fam(*owned):
    return [{"dex_id": i + 1, "name": f"Mon {i + 1}", "arts_owned": n, "arts": 99, "percent": 1, "running": False}
            for i, n in enumerate(owned)]


def test_single_cards_biggest_drop_first():
    items = [{"card_id": c} for c in ("a", "b", "c", "d")]
    moves = {"a": 1.5, "b": -0.5, "d": -4.0}
    assert [w["card_id"] for w in chase_preview.by_drop(items, moves)] == ["d", "b", "a", "c"]


def test_family_score_adds_arts_owned_and_ignores_totals():
    eevee = [dict(f, arts=t) for f, t in zip(_fam(2, 8, 3), (20, 47, 35))]
    assert chase_preview.family_score(eevee) == 13
    small, big = _fam(5), _fam(2, 8, 3)
    assert chase_preview.by_score([small, big]) == [big, small]


def test_daily_mix_changes_by_day_and_keeps_families_whole():
    groups = [_fam(i) for i in range(12)]
    today = chase_preview.daily_mix(groups, 1, date(2026, 12, 14))
    assert today == chase_preview.daily_mix(groups, 1, date(2026, 12, 14))  # the same all day
    assert sorted(map(id, today)) == sorted(map(id, groups))  # every family, none split
    assert any(chase_preview.daily_mix(groups, 1, date(2026, 12, d)) != today for d in (15, 16, 17))


def test_artists_most_owned_first():
    assert [a["n"] for a in chase_preview.by_owned([{"n": 1, "arts_owned": 2}, {"n": 2, "arts_owned": 9}])] == [2, 1]


def test_chases_page_previews_and_see_all(client, monkeypatch):
    uid = _setup_with_set(client)
    for card in ("t1-1", "t1-2"):
        wants.add(main.conn, uid, card, by=uid)
    monkeypatch.setattr(collection_pages.worth, "chase_moves", lambda conn, cid: {"t1-2": -3.0, "t1-1": 1.0})
    eevee, pichu = _fam(2, 8, 3), _fam(20)
    monkeypatch.setattr(collection_pages, "_followed_groups", lambda cid: [pichu, eevee])
    artists = [{"dex_id": -1, "norm": "a", "name": "Few", "arts_owned": 1, "arts": 5, "percent": 20},
               {"dex_id": -2, "norm": "b", "name": "Many", "arts_owned": 7, "arts": 90, "percent": 8}]
    monkeypatch.setattr(chase_pages, "followed_artist_list", lambda conn, cid: [dict(a) for a in artists])

    page = client.get("/chases").text
    singles = page.split("<h2>Single cards</h2>")[1].split("<h2>Pokémon</h2>")[0]
    assert singles.index("/cards/t1-2") < singles.index("/cards/t1-1")  # the drop first
    assert "Biggest price drops first" in singles and 'href="/chases/cards">See all 2' in singles
    assert 'href="/chases/pokemon">See all 4' in page and 'href="/chases/artists">See all 2' in page
    assert 'data-rows="3"' in page and page.count('class="mtile"') == 2
    rest = page.split("<h2>Pokémon</h2>")[1]
    assert 'class="chase-sub' not in rest  # no description under Pokémon or Artists
    assert rest.index("Many") < rest.index("Few")

    cards = client.get("/chases/cards").text
    assert cards.index("/cards/t1-2") < cards.index("/cards/t1-1") and 'href="/chases"' in cards
    assert "/cards/t1-2" not in client.get("/chases/cards", params={"q": "zzz"}).text  # filters apply
    mons = client.get("/chases/pokemon").text
    assert mons.index('data-n="1"') < mons.index('data-n="3"')  # 20 arts owned before the family's 2 + 8 + 3
    assert "data-rows" not in mons and "chase-sub" not in mons  # every family, no score or description
    arts = client.get("/chases/artists").text
    assert arts.index("Many") < arts.index("Few")


def test_previews_stop_after_two_rows_at_3_4_and_6_across():
    css = (STATIC / "css" / "chases.css").read_text()
    for cols in ("repeat(3, minmax(0, 1fr))", "repeat(4, minmax(0, 1fr))", "repeat(6, minmax(0, 1fr))"):
        assert f".chase-cols {{ grid-template-columns:{cols}; }}" in css
    for n in ("n+7", "n+9", "n+13"):
        assert f":nth-child({n}) {{ display:none; }}" in css
    js = (STATIC / "js" / "chases.js").read_text()
    assert "dataset.rows" in js and "t.hidden = at < 0" in js


def test_see_all_is_a_full_tap_target_and_its_arrow_is_not_read_out():
    css = (STATIC / "css" / "chases.css").read_text()
    rule = css.split(".see-all {", 1)[1].split("}", 1)[0]
    assert "min-height:44px" in rule and "margin:-10px -8px" in rule  # 44px to tap; the heading row keeps its size
    assert 'content:" ›" / ""' in css.split(".see-all::after {", 1)[1].split("}", 1)[0]
