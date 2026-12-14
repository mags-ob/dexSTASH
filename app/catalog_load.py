"""The whole card catalog (#125): every set and card of English and the languages you use, downloaded once.

Find's card catalog (card_index) already fetched every set of a language you searched in. It now keeps each set
and its cards' details whole (index_sets, index_cards.detail), in the catalog file that backups skip, so a set is
copied into the main file with no download (catalog.copy_set) when you open or add one of its cards. The main file
keeps only the sets someone keeps a card from; the others go each night (drop_unkept_sets) and come back from the
catalog when opened again.

The download is the card catalog's own job, one language at a time, at the background pace every request to
TCGdex keeps (sites.wait_turn), so pages never wait. Japanese and Taiwan sets have no GraphQL, so their cards come
one by one: a first download of those takes a few hours. It carries on after a restart, and Data sources can pause it.
"""
import logging
import sqlite3

from . import card_index, db
from .tcgdex import LANGUAGES

log = logging.getLogger("dexstash.catalog")


def languages(conn: sqlite3.Connection) -> list[str]:
    """English and the languages you use: of the sets stored here (cards you have, chase, opened) and of the
    languages searched in Find. Mainland Chinese sets come from their own list (chinese.py), not TCGdex, so zh-cn is
    never downloaded here."""
    used = {r[0] for r in conn.execute("SELECT DISTINCT language FROM sets")} | set(card_index.languages(conn))
    return ["en"] + sorted(lang for lang in used if lang in LANGUAGES and lang not in ("en", "zh-cn"))


def start_all(conn: sqlite3.Connection, api_for) -> list[str]:
    """Start (or carry on) the download of every language that isn't whole yet. Returns the languages started."""
    if not card_index.enabled() or card_index.paused(conn):
        return []
    started = []
    for lang in languages(conn):
        if not whole(conn, lang) and card_index.start(api_for(lang), priority=1):
            started.append(lang)
    return started


def whole(conn: sqlite3.Connection, lang: str) -> bool:
    """Every set of the language is here with its details."""
    listed = _listed(conn, lang)
    have = conn.execute("SELECT COUNT(*) FROM index_sets WHERE lang = ? AND name IS NOT NULL", (lang,)).fetchone()[0]
    return bool(listed) and have >= listed and not card_index.to_fill(conn, lang)


def _listed(conn, lang: str) -> int | None:
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (f"catalog_listed:{lang}",)).fetchone()
    return int(row[0]) if row and str(row[0]).isdigit() else None


def set_paused(conn: sqlite3.Connection, on: bool) -> None:
    with db.transaction(conn):
        conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('catalog_paused', ?)", ("1" if on else "0",))


def status(conn: sqlite3.Connection) -> dict:
    """For Data sources › Card sets: each language's sets and cards, whether it's whole, and how far the
    download is ({'langs': [...], 'done': sets, 'total': sets, 'running': bool, 'paused': bool})."""
    from .card_pictures import LANG_NAMES
    running = card_index.building()
    out, done, total = [], 0, 0
    for lang in languages(conn):
        listed = _listed(conn, lang)
        row = conn.execute("SELECT COUNT(*) AS sets, COALESCE(SUM(cards), 0) AS cards FROM index_sets "
                           "WHERE lang = ? AND name IS NOT NULL", (lang,)).fetchone()
        left = card_index.to_fill(conn, lang)
        out.append({"lang": lang, "name": LANG_NAMES.get(lang, lang), "sets": row["sets"], "cards": row["cards"],
                    "listed": listed, "details_left": left, "whole": bool(listed) and row["sets"] >= listed and not left,
                    "running": lang in running})
        done += min(row["sets"], listed or row["sets"])
        total += listed or row["sets"]
    return {"langs": out, "done": done, "total": total, "running": bool(running),
            "paused": card_index.paused(conn), "on": card_index.enabled()}


# Cards the main file keeps their set for: kept for prices (prices.KEPT_SQL; opened ones for a day), pulled from a
# pack, or with a note, so a note on a card nobody keeps isn't deleted with its set.
def _in_use() -> str:
    from . import prices
    return f"{prices.KEPT_SQL} UNION SELECT card_id FROM pulls UNION SELECT card_id FROM notes"


def drop_unkept_sets(conn: sqlite3.Connection) -> int:
    """#125, each night: sets in the main file nobody keeps a card from (stored only because a card was opened),
    which the whole catalog has, so they come back with no download. Never a set with cards added by hand or from
    the mainland Chinese list, or one a purchase names. Returns how many sets went."""
    sets = [r[0] for r in conn.execute(
        f"""SELECT s.set_id FROM sets s
            WHERE NOT EXISTS (SELECT 1 FROM cards c WHERE c.set_id = s.set_id
                              AND (c.id IN ({_in_use()}) OR c.source IS NOT NULL OR c.hand_added_by IS NOT NULL))
              AND s.set_id NOT IN (SELECT set_id FROM purchases WHERE set_id IS NOT NULL)
              AND EXISTS (SELECT 1 FROM index_sets x WHERE x.name IS NOT NULL
                          AND x.lang = s.language AND s.set_id = CASE x.lang WHEN 'en' THEN x.set_id
                                                                 ELSE x.lang || ':' || x.set_id END)""")]
    with db.transaction(conn):
        for set_id in sets:
            for table in ("notes", "prices", "price_snapshots"):
                conn.execute(f"DELETE FROM {table} WHERE card_id IN (SELECT id FROM cards WHERE set_id = ?)", (set_id,))
            conn.execute("DELETE FROM cards WHERE set_id = ?", (set_id,))
            conn.execute("DELETE FROM sets WHERE set_id = ?", (set_id,))
    if sets:
        log.info("%d set%s nobody keeps a card from left the main file (they're in the catalog)",
                 len(sets), "" if len(sets) == 1 else "s")
    return len(sets)
