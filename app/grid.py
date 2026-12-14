"""dexGRID (#150): a daily 3×3 Pokémon puzzle. Each row and each column has a rule
("Fire type", "Gen 4", "Doesn't evolve"); a square takes a Pokémon that fits both.

Everyone on the server gets the same grid on the same day (the app's time zone); each
login plays alone. The rules come from PokéAPI's species files, already downloaded for
Describe a Pokémon (pokeapi.py), and points from how many cards each Pokémon has in the
local card catalog. Nothing here reaches another site: when the files aren't here yet,
dexGRID says so and the page starts the same download Describe a Pokémon uses."""

import json
import random
import sqlite3
import threading
import time
from datetime import date, timedelta
from pathlib import Path

from . import clock, pokeapi

NEEDS = ("pokemon_species", "pokemon_types", "types", "pokemon_colors")
MIN_ANSWERS = 3  # every square of a grid has at least this many Pokémon that fit
STREAK_SQUARES = 3  # squares filled in a day for it to count towards the streak (all 9 is "solved")
LOW, HIGH = 10, 100  # points for the most printed and the least printed answer of a square
NEW_BONUS = 20  # a Pokémon this login hasn't used in an earlier grid
SHARED = 15  # #125 L11: on the same wavelength, another login here answered the same square with the same Pokémon
NO_COUNTS = 50  # points while the card catalog isn't built, so there's nothing to compare

GENERATIONS = 9
STAGES = {"none": "Doesn't evolve", "first": "First stage", "final": "Final stage"}


class Dex:
    """What dexGRID knows about each Pokémon: types, generation, colour, legendary or
    mythical, and where it sits in its line. Read from PokéAPI's files, never downloaded here."""

    def __init__(self, folder: Path | None = None):
        species = pokeapi.rows("pokemon_species", folder)
        type_names = {r["id"]: r["identifier"].capitalize() for r in pokeapi.rows("types", folder)}
        colours = {r["id"]: r["identifier"].capitalize() for r in pokeapi.rows("pokemon_colors", folder)}
        self.info: dict[int, dict] = {}
        parent: dict[int, int | None] = {}
        for r in species:
            dex = int(r["id"])
            if dex > pokeapi.SPECIES:
                continue
            parent[dex] = int(r["evolves_from_species_id"]) if r["evolves_from_species_id"] else None
            self.info[dex] = {"gen": int(r["generation_id"]), "colour": colours.get(r["color_id"], ""),
                              "legendary": r.get("is_legendary") == "1" or r.get("is_mythical") == "1", "types": []}
        for r in sorted(pokeapi.rows("pokemon_types", folder), key=lambda r: int(r["slot"])):
            dex = int(r["pokemon_id"])  # numbers above the species count are other forms
            if dex in self.info:
                self.info[dex]["types"].append(type_names.get(r["type_id"], ""))
        children = {p for p in parent.values() if p}
        for dex, info in self.info.items():
            info["parent"] = parent.get(dex)
            info["evolves"] = dex in children
            info["stage"] = ("none" if not info["parent"] and not info["evolves"] else
                             "first" if not info["parent"] else "final" if not info["evolves"] else "middle")
        self.rules = self._rules()

    def _rules(self) -> dict[str, dict]:
        """Every rule: key -> {'label', 'kind', 'fits': set of Pokémon numbers}."""
        rules: dict[str, dict] = {}

        def add(key, label, kind, test):
            rules[key] = {"label": label, "kind": kind, "fits": {d for d, i in self.info.items() if test(i)}}

        for name in sorted({t for i in self.info.values() for t in i["types"] if t}):
            add(f"type:{name}", f"{name} type", "type", lambda i, n=name: n in i["types"])
        for gen in range(1, GENERATIONS + 1):
            add(f"gen:{gen}", f"Gen {gen}", "gen", lambda i, g=gen: i["gen"] == g)
        for stage, label in STAGES.items():
            add(f"stage:{stage}", label, "stage", lambda i, s=stage: i["stage"] == s)
        add("legendary", "Legendary or Mythical", "legendary", lambda i: i["legendary"])
        add("types:2", "Two types", "types", lambda i: len(i["types"]) == 2)
        for colour in sorted({i["colour"] for i in self.info.values() if i["colour"]}):
            add(f"colour:{colour}", f"{colour} in the Pokédex", "colour", lambda i, c=colour: i["colour"] == c)
        return {k: r for k, r in rules.items() if r["fits"]}

    def answers(self, row: str, column: str) -> set[int]:
        """The Pokémon that fit both rules."""
        return self.rules[row]["fits"] & self.rules[column]["fits"]

    def why_not(self, rule: str, dex: int, name: str) -> str | None:
        """None when dex fits rule; otherwise why not, in plain words."""
        if dex in self.rules[rule]["fits"]:
            return None
        info, kind = self.info.get(dex, {}), self.rules[rule]["kind"]
        label = self.rules[rule]["label"]
        if kind == "type":
            return f"{name} is {' and '.join(info.get('types') or ['another'])} type, not {label}."
        if kind == "gen":
            return f"{name} is from Gen {info.get('gen')}, not {label}."
        if kind == "stage":
            if rule == "stage:none":
                return f"{name} is part of an evolution line."
            if rule == "stage:first":
                return f"{name} evolves from another Pokémon." if info.get("parent") else f"{name} doesn't evolve."
            return f"{name} can still evolve." if info.get("evolves") else f"{name} doesn't evolve from anything."
        if kind == "types":
            return f"{name} has one type, not two."
        if kind == "colour":
            return f"{name} is {info.get('colour', 'another colour')} in the Pokédex, not {label.split()[0]}."
        return f"{name} isn't {label}."


