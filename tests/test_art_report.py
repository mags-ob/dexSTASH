"""#131: "Why these are one art": every card in a card's art, where its picture came from and the rule that joined
it, on the card page and from a copy of a database."""
import math

import numpy as np

from app import art_report, arts, chase, main, pictures, web
from test_app import client  # noqa: F401
from test_match_arts import store  # noqa: F401

DIM = pictures.DIM


def _at(degrees: float) -> np.ndarray:
    """A unit vector at this angle in one plane: two such score cos(the angle between them)."""
    v = np.zeros(DIM, np.float32)
    v[0], v[1] = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return v


# Hop's Snorlax's shape: A~B across languages (0.90), B~C in one language (0.94), but A and C far apart (0.70).
CHAIN = {"en-a": _at(0), "ja:b": _at(25.8), "ja:c": _at(45.7)}


def _chain_cards(artist="GOSSAN"):
    return [{"card_id": "en-a", "lang": "en", "illustrator": artist, "rarity": "Rare", "release_date": "2025-01-01"},
            {"card_id": "ja:b", "lang": "ja", "illustrator": artist, "rarity": "Rare", "release_date": "2025-01-01"},
            {"card_id": "ja:c", "lang": "ja", "illustrator": artist, "rarity": "Illustration Rare", "release_date": "2023-01-01"}]


def test_grouping_notes_each_join_with_its_score_bar_and_rule():
    trace = []
    out = chase.group(_chain_cards(), {}, [], art=CHAIN, trace=trace)
    assert len(out) == 1  # today's rule chains all three into one art
    joins = {(t["a"], t["b"]): t for t in trace}
    assert joins[("ja:b", "ja:c")]["rule"] == "same artist, same language" and joins[("ja:b", "ja:c")]["bar"] == 0.93
    assert joins[("en-a", "ja:b")]["rule"] == "same artist, other language"
    assert all(t["score"] >= t["bar"] for t in trace)
    assert chase.art_rule({"illustrator": "A"}, {"illustrator": "B"}) == (None, "different artists")
    assert chase.art_bar(_chain_cards()[0], _chain_cards()[1]) == chase.OTHER_LANGUAGE_THRESHOLD


def _catalog(cards):
    for lang, card in cards:
        main.conn.execute("""INSERT INTO index_cards (lang, id, set_id, local_id, name, folded, rarity, illustrator, dex_ids)
                             VALUES (?, ?, ?, ?, 'Snorlax', 'snorlax', 'Rare', 'GOSSAN', '[143]')""",
                          (lang, card, card.split("-")[0], card.split("-")[1]))
    main.conn.commit()


def test_the_report_shows_the_chain_and_flags_a_card_far_from_the_cover(client, store):  # noqa: F811
    pictures.index_for("en").put([{"card": "en-a", "set": "en", "key": "https://assets.tcgdex.net/en/x/a"}],
                                 CHAIN["en-a"].reshape(1, DIM), CHAIN["en-a"].reshape(1, DIM))
    pictures.index_for("ja").put([{"card": "ja:b", "set": "ja:b", "key": "https://assets.tcgdex.net/ja/x/b"},
                                  {"card": "ja:c", "set": "ja:c", "key": "https://limitlesstcg.example/c.png"}],
                                 np.stack([CHAIN["ja:b"], CHAIN["ja:c"]]), np.stack([CHAIN["ja:b"], CHAIN["ja:c"]]))
    pictures.index_for("en").save()
    pictures.index_for("ja").save()
    _catalog([("en", "en-a"), ("ja", "b-1"), ("ja", "c-1")])
    main.conn.execute("UPDATE index_cards SET id = 'b' WHERE id = 'b-1'")
    main.conn.execute("UPDATE index_cards SET id = 'c' WHERE id = 'c-1'")
    main.conn.commit()
    assert arts.rebuild(main.conn, names=None) == 3

    report = art_report.explain(main.conn, "en-a")
    assert report["store"] == "all" and report["dex"] == 143 and report["cover"] == "en-a" and not report["changed"]
    rows = {c["card_id"]: c for c in report["cards"]}
    assert list(rows) == ["en-a", "ja:b", "ja:c"]  # walked out from the cover
    assert rows["ja:b"]["via"] == "en-a" and rows["ja:c"]["via"] == "ja:b"  # the chain, step by step
    assert rows["ja:c"]["picture"] == "Limitless" and rows["en-a"]["picture"] == "TCGdex"
    assert rows["ja:c"]["far"] and not rows["ja:b"]["far"]  # 0.70 like the cover, under its 0.885 bar
    text = art_report.text(report)
    assert "ja:c" in text and "like ja:b · same artist, same language (bar 93%)" in text and "far from the cover" in text

    # The sheet loads on its own, with a Copy report button.
    client.post("/setup", data={"code": web.setup_code(), "username": "misty", "password": "pikachu123"})
    page = client.get("/cards/en-a/art-report").text
    assert "Copy report" in page and "⚠" in page and 'id="art-why-text"' in page


