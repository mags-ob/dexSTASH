"""#167: the data fix workbench (tools/workbench/): a clean copy built by the app's own steps, a local review page
that lists the arts that look wrong, choices saved as fix files, and fixes turned on and off. No other site."""
import json

import pytest
from fastapi.testclient import TestClient

from app import arts, data_fixes, db, main, pictures
from test_app import client  # noqa: F401
from test_art_report import CHAIN, DIM, _catalog
from test_data_fixes import _clear
from test_match_arts import store  # noqa: F401
from tools.workbench import build, fixes, review


# --- fix files -------------------------------------------------------------------------------------------------

def test_keep_apart_writes_one_checked_file_per_card_and_lists_them(tmp_path):
    files = fixes.keep_apart("sv09-117", ["ja:SV2a-181", "zh-tw:SV2a-181"], "Different pictures by the same artist.")
    assert [name for name, _ in files] == ["keep-apart-sv09-117-ja-sv2a-181", "keep-apart-sv09-117-zh-tw-sv2a-181"]
    (tmp_path / "index.json").write_text('["older.json"]')
    paths = fixes.save(files, tmp_path)
    for path in paths:  # each reads back as the app reads a fix, laid out like the files written by hand
        body = json.loads(path.read_text())
        assert data_fixes.problems(path.stem, body) == [] and body["cards"][0] == "sv09-117"
        assert '"cards": ["sv09-117", ' in path.read_text()
    assert json.loads((tmp_path / "index.json").read_text()) == sorted(
        ["older.json", "keep-apart-sv09-117-ja-sv2a-181.json", "keep-apart-sv09-117-zh-tw-sv2a-181.json"])
    assert fixes.join("sv09-117", "ja:SV9-075", "Same picture.")[0][0] == "join-sv09-117-ja-sv9-075"


