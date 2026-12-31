"""Why these cards are one art (#131): every card in a card's art, where each picture came from, and the rule
that joined it. The card page's sheet, python -m app.art_report and the data fix workbench (#167, flagged) read it.

It groups the card's Pokémon again with the same rule and inputs as the stored arts (a followed Pokémon's with
your fixes, else card_arts), but keeps a note of each join. Reads the database and the fingerprints already made;
no pictures and no other site.
"""

import sqlite3

from . import arts, catalog, chase, data_fixes, tags

# The picture a fingerprint was made from, in plain words, by where it came from.
_SOURCES = (("assets.tcgdex.net", "TCGdex"), ("limitlesstcg", "Limitless"), ("tcgplayer", "TCGplayer"))


def _source(key: str | None) -> str:
    """Where a card's fingerprint picture came from, in plain words."""
    if not key:
        return "no picture"
    if key.startswith("twin:"):
        return "Japanese version"
    if key.startswith("chs:") or key.startswith("/chs-img/"):
        return "Chinese datasets"
    if key == "own":
        return "this Pokémon's pictures"
    for part, label in _SOURCES:
        if part in key:
            return label
    return "another site"


def _details(conn: sqlite3.Connection, card_ids: list[str]) -> dict[str, dict]:
    """card id -> {name, set, number}, from the followed cards, the stored sets, then the card catalog."""
    out: dict[str, dict] = {}
    for cid in card_ids:
        r = conn.execute("SELECT name, set_name, set_code, set_id, number FROM pokemon_cards WHERE card_id = ? LIMIT 1",
                         (cid,)).fetchone()
        if r:
            out[cid] = {"name": r["name"], "set": r["set_name"] or r["set_code"] or r["set_id"], "number": r["number"]}
            continue
        r = conn.execute("SELECT c.name, c.number, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id "
                         "WHERE c.id = ?", (cid,)).fetchone()
        if r:
            out[cid] = {"name": r["name"], "set": r["set_name"], "number": r["number"]}
            continue
        lang = cid.split(":", 1)[0] if ":" in cid else "en"
        r = conn.execute("SELECT name, set_id, local_id FROM index_cards WHERE lang = ? AND id = ?",
                         (lang, catalog.tcgdex_set_id(cid))).fetchone()
        out[cid] = ({"name": r["name"], "set": r["set_id"], "number": r["local_id"]} if r
                    else {"name": None, "set": None, "number": None})
    return out


def _inputs(conn: sqlite3.Connection, card_id: str):
    """(store, dex, cards, whole fingerprints, illustrations, picture sources) for the card's Pokémon, as its stored
    art was made; None when the card is in no art."""
    r = conn.execute("""SELECT a.dex_id FROM art_cards ac JOIN arts a ON a.id = ac.art_id
                        WHERE ac.card_id = ? ORDER BY a.dex_id < 0, a.dex_id LIMIT 1""", (card_id,)).fetchone()
    if r:  # a followed Pokémon's (or artist's) arts, as chase.regroup makes them
        dex = r[0]
        cards = [dict(c) for c in conn.execute(
            "SELECT card_id, lang, illustrator, release_date, rarity FROM pokemon_cards WHERE dex_id = ? AND how <> 'removed'",
            (dex,))]
        missing = [c["card_id"] for c in cards if c["lang"] == "zh-cn" and not c["illustrator"]]
        found = tags.chs_illustrators(conn, missing) if missing else {}
        for c in cards:
            c["illustrator"] = c["illustrator"] or found.get(c["card_id"])
        whole, art = chase.fingerprints(conn, dex, None, art=True)
        sources: dict = {}
        ids = {c["card_id"] for c in cards}
        arts._with_twins(arts._illustrations(ids | {"ja:" + i[6:] for i in ids if i.startswith("zh-tw:")}, sources),
                         sources)
        for cid in art:
            sources.setdefault(cid, "own")
        return "followed", dex, cards, whole, art, sources
    r = conn.execute("SELECT dex_id FROM card_arts WHERE card_id = ?", (card_id,)).fetchone()
    if r:  # every other Pokémon, as arts.rebuild makes them
        dex = r[0]
        cards = arts._cards(conn, arts._names(), only=dex).get(dex, [])
        ids = {c["card_id"] for c in cards}
        sources = {}
        art = arts._with_twins(arts._illustrations(ids | {"ja:" + i[6:] for i in ids if i.startswith("zh-tw:")},
                                                   sources), sources)
        cards = [c for c in cards if c["card_id"] in art]
        return "all", dex, cards, {}, art, sources
    return None