def test_a_card_in_no_art_says_so():
    report = art_report.explain(main.conn, "nowhere-1")
    assert report["store"] is None and report["cards"][0]["rule"] == "in no art"
    assert "In no art" in art_report.text(report)


def test_the_replay_takes_other_bars_and_puts_them_back_after(capsys, monkeypatch):
    seen = {}
    monkeypatch.setattr(art_report, "explain", lambda conn, card_id: seen.setdefault(card_id, chase.OTHER_LANGUAGE_THRESHOLD)
                        and {"card_id": card_id, "dex": 1, "store": None, "cover": card_id, "changed": False, "cards": []})
    monkeypatch.setattr(chase, "OTHER_LANGUAGE_THRESHOLD", chase.OTHER_LANGUAGE_THRESHOLD)
    art_report.main(["a-1", "--other-language", "0.95"])
    assert seen == {"a-1": 0.95} and "Why these are one art: a-1" in capsys.readouterr().out


def test_the_shipped_snorlax_fixes_break_the_chain_and_keep_the_twins():
    """#131 AC4, AC5: the keep-apart files in data-fixes/ stop Hop's Snorlax chaining into the 151 Snorlax, while
    each art keeps its other-language twin."""
    import json
    from app import data_fixes
    apart = set()
    for name in json.loads((data_fixes.FOLDER / data_fixes.INDEX).read_text(encoding="utf-8")):
        body = json.loads((data_fixes.FOLDER / name).read_text(encoding="utf-8"))
        if body["type"] == "keep_arts_apart":
            apart |= {frozenset((a, b)) for i, a in enumerate(body["cards"]) for b in body["cards"][i + 1:]}
    cards = [{"card_id": c, "lang": lang, "illustrator": "GOSSAN", "rarity": "Rare", "release_date": "2025"}
             for c, lang in (("sv09-117", "en"), ("ja:SV9-075", "ja"), ("ja:SV2a-181", "ja"), ("zh-tw:SV2a-181", "zh-tw"))]
    art = {"sv09-117": _at(0), "ja:SV9-075": _at(15), "ja:SV2a-181": _at(35), "zh-tw:SV2a-181": _at(35)}
    assert len(chase.group(cards, {}, [], art=art)) == 1  # without the fixes: one chained art
    out = {frozenset(a["cards"]) for a in chase.group(cards, {}, [], art=art, rules=(apart, []))}
    assert frozenset({"ja:SV2a-181", "zh-tw:SV2a-181"}) in out
    assert not any({"sv09-117", "ja:SV2a-181"} <= a or {"sv09-117", "zh-tw:SV2a-181"} <= a for a in out)


def test_an_art_fix_on_catalog_cards_counts_and_groups_that_pokemon_again(client, store):  # noqa: F811
    """#131 AC4: a keep-apart fix naming Japanese and Taiwan catalog cards (ids with a language) is on, and turning
    it on or off groups only that Pokémon's arts again, with no full rebuild."""
    from test_data_fixes import _clear, _fix, _row
    from test_app import _setup_with_set
    _setup_with_set(client)
    _clear()
    v = _at(0)
    pictures.index_for("en").put([{"card": "x09-117", "set": "x09", "key": "https://assets.tcgdex.net/en/a"}],
                                 v.reshape(1, DIM), v.reshape(1, DIM))
    pictures.index_for("ja").put([{"card": "ja:XV2a-181", "set": "ja:XV2a", "key": "https://assets.tcgdex.net/ja/b"}],
                                 v.reshape(1, DIM), v.reshape(1, DIM))
    pictures.index_for("en").save()
    pictures.index_for("ja").save()
    for lang, card in (("en", "x09-117"), ("ja", "XV2a-181")):
        main.conn.execute("""INSERT INTO index_cards (lang, id, set_id, local_id, name, folded, rarity, illustrator, dex_ids)
                             VALUES (?, ?, ?, ?, 'Snorlax', 'snorlax', 'Rare', 'GOSSAN', '[143]')""",
                          (lang, card, card.split("-")[0], card.split("-")[1]))
    main.conn.commit()
    arts.rebuild(main.conn, names=None)
    assert set(arts.members(main.conn, "x09-117")) == {"x09-117", "ja:XV2a-181"}

    data_fixes_mod = __import__("app.data_fixes", fromlist=["x"])
    data_fixes_mod.sync(main.conn, release={"snorlax": _fix("keep_arts_apart", cards=["x09-117", "ja:XV2a-181"])},
                        github={})
    data_fixes_mod.apply(main.conn)
    assert _row("snorlax")["status"] == "on"  # found in the catalog by language and TCGdex id
    assert arts.members(main.conn, "x09-117") == ["x09-117"]  # grouped again straight away
    data_fixes_mod.choose(main.conn, {"snorlax": False})
    assert set(arts.members(main.conn, "x09-117")) == {"x09-117", "ja:XV2a-181"}