def test_a_file_that_wouldnt_check_or_already_exists_saves_nothing(tmp_path):
    with pytest.raises(ValueError, match="why must say why"):
        fixes.save(fixes.keep_apart("a-1", ["b-1"], "  "), tmp_path)
    fixes.save(fixes.keep_apart("a-1", ["b-1"], "Different."), tmp_path)
    with pytest.raises(ValueError, match="already a fix file"):
        fixes.save(fixes.keep_apart("a-1", ["b-1", "c-1"], "Different."), tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["index.json", "keep-apart-a-1-b-1.json"]
    assert len(fixes.fix_id("keep_arts_apart", ["x" * 60, "y" * 60])) <= 80


# --- the clean copy ----------------------------------------------------------------------------------------------

def test_the_build_never_uses_a_database_with_a_collection_or_logins(tmp_path):
    conn = db.connect(tmp_path / "server.db")
    db.init(conn)
    conn.execute("INSERT INTO users (username, password_hash) VALUES ('misty', 'x')")
    conn.commit()
    with pytest.raises(build.NotClean, match="logins"):
        build.build(conn, None, None, say=lambda s: None, step_list=[])


def test_the_build_runs_each_step_in_order_and_a_failed_one_doesnt_stop_the_rest(tmp_path):
    conn = db.connect(tmp_path / "clean.db")
    ran, said = [], []

    def step(name, fail=False):
        def run():
            ran.append(name)
            if fail:
                raise RuntimeError("TCGdex didn't answer")
            return "ok"
        return name, run
    steps = [step("catalog:en"), step("catalog:ja", fail=True), step("fingerprints"), step("fixes")]
    done = build.build(conn, None, None, say=said.append, step_list=steps)
    assert ran == ["catalog:en", "catalog:ja", "fingerprints", "fixes"]
    assert dict(done)["catalog:ja"] == "failed: TCGdex didn't answer" and dict(done)["fixes"] == "ok"
    assert build.mine(conn) == []  # a new database: no collection, no logins, no hand fixes
    ran.clear()
    build.build(conn, None, None, say=said.append, step_list=steps, only=["catalog"])
    assert ran == ["catalog:en", "catalog:ja"]  # a second run on the same copy, only the steps asked for
    names = [name for name, _ in build.steps(conn, None, None, said.append)]
    assert names == ["catalog:en", "catalog:ja", "catalog:zh-tw", "names", "chinese", "tcgplayer", "fingerprints", "fixes"]


# --- the review page ---------------------------------------------------------------------------------------------

def _chain():
    """Hop's Snorlax's shape in the catalog: en-a ~ ja:b ~ ja:c, with ja:c far from the cover."""
    pictures.index_for("en").put([{"card": "en-a", "set": "en", "key": "k-a", "url": "https://assets.tcgdex.net/a"}],
                                 CHAIN["en-a"].reshape(1, DIM), CHAIN["en-a"].reshape(1, DIM))
    rows = [{"card": "ja:b", "set": "ja:b", "key": "k-b", "url": "https://assets.tcgdex.net/b"},
            {"card": "ja:c", "set": "ja:c", "key": "k-c", "url": "https://assets.tcgdex.net/c"}]
    vectors = __import__("numpy").stack([CHAIN["ja:b"], CHAIN["ja:c"]])
    pictures.index_for("ja").put(rows, vectors, vectors)
    pictures.index_for("en").save()
    pictures.index_for("ja").save()
    _catalog([("en", "en-a"), ("ja", "b-1"), ("ja", "c-1")])
    main.conn.execute("UPDATE index_cards SET id = 'b' WHERE id = 'b-1'")
    main.conn.execute("UPDATE index_cards SET id = 'c' WHERE id = 'c-1'")
    main.conn.commit()
    arts.rebuild(main.conn, names=None)


@pytest.fixture
def bench(client, store, tmp_path, monkeypatch):  # noqa: F811
    folder = tmp_path / "data-fixes"
    folder.mkdir()
    monkeypatch.setattr(data_fixes, "FOLDER", folder)  # the app reads the workbench's new files from here
    _clear()
    _chain()
    yield TestClient(review.make_app(main.conn, tmp_path, folder)), folder
    _clear()


def test_the_page_lists_the_chained_art_and_keep_apart_saves_a_file_and_regroups(bench):
    page, folder = bench
    html = page.get("/").text
    assert "Arts · 1" in html and "⚠ 1 card under its bar" in html and "https://assets.tcgdex.net/c" in html
    assert 'value="ja:c" checked' in html  # the far card is ticked already
    r = page.post("/keep-apart", data={"cover": "en-a", "picked": ["ja:c"], "why": "Different pictures."})
    assert r.status_code == 200 and "Saved keep-apart-en-a-ja-c.json" in r.text
    assert (folder / "keep-apart-en-a-ja-c.json").exists()
    # Applied at once (only this Pokémon is grouped again): ja:b is nearer ja:c (94%) than en-a (90%), so it stays
    # with ja:c, and en-a is on its own.
    assert arts.members(main.conn, "en-a") == ["en-a"] and set(arts.members(main.conn, "ja:c")) == {"ja:b", "ja:c"}
    assert "Arts · 0" in page.get("/").text

    # Fixes on and off: off shows the clean copy without it, and the chained art is back on the list.
    page.post("/fixes", data={"fix": "keep-apart-en-a-ja-c", "on": "0"})
    assert set(arts.members(main.conn, "en-a")) == {"en-a", "ja:b", "ja:c"}
    assert "Arts · 1" in page.get("/").text and "Turn on" in page.get("/fixes").text
    page.post("/fixes", data={"fix": "*", "on": "1"})
    assert arts.members(main.conn, "en-a") == ["en-a"]


def test_fine_hides_an_art_until_its_cards_change(bench, tmp_path):
    page, _ = bench
    report = review.art_report.flagged(main.conn)[0]
    page.post("/fine", data={"key": review.fine_key(report), "dex": report["dex"]})
    assert "Arts · 0" in page.get("/").text
    assert json.loads((tmp_path / "fine.json").read_text()) == [review.fine_key(report)]
    assert review.fine_key(dict(report, cards=report["cards"][:2])) != review.fine_key(report)


def test_join_needs_a_card_and_a_card_can_be_looked_up(bench):
    page, folder = bench
    assert "Type the card id to join." in page.post("/join", data={"cover": "en-a", "other": " ", "why": "x"}).text
    assert "en-a" in page.get("/", params={"card": "ja:b"}).text
    assert review.HOST == "127.0.0.1"  # the page never listens beyond this computer