def explain(conn: sqlite3.Connection, card_id: str) -> dict:
    """Why the card's art holds the cards it does: {card_id, dex, store ('followed', 'all' or None), cover,
    cards: [{card_id, lang, name, set, number, artist, rarity, picture, cover_score, via, score, bar, rule,
    far}], changed: the stored art differs from today's grouping}. A card in no art comes back alone."""
    inputs = _inputs(conn, card_id)
    if inputs is None:
        d = _details(conn, [card_id])[card_id]
        lang = card_id.split(":", 1)[0] if ":" in card_id else "en"
        return {"card_id": card_id, "dex": None, "store": None, "cover": card_id, "changed": False,
                "cards": [dict(d, card_id=card_id, lang=lang, artist=None, rarity=None, picture=None, cover_score=None,
                               via=None, score=None, bar=None, rule="in no art", far=False)]}
    store, dex, cards, whole, art, sources = inputs
    trace: list = []
    groups = chase.group(cards, whole, chase.fixes_of(conn, dex), art=art, rules=data_fixes.art_rules(conn), trace=trace)
    return _report(conn, card_id, store, dex, cards, whole, art, sources, groups, trace)


def _report(conn, card_id, store, dex, cards, whole, art, sources, groups, trace) -> dict:
    """One art's report from a grouping already made with trace (explain, flagged)."""
    import numpy as np
    mine = next((g for g in groups if card_id in g["cards"]), None)
    members = list(mine["cards"]) if mine else [card_id]
    cover = mine["cover"] if mine else card_id
    by_id = {c["card_id"]: c for c in cards}
    # Each card's way in: the joins inside the art, walked out from the cover.
    links: dict[str, list[dict]] = {}
    for t in trace:
        if t["a"] in members and t["b"] in members:
            links.setdefault(t["a"], []).append(dict(t, other=t["b"]))
            links.setdefault(t["b"], []).append(dict(t, other=t["a"]))
    via: dict[str, dict] = {cover: {}}
    todo = [cover]
    while todo:
        here = todo.pop(0)
        for t in links.get(here, []):
            if t["other"] not in via:
                via[t["other"]] = dict(t, via=here)
                todo.append(t["other"])
    details = _details(conn, members)
    out = []
    for cid in sorted(members, key=lambda c: (c != cover, list(via).index(c) if c in via else 999, c)):
        c = by_id.get(cid, {"lang": cid.split(":", 1)[0] if ":" in cid else "en"})
        score = None
        if cid in art and cover in art:
            score = round(float(np.dot(art[cid], art[cover])), 3)
        bar = chase.art_bar(c, by_id[cover]) if cid != cover and cover in by_id else None
        v = via.get(cid, {})
        out.append(dict(details[cid], card_id=cid, lang=c.get("lang"), artist=c.get("illustrator"),
                        rarity=c.get("rarity"), picture=_source(sources.get(cid)) if cid in art or cid in whole else None,
                        cover_score=score, via=v.get("via"), score=v.get("score"), bar=v.get("bar"), rule=v.get("rule"),
                        far=cid != cover and score is not None and (bar is None or score < bar)))
    stored = set(arts.members(conn, card_id))
    return {"card_id": card_id, "dex": dex, "store": store, "cover": cover, "cards": out,
            "changed": stored != set(members)}


