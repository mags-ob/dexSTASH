"""Data fixes (#110): standing corrections to downloaded card data, as data files, never code.

A fix is one JSON file in data-fixes/ that picks a type from TYPES, names the sets or cards it's about by id and
says why. The image carries the folder as of its release; with "Get newer fixes from GitHub" on (github_on, off
on a new install), the nightly check also reads the folder on the repository's main branch and uses a fix found there a day
after it first appears, so a bad merge can be taken back.

Fixes are applied after the backup at start-up, after each Check for updates and after the nightly update, because
a download can bring the source's mistake back. A hand edit always wins: a fix meeting one is skipped and shows as
"Your choice". Turning a fix off puts back what the source had (kept when the fix first changed it).

The state of each fix on this install is a row in data_fixes; the files are only ever read.
"""

import json
import logging
import re
import sqlite3
from datetime import timedelta
from pathlib import Path

from . import REPO_URL, clock, numbers

log = logging.getLogger("dexstash.data_fixes")

FORMAT = 1  # the newest format this app reads; a file with a higher one is skipped until the app is updated
FOLDER = Path(__file__).resolve().parent.parent / "data-fixes"
INDEX = "index.json"  # the list of fix files, so they can be read from GitHub without listing a folder
WAIT = timedelta(days=1)  # a fix first seen on GitHub is used this much later
AUTO_KEY = "data_fixes_auto"  # app_meta: '0' when new fixes wait to be turned on by hand
GITHUB_KEY = "data_fixes_github"  # app_meta: '1' when newer fixes are read from GitHub (off on a new install)
_RAW = REPO_URL.replace("https://github.com/", "https://raw.githubusercontent.com/") + "/main/data-fixes/"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")

# type -> (shown name, the fields it needs: name -> kind). Kinds: set, card, cards (two or more), text, int,
# int_or_none.
TYPES = {
    "set_name": ("Set name", {"set": "set", "name": "text"}),
    "english_set_name": ("English set name", {"set": "set", "name": "text"}),
    "tcgplayer_set_match": ("TCGplayer set match", {"set": "set", "group": "int"}),
    "cardtrader_set_match": ("CardTrader set match", {"set": "set", "expansion": "int_or_none"}),
    "keep_arts_apart": ("Keep two arts apart", {"cards": "cards"}),
    "join_arts": ("Join two arts", {"cards": "cards"}),
    "card_number": ("Card number", {"card": "card", "number": "text"}),
}
STATUS = {"on": "On", "off": "Off", "yours": "Your choice", "missing": "Not here", "waiting": "Arrives tomorrow",
          "unknown": "Needs a newer dexSTASH"}


def problems(fix_id: str, body) -> list[str]:
    """What's wrong with one fix file (empty when it's fine): checked by the tests for every file in the folder,
    and before a file from GitHub is used."""
    out = []
    if not ID.match(fix_id or ""):
        out.append("the file name must be lower case letters, digits and dashes")
    if not isinstance(body, dict):
        return out + ["a fix is a JSON object"]
    if not isinstance(body.get("format"), int) or body["format"] < 1:
        out.append("format must be a whole number, 1 or more")
    if not isinstance(body.get("why"), str) or not body["why"].strip():
        out.append("why must say why, in a sentence")
    if body.get("format") != FORMAT and isinstance(body.get("format"), int) and body["format"] > FORMAT:
        return out  # a newer format: this app can't check its fields
    kind = TYPES.get(body.get("type"))
    if kind is None:
        return out + [f"type must be one of: {', '.join(TYPES)}"]
    for field, want in kind[1].items():
        value = body.get(field)
        if want in ("set", "card", "text") and not (isinstance(value, str) and value.strip()):
            out.append(f"{field} must be text")
        elif want == "cards" and not (isinstance(value, list) and len(value) >= 2 and
                                      all(isinstance(v, str) and v.strip() for v in value) and len(set(value)) == len(value)):
            out.append(f"{field} must list two or more different card ids")
        elif want == "int" and not (isinstance(value, int) and not isinstance(value, bool)):
            out.append(f"{field} must be a whole number")
        elif want == "int_or_none" and not (value is None or (isinstance(value, int) and not isinstance(value, bool))):
            out.append(f"{field} must be a whole number, or null for none")
    extra = set(body) - {"format", "type", "why", *kind[1]}
    if extra:
        out.append(f"unknown fields: {', '.join(sorted(extra))}")
    return out


