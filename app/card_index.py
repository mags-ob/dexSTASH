"""A local card catalog for Find, search and close matches.

Every card of every TCGdex set in a language, fetched once per set with one GraphQL request (or the set's
list, then each card's details one at a time when GraphQL refuses) and kept in the
catalog file (dexstash-catalog.db, index_sets and index_cards), with a full-text index of names and artists
(index_names, SQLite FTS5 with trigrams, so any part of a name matches as TCGdex's own filter does). Once a
language has every set, TCGdex.search_cards answers from here instead of asking TCGdex, and Find's rarity and
kind filters read the stored rarity instead of fetching cards one by one.

A language is fetched the first time someone searches in it, in the background at low priority (searches and
pages come first). The price update looks again each night: a set TCGdex lists more cards for, and any set not
fetched for INDEX_DAYS, is fetched again. Until a language is complete, searches ask TCGdex as before.
Nothing here has prices; those come from the price tables (stored prices, then TCGCSV's).
"""

import json
import logging
import re
import threading
import time
from datetime import timedelta

from . import clock, db, settings
from .display import fold

log = logging.getLogger("dexstash.index")

PAUSE = 1.0          # seconds between sets, so a first fetch never crowds TCGdex or the NAS
INDEX_DAYS = 60      # a set is fetched again after this, in case TCGdex corrected it
MAX_CARDS = 5000     # one search returns at most this many briefs (TCGdex's own lists are long too)
# More than tcgdex.GRAPHQL_FIELDS: what tells a Pokémon from a Trainer or an Energy. If TCGdex refuses these,
# the set is asked again with the fields it's known to take.
FIELDS = ("id localId name image rarity illustrator dexId types trainerType energyType category hp stage suffix "
          "variants { normal reverse holo firstEdition } variants_detailed { type foil }")
BASIC_FIELDS = "id localId name image rarity illustrator dexId types trainerType"


def enabled() -> bool:
    return settings.on("CARD_INDEX")


def _now() -> str:
    return clock.now()


_conn = None
_conn_lock = threading.Lock()


def _db():
    """The index's own connection (searches run on many threads, so statements take turns)."""
    global _conn
    with _conn_lock:
        if _conn is None:
            _conn = db.SharedConnection(db.connect())
            make_names(_conn)
        return _conn


def forget() -> None:
    """After Rebuild downloaded data: ask again which languages are complete."""
    _complete.clear()


def reset() -> None:
    """Forget the connection and what's known to be complete (tests, Rebuild downloaded data)."""
    global _conn
    with _conn_lock:
        if _conn is not None:
            try:
                _conn.close()
            except Exception:
                pass
        _conn = None
    _complete.clear()


_FTS = None


def make_names(conn) -> bool:
    """The full-text index of names, when this SQLite has FTS5 with trigrams (3.34 and later); else names are
    matched with LIKE, which finds the same cards a little slower."""
    global _FTS
    try:
        conn.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS catalog.index_names USING fts5(
                          folded, artist, lang UNINDEXED, id UNINDEXED, set_id UNINDEXED, tokenize = 'trigram')""")
        _FTS = True
    except Exception as e:
        log.info("no full-text index (%s): names are matched with LIKE", e)
        _FTS = False
    return _FTS


# --- what a card is ---------------------------------------------------------------------------------------

def kind_of(card: dict) -> str | None:
    """'pokemon', 'trainer' or 'energy', from the fields only one kind has (as search.card_kind does)."""
    if card.get("energyType"):
        return "energy"
    if card.get("trainerType"):
        return "trainer"
    if card.get("hp") or card.get("types") or card.get("dexId"):
        return "pokemon"
    from .search import card_kind
    if card.get("category"):
        return card_kind(card)
    return "energy" if card.get("name") and "energy" in fold(card["name"]) else None


# #125: what a set copied from here into the main file needs of each card (catalog.copy_set): its printings, and
# what its automatic tags come from. Attacks, text and prices aren't kept.
DETAIL_KEYS = ("id", "localId", "name", "image", "rarity", "illustrator", "dexId", "types", "trainerType", "energyType",
               "category", "hp", "stage", "suffix", "variants", "variants_detailed")


def _detail(c: dict, full: bool = False) -> str | None:
    """A card's details as kept (DETAIL_KEYS), or None when TCGdex sent no printings (a set list without details).
    full: the card's own reply (fill_details), kept even without printings so it isn't asked again."""
    if not full and not isinstance(c.get("variants"), dict):
        return None
    return json.dumps({k: c[k] for k in DETAIL_KEYS if c.get(k) is not None}, ensure_ascii=False)


def _row(lang: str, set_id: str, c: dict) -> tuple:
    return (lang, c["id"], set_id, str(c.get("localId") or ""), c.get("name") or "", fold(c.get("name")),
            c.get("image"), c.get("rarity"), c.get("illustrator"), kind_of(c),
            json.dumps(c.get("dexId")) if c.get("dexId") else None, _detail(c))


def set_meta(data: dict | None) -> dict:
    """The set itself from TCGdex's set reply, as index_sets keeps it (#125)."""
    data = data or {}
    counts = data.get("cardCount") or {}
    return {"name": data.get("name"), "series": (data.get("serie") or {}).get("name"),
            "release_date": data.get("releaseDate"), "printed_total": counts.get("official") or counts.get("total"),
            "total": counts.get("total") or len(data.get("cards") or []), "logo": data.get("logo"),
            "symbol": data.get("symbol")}