def flagged(conn: sqlite3.Connection, dexes=None, skip=lambda report: False) -> list[dict]:
    """Every art that looks wrong, worst first (#167's review): an art with a card far from its cover, that came in
    through another card. One grouping per Pokémon, as explain makes it. dexes: only these Pokémon (default: every
    Pokémon in card_arts). skip(report): leave one out (the workbench's "Fine"). Each report also has worst: the
    lowest likeness to the cover among its far cards."""
    if dexes is None:
        dexes = [r[0] for r in conn.execute("SELECT DISTINCT dex_id FROM card_arts ORDER BY dex_id")]
    out = []
    for dex in dexes:
        first = conn.execute("SELECT card_id FROM card_arts WHERE dex_id = ? LIMIT 1", (dex,)).fetchone()
        inputs = _inputs(conn, first[0]) if first else None
        if inputs is None:
            continue
        store, dex, cards, whole, art, sources = inputs
        trace: list = []
        groups = chase.group(cards, whole, chase.fixes_of(conn, dex), art=art, rules=data_fixes.art_rules(conn),
                             trace=trace)
        for g in groups:
            if len(g["cards"]) < 2:
                continue
            report = _report(conn, g["cover"], store, dex, cards, whole, art, sources, groups, trace)
            far = [c["cover_score"] for c in report["cards"] if c["far"]]
            if far and not skip(report):
                report["worst"] = min(far)
                out.append(report)
    return sorted(out, key=lambda r: (r["worst"], r["dex"]))


def pct(x) -> str:
    """A likeness as a percentage, "?" when unknown."""
    return "?" if x is None else f"{x * 100:.1f}%".replace(".0%", "%")


def line(c: dict) -> str:
    """One card's reason in plain words."""
    if c["rule"] == "in no art":
        return "In no art: no other card matched it closely enough, or it has no picture to compare yet."
    if c["via"] is None:
        return "Cover of the art" if c["rule"] is None else c["rule"]
    if c["rule"] == "your fix":
        return f"Joined by your fix, with {c['via']}"
    return f"{pct(c['score'])} like {c['via']} · {c['rule']} (bar {pct(c['bar'])})"


def text(report: dict) -> str:
    """The report as plain text, to copy into an issue or a chat."""
    store = {"followed": "a followed Pokémon's arts", "all": "every Pokémon's arts", None: "no art"}[report["store"]]
    out = [f"Why these are one art: {report['card_id']}",
           f"Pokémon #{report['dex']} · {len(report['cards'])} card{'' if len(report['cards']) == 1 else 's'} · from {store}"]
    if report["changed"]:
        out.append("Note: the stored art differs from today's grouping; it updates on the next Check for updates.")
    for c in report["cards"]:
        out.append("")
        out.append(f"{(c['lang'] or '?').upper()} {c['card_id']} · {c['name'] or '?'} · {c['set'] or '?'} #{c['number'] or '?'}")
        out.append(f"  artist: {c['artist'] or 'unknown'} · rarity: {c['rarity'] or '?'} · picture: {c['picture'] or 'no picture'}")
        out.append(f"  {line(c)}")
        if c["card_id"] != report["cover"]:
            out.append(f"  {pct(c['cover_score'])} like the cover" + (" (far from the cover)" if c["far"] else ""))
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    """Print the report for cards, from a copy of a database, with the bars changed when asked: replaying a rule
    before it ships (#131). Run it on a copy, with its data folder next to it:
    DEXSTASH_DB=/copy/dexstash.db python -m app.art_report sv09-117 ja:SV2a-181 --other-language 0.9"""
    import argparse
    from . import db
    p = argparse.ArgumentParser(description="Why these cards are one art, replayed from a copy of a database.")
    p.add_argument("cards", nargs="+", help="our card ids, such as sv09-117 or ja:SV2a-181")
    for flag, name in (("--same-language", "ART_THRESHOLD"), ("--other-language", "OTHER_LANGUAGE_THRESHOLD"),
                       ("--no-artist", "NO_ARTIST_THRESHOLD"), ("--recolour", "RECOLOUR_THRESHOLD")):
        p.add_argument(flag, type=float, dest=name, help=f"bar instead of {getattr(chase, name)}")
    args = p.parse_args(argv)
    for name in ("ART_THRESHOLD", "OTHER_LANGUAGE_THRESHOLD", "NO_ARTIST_THRESHOLD", "RECOLOUR_THRESHOLD"):
        if getattr(args, name) is not None:
            setattr(chase, name, getattr(args, name))
    conn = db.connect()
    for n, card_id in enumerate(args.cards):
        print(("\n" + "-" * 60 + "\n") * bool(n) + text(explain(conn, card_id)))


if __name__ == "__main__":
    main()