def read_folder(folder: Path | None = None) -> dict[str, dict]:
    """The fix files the image carries: id -> body. A file that doesn't read or check is logged and left out."""
    folder = folder or FOLDER
    out = {}
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        if path.name == INDEX:
            continue
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.warning("data fix %s doesn't read: %s", path.name, e)
            continue
        wrong = problems(path.stem, body)
        if wrong:
            log.warning("data fix %s left out: %s", path.name, "; ".join(wrong))
            continue
        out[path.stem] = body
    return out


def fetch_github(get=None) -> dict[str, dict] | None:
    """The fix files on GitHub's main branch: id -> body, or None when GitHub can't be reached (nothing changes
    then). Asked only when github_on; goes through sites.client(), so it takes its turn in the queue."""
    from . import sites
    if get is None:
        def get(url):
            with sites.client(timeout=30, follow_redirects=True) as client:
                resp = client.get(url)
                resp.raise_for_status()
                return resp.json()
    try:
        names = get(_RAW + INDEX)
        if not isinstance(names, list):
            raise ValueError("index.json isn't a list")
        out = {}
        for name in names:
            if not (isinstance(name, str) and name.endswith(".json")):
                continue
            body = get(_RAW + name)
            fix_id = name[:-5]
            wrong = problems(fix_id, body)
            if wrong:
                log.warning("data fix %s on GitHub left out: %s", name, "; ".join(wrong))
                continue
            out[fix_id] = body
        return out
    except Exception as e:
        log.warning("data fixes not read from GitHub: %s", e)
        return None


def github_on(conn: sqlite3.Connection) -> bool:
    """Whether newer fixes are read from GitHub: off until someone turns it on (setup suggests it)."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (GITHUB_KEY,)).fetchone()
    return row is not None and row[0] == "1"


def set_github(conn: sqlite3.Connection, value: bool) -> None:
    conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                 (GITHUB_KEY, "1" if value else "0"))


def auto(conn: sqlite3.Connection) -> bool:
    """Whether new fixes start working by themselves (on unless switched off)."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (AUTO_KEY,)).fetchone()
    return row is None or row[0] != "0"


def set_auto(conn: sqlite3.Connection, value: bool) -> None:
    conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                 (AUTO_KEY, "1" if value else "0"))


def sync(conn: sqlite3.Connection, release: dict[str, dict] | None = None, github: dict[str, dict] | None = None) -> list[str]:
    """Note the fixes the image carries and (when given) those on GitHub: a new one gets a row, on or off by the
    auto switch; one that's gone from both is undone and its row deleted. github None keeps the GitHub fixes
    already known (GitHub not asked, or not reachable). Returns the new ids. Doesn't commit."""
    release = read_folder() if release is None else release
    known = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM data_fixes")}
    if github is None:
        github = {i: json.loads(r["body"]) for i, r in known.items() if r["source"] == "github"}
    wanted = 1 if auto(conn) else 0
    new = []
    for fix_id, body in {**github, **release}.items():
        source = "release" if fix_id in release else "github"
        text = json.dumps(body, sort_keys=True)
        row = known.get(fix_id)
        if row is None:
            conn.execute("INSERT INTO data_fixes (id, source, body, first_seen, wanted) VALUES (?, ?, ?, ?, ?)",
                         (fix_id, source, text, clock.now(), wanted))
            new.append(fix_id)
        elif row["body"] != text or row["source"] != source:
            _undo(conn, row)  # a changed fix: undone, then applied again as it is now
            conn.execute("UPDATE data_fixes SET source = ?, body = ?, before = NULL, status = NULL WHERE id = ?",
                         (source, text, fix_id))
    for fix_id, row in known.items():
        if fix_id not in release and fix_id not in github:
            _undo(conn, row)
            conn.execute("DELETE FROM data_fixes WHERE id = ?", (fix_id,))
            log.info("data fix %s is gone from the list; the source's data is back", fix_id)
    return new


def _ready(row) -> bool:
    if row["source"] != "github":
        return True
    seen = clock.parse(row["first_seen"])
    return seen is not None and clock.parse(clock.since(WAIT)) >= seen


