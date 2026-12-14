"""#125 C1 to C3: dexSTASH doesn't ask TCGdex the same thing again and again."""
import httpx
import pytest

from app import card_index, main, tcgdex
from test_app import _setup_with_set, client  # noqa: F401


class SavedReplies:
    """DiskCache on, in memory (tests run with the saved replies off)."""
    def __init__(self):
        self.saved = {}

    def get(self, key):
        return self.saved.get(key)

    def put(self, key, value):
        self.saved[key] = value


def _api(lang, answer):
    asked = []

    def handle(request):
        asked.append(request.url.path)
        return answer(request)
    return tcgdex.TCGdex(lang, client=httpx.Client(base_url=f"https://api.example/v2/{lang}",
                                                   transport=httpx.MockTransport(handle))), asked


def test_a_card_tcgdex_hasnt_got_isnt_asked_for_again_this_week(monkeypatch):
    """C1: a Taiwan card's Japanese version that doesn't exist is asked for once."""
    monkeypatch.setattr(tcgdex, "DISK", SavedReplies())
    api, asked = _api("ja", lambda r: httpx.Response(404, json={"error": "not found"}))
    for _ in range(3):
        with pytest.raises(tcgdex.CardNotFound):
            api.get_card_cached("SC1a-001")
        api._cards.clear()  # a new start: only the saved reply is left
    assert asked == ["/v2/ja/cards/SC1a-001"]


def test_a_network_problem_isnt_taken_for_not_found(monkeypatch):
    saved = SavedReplies()
    monkeypatch.setattr(tcgdex, "DISK", saved)
    monkeypatch.setattr(tcgdex, "RETRY_PAUSE", 0)
    api, asked = _api("ja", lambda r: httpx.Response(503))
    with pytest.raises(httpx.HTTPStatusError):
        api.get_card_cached("SV2a-001")
    assert saved.saved == {}  # asked again next time


def test_a_language_with_no_pocket_sets_isnt_asked_at_every_start(monkeypatch):
    """C2: Japanese and Chinese have no TCG Pocket series (404); asked again only after a week."""
    saved = SavedReplies()
    monkeypatch.setattr(tcgdex, "DISK", saved)
    for _ in range(3):  # three starts
        api, asked = _api("ja", lambda r: httpx.Response(404))
        api._refresh_pocket()
    assert asked == [] and saved.saved == {"ja/series/tcgp/none": True}
    first, asked = _api("zh-tw", lambda r: httpx.Response(404))
    first._refresh_pocket()
    assert asked == ["/v2/zh-tw/series/tcgp"]


def test_a_failed_set_waits_for_the_nightly_update_and_is_named(client, monkeypatch, caplog):
    """C3: a set TCGdex won't send isn't asked for on every search, and the log says which and why."""
    from test_round15d import INDEX_CARDS, IndexTCGdex, _index_on
    _setup_with_set(client)
    _index_on(monkeypatch)
    main.conn.execute("DELETE FROM app_meta WHERE key LIKE 'card_index_failed:%'")
    fake = IndexTCGdex()
    tried = []

    def fetch(api, set_id, why=None):
        tried.append(set_id)
        if set_id == "sv1":
            why.append("Server error '500 Internal Server Error'")
            return None
        return INDEX_CARDS.get(set_id)
    monkeypatch.setattr(card_index, "_fetch_set", fetch)
    fetched, errors = card_index.build(fake.api, main.conn, sleep=lambda s: None)
    assert errors == ["en sv1 (Server error '500 Internal Server Error')"]
    assert "set sv1 not fetched (Server error '500 Internal Server Error')" in caplog.text
    tried.clear()
    for _ in range(3):  # searches start the catalog again: sv1 isn't asked for
        card_index.build(fake.api, main.conn, sleep=lambda s: None)
    assert "sv1" not in tried
    # Still failing days later: still waits, as the nightly update tried it again.
    main.conn.execute("UPDATE app_meta SET value = '{\"sv1\": \"2000-01-01T00:00:00+00:00\"}' WHERE key = 'card_index_failed:en'")
    card_index.build(fake.api, main.conn, sleep=lambda s: None, retry_failed=True)  # the nightly update
    assert tried.count("sv1") == 1
    card_index.build(fake.api, main.conn, sleep=lambda s: None)
    assert tried.count("sv1") == 1


def test_card_details_tcgdex_hasnt_got_arent_asked_for_forever(client, monkeypatch, caplog):
    """Her 14 Dec report: old Japanese cards (neo3-30…) answer 404 for their own page, and the catalog asked for them
    again on every turn. They're kept without details, the log says so once, and the language is done."""
    from test_round15d import IndexTCGdex, _index_on
    _setup_with_set(client)
    _index_on(monkeypatch)
    fake = IndexTCGdex()
    card_index.build(fake.api, main.conn, sleep=lambda s: None)
    main.conn.execute("UPDATE index_cards SET illustrator = NULL, detail = NULL WHERE lang = 'en'")
    asked = []

    def gone(card_id):
        asked.append(card_id)
        raise httpx.HTTPStatusError("404", request=httpx.Request("GET", "https://x"), response=httpx.Response(404))
    monkeypatch.setattr(fake.api, "get_card", gone)
    caplog.clear()
    left = card_index.to_fill(main.conn, "en")
    assert left and card_index.fill_details(fake.api, main.conn) == 0
    assert card_index.to_fill(main.conn, "en") == 0 and len(asked) == left
    assert caplog.text.count("TCGdex has no page for") == 1 and "details of" not in caplog.text
    card_index.fill_details(fake.api, main.conn)
    assert len(asked) == left  # not asked again