_dex: Dex | None = None
_dex_lock = threading.Lock()


def ready(folder: Path | None = None) -> bool:
    """PokéAPI's files are here (no download)."""
    return _dex is not None or all(pokeapi.have(n, folder) for n in NEEDS)


def dex(folder: Path | None = None) -> Dex:
    """The rules, read once. Call ready() first: this never downloads."""
    global _dex
    if folder is not None:
        return Dex(folder)
    with _dex_lock:
        if _dex is None:
            _dex = Dex()
        return _dex


def forget() -> None:
    """Read the files again next time (after Data sources fetches them again)."""
    global _dex
    _dex = None


def make(day: str, d: Dex) -> list[str]:
    """A grid for day: three row rules then three column rules, the same for the same day.
    Every square has at least MIN_ANSWERS Pokémon that fit."""
    rng = random.Random(f"dexgrid-{day}")
    keys = sorted(d.rules)
    big = [k for k in keys if len(d.rules[k]["fits"]) >= MIN_ANSWERS * 3]
    for _ in range(5000):
        picked = rng.sample(big, 6)
        rows, columns = picked[:3], picked[3:]
        if len({d.rules[k]["kind"] for k in rows}) < 2 or len({d.rules[k]["kind"] for k in columns}) < 2:
            continue  # a row of three types and nothing else reads dull
        if all(len(d.answers(r, c)) >= MIN_ANSWERS for r in rows for c in columns):
            return rows + columns
    raise RuntimeError("couldn't make a grid")


def today_grid(conn: sqlite3.Connection, day: date, d: Dex) -> list[str]:
    """The day's rules, made and saved the first time anyone opens dexGRID that day."""
    key = day.isoformat()
    row = conn.execute("SELECT rules FROM grid_days WHERE day = ?", (key,)).fetchone()
    if row:
        return json.loads(row[0])
    rules = make(key, d)
    conn.execute("INSERT OR IGNORE INTO grid_days (day, rules, made_at) VALUES (?, ?, ?)",
                 (key, json.dumps(rules), clock.now()))
    conn.commit()
    return json.loads(conn.execute("SELECT rules FROM grid_days WHERE day = ?", (key,)).fetchone()[0])