def apply(conn: sqlite3.Connection) -> dict:
    """Apply every fix that's on and ready, and undo every one that's off. Safe to run any time; quick. Returns
    {'on': n, 'off': n, 'yours': n}. Commits."""
    from . import db
    counts = {"on": 0, "off": 0, "yours": 0}
    art_cards: list[str] = []  # cards of art fixes that started or stopped counting: their Pokémon group again
    with db.transaction(conn):
        for row in [dict(r) for r in conn.execute("SELECT * FROM data_fixes ORDER BY id")]:
            body = json.loads(row["body"])
            if body.get("format", 0) > FORMAT or body.get("type") not in TYPES:
                status = "unknown"
            elif not row["wanted"]:
                _undo(conn, row)
                status = "off"
            elif not _ready(row):
                status = "waiting"
            else:
                before = json.loads(row["before"]) if row["before"] else None
                status, before = APPLY[body["type"]](conn, body, before)
                conn.execute("UPDATE data_fixes SET before = ? WHERE id = ?",
                             (json.dumps(before) if before is not None else None, row["id"]))
            if status != row["status"]:
                counting = {"on", "yours"}
                if body.get("type") in ("keep_arts_apart", "join_arts") and (status in counting) != (row["status"] in counting):
                    art_cards += body.get("cards") or []
                if status in ("on", "yours", "off"):
                    log.info("data fix %s: %s", row["id"], STATUS[status].lower())
                conn.execute("UPDATE data_fixes SET status = ?, applied_at = ? WHERE id = ?",
                             (status, clock.now(), row["id"]))
            if status in counts:
                counts[status] += 1
    if art_cards:
        from . import arts
        try:
            arts.regroup_pokemon(conn, arts.dex_of(conn, art_cards))
        except Exception:
            log.exception("couldn't group the arts again after an art fix")
    return counts


def refresh(conn: sqlite3.Connection, github: dict[str, dict] | None = None) -> dict:
    """sync then apply: what start-up, Check for updates and the nightly run call."""
    sync(conn, github=github)
    conn.commit()
    return apply(conn)


def choose(conn: sqlite3.Connection, wanted: dict[str, bool]) -> dict:
    """Turn fixes on or off (Apply): wanted is id -> on. Marks them seen. Returns apply's counts."""
    for fix_id, on in wanted.items():
        conn.execute("UPDATE data_fixes SET wanted = ?, seen = 1 WHERE id = ?", (1 if on else 0, fix_id))
    conn.commit()
    return apply(conn)


def seen(conn: sqlite3.Connection, fix_id: str) -> None:
    """A fix was opened: it's no longer New."""
    conn.execute("UPDATE data_fixes SET seen = 1 WHERE id = ?", (fix_id,))
    conn.commit()


def listing(conn: sqlite3.Connection) -> list[dict]:
    """Every fix for the Data fixes page: id, label, what it's about, why, source, on, new, status, applied_at."""
    out = []
    for r in conn.execute("SELECT * FROM data_fixes ORDER BY first_seen DESC, id"):
        body = json.loads(r["body"])
        out.append({"id": r["id"], "type": body.get("type"), "label": TYPES.get(body.get("type"), ("Unknown fix",))[0],
                    "about": about(body), "why": body.get("why", ""), "source": r["source"], "on": bool(r["wanted"]),
                    "new": not r["seen"], "status": r["status"] or ("on" if r["wanted"] else "off"),
                    "status_label": STATUS.get(r["status"] or ("on" if r["wanted"] else "off"), ""),
                    "applied_at": r["applied_at"], "first_seen": r["first_seen"], "ids": targets(body),
                    "github": f"{REPO_URL}/blob/main/data-fixes/{r['id']}.json"})
    return out


def targets(body: dict) -> list[str]:
    """The set or card ids a fix names."""
    if "cards" in body:
        return list(body["cards"])
    return [body[k] for k in ("set", "card") if isinstance(body.get(k), str)]


def about(body: dict) -> str:
    """One line on what a fix does."""
    kind = body.get("type")
    if kind in ("set_name", "english_set_name"):
        return f'{body["set"]}: "{body["name"]}"'
    if kind == "card_number":
        return f'{body["card"]}: number {body["number"]}'
    if kind == "tcgplayer_set_match":
        return f'{body["set"]}: TCGplayer set {body["group"]}'
    if kind == "cardtrader_set_match":
        return f'{body["set"]}: ' + ("not on CardTrader" if body["expansion"] is None else f'CardTrader expansion {body["expansion"]}')
    if kind in ("keep_arts_apart", "join_arts"):
        return " and ".join(body["cards"])
    return ""


