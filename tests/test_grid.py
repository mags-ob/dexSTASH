"""dexGRID (#150): a daily 3×3 Pokémon puzzle. Rules come from PokéAPI's species files (made up here, small),
points from the local card catalog. Nothing reaches another site."""
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from markupsafe import escape

from app import display, grid, main, pokeapi
from test_app import _login, _setup_with_set, client  # noqa: F401

TYPES = ["normal", "fire", "water", "grass", "flying", "psychic"]
COLOURS = ["red", "blue", "green", "yellow"]


def _write(folder, name, rows):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def make_files(folder, count=240):
    """count made-up Pokémon over three generations: lines of three, lines of two and ones that don't evolve,
    with one or two of six types and four colours; every tenth is legendary."""
    species, types = [], []
    dex, line = 1, 0
    while dex <= count:
        size, line = (1, 2, 3)[line % 3], line + 1
        for step in range(size):
            if dex > count:
                break
            species.append({"id": dex, "identifier": f"mon{dex}", "generation_id": 1 + (dex - 1) * 3 // count,
                            "evolves_from_species_id": dex - 1 if step else "", "evolution_chain_id": dex - step,
                            "color_id": 1 + dex % len(COLOURS), "is_legendary": int(dex % 10 == 0), "is_mythical": 0,
                            "order": dex})
            types.append({"pokemon_id": dex, "type_id": 1 + dex % len(TYPES), "slot": 1})
            if dex % 2:
                types.append({"pokemon_id": dex, "type_id": 1 + (dex // 7) % len(TYPES), "slot": 2})
            dex += 1
    types = [t for t in types if not (t["slot"] == 2 and t["type_id"] == 1 + t["pokemon_id"] % len(TYPES))]
    _write(folder, "pokemon_species", species)
    _write(folder, "pokemon_types", types)
    _write(folder, "types", [{"id": i + 1, "identifier": t} for i, t in enumerate(TYPES)])
    _write(folder, "pokemon_colors", [{"id": i + 1, "identifier": c} for i, c in enumerate(COLOURS)])


@pytest.fixture
def dexfiles(monkeypatch):
    """The made-up files where the app keeps PokéAPI's, read afresh."""
    make_files(pokeapi.FOLDER)
    grid.forget()
    grid.forget_counts()
    main.conn.execute("DELETE FROM grid_days")
    main.conn.execute("DELETE FROM grid_answers")
    main.conn.execute("DELETE FROM grid_plays")
    main.conn.execute("DELETE FROM app_meta WHERE key = 'dexgrid'")
    main.conn.commit()
    yield grid.dex()
    grid.forget()
    grid.forget_counts()
    for name in grid.NEEDS:  # other tests expect no PokéAPI files here
        pokeapi.path(name).unlink(missing_ok=True)


def _answer_for(d, rules, square, used=()):
    row, column = grid.rules_of(rules, square)
    return sorted(d.answers(row, column) - set(used))[0]


def test_rules_from_the_species_files(tmp_path):
    make_files(tmp_path)
    d = grid.dex(tmp_path)
    assert {"gen:1", "gen:2", "gen:3", "stage:none", "stage:first", "stage:final", "legendary", "types:2",
            "type:Fire", "colour:Red"} <= set(d.rules)
    assert 1 in d.rules["stage:none"]["fits"]  # 1 alone, 2 › 3, then 4 › 5 › 6
    assert {2, 4} <= d.rules["stage:first"]["fits"] and {3, 6} <= d.rules["stage:final"]["fits"]
    assert d.info[5]["stage"] == "middle"
    assert d.rules["legendary"]["fits"] == {i for i in d.info if i % 10 == 0}


def test_same_grid_for_the_same_day_and_every_square_has_three_answers(tmp_path):
    """AC2 and AC4."""
    make_files(tmp_path)
    d = grid.dex(tmp_path)
    first = grid.make("2026-12-12", d)
    assert first == grid.make("2026-12-12", d)
    assert len(set(first)) == 6
    for day in range(30):
        rules = grid.make((date(2026, 12, 1) + timedelta(days=day)).isoformat(), d)
        assert all(len(d.answers(*grid.rules_of(rules, s))) >= grid.MIN_ANSWERS for s in range(9))
    assert any(grid.make(f"2026-11-{n:02d}", d) != first for n in range(1, 10))


def test_points_rarer_answers_score_more():
    """AC7: the most printed answer of a square scores LOW, the least printed HIGH, ties the same."""
    answers = {1, 2, 3, 4, 5}
    counts = {1: 50, 2: 20, 3: 20, 4: 5, 5: 1}
    assert grid.base_points(answers, 1, counts) == grid.LOW
    assert grid.base_points(answers, 5, counts) == grid.HIGH
    assert grid.base_points(answers, 2, counts) == grid.base_points(answers, 3, counts)
    assert grid.LOW < grid.base_points(answers, 2, counts) < grid.base_points(answers, 4, counts) < grid.HIGH
    assert grid.base_points(answers, 1, {}) == grid.NO_COUNTS  # no catalog yet
    assert grid.base_points({7}, 7, counts) == grid.HIGH


def test_counts_come_from_the_local_catalog(dexfiles):
    """AC3: points read the card catalog already kept here."""
    main.conn.execute("DELETE FROM index_cards")
    for n, dex_ids in enumerate(["[4]", "[4]", "[4, 5]", None]):
        main.conn.execute("INSERT INTO index_cards (lang, id, set_id, local_id, name, folded, dex_ids) "
                          "VALUES ('en', ?, 's', ?, 'x', 'x', ?)", (f"c{n}", str(n), dex_ids))
    main.conn.commit()
    try:
        assert grid.card_counts(main.conn) == {4: 3, 5: 1}
    finally:
        main.conn.execute("DELETE FROM index_cards")
        main.conn.commit()
        grid.forget_counts()


def test_wrong_pick_says_why_and_costs_nothing(client, dexfiles):
    """AC6, AC5: any Pokémon can answer; a wrong one names the rule it missed."""
    user_id = _setup_with_set(client)
    today = display.today()
    rules = grid.today_grid(main.conn, today, dexfiles)
    row, column = grid.rules_of(rules, 0)
    wrong = next(i for i in dexfiles.info if i not in dexfiles.answers(row, column))
    r = client.post("/grid/answer", data={"square": 0, "dex": wrong}, headers={"HX-Request": "true"})
    assert r.status_code == 200 and "Try again" in r.text
    assert any(w in r.text for w in (" not ", "isn't", "evolve", "evolution line", "one type"))
    board = grid.board(main.conn, user_id, today, dexfiles)
    assert board["filled"] == 0 and board["guesses"] == 1 and board["points"] == 0

    right = _answer_for(dexfiles, rules, 0)
    r = client.post("/grid/answer", data={"square": 0, "dex": right}, headers={"HX-Request": "true"})
    assert r.status_code == 204 and r.headers["HX-Refresh"] == "true"
    board = grid.board(main.conn, user_id, today, dexfiles)
    assert board["filled"] == 1 and board["guesses"] == 2
    assert board["squares"][0]["points"] == grid.NO_COUNTS + grid.NEW_BONUS  # no catalog in tests; new to you

    again = grid.answer(main.conn, user_id, today, 1, right, dexfiles, "It")
    assert not again["ok"] and "already on your grid" in again["message"]


def test_new_to_you_bonus_only_the_first_time(client, dexfiles):
    user_id = _setup_with_set(client)
    yesterday, today = date(2026, 12, 10), date(2026, 12, 11)
    rules = grid.today_grid(main.conn, yesterday, dexfiles)
    pick = _answer_for(dexfiles, rules, 0)
    assert grid.answer(main.conn, user_id, yesterday, 0, pick, dexfiles, "It")["points"] == grid.NO_COUNTS + grid.NEW_BONUS
    rules = grid.today_grid(main.conn, today, dexfiles)
    square = next((s for s in range(9) if pick in dexfiles.answers(*grid.rules_of(rules, s))), None)
    if square is not None:
        assert grid.answer(main.conn, user_id, today, square, pick, dexfiles, "It")["points"] == grid.NO_COUNTS


def _solve(user_id, day, d):
    rules = grid.today_grid(main.conn, day, d)
    used = []
    for s in range(9):
        pick = _answer_for(d, rules, s, used)
        used.append(pick)
        assert grid.answer(main.conn, user_id, day, s, pick, d, "It")["ok"]


def test_streak_best_played_and_who_finished(client, dexfiles):
    """AC8 and AC9."""
    owner = _setup_with_set(client)
    client.post("/account/users", data={"username": "brock", "password": "onix-rocks1"})
    brock = main.conn.execute("SELECT id FROM users WHERE username = 'brock'").fetchone()[0]
    today = display.today()
    for back in (5, 4, 2, 1):
        _solve(owner, today - timedelta(days=back), dexfiles)
    s = grid.stats(main.conn, owner, today)
    assert (s["streak"], s["best"], s["played"]) == (2, 2, 4)
    _solve(owner, today, dexfiles)
    assert grid.stats(main.conn, owner, today)["streak"] == 3
    assert grid.stats(main.conn, owner, today + timedelta(days=2))["streak"] == 0

    page = client.get("/grid").text
    assert "Solved!" in page and '<span class="dg-chip"><b>brock</b> 0</span>' in page  # #125 L10: everyone's points so far
    _solve(brock, today, dexfiles)
    brock_points = grid.day_points(main.conn, brock, today.isoformat())
    page = client.get("/grid").text
    assert f'<span class="dg-chip"><b>brock</b> {brock_points}</span>' in page
    brock_pick = main.conn.execute("SELECT dex_id FROM grid_answers WHERE user_id = ? AND square = 4 AND day = ?",
                                   (brock, today.isoformat())).fetchone()[0]
    assert f"/pokemon/{brock_pick}\"" not in page or main.conn.execute(
        "SELECT 1 FROM grid_answers WHERE user_id = ? AND dex_id = ? AND day = ?", (owner, brock_pick, today.isoformat())
    ).fetchone()  # only your own answers link from the grid


def test_same_grid_for_every_login(client, dexfiles):
    """AC1 and AC2: two logins see the same rules on the same day."""
    _setup_with_set(client)
    client.post("/account/users", data={"username": "brock", "password": "onix-rocks1"})
    mine = client.get("/grid").text
    brocks = _login("brock", "onix-rocks1").get("/grid").text
    rules = json.loads(main.conn.execute("SELECT rules FROM grid_days").fetchone()[0])
    for label in (dexfiles.rules[k]["label"] for k in rules):
        shown = str(escape(label))  # the page escapes the apostrophe in "Doesn't evolve"
        assert shown in mine and shown in brocks
    assert mine.count('class="dg-sq"') == 9


def test_search_by_number_and_the_pick_sheet(client, dexfiles):
    """AC11: the pick sheet searches the app's own lists."""
    _setup_with_set(client)
    r = client.get("/grid/search", params={"q": "#12", "square": 3})
    assert 'name="dex" value="12"' in r.text and 'name="square" value="3"' in r.text
    assert "No Pokémon called that." in client.get("/grid/search", params={"q": "9999", "square": 0}).text


def test_dexgrid_is_always_on_with_no_switch(client, dexfiles):
    """#125 L12 (replaces AC10's switch): dexGRID can't be turned off; Account has no switch and the old address is gone."""
    _setup_with_set(client)
    assert 'href="/grid"' in client.get("/").text and client.get("/grid").status_code == 200
    account = client.get("/account").text
    assert "/account/dexgrid" not in account and "Daily Pokémon puzzle on Home" not in account
    assert client.post("/account/dexgrid", data={}).status_code in (404, 405)
    main.conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('dexgrid', 'off')")  # an old switch setting
    assert client.get("/grid").status_code == 200 and 'href="/grid"' in client.get("/").text


def test_waits_for_the_pokemon_list_without_reaching_out(client, monkeypatch):
    """AC3: with no PokéAPI files the page says so and starts the usual background download, never fetching itself."""
    _setup_with_set(client)
    grid.forget()
    monkeypatch.setattr(grid, "ready", lambda folder=None: False)
    started = []
    from app import web
    monkeypatch.setattr(web.background, "start", lambda key, *a, **k: started.append(key))
    page = client.get("/grid").text
    assert "Getting the Pokémon list" in page and started == ["describe"]
    assert "dg-tile" not in client.get("/").text  # Home's tile (#153) waits for the Pokémon list too


def _fill(user_id, day, d, squares):
    rules = grid.today_grid(main.conn, day, d)
    used = []
    for s in squares:
        pick = _answer_for(d, rules, s, used)
        used.append(pick)
        assert grid.answer(main.conn, user_id, day, s, pick, d, "It")["ok"]


def test_a_streak_day_needs_three_squares(client, dexfiles):
    """AC16: 3 or more squares keep the streak; solved still means all 9."""
    owner = _setup_with_set(client)
    today = display.today()
    _fill(owner, today - timedelta(days=3), dexfiles, [0, 1, 2])
    _fill(owner, today - timedelta(days=2), dexfiles, [0, 1])  # only 2: breaks the run
    _fill(owner, today - timedelta(days=1), dexfiles, [0, 1, 2, 3])
    s = grid.stats(main.conn, owner, today)
    assert (s["streak"], s["best"], s["solved"], s["safe"], s["need"]) == (1, 1, 0, False, 3)
    page = client.get("/grid").text
    assert "dg-streak need" in page and "3 more" in page
    _fill(owner, today, dexfiles, [4, 5])
    assert grid.stats(main.conn, owner, today)["need"] == 1
    _fill(owner, today, dexfiles, [6])
    s = grid.stats(main.conn, owner, today)
    assert (s["streak"], s["safe"], s["need"]) == (2, True, 0)
    assert "dg-streak safe" in client.get("/grid").text


def test_remove_an_answer_opens_the_square_and_takes_its_points(client, dexfiles):
    """AC17: removing is free; points come off; a solved grid isn't solved any more."""
    owner = _setup_with_set(client)
    today = display.today()
    _solve(owner, today, dexfiles)
    before = grid.board(main.conn, owner, today, dexfiles)
    gone = before["squares"][4]["points"]
    r = client.post("/grid/remove", data={"square": 4}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/grid"
    after = grid.board(main.conn, owner, today, dexfiles)
    assert after["filled"] == 8 and 4 not in after["squares"] and not after["solved"]
    assert after["points"] == before["points"] - gone
    play = main.conn.execute("SELECT points, solved_at FROM grid_plays WHERE user_id = ? AND day = ?",
                             (owner, today.isoformat())).fetchone()
    assert play["points"] == after["points"] and play["solved_at"] is None
    page = client.get("/grid").text
    assert page.count('data-show="dg-remove"') == 8 and page.count('data-show="dg-pick"') == 1
    assert not grid.remove(main.conn, owner, today, 4)  # already open


def test_tab_icon_mirrors_todays_squares_and_home_tile(client, dexfiles):
    """AC13, AC14: the dexGRID tab shows today's filled squares. Home's dexGRID tile came back in #153."""
    owner = _setup_with_set(client)
    _fill(owner, display.today(), dexfiles, [0, 4, 8])
    home = client.get("/").text
    assert "dg-tile" in home and "3 of 9 today" in home
    assert "3 of 9 today</span>" in home and '<span class="one dg-streak">1-day streak</span>' in home  # #125: own line
    assert "dexGRID, 3 of 9 squares today" in home
    assert home.count('class="f"') >= 3  # the tab's filled squares (top bar and phone tab bar)
    assert grid.tab_squares(main.conn, owner, display.today()) == {0, 4, 8}


def test_week_row_and_chips_replace_the_month(client, dexfiles):
    """#125 L10: the last 7 days by short name (today last), no month calendar, everyone's points as chips, you first,
    and no catalog note."""
    owner = _setup_with_set(client)
    w = grid.week(main.conn, owner, date(2026, 12, 14))  # a Monday
    assert [d["name"] for d in w] == ["Tue", "Wed", "Thur", "Fri", "Sat", "Sun", "Mon"] and w[-1]["day"] == date(2026, 12, 14)
    page = client.get("/grid").text
    assert 'class="dg-week"' in page and "dg-cal" not in page and "December</h2>" not in page
    assert page.index('class="dg-grid"') < page.index('class="dg-week"') < page.index('class="dg-who"') < page.index("dg-how")
    assert page.index("points today") < page.index('class="dg-grid"')
    assert '<span class="dg-chip me"><b>You</b> 0</span>' in page and "card catalog isn't built yet" not in page


def test_same_pick_on_the_same_square_scores_for_both(client, dexfiles):
    """#125 L11: two logins answer a square with the same Pokémon: both get SHARED more and the square shows the mark.
    It follows removals."""
    owner = _setup_with_set(client)
    client.post("/account/users", data={"username": "brock", "password": "onix-rocks1"})
    brock = main.conn.execute("SELECT id FROM users WHERE username = 'brock'").fetchone()[0]
    today = display.today()
    _fill(owner, today, dexfiles, [0])
    alone = grid.day_points(main.conn, owner, today.isoformat())
    assert "dg-same" not in client.get("/grid").text
    pick = main.conn.execute("SELECT dex_id FROM grid_answers WHERE user_id = ? AND square = 0", (owner,)).fetchone()[0]
    result = grid.answer(main.conn, brock, today, 0, pick, dexfiles, "It")
    assert result["ok"] and "someone else picked it too" in result["message"]
    assert grid.day_points(main.conn, owner, today.isoformat()) == alone + grid.SHARED
    page = client.get("/grid").text
    assert 'class="dg-same"' in page and "someone else picked it too" in page and f"+{alone + grid.SHARED}<" in page
    assert grid.remove(main.conn, brock, today, 0)
    assert grid.day_points(main.conn, owner, today.isoformat()) == alone and "dg-same" not in client.get("/grid").text


def test_describe_it_in_the_pick_sheet(client, dexfiles):
    """#125 L13: the pick sheet has Find's "Don't know the name? Describe it"; a Pokémon tapped there goes into the
    pick sheet's search instead of opening Find."""
    _setup_with_set(client)
    page = client.get("/grid").text
    sheet = page.split('id="dg-pick"', 1)[1].split("</dialog>", 1)[0]
    assert "data-describe-open" in sheet and "Don't know the name? Describe it" in sheet
    assert '<dialog class="sheet describe" id="describe"' in page and "js/describe.js" in page
    root = Path(main.__file__).parent
    assert 'data-describe-pick="{{ r.name }}"' in (root / "templates/_describe_results.html").read_text()
    js = (root / "static/js/grid.js").read_text()
    assert '#describe-results [data-describe-pick]' in js and 'htmx.trigger(q, "search")' in js


def test_week_strip_day_names_sit_only_on_readable_colour_pairs():
    """The day names are small: they sit on the bar (in the text colour) or on the theme colour (in --on, which
    themes.py keeps at 4.5:1), never on a mix of the two, which pale themes made unreadable in dark mode."""
    css = (Path(__file__).parent.parent / "app" / "static" / "css" / "grid.css").read_text(encoding="utf-8")
    week = "\n".join(line for line in css.splitlines() if line.startswith(".dg-week"))
    assert "color-mix" not in week
    assert ".dg-week .l2, .dg-week .l3 { background:var(--accent); color:var(--on); }" in week


def test_average_takes_the_same_few_queries_however_many_days(client, dexfiles):
    """The average on the dexGRID page is worked out in a fixed number of queries, not two per solved day, and
    still counts the same-wavelength bonus."""
    owner = _setup_with_set(client)
    client.post("/account/users", data={"username": "brock", "password": "onix-rocks1"})
    brock = main.conn.execute("SELECT id FROM users WHERE username = 'brock'").fetchone()[0]
    today = display.today()

    def queries():
        seen = []
        main.conn.raw.set_trace_callback(seen.append)
        try:
            s = grid.stats(main.conn, owner, today)
        finally:
            main.conn.raw.set_trace_callback(None)
        return s, len(seen)

    _solve(owner, today - timedelta(days=1), dexfiles)
    one, few = queries()
    for n in range(2, 21):
        _solve(owner, today - timedelta(days=n), dexfiles)
    pick = main.conn.execute("SELECT dex_id FROM grid_answers WHERE user_id = ? AND day = ? AND square = 0",
                             (owner, (today - timedelta(days=2)).isoformat())).fetchone()[0]
    assert grid.answer(main.conn, brock, today - timedelta(days=2), 0, pick, dexfiles, "It")["ok"]  # one shared square
    many, more = queries()
    assert more == few and many["solved"] == 20
    days = [(today - timedelta(days=n)).isoformat() for n in range(1, 21)]
    assert grid.points_by_day(main.conn, owner) == {d: grid.day_points(main.conn, owner, d) for d in days}
    assert many["average"] == round(sum(grid.day_points(main.conn, owner, d) for d in days) / 20)