def rules_of(rules: list[str], square: int) -> tuple[str, str]:
    """A square's row rule and column rule (squares 0 to 8, row by row)."""
    return rules[square // 3], rules[3 + square % 3]


_counts: tuple[float, dict[int, int]] | None = None


def card_counts(conn: sqlite3.Connection) -> dict[int, int]:
    """How many cards each Pokémon has in the local card catalog, every language. Worked out at most hourly."""
    global _counts
    if _counts and time.monotonic() - _counts[0] < 3600:
        return _counts[1]
    counts: dict[int, int] = {}
    try:
        for dex_id, n in conn.execute(
                "SELECT CAST(j.value AS INTEGER), COUNT(*) FROM index_cards c, json_each(c.dex_ids) j "
                "WHERE c.dex_ids IS NOT NULL AND json_valid(c.dex_ids) GROUP BY 1"):
            counts[dex_id] = n
    except sqlite3.OperationalError:  # no catalog yet
        pass
    _counts = (time.monotonic(), counts)
    return counts


def forget_counts() -> None:
    global _counts
    _counts = None


def base_points(answers: set[int], pick: int, counts: dict[int, int]) -> int:
    """LOW for the most printed answer of the square, HIGH for the least printed, evenly between.
    Answers printed as often as each other score the same."""
    if not counts:
        return NO_COUNTS
    if len(answers) < 2:
        return HIGH
    more = sum(1 for a in answers if counts.get(a, 0) > counts.get(pick, 0))
    return LOW + round((HIGH - LOW) * more / (len(answers) - 1))


def used_before(conn: sqlite3.Connection, user_id: int, dex_id: int, day: str) -> bool:
    return conn.execute("SELECT 1 FROM grid_answers WHERE user_id = ? AND dex_id = ? AND day < ? LIMIT 1",
                        (user_id, dex_id, day)).fetchone() is not None


def answer(conn: sqlite3.Connection, user_id: int, day: date, square: int, dex_id: int, d: Dex,
           name: str) -> dict:
    """Try dex_id in a square of the day's grid: {'ok', 'message', 'points'}. Wrong guesses cost
    nothing but are counted. Each Pokémon once per grid; a filled square stays filled."""
    key = day.isoformat()
    rules = today_grid(conn, day, d)
    if not 0 <= square <= 8:
        return {"ok": False, "message": "That square isn't on the grid.", "points": 0}
    if conn.execute("SELECT 1 FROM grid_answers WHERE user_id = ? AND day = ? AND square = ?",
                    (user_id, key, square)).fetchone():
        return {"ok": False, "message": "That square is already filled.", "points": 0}
    if dex_id not in d.info:
        return {"ok": False, "message": "That isn't a Pokémon dexGRID knows.", "points": 0}
    conn.execute("INSERT INTO grid_plays (user_id, day, guesses, points) VALUES (?, ?, 1, 0) "
                 "ON CONFLICT (user_id, day) DO UPDATE SET guesses = guesses + 1", (user_id, key))
    if conn.execute("SELECT 1 FROM grid_answers WHERE user_id = ? AND day = ? AND dex_id = ?",
                    (user_id, key, dex_id)).fetchone():
        conn.commit()
        return {"ok": False, "message": f"{name} is already on your grid. Each Pokémon once per grid.", "points": 0}
    row, column = rules_of(rules, square)
    why = d.why_not(row, dex_id, name) or d.why_not(column, dex_id, name)
    if why:
        conn.commit()
        return {"ok": False, "message": why, "points": 0}
    points = base_points(d.answers(row, column), dex_id, card_counts(conn))
    new = not used_before(conn, user_id, dex_id, key)
    points += NEW_BONUS if new else 0
    conn.execute("INSERT INTO grid_answers (user_id, day, square, dex_id, points, new, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                 (user_id, key, square, dex_id, points, int(new), clock.now()))
    filled, total = conn.execute("SELECT COUNT(*), COALESCE(SUM(points), 0) FROM grid_answers WHERE user_id = ? AND day = ?",
                                 (user_id, key)).fetchone()
    conn.execute("UPDATE grid_plays SET points = ?, solved_at = CASE WHEN ? = 9 THEN ? ELSE solved_at END "
                 "WHERE user_id = ? AND day = ?", (total, filled, clock.now(), user_id, key))
    conn.commit()
    if square in shared_squares(conn, user_id, key):
        points += SHARED
        new_note = " (new to you, and someone else picked it too)" if new else " (someone else picked it too)"
    else:
        new_note = " (new to you)" if new else ""
    message = f"{name} fits! +{points}{new_note}"
    return {"ok": True, "message": message, "points": points}


def shared_squares(conn: sqlite3.Connection, user_id: int, key: str) -> set[int]:
    """The squares of one login's grid on a day (ISO date) that another login of the same collection answered
    with the same Pokémon. Worked out when asked, so it follows answers being added and removed."""
    return {r[0] for r in conn.execute(
        "SELECT DISTINCT a.square FROM grid_answers a "
        "JOIN grid_answers b ON b.day = a.day AND b.square = a.square AND b.dex_id = a.dex_id AND b.user_id <> a.user_id "
        "JOIN users ua ON ua.id = a.user_id JOIN users ub ON ub.id = b.user_id AND ub.collection_id = ua.collection_id "
        "WHERE a.user_id = ? AND a.day = ?", (user_id, key))}


def day_points(conn: sqlite3.Connection, user_id: int, key: str) -> int:
    """One login's points on a day: its answers, plus SHARED for each square on the same wavelength."""
    total = conn.execute("SELECT COALESCE(SUM(points), 0) FROM grid_answers WHERE user_id = ? AND day = ?",
                         (user_id, key)).fetchone()[0]
    return total + SHARED * len(shared_squares(conn, user_id, key))


def points_by_day(conn: sqlite3.Connection, user_id: int) -> dict[str, int]:
    """One login's points on every day it played (ISO date -> points), same-wavelength bonus included: two
    queries however long the history, so the average on the dexGRID page doesn't slow down over the years."""
    totals = dict(conn.execute("SELECT day, SUM(points) FROM grid_answers WHERE user_id = ? GROUP BY day", (user_id,)))
    for day, n in conn.execute(
            "SELECT a.day, COUNT(DISTINCT a.square) FROM grid_answers a "
            "JOIN grid_answers b ON b.day = a.day AND b.square = a.square AND b.dex_id = a.dex_id AND b.user_id <> a.user_id "
            "JOIN users ua ON ua.id = a.user_id JOIN users ub ON ub.id = b.user_id AND ub.collection_id = ua.collection_id "
            "WHERE a.user_id = ? GROUP BY a.day", (user_id,)):
        totals[day] = totals.get(day, 0) + SHARED * n
    return totals


def board(conn: sqlite3.Connection, user_id: int, day: date, d: Dex) -> dict:
    """The day's grid as one login sees it: rules, labels, the squares filled (each with its points, the
    same-wavelength bonus included, and whether it's shared), points and guesses."""
    key = day.isoformat()
    rules = today_grid(conn, day, d)
    shared = shared_squares(conn, user_id, key)
    filled = {r["square"]: {**dict(r), "shared": r["square"] in shared, "points": r["points"] + (SHARED if r["square"] in shared else 0)}
              for r in conn.execute("SELECT square, dex_id, points, new FROM grid_answers WHERE user_id = ? AND day = ?",
                                    (user_id, key))}
    play = conn.execute("SELECT guesses, points, solved_at FROM grid_plays WHERE user_id = ? AND day = ?",
                        (user_id, key)).fetchone()
    return {"day": key, "rules": rules, "labels": [d.rules[k]["label"] for k in rules], "squares": filled,
            "filled": len(filled), "points": sum(s["points"] for s in filled.values()),
            "guesses": play["guesses"] if play else 0, "solved": bool(play and play["solved_at"]),
            "counts_ready": bool(card_counts(conn))}


def _day_counts(conn: sqlite3.Connection, user_id: int) -> dict[date, int]:
    """Squares filled on each day this login played."""
    return {date.fromisoformat(day): n for day, n in conn.execute(
        "SELECT day, COUNT(*) FROM grid_answers WHERE user_id = ? GROUP BY day", (user_id,))}


def stats(conn: sqlite3.Connection, user_id: int, today: date) -> dict:
    """One login's streak (days in a row with STREAK_SQUARES or more filled, ending today or
    yesterday), whether today already counts, squares still needed today, best streak, grids played
    and solved, and average points of solved grids."""
    counts = _day_counts(conn, user_id)
    kept = sorted(day for day, n in counts.items() if n >= STREAK_SQUARES)
    best = run = 0
    last = None
    for day in kept:
        run = run + 1 if last and day - last == timedelta(days=1) else 1
        best, last = max(best, run), day
    streak = run if last and today - last <= timedelta(days=1) else 0
    by_day = points_by_day(conn, user_id)
    points = [by_day.get(r[0], 0) for r in conn.execute(
        "SELECT day FROM grid_plays WHERE user_id = ? AND solved_at IS NOT NULL", (user_id,))]
    filled = counts.get(today, 0)
    return {"streak": streak, "best": best, "played": len(counts), "solved": len(points),
            "safe": filled >= STREAK_SQUARES, "need": max(0, STREAK_SQUARES - filled),
            "average": round(sum(points) / len(points)) if points else 0}


DAY_NAMES = ("Mon", "Tue", "Wed", "Thur", "Fri", "Sat", "Sun")  # her spelling, 14 Dec 2026


def week(conn: sqlite3.Connection, user_id: int, today: date) -> list[dict]:
    """The last 7 days, ending today: each day's short name and squares filled (#125 L10)."""
    counts = _day_counts(conn, user_id)
    days = [today - timedelta(days=n) for n in range(6, -1, -1)]
    return [{"day": d, "name": DAY_NAMES[d.weekday()], "filled": counts.get(d, 0)} for d in days]


def tab_squares(conn: sqlite3.Connection, user_id: int, day: date) -> set[int] | None:
    """The squares this login has filled today, for the tab icon. dexGRID is always on (#125 L12)."""
    return {r[0] for r in conn.execute("SELECT square FROM grid_answers WHERE user_id = ? AND day = ?",
                                       (user_id, day.isoformat()))}


def remove(conn: sqlite3.Connection, user_id: int, day: date, square: int) -> bool:
    """Take an answer off the day's grid: the square opens again and its points come off. Free.
    False when the square wasn't filled."""
    key = day.isoformat()
    gone = conn.execute("DELETE FROM grid_answers WHERE user_id = ? AND day = ? AND square = ?",
                        (user_id, key, square)).rowcount
    if gone:
        conn.execute("UPDATE grid_plays SET solved_at = NULL, points = (SELECT COALESCE(SUM(points), 0) "
                     "FROM grid_answers WHERE user_id = ? AND day = ?) WHERE user_id = ? AND day = ?",
                     (user_id, key, user_id, key))
    conn.commit()
    return bool(gone)


def scores(conn: sqlite3.Connection, user: dict, day: date) -> list[dict]:
    """Every login of the same collection with its points on the day's grid so far, you first, then the
    highest. Never their answers."""
    key = day.isoformat()
    people = [dict(r) for r in conn.execute("SELECT id, username FROM users WHERE collection_id = ? ORDER BY username",
                                            (user["collection_id"],))]
    rows = [{"username": p["username"], "me": p["id"] == user["id"], "points": day_points(conn, p["id"], key)} for p in people]
    return sorted(rows, key=lambda r: (not r["me"], -r["points"], r["username"]))