def counts(conn: sqlite3.Connection) -> dict:
    """For the Data sources list row: how many fixes, how many on, and how many are new."""
    row = conn.execute("SELECT COUNT(*), COALESCE(SUM(wanted), 0), COALESCE(SUM(1 - seen), 0) FROM data_fixes").fetchone()
    return {"total": row[0], "on": row[1], "new": row[2]}


def art_rules(conn: sqlite3.Connection) -> tuple[set[frozenset], list[tuple[str, str]]]:
    """The art fixes that are on: (pairs never joined into one art, pairs joined as one). Hand fixes (art_fixes)
    still win in chase.group: a card you placed by hand isn't grouped by these."""
    apart: set[frozenset] = set()
    joins: list[tuple[str, str]] = []
    try:
        rows = conn.execute("SELECT body FROM data_fixes WHERE wanted = 1 AND status IN ('on', 'yours')").fetchall()
    except sqlite3.Error:  # an older database, before the table
        return apart, joins
    for (text,) in rows:
        body = json.loads(text)
        cards = body.get("cards") or []
        if body.get("type") == "keep_arts_apart":
            apart |= {frozenset((a, b)) for i, a in enumerate(cards) for b in cards[i + 1:]}
        elif body.get("type") == "join_arts":
            joins += [(cards[0], c) for c in cards[1:]]
    return apart, joins


# --- each type: apply(conn, body, before) -> (status, before) and undo(conn, body, before) --------------------

def _set_column(column: str):
    def apply_(conn, body, before):
        row = conn.execute(f"SELECT {column} FROM sets WHERE set_id = ?", (body["set"],)).fetchone()
        if row is None:
            return "missing", before
        if row[0] != body["name"]:
            before = before if before is not None else {"value": row[0]}
            conn.execute(f"UPDATE sets SET {column} = ? WHERE set_id = ?", (body["name"], body["set"]))
            if column == "english_name" or column == "name":
                from . import english
                english.changed()
        return "on", before

    def undo(conn, body, before):
        if before is not None:
            conn.execute(f"UPDATE sets SET {column} = ? WHERE set_id = ? AND {column} = ?",
                         (before["value"], body["set"], body["name"]))
            from . import english
            english.changed()
    return apply_, undo