def store_set(conn, lang: str, set_id: str, cards: list[dict], listed: int | None = None, meta: dict | None = None) -> int:
    """Keep one set's cards (replacing what was kept). listed is how many cards TCGdex's set list says it has; meta
    the set itself (set_meta), kept when given."""
    rows = [_row(lang, set_id, c) for c in cards if c.get("id")]
    # A set list without details (GraphQL refused) keeps the details fetched card by card before (fill_details).
    kept = {r["id"]: r for r in conn.execute("SELECT id, rarity, illustrator, kind, dex_ids, detail FROM index_cards "
                                             "WHERE lang = ? AND set_id = ? AND illustrator IS NOT NULL", (lang, set_id))}
    rows = [r[:7] + (r[7] or kept[r[1]]["rarity"], kept[r[1]]["illustrator"], r[9] or kept[r[1]]["kind"],
                     kept[r[1]]["dex_ids"], r[11] or kept[r[1]]["detail"]) if r[8] is None and r[1] in kept else r
            for r in rows]
    old = conn.execute("SELECT * FROM index_sets WHERE lang = ? AND set_id = ?", (lang, set_id)).fetchone()
    meta = meta or ({k: old[k] for k in set_meta(None)} if old else set_meta(None))
    with db.transaction(conn):
        conn.execute("DELETE FROM index_cards WHERE lang = ? AND set_id = ?", (lang, set_id))
        conn.executemany("""INSERT OR REPLACE INTO index_cards (lang, id, set_id, local_id, name, folded, image, rarity,
                              illustrator, kind, dex_ids, detail) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", rows)
        if _FTS:
            conn.execute("DELETE FROM index_names WHERE lang = ? AND set_id = ?", (lang, set_id))
            conn.executemany("INSERT INTO index_names (folded, artist, lang, id, set_id) VALUES (?, ?, ?, ?, ?)",
                             [(r[5], fold(r[8]), lang, r[1], set_id) for r in rows])
        conn.execute("INSERT OR REPLACE INTO index_sets (lang, set_id, cards, listed, fetched_at, name, series, "
                     "release_date, printed_total, total, logo, symbol) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (lang, set_id, len(rows), listed, _now(), meta["name"], meta["series"], meta["release_date"],
                      meta["printed_total"], meta["total"], meta["logo"], meta["symbol"]))
    _complete.pop(lang, None)
    return len(rows)


def _set_reply(api, set_id: str) -> dict:
    """TCGdex's set reply, saved for a week, so the set's own details (set_meta) cost no second request."""
    return (getattr(api, "get_set_cached", None) or api.get_set)(set_id)


def _fetch_set(api, set_id: str, why: list | None = None) -> list[dict] | None:
    """A set's cards with their details, by GraphQL; with the basic fields if TCGdex refuses the others; else
    the set's REST reply (names and numbers only, no rarity). Cards that came without a field TCGdex refused
    (tcgdex.graphql_set) are kept as having no details, so they keep the ones they had or are asked later.
    With none, why gets the reason (#125 C3)."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", set_id or ""):
        if why is not None:
            why.append("its id can't be asked for")
        return None
    from .tcgdex import graphql_set
    for fields in (FIELDS, BASIC_FIELDS):
        try:
            cards, left_out = graphql_set(api.client, api.lang, set_id, fields)
            if cards is None and left_out is None:  # GraphQL hasn't got the set: other fields won't help
                break
            if cards is not None:
                for c in cards:  # details came: a card with no artist isn't asked again (fill_details)
                    c["illustrator"] = None if left_out else (c.get("illustrator") or "")
                return cards
        except Exception as e:
            log.info("index: GraphQL for %s %s failed: %s", api.lang, set_id, e)
    try:
        return _set_reply(api, set_id).get("cards") or []
    except Exception as e:
        log.info("index: set %s %s not fetched: %s", api.lang, set_id, e)
        if why is not None:
            why.append(str(e) or type(e).__name__)
        return None


TO_FILL = "illustrator IS NULL OR detail IS NULL"  # #125: a card's printings too, for copying its set
FILL_EACH = 500  # cards asked for in one turn; the job then waits behind the others and carries on


def to_fill(conn, lang: str) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM index_cards WHERE lang = ? AND ({TO_FILL})", (lang,)).fetchone()[0]


def paused(conn) -> bool:
    """#125: the whole catalog's download is paused on Data sources."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = 'catalog_paused'").fetchone()
    return bool(row and row[0] == "1")


def fill_details(api, conn=None, progress=None, limit: int | None = None, stop=lambda: False) -> int:
    """The artist, Pokémon number and rarity of cards kept without them, asked of TCGdex one card at a time
    through the queue. TCGdex's GraphQL stopped sending them (Nov 2026: it fails a set over one card's missing
    field, and has no Japanese or Taiwan sets), and arts and Find's groups need them. A card with no artist
    keeps '' so it isn't asked again, and so does one TCGdex says it hasn't got (404, #125); one TCGdex didn't send
    for another reason is asked next time. Taiwan cards, which have no
    Pokémon number, take their Japanese twin's. Returns how many cards were filled."""
    conn = conn or _db()
    ids = [r[0] for r in conn.execute(f"SELECT id FROM index_cards WHERE lang = ? AND ({TO_FILL}) "
                                      "ORDER BY set_id DESC, id", (api.lang,)).fetchall()][:limit]
    filled, missing = 0, []
    for n, card_id in enumerate(ids):
        if stop():
            break
        if progress is not None and n % 25 == 0:
            progress(n, len(ids))
        try:
            c = api.get_card(card_id)
        except Exception as e:
            from .tcgdex import _not_found
            if _not_found(e):  # TCGdex hasn't got this card's page (old Japanese sets): kept without details, not asked again
                conn.execute("UPDATE index_cards SET illustrator = COALESCE(illustrator, ''), detail = COALESCE(detail, '{}') "
                             "WHERE lang = ? AND id = ?", (api.lang, card_id))
                missing.append(card_id)
                continue
            log.info("index: details of %s %s not fetched: %s", api.lang, card_id, e)
            continue
        if not isinstance(c, dict):
            continue
        dex = c.get("dexId")
        rarity = c.get("rarity") if c.get("rarity") not in (None, "None") else None
        conn.execute("UPDATE index_cards SET illustrator = ?, dex_ids = ?, rarity = COALESCE(?, rarity), "
                     "kind = COALESCE(?, kind), detail = COALESCE(?, detail) WHERE lang = ? AND id = ?",
                     (c.get("illustrator") or "", json.dumps(dex) if dex else None, rarity, kind_of(c), _detail(c, True),
                      api.lang, card_id))
        if _FTS:
            conn.execute("UPDATE index_names SET artist = ? WHERE lang = ? AND id = ?",
                         (fold(c.get("illustrator")), api.lang, card_id))
        filled += 1
    conn.execute("""UPDATE index_cards SET dex_ids = (SELECT j.dex_ids FROM index_cards j WHERE j.lang = 'ja'
                    AND j.id = index_cards.id) WHERE lang = 'zh-tw' AND dex_ids IS NULL""")
    dex_from_names(conn)
    if filled:
        log.info("card index %s: details of %d cards fetched", api.lang, filled)
    if missing:  # one line, not one per card
        log.info("card index %s: TCGdex has no page for %d cards (%s%s); kept without details, not asked again",
                 api.lang, len(missing), ", ".join(missing[:3]), "…" if len(missing) > 3 else "")
    return filled


def dex_from_names(conn, names=None) -> int:
    """Taiwan Pokémon cards with no Japanese twin (TCGdex has many Taiwan sets it has no Japanese cards for): their
    Pokémon from the card's Chinese name ('電龍V' -> 181), when the name list is here. Returns how many."""
    if names is None:
        from .names import Names
        names = Names(db.DB_PATH.parent / "pokemon_species_names.csv")
    if not names.available():
        return 0
    rows = conn.execute("SELECT id, name FROM index_cards WHERE lang = 'zh-tw' AND dex_ids IS NULL "
                        "AND kind = 'pokemon'").fetchall()
    found = []
    for r in rows:
        name = (r["name"] or "").replace("<", "").replace(">", "")  # '<火箭隊的>電龍'
        english = names.to_english(name)
        dex = names.species_id(english) if english else names.species_id(name)
        if dex:
            found.append((json.dumps([dex]), r["id"]))
    conn.executemany("UPDATE index_cards SET dex_ids = ? WHERE lang = 'zh-tw' AND id = ?", found)
    return len(found)


def due(conn, lang: str, sets: list[dict]) -> list[dict]:
    """The sets of a language to fetch: never fetched, TCGdex lists more cards than are kept, or older than
    INDEX_DAYS. New sets first. TCG Pocket sets never are."""
    from .tcgdex import is_pocket
    sets = [s for s in sets if not is_pocket(s.get("id"))]
    have = {r["set_id"]: dict(r) for r in conn.execute("SELECT * FROM index_sets WHERE lang = ?", (lang,))}
    old = clock.since(timedelta(days=INDEX_DAYS))
    out = []
    for s in reversed(sets):  # TCGdex lists oldest first
        kept = have.get(s["id"])
        listed = (s.get("cardCount") or {}).get("total")
        if (kept is None or (listed and listed > (kept["cards"] or 0) and listed != kept["listed"]) or kept["fetched_at"] < old
                or kept["name"] is None):  # #125: fetched before sets were kept whole
            out.append(s)
    return out


FAILED_FOR = timedelta(days=2)  # 0.18.2: a set TCGdex wouldn't send doesn't keep a language "incomplete" this long


def _failed_key(lang: str) -> str:
    return f"card_index_failed:{lang}"


def failed(conn, lang: str) -> set[str]:
    """0.18.2: the sets of a language TCGdex wouldn't send in the last FAILED_FOR (tried again each night)."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (_failed_key(lang),)).fetchone()
    try:
        seen = json.loads(row[0]) if row else {}
    except ValueError:
        seen = {}
    since = clock.since(FAILED_FOR)
    return {set_id for set_id, at in seen.items() if at >= since}


def _note_failed(conn, lang: str, tried: set[str], bad: set[str]) -> None:
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (_failed_key(lang),)).fetchone()
    try:
        seen = json.loads(row[0]) if row else {}
    except ValueError:
        seen = {}
    now = clock.now()
    # #125 C3: the time of the last failure, so a set that keeps failing stays waiting for the nightly update
    # instead of being asked for on every search once FAILED_FOR had passed since its first failure.
    seen = {k: v for k, v in seen.items() if k not in tried} | {k: now for k in bad}
    conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                 (_failed_key(lang), json.dumps(seen)))


def build(api, conn=None, sleep=time.sleep, limit: int | None = None, stop=lambda: False,
          retry_failed: bool = False) -> tuple[int, list[str]]:
    """Fetch the sets of api's language that are due (until stop() says so). Returns (sets fetched, problems).
    #125 C3: a set that failed lately is tried again only with retry_failed (the nightly update), not on each
    search; each failed set is named in the log with why."""
    from .tcgdex import is_pocket
    conn = conn or _db()
    make_names(conn)
    sets = [s for s in api.list_sets() if not is_pocket(s.get("id"))]
    with db.transaction(conn):  # #125: how many sets the language has, for Data sources
        conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES (?, ?)", (f"catalog_listed:{api.lang}", str(len(sets))))
    fetched, errors, tried, bad = 0, [], set(), set()
    skip = set() if retry_failed else failed(conn, api.lang)
    for s in [s for s in due(conn, api.lang, sets) if s["id"] not in skip][:limit]:
        if stop():
            break
        why: list[str] = []
        cards = _fetch_set(api, s["id"], why)
        tried.add(s["id"])
        if cards is None:
            reason = why[-1] if why else "no reply"
            log.warning("card index %s: set %s not fetched (%s); tried again with the nightly update",
                        api.lang, s["id"], reason)
            errors.append(f"{api.lang} {s['id']} ({reason})")
            bad.add(s["id"])
        else:
            try:  # #125: the set itself, so it can be copied into the main file with no download
                meta = set_meta(_set_reply(api, s["id"]))
            except Exception as e:
                log.info("index: set %s %s details not fetched: %s", api.lang, s["id"], e)
                meta = set_meta(s)  # the set list's own: no release date, so it's asked again in INDEX_DAYS
            store_set(conn, api.lang, s["id"], cards, (s.get("cardCount") or {}).get("total"), meta)
            fetched += 1
        sleep(PAUSE)
    with db.transaction(conn):  # sets TCGdex no longer lists
        _note_failed(conn, api.lang, tried, bad)
        listed = {s["id"] for s in sets}
        for r in conn.execute("SELECT set_id FROM index_sets WHERE lang = ?", (api.lang,)).fetchall():
            if r["set_id"] not in listed:
                conn.execute("DELETE FROM index_cards WHERE lang = ? AND set_id = ?", (api.lang, r["set_id"]))
                conn.execute("DELETE FROM index_sets WHERE lang = ? AND set_id = ?", (api.lang, r["set_id"]))
                if _FTS:
                    conn.execute("DELETE FROM index_names WHERE lang = ? AND set_id = ?", (api.lang, r["set_id"]))
    _complete.pop(api.lang, None)
    if fetched or errors:
        log.info("card index %s: %d sets fetched, %d problems", api.lang, fetched, len(errors))
    return fetched, errors


def languages(conn) -> list[str]:
    """The languages the index has started, for the nightly look."""
    return [r[0] for r in conn.execute("SELECT DISTINCT lang FROM index_sets")]


def _arts_again(conn, job=None) -> None:
    """Group the arts again with the new artists and Pokémon, when Enhanced Search has illustrations to match."""
    from . import arts, pictures
    if pictures.languages():
        arts.rebuild(conn, job)


def refresh(conn, api_for) -> list[str]:
    """The price update's turn: every language already in the index. Returns problems."""
    if not enabled():
        return []
    errors = []
    filled = 0
    for lang in languages(conn):
        try:
            errors += build(api_for(lang), conn, retry_failed=True)[1]
            filled += fill_details(api_for(lang), conn, limit=FILL_EACH)  # #125: the rest in the background
            if to_fill(conn, lang):
                start(api_for(lang), priority=1)
        except Exception as e:
            log.warning("card index %s: %s", lang, e)
            errors.append(f"card index {lang}: {e}")
    if filled:
        _arts_again(conn)
    if not errors:
        return []
    return [f"Card catalog: {len(errors)} set{'s' if len(errors) != 1 else ''} not fetched; tried again next time."]


# --- background fetching --------------------------------------------------------------------------------

runner = None  # the app's jobs.Jobs (web.py sets it)


def _key(lang: str) -> str:
    return f"card-index:{lang}"


def building() -> set[str]:
    """The languages being fetched now, or waiting their turn."""
    if runner is None:
        return set()
    return {r[0].partition(":")[2] for r in runner.conn.execute(
        "SELECT key FROM jobs WHERE key LIKE 'card-index:%' AND status IN ('waiting', 'running')").fetchall()}


def start(api, priority: int = 0, wait: bool = False) -> bool:
    """Fetch a language as a job ('card-index:<lang>'), one language at a time with the rest of the jobs."""
    if not enabled() or runner is None:
        return False
    from .card_pictures import LANG_NAMES

    name = LANG_NAMES.get(api.lang, api.lang)

    def run(conn, job):
        stop = lambda: paused(conn)  # noqa: E731
        before = to_fill(conn, api.lang)
        fetched, errors = build(api, sleep=lambda s: (job.progress(job.done + 1), time.sleep(s)), stop=stop)
        filled = fill_details(api, progress=lambda n, total: job.progress(n, total, "Fetching card details"),
                              limit=FILL_EACH, stop=stop)
        left = to_fill(conn, api.lang)
        # #125: one turn at a time, so other jobs go in between; a turn that got no further (TCGdex not answering)
        # doesn't queue another, and the nightly update carries on.
        if not stop() and left and (fetched or filled or left < before):
            runner.start(_key(api.lang), f"Downloading the card catalog ({name})", run, priority=1, again=True)
        elif filled:
            _arts_again(conn, job)
        if not (fetched or filled or errors):
            return "Find's card catalog is up to date."
        return (f"{fetched} set{'' if fetched == 1 else 's'} added to Find's card catalog"
                + (f", details of {filled} cards" if filled else "")
                + (f"; {len(errors)} not fetched, tried again next time." if errors else "."))
    if paused(runner.conn):
        return False
    return runner.start(_key(api.lang), f"Downloading the card catalog ({name})", run, priority=priority, wait=wait)


# --- searching -------------------------------------------------------------------------------------------

_complete: dict[str, tuple[float, bool]] = {}
COMPLETE_FOR = 300  # seconds a "this language is complete" answer is reused


def complete(conn, api) -> bool:
    """Every set TCGdex lists in api's language is in the index (0.18.2: or wouldn't send lately, so one broken
    set doesn't send every search to TCGdex). Starts fetching what's missing when not."""
    hit = _complete.get(api.lang)
    if hit and time.monotonic() - hit[0] < COMPLETE_FOR:
        return hit[1]
    from .tcgdex import is_pocket
    have = {r[0] for r in conn.execute("SELECT set_id FROM index_sets WHERE lang = ?", (api.lang,))}
    wanted = {s["id"] for s in api.list_sets() if not is_pocket(s.get("id"))}
    ok = bool(wanted) and bool(have) and wanted - have <= failed(conn, api.lang)
    _complete[api.lang] = (time.monotonic(), ok)
    if not ok:
        start(api)
    return ok


def ready(api) -> bool:
    """The index is on and holds every set of api's language, so a search needn't wait on TCGdex for it."""
    if not enabled():
        return False
    try:
        return complete(_db(), api)
    except Exception:
        return False


def _like(text: str) -> str:
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def search(api, local_id: str | list[str] | None = None, name: str | None = None,
           illustrator: str | None = None, partial: bool = False) -> list[dict] | None:
    """Brief cards like TCGdex.search_cards gives (id, localId, name, image), plus rarity and kind, from the
    index. None when the index can't answer yet for this language (then TCGdex is asked). partial (0.18.2): answer
    from whatever is kept, for when TCGdex didn't answer; None only when nothing of the language is kept."""
    if not enabled() or not (local_id or name or illustrator):
        return None
    try:
        conn = _db()
        if partial:
            if not conn.execute("SELECT 1 FROM index_sets WHERE lang = ? LIMIT 1", (api.lang,)).fetchone():
                return None
        elif not complete(conn, api):
            return None
        where, args = ["c.lang = ?"], [api.lang]
        if local_id:
            forms = [local_id] if isinstance(local_id, str) else list(local_id)
            where.append(f"c.local_id IN ({', '.join('?' * len(forms))})")
            args += forms
        for column, text in (("folded", name), ("artist", illustrator)):
            if not text:
                continue
            wanted = fold(text)
            if _FTS and len(wanted) >= 3:
                where.append(f"c.id IN (SELECT id FROM index_names WHERE lang = ? AND {column} LIKE ? ESCAPE '\\')")
                args += [api.lang, _like(wanted)]
            else:
                where.append(f"{'c.folded' if column == 'folded' else 'lower(c.illustrator)'} LIKE ? ESCAPE '\\'")
                args.append(_like(wanted))
        rows = conn.execute(f"""SELECT c.id, c.local_id, c.name, c.image, c.rarity, c.kind FROM index_cards c
                                WHERE {' AND '.join(where)} LIMIT {MAX_CARDS}""", args)
        return [{"id": r["id"], "localId": r["local_id"], "name": r["name"], "image": r["image"],
                 "rarity": r["rarity"], "_kind": r["kind"]} for r in rows]
    except Exception as e:  # never in the way of a search: TCGdex answers instead
        log.info("card index not used (%s): %s", api.lang, e)
        return None


def status(conn) -> list[dict]:
    """For Data sources: per language, sets and cards kept and when last fetched."""
    return [dict(r) for r in conn.execute("""SELECT lang, COUNT(*) AS sets, SUM(cards) AS cards, MAX(fetched_at) AS at
                                             FROM index_sets GROUP BY lang ORDER BY lang""")]