def _number_apply(conn, body, before):
    row = conn.execute("SELECT c.number, s.printed_total FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                       (body["card"],)).fetchone()
    if row is None:
        return "missing", before
    if row[0] != body["number"]:
        before = before if before is not None else {"value": row[0]}
        sort, main = numbers.parse_number(body["number"], row[1] or 0)
        conn.execute("UPDATE cards SET number = ?, sort_number = ?, is_main_set = ? WHERE id = ?",
                     (body["number"], sort, int(main), body["card"]))
    return "on", before


def _number_undo(conn, body, before):
    if before is None:
        return
    row = conn.execute("SELECT c.number, s.printed_total FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                       (body["card"],)).fetchone()
    if row and row[0] == body["number"]:
        sort, main = numbers.parse_number(before["value"], row[1] or 0)
        conn.execute("UPDATE cards SET number = ?, sort_number = ?, is_main_set = ? WHERE id = ?",
                     (before["value"], sort, int(main), body["card"]))


def _tcgplayer_apply(conn, body, before):
    from . import tcgcsv
    row = conn.execute("SELECT language FROM sets WHERE set_id = ?", (body["set"],)).fetchone()
    category = tcgcsv.CATEGORIES.get(row[0]) if row else None
    if category is None or not conn.execute("SELECT 1 FROM tcgcsv_groups WHERE category = ? AND group_id = ?",
                                            (category, body["group"])).fetchone():
        return "missing", before
    old = conn.execute("SELECT group_id, matched_by FROM tcgcsv_sets WHERE set_id = ?", (body["set"],)).fetchone()
    if old and old["matched_by"] == "you":
        return "yours", before
    if old and old["group_id"] == body["group"] and old["matched_by"] == "fix":
        return "on", before
    if old and old["group_id"] != body["group"]:
        tcgcsv._rematched(conn, body["set"])
    conn.execute("INSERT INTO tcgcsv_sets (set_id, category, group_id, matched_by) VALUES (?, ?, ?, 'fix') "
                 "ON CONFLICT (set_id) DO UPDATE SET category = excluded.category, group_id = excluded.group_id, "
                 "matched_by = 'fix', products_at = NULL, prices_at = NULL", (body["set"], category, body["group"]))
    return "on", before if before is not None else {}


def _tcgplayer_undo(conn, body, before):
    from . import tcgcsv
    if conn.execute("SELECT 1 FROM tcgcsv_sets WHERE set_id = ? AND matched_by = 'fix'", (body["set"],)).fetchone():
        tcgcsv._rematched(conn, body["set"])
        conn.execute("DELETE FROM tcgcsv_sets WHERE set_id = ? AND matched_by = 'fix'", (body["set"],))
        tcgcsv.match_sets(conn, [body["set"]], commit=False)  # the automatic match again, if there is one


def _cardtrader_apply(conn, body, before):
    if not conn.execute("SELECT 1 FROM sets WHERE set_id = ?", (body["set"],)).fetchone():
        return "missing", before
    old = conn.execute("SELECT expansion_id, picked FROM ct_sets WHERE set_id = ?", (body["set"],)).fetchone()
    if old and old["picked"] == 1:
        return "yours", before
    if not (old and old["picked"] == 2 and old["expansion_id"] == body["expansion"]):
        conn.execute("INSERT INTO ct_sets (set_id, expansion_id, picked, checked_at) VALUES (?, ?, 2, ?) "
                     "ON CONFLICT(set_id) DO UPDATE SET expansion_id = excluded.expansion_id, picked = 2, "
                     "checked_at = excluded.checked_at", (body["set"], body["expansion"], clock.now()))
    return "on", before if before is not None else {}


def _cardtrader_undo(conn, body, before):
    conn.execute("DELETE FROM ct_sets WHERE set_id = ? AND picked = 2", (body["set"],))  # matched again next read


def _arts_apply(conn, body, before):
    """Art fixes are read by the art grouping itself (art_rules); here only whether they meet a hand fix or none
    of their cards are here. They take effect the next time the Pokémon's arts are checked."""
    cards = body["cards"]
    marks = ",".join("?" * len(cards))
    if conn.execute(f"SELECT 1 FROM art_fixes WHERE card_id IN ({marks}) OR join_card_id IN ({marks}) LIMIT 1",
                    cards + cards).fetchone():
        return "yours", before
    here = conn.execute(f"SELECT COUNT(*) FROM cards WHERE id IN ({marks})", cards).fetchone()[0]
    try:  # the catalog keeps TCGdex's own id with its language ('ja:SV2a-181' is ja, 'SV2a-181')
        for cid in cards:
            lang, tcgdex_id = cid.split(":", 1) if ":" in cid else ("en", cid)
            here += conn.execute("SELECT COUNT(*) FROM index_cards WHERE lang = ? AND id = ?",
                                 (lang, tcgdex_id)).fetchone()[0]
    except sqlite3.Error:
        pass
    return ("on" if here else "missing"), before


def _no_undo(conn, body, before):
    pass


_SET_NAME = _set_column("name")
_ENGLISH = _set_column("english_name")
APPLY = {"set_name": _SET_NAME[0], "english_set_name": _ENGLISH[0], "tcgplayer_set_match": _tcgplayer_apply,
         "cardtrader_set_match": _cardtrader_apply, "keep_arts_apart": _arts_apply, "join_arts": _arts_apply,
         "card_number": _number_apply}
UNDO = {"set_name": _SET_NAME[1], "english_set_name": _ENGLISH[1], "tcgplayer_set_match": _tcgplayer_undo,
        "cardtrader_set_match": _cardtrader_undo, "keep_arts_apart": _no_undo, "join_arts": _no_undo,
        "card_number": _number_undo}


def _undo(conn, row) -> None:
    body = json.loads(row["body"])
    if body.get("type") in UNDO and row["status"] in ("on", "yours"):
        before = json.loads(row["before"]) if row["before"] else None
        UNDO[body["type"]](conn, body, before)
    conn.execute("UPDATE data_fixes SET before = NULL WHERE id = ?", (row["id"],))
