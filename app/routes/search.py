"""Search pages."""
import json
from dataclasses import dataclass, field
from html import escape
import re
import secrets
import threading
import time
from urllib.parse import quote, urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from .. import binder_pockets, catalog, chinese, display, english, extras, find_arts, handmade, inventory, notes, prices, search, spending
from .. import (card_index, card_pictures, recent, recent_searches, chase, pokemon_words, saved_searches, smart, spelling, tags,
                tcgdex, themes, tile_prices)
from ..tcgdex import LANGUAGES
from .. import web
from ..web import (_Route, _artist_matches, _build_describe, _card_pokemon, _card_view_extras, _ensure_card,
                   _evolution, _fix_row, _following, _links, _longer_names, _pokemon_name, _price, _prices_for,
                   _read_set_later, _save_found_link, _scan_fix, _set_sort, _set_values, _store_price, _tcgdex_links, background, conn,
                   current_user, log, templates)

router = APIRouter(route_class=_Route)


@dataclass
class _Ask:
    """One Find search as the address asks for it: what was typed, the filters, and the languages it covers."""
    q: str
    lang: str
    set: str
    rarity: str
    kind: str
    owned: str
    sort: str
    fix: str
    scan: str
    tag: str
    deeper: int
    loading: list  # languages left out until their card catalog is here
    langs: list  # the languages whose cards are listed
    many: bool  # set filter values carry their language: 'zh-tw:SV8a'
    set_lang: str
    set_code: str
    by: str  # "artist" when searching by artist
    picked_by: str  # the Artist chip sticks to the next search; an artist found by name doesn't
    artist_q: str
    reading: "smart.Reading"
    query: str
    number: str | None
    total: str | None
    name: str | None
    wanted_tags: list

    def searched(self) -> list[str]:
        """Every language this search asks, including ones whose cards aren't listed (for their sets)."""
        return [x for x in _expand(self.lang) if x not in self.loading]


@dataclass
class _Have:
    """What the collection already has, for marking results."""
    owned_ids: set
    stored_sets: set
    owned_sets: set
    vintage: object


@dataclass
class _Found:
    """What a Find search found, gathered language by language."""
    results: list = field(default_factory=list)
    hand: list = field(default_factory=list)  # cards added by hand
    sets: list = field(default_factory=list)  # the set filter's choices
    set_matches: list = field(default_factory=list)
    close_sets: list = field(default_factory=list)
    set_rank: dict = field(default_factory=dict)  # (language, TCGdex set id) -> 0 (oldest) .. 1 (newest)
    capped: list = field(default_factory=list)
    error: str | None = None
    translation: object = None
    translate_error: str | None = None

    def newest(self, r: dict) -> float:
        return self.set_rank.get((r.get("lang"), catalog.tcgdex_set_id(r.get("set_id") or "")), 0)


@router.get("/search")
def search_view(
    request: Request, q: str = "", lang: str = "", set: str = "", rarity: str = "", kind: str = "", owned: str = "",
    sort: str = "", fix: str = "", scan: str = "", tag: str = "", by: str = "", deeper: int = 1,
    user=Depends(current_user),
):
    ask = _read_search(request, q, lang, set, rarity, kind, owned, sort, fix, scan, tag, by, deeper)
    have = _Have(
        owned_ids={r[0] for r in conn.execute("SELECT DISTINCT card_id FROM inventory WHERE user_id = ?", (user["collection_id"],))},
        stored_sets={r[0] for r in conn.execute("SELECT set_id FROM sets")},
        owned_sets={r[0] for r in conn.execute("SELECT DISTINCT c.set_id FROM inventory i JOIN cards c ON c.id = i.card_id "
                                               "WHERE i.user_id = ?", (user["collection_id"],))},
        vintage=smart.vintage_years(conn))
    found = _Found()
    for one in ask.searched():
        one_query, one_translation = _translate(ask, found, one)
        if one == chinese.LANG:
            sets_for_match = _search_mainland(ask, found, have, one, one_translation)
        else:
            sets_for_match = _search_tcgdex(ask, found, have, one, one_query)
            _search_hand_added(ask, found, have, one, one_translation)
        _match_sets(ask, found, have, one, sets_for_match)
    close, filtered = _narrow(ask, found, have, user)
    if ask.q.strip() or ask.set:
        request.session["find_url"] = str(request.url.path) + ("?" + request.url.query if request.url.query else "")
    return _find_page(request, user, ask, found, have, close, filtered)


def _read_search(request: Request, q: str, lang: str, set: str, rarity: str, kind: str, owned: str, sort: str,
                 fix: str, scan: str, tag: str, by: str, deeper: int) -> _Ask:
    """What a Find search asks for: its languages, whether it's by artist, and the words read from what was typed."""
    # No language picked: every language, one tile per art (#95). A language picked under Filters sticks between
    # searches, like variant and condition. "Chinese" searches TCGdex's Taiwan and Hong Kong sets and the
    # mainland sets stored here.
    lang = lang or request.session.get("find_lang", ALL)
    lang = ALL if lang == ALL else tcgdex.choice_of(lang) if tcgdex.choice_of(lang) in tcgdex.CHOICES else ALL
    request.session["find_lang"] = lang
    langs = _expand(lang)
    loading = _loading(lang)
    langs = [x for x in langs if x not in loading]
    many = len(langs) > 1
    set_lang, _, set_code = set.partition(":") if many and ":" in set else (langs[0], "", set)
    if many and ":" in set:
        langs = [set_lang] if set_lang in langs else langs

    # Search by artist. The Artist chip (by=artist), or a name that is an artist and not a Pokémon. Only a whole
    # artist name counts, so a name with a digit can be one ("5ban Graphics") without catching "pikachu 25".
    by = by if by == "artist" else ""
    picked_by = by
    artist_q = " ".join(q.split())
    if not by and len(artist_q) >= 3 and any(ch.isalpha() for ch in artist_q):
        try:
            is_pokemon = web.names.species_id(artist_q) is not None or web.names.species_id(web.names.to_english(artist_q) or "") is not None
        except Exception:
            is_pokemon = False
        if not is_pokemon and chase.artist_norm(artist_q) in web._artist_norms(web.api):
            by = "artist"
    reading = _read_words(q, lang) if not by else smart.Reading(q=q, rest=q)
    if reading.set and not set:  # a set name typed in the search: that set only
        set_lang = reading.set["lang"]
        set_code = reading.set["id"]
        langs = [set_lang]
    query = reading.rest if reading.any else q
    number, total, name = search.parse_query(query)
    tag = tags.clean(tag)
    return _Ask(
        q=q, lang=lang, set=set, rarity=rarity, kind=kind if kind in search.KINDS else "", owned=owned,
        sort=sort if sort in search.SORTS else "", fix=fix, scan=scan, tag=tag,
        deeper=min(max(deeper, 1), 4),  # each step asks TCGdex about at most search.MAX_DETAILS more cards
        loading=loading, langs=langs, many=many, set_lang=set_lang, set_code=set_code, by=by, picked_by=picked_by,
        artist_q=artist_q, reading=reading, query=query, number=number, total=total, name=name,
        wanted_tags=list(dict.fromkeys(reading.tags + ([tag] if tag else []))))


def _translate(ask: _Ask, found: _Found, one: str) -> tuple[str, object]:
    """An English Pokémon name searches for that Pokémon's name in the chosen language: the words to search in
    that language, and the translation used (None when there's none)."""
    one_query, one_translation = ask.query, None
    if one != "en" and ask.name and not ask.by:
        try:
            one_translation = web.names.translate(ask.name, one)
        except Exception as e:  # name list couldn't be downloaded
            log.warning("Find couldn't load the Pokémon name list: %s", e)
            found.translate_error = "Couldn't load the Pokémon name list, so names are searched as typed."
        if one_translation:
            one_query = one_translation.name + (f" {ask.number}" if ask.number else "") + (f"/{ask.total}" if ask.total else "")
            found.translation = found.translation or one_translation
    return one_query, one_translation


def _search_mainland(ask: _Ask, found: _Found, have: _Have, one: str, one_translation) -> list[dict]:
    """Mainland sets: TCGdex lists them without cards, so they're searched here. Gives the sets a set name
    typed is matched against."""
    one_set = ask.set_code if one == ask.set_lang else ""
    one_sets = [{"id": catalog.tcgdex_set_id(r["set_id"]), "name": f"{r['name']} ({catalog.tcgdex_set_id(r['set_id'])})",
                 "plain_name": r["name"], "logo": r["logo_url"]}
                for r in conn.execute("SELECT set_id, name, logo_url FROM sets WHERE language = ? "
                                      "ORDER BY release_date DESC, set_id DESC", (one,))]
    found.set_rank.update({(one, x["id"]): 1 - i / max(len(one_sets), 1) for i, x in enumerate(one_sets)})
    found.sets += [dict(x, id=f"{one}:{x['id']}") for x in one_sets] if ask.many else one_sets
    codes = {x["id"].upper() for x in one_sets}
    if one_set and one_set.upper() not in codes:
        one_set = ""
    name, number, reading = ask.name, ask.number, ask.reading
    code, card_name, card_number = one_set or None, name, number
    if name and name.split()[0].upper() in codes:  # 'CSV7C 141'
        code, card_name = name.split()[0].upper(), " ".join(name.split()[1:]) or None
    elif number and not name and number.upper() in codes:  # 'CSV7C' alone reads like a number
        code, card_number = number.upper(), None
    if one in ask.langs and (ask.query.strip() or one_set) and not ask.wanted_tags and not ask.by:  # (no artists in these)
        rows = chinese.search_local(conn, card_number, ask.total, card_name,
                                    chinese_name=one_translation.name if one_translation and card_name else None,
                                    code=code, limit=search.MAX_SET_RESULTS if code and not (card_number or card_name)
                                    else search.MAX_RESULTS)
        for r in rows:
            if ask.rarity and (r["rarity"] or "").casefold() != ask.rarity.casefold():
                continue
            if reading.any and not (smart.name_ok(reading, r["name"]) and smart.rarity_ok(reading, r["rarity"])
                                    and ("vintage" not in reading.flags)):
                continue
            found.results.append({
                "id": r["id"], "local": True, "lang": one, "number": r["number"], "name": r["name"],
                "image_url": r["image_url"], "set_id": r["set_id"], "set_name": r["set_name"],
                "printed_total": r["printed_total"], "rarity": r["rarity"], "owned": r["id"] in have.owned_ids,
                "price": None, "english": r.get("twin_name"),
            })
    return [dict(x, lang=one, set_id=f"{one}:{x['id']}") for x in one_sets]


def _search_tcgdex(ask: _Ask, found: _Found, have: _Have, one: str, one_query: str) -> list[dict]:
    """One TCGdex language: its sets for the set filter, and its cards. Gives the sets a set name typed is
    matched against."""
    client = web.api_for(one)
    one_set = ask.set_code if one == ask.set_lang else ""
    sets_for_match = []
    try:
        tcg_sets = client.list_sets()
        found.set_rank.update({(one, x["id"]): i / max(len(tcg_sets), 1) for i, x in enumerate(tcg_sets)})
        one_sets = search.set_choices(client)
        found.sets += [dict(x, id=f"{one}:{x['id']}") for x in one_sets] if ask.many else one_sets
        sets_for_match = [{"id": s["id"], "plain_name": s["name"], "lang": one,
                           "logo": f"{s['logo']}.webp" if s.get("logo") else None,
                           "set_id": catalog.local_id(one, s["id"])} for s in reversed(tcg_sets)]
        if one_set and one_set not in {x["id"] for x in one_sets}:
            one_set = ""  # a set from another language; drop it rather than show nothing
        if one in ask.langs and (ask.query.strip() or one_set) and not ask.wanted_tags:
            cards, seen_ids = [], {}
            # "pokemon" also asks TCGdex for "pokémon", which it matches only as written.
            for form in _accent_queries(one_query, ask.name if one == "en" else None) if not ask.by else [""]:
                for r in search.find_cards(client, form, set_id=one_set or None, rarity=ask.rarity or None,
                                           kind=ask.kind or None, smart=ask.reading if ask.reading.any else None,
                                           release=getattr(client, "release_date", None), vintage_years=have.vintage,
                                           stored=_stored_detail(one), artist=ask.artist_q if ask.by else None,
                                           longer=_longer_names, deeper=ask.deeper, capped=found.capped):
                    if r["id"] not in seen_ids:
                        seen_ids[r["id"]] = True
                        cards.append(r)
            for r in cards:
                r["lang"] = one
                r["owned"] = catalog.local_id(one, r["id"]) in have.owned_ids
                r["price"] = None  # priced as they come on screen
            found.results += cards
    except Exception as e:  # network error from TCGdex: the detail goes to the Activity log
        log.warning("Find couldn't search TCGdex: %s", e)
        found.error = tcgdex.UNREACHABLE
    return sets_for_match


def _search_hand_added(ask: _Ask, found: _Found, have: _Have, one: str, one_translation) -> None:
    """Cards added by hand never come back from TCGdex, so they're looked up here."""
    if not (ask.query.strip() and not ask.set and not ask.reading.any and one in ask.langs and not ask.by):
        return
    hand_name = (one_translation.name if one_translation else ask.name) or None
    cards = handmade.for_language(conn, one, ask.number, hand_name)
    if not cards and one_translation:
        cards = handmade.for_language(conn, one, ask.number, ask.name)
    for h in cards:
        h["owned"] = h["id"] in have.owned_ids
        h["price"], h["local"] = None, True  # priced below with the rest
    found.hand += cards


def _match_sets(ask: _Ask, found: _Found, have: _Have, one: str, sets_for_match: list[dict]) -> None:
    """Sets whose name or code matches what was typed show at the top; the rest are kept for close spellings."""
    wanted = display.fold(ask.q.strip())
    if one in ask.langs and len(wanted) >= 3 and not ask.set and not ask.reading.any and not ask.by:
        english_names = english.labels(conn)["names"]  # round 27: a Japanese or Chinese set by its English name too
        for x in sets_for_match:
            if wanted in display.fold(x["plain_name"]) or wanted == display.fold(x["id"]) or \
                    wanted in display.fold(english_names.get(x["set_id"]) or ""):
                found.set_matches.append({**x, "stored": x["set_id"] in have.stored_sets, "owned": x["set_id"] in have.owned_sets})
            else:
                found.close_sets.append((x, english_names.get(x["set_id"])))


def _narrow(ask: _Ask, found: _Found, have: _Have, user) -> tuple[dict | None, bool]:
    """Filters and sorts the results, and finds close matches when nothing was found. Gives the close matches
    and whether a filter was on."""
    # No set's name has what was typed: a set it's a close spelling of, words in any order (#120).
    q, number, name = ask.q, ask.number, ask.name
    if not found.set_matches and found.close_sets and len(display.fold(q.strip())) >= 4 and not number and not _is_pokemon(q):
        for x in _close_sets(q, found.close_sets):
            found.set_matches.append({**x, "stored": x["set_id"] in have.stored_sets, "owned": x["set_id"] in have.owned_sets,
                                      "close": True})

    if ask.set and ask.set not in {x["id"] for x in found.sets}:
        ask.set = ""
    if ask.wanted_tags:  # tags live on stored cards, so a tag search lists those
        found.results = _tagged_results(ask.wanted_tags, ask.langs, number, name, found.translation,
                                        ask.set_code if ask.set else "", have.owned_ids)
    if ask.owned == "yes":
        found.results = [r for r in found.results if r["owned"]]
    elif ask.owned == "no":
        found.results = [r for r in found.results if not r["owned"]]
    if ask.sort in ("price_desc", "price_asc"):
        _price_results(found.results, user)  # sorting by price needs them all first
    found.results = search.sort_results(found.results, ask.sort, found.newest)
    # Close matches: nothing for the name and number together, so the number alone and the name alone.
    # Also for a number on its own, and whenever a filter left nothing (worked out without the filter).
    filtered = bool(ask.set or ask.rarity or ask.kind or ask.owned or ask.wanted_tags) and not ask.by
    close = None
    if not found.results and not found.hand and not ask.by and (number or (name and filtered)) and not ask.reading.any:
        close = _close_matches(ask.langs, name, number, have.owned_ids, lambda r: -found.newest(r), user)
    return close, filtered


def _pokemon_box(ask: _Ask, found: _Found, user) -> tuple[dict | None, dict | None]:
    """One Pokémon searched: its evolution line above the results (tapping one searches it), and the box with
    its sprite, ★ and tags."""
    evo, poke = None, None
    name, translation = ask.name, found.translation
    if name and web.names.available() and not ask.by:
        try:
            dex = web.names.species_id(name)
            if dex and _plain_name(web.names.english_name(dex)) in (_plain_name(name), _plain_name(translation.english if translation else "")):
                evo = _evolution(user["collection_id"], dex, start=False)
                # The box always shows the Pokémon (sprite and name, even with no evolution line),
                # its ★ (followed or not) and a link to its Pokémon set; tags only once the describer is ready.
                poke = {"dex": dex, "name": _pokemon_name(dex), "following": _following(user["collection_id"], dex),
                        "sprite": f"/sprites/{dex}.png" if themes.sprite_path(dex, False).exists() else None,
                        "tags": pokemon_words.for_pokemon(conn, web.describer, dex) if web.describer.ready() else None}
        except Exception as e:
            log.info("no evolution strip for %r: %s", name, e)
    return evo, poke


def _filter_chips(ask: _Ask, user, set_names: dict) -> tuple[dict, dict, list, dict]:
    """The filters a search carries to the next one (keep), the scan or import fix it's for (carry), the chips
    of the filters that are on (active), and each chip's link with that filter off (clear)."""
    carry = {k: v for k, v in (("fix", ask.fix if _fix_row(user, ask.fix) else ""),
                               ("scan", ask.scan if _scan_fix(user, ask.scan) else "")) if v}
    keep = {k: v for k, v in (("by", ask.picked_by), ("set", ask.set), ("rarity", ask.rarity), ("kind", ask.kind),
                              ("owned", ask.owned), ("sort", ask.sort), ("tag", ask.tag)) if v}
    active = ([(tcgdex.CHOICES[ask.lang], "lang")] if ask.lang != ALL else []) + [
        (label, key) for key, label in (("by", "Artist" if ask.by else None), ("set", set_names.get(ask.set)), ("rarity", ask.rarity),
                                        ("kind", search.KINDS.get(ask.kind)),
                                        ("owned", {"yes": "Owned", "no": "Not owned"}.get(ask.owned)),
                                        ("sort", search.SORTS.get(ask.sort)), ("tag", f"#{ask.tag}")) if key in keep and label]
    every = {"q": ask.q, "lang": ask.lang, **keep, **carry}
    clear = {key: "/search?" + urlencode({k: v for k, v in every.items() if v and k != key and not (key == "lang" and k == "set")}
                                         | ({"lang": ALL} if key == "lang" else {})) for _, key in active}
    return keep, carry, active, clear


def _find_page(request: Request, user, ask: _Ask, found: _Found, have: _Have, close: dict | None, filtered: bool):
    """Find's page for a search: the first 24 results priced, the rest kept for scrolling; or, for a deeper
    step, only the cards it added."""
    q, lang, set, name, number, by, reading = ask.q, ask.lang, ask.set, ask.name, ask.number, ask.by, ask.reading
    results, hand = found.results, found.hand
    # Spelling help: "Did you mean …?" when the name isn't a Pokémon and little was found.
    # #120: a close set or artist name too, not only a Pokémon's.
    did_you_mean = None
    if name and not number and len(results) + len(hand) < 3 and not by:
        did_you_mean = _did_you_mean(q, name, lang, [] if found.set_matches else found.close_sets)
    evo, poke = _pokemon_box(ask, found, user)
    known_rarities = [r[0] for r in conn.execute(
        "SELECT DISTINCT c.rarity FROM cards c JOIN sets s ON s.set_id = c.set_id "
        f"WHERE s.language IN ({','.join('?' * len(_expand(lang)))}) AND c.rarity IS NOT NULL",
        _expand(lang))]
    set_names = {x["id"]: x["name"] for x in found.sets}
    keep, carry, active, clear = _filter_chips(ask, user, set_names)
    # Artists whose name has what was typed, offered above the results.
    artist_hits = [] if by or evo or number or not name else [
        n for n in _artist_matches(q, 3) if chase.artist_norm(n) != chase.artist_norm(q)]
    artist_here = chase.artist(conn, ask.artist_q) if by else None
    found_cards = len(results)
    # Kept only when it found something; never a search made to fix a scan or import, nor a deeper step of one shown.
    if (q.strip() or set or ask.tag) and not (ask.fix or ask.scan) and ask.deeper == 1 and (results or hand or found.set_matches):
        _keep_recent(user, q, lang, reading, keep, found.set_matches, set_names.get(set), bool(results or hand), by)
    by_art = lang in BY_ART
    if by_art:  # one tile per art; the covers' prices are worked out as they come on screen
        if lang == ALL and not ask.sort:  # every language: newest sets first across them, not English then the rest
            results = sorted(results, key=lambda r: -found.newest(r))
        results = find_arts.tiles(conn, results, have.owned_ids, _our_id)
    # A capped search checks the next cards when you scroll past the last tile (deeper=2, 3, 4).
    further = "/search?" + urlencode({**{k: v for k, v in request.query_params.items() if k not in ("deeper", "after")},
                                      "deeper": ask.deeper + 1}) if found.capped and ask.deeper < 4 else None
    if request.query_params.get("after"):  # only the new cards are priced, in _deeper_page
        return _deeper_page(request, user, _find_pages.get(user, request.query_params["after"]), results, found.error,
                            further, lang, carry)
    # Load as you scroll: 24 now, priced; the rest 24 at a time as they come on screen.
    _price_results(results[:search.PAGE] + hand, user)
    token = _find_pages.keep(user, results, ("?" + urlencode(carry)) if carry else "", lang, further) \
        if len(results) > search.PAGE or further else None
    empty_find = not q.strip() and not set and not ask.wanted_tags and not by and not request.query_params.get("describe")
    return templates.TemplateResponse(request, "search.html", {
        "user": user, "q": q, "lang": lang, "set": set, "results": results, "error": found.error, "hand": hand,
        "number": number, "total": ask.total, "name": name, "set_matches": found.set_matches[:8],
        "rarity": ask.rarity, "kind": ask.kind, "owned": ask.owned, "kinds": search.KINDS, "sort": ask.sort, "sorts": search.SORTS,
        "rarities": search.rarity_choices(known_rarities, _expand(lang)[0]),
        "translation": found.translation, "translate_error": found.translate_error,
        "languages": tcgdex.CHOICES, "sets": found.sets,
        "filter_count": sum(1 for v in (lang != ALL, by, set, ask.rarity, ask.kind, ask.owned, ask.sort, ask.tag) if v),
        "by_art": by_art, "found_cards": found_cards, "loading": [LANGUAGES[x] for x in ask.loading],
        "by": by, "by_chip": ask.picked_by, "artist_hits": artist_hits,
        "artist_link": "/artists/" + quote(chase.artist_norm(ask.artist_q)) if by and ask.artist_q and (
            artist_here or chase.artist_norm(ask.artist_q) in web._artist_norms(web.api)) else None,
        "artist_name": (artist_here or {}).get("name") or next(
            (n for n in tcgdex.artist_names(web.api) if chase.artist_norm(n) == chase.artist_norm(ask.artist_q)), ask.artist_q) if by else "",
        "tag": ask.tag, "my_tags": tags.mine(conn),
        "variants": inventory.VARIANTS, "conditions": inventory.CONDITIONS,
        "variant": request.session.get("entry_variant", "normal"),
        "condition": request.session.get("entry_condition", "NM"),
        "origins": inventory.ORIGINS, "origin": request.session.get("entry_origin", ""),
        "max_results": search.MAX_SET_RESULTS if set else search.MAX_RESULTS,
        "token": token, "page": search.PAGE, "close": close, "filtered": filtered,
        "further": further,
        "unfiltered": "/search?" + urlencode({k: v for k, v in {"q": q, "lang": lang, **carry}.items() if v}),
        "filter_names": [label for label, key in active if key not in ("sort", "lang")],
        "fix": carry.get("fix", ""), "fix_row": _fix_row(user, ask.fix),
        "scan": carry.get("scan", ""), "scan_fix": _scan_fix(user, ask.scan),
        "carry": ("?" + urlencode(carry)) if carry else "", "keep": {**keep, **carry}, "active": active, "clear": clear,
        "from_find": True, "reading": reading, "did_you_mean": did_you_mean, "evo": evo, "poke": poke,
        "describe_word": request.query_params.get("describe", ""), "here_url": str(request.url.path) + "?" + str(request.url.query),
        "evo_href": "/search?" + urlencode({"lang": lang}) + "&q=",
        "saved": saved_searches.all_for(conn, user["id"]), "this_query": saved_searches.clean_query(request.url.query),
        "recent_views": recent.latest(conn, user["id"]) if empty_find else [],  # round 27: a tag search shows only its cards
        "recent_searches": recent_searches.latest(conn, user["id"]) if empty_find and not carry else [],
        "words_only": reading.any and not (ask.query.strip() or set or reading.set or ask.wanted_tags),
    })


def _deeper_page(request: Request, user, shown: dict | None, results: list[dict], error, further, lang: str,
                 carry: dict):
    """The cards a deeper step found that weren't showing yet, added under the ones that were. A failed step
    offers to try again."""
    if shown is None:
        return HTMLResponse("")  # the earlier results are gone (the app restarted): searching again shows them
    if error:
        return templates.TemplateResponse(request, "_find_deeper.html", {"failed": request.url.path + "?" + request.url.query})
    seen = {(r.get("lang"), r["id"]) for r in shown["results"]}
    fresh = [r for r in results if (r.get("lang"), r["id"]) not in seen]
    every = shown["results"] + fresh
    rows = fresh[:search.PAGE]
    _price_results(rows, user)
    token = _find_pages.keep(user, every, ("?" + urlencode(carry)) if carry else "", lang, further)
    return templates.TemplateResponse(request, "_find_page.html", {
        "rows": rows, "carry": shown["carry"], "lang": shown["lang"], "token": token,
        "next": len(shown["results"]) + len(rows), "total": len(every), "more": True, "further": further})


def _keep_recent(user, q: str, lang: str, reading, keep: dict, set_matches: list, set_name: str | None,
                 found_cards: bool, by: str) -> None:
    """A search that found something goes to the front of this login's recent searches (#120), as Find read it:
    a set name read from the words (perhaps misspelt) is kept spelt right, a misspelt set name alone is kept as
    the set it found, and the language actually used is kept with it."""
    words = " ".join(q.split())
    if reading.set:  # 'pikachu paledea evolvd': the other words, then the set's name as it's spelt
        set_words = reading.set.get("plain_name") or reading.set["id"]
        base = next((rq for label, rq in reading.chips if label in (set_words, reading.set.get("label"))), words)
        words = f"{base} {set_words}".strip()
    close = [m for m in set_matches if m.get("close")]
    if close and not found_cards:  # 'evolved paldea' alone
        words = english.labels(conn)["names"].get(close[0]["set_id"]) or close[0]["plain_name"] or close[0]["id"]
    if by:
        kind = "artist"
    elif (set_matches and not found_cards) or (keep.get("set") and not words):
        kind = "set"
    else:
        kind = "words"
    label = words or set_name or (f"#{keep['tag']}" if keep.get("tag") else "")
    sub = [tcgdex.CHOICES[lang]] if lang != ALL and lang in tcgdex.CHOICES else []
    sub += [x for x in (set_name if label != set_name else None, search.SORTS.get(keep.get("sort", "")),
                        {"yes": "Owned", "no": "Not owned"}.get(keep.get("owned", "")), keep.get("rarity"),
                        search.KINDS.get(keep.get("kind", ""))) if x]
    if not sub and kind in ("set", "artist"):
        sub = [kind.capitalize()]
    href = recent_searches.search_href({"q": words, "lang": lang, **keep})
    recent_searches.record(conn, user["id"], href, label, " · ".join(sub), kind)


def _is_pokemon(text: str) -> bool:
    """Whether text is a Pokémon's name (English or as Find translates it)."""
    try:
        return web.names.available() and (web.names.species_id(text) is not None
                                          or web.names.species_id(web.names.to_english(text) or "") is not None)
    except Exception:
        return False


def _set_href(x: dict, stored: bool) -> str:
    """A set from Find: its own page when it's stored here, its preview when not (as Find's set results link)."""
    return f"/sets/{x['set_id']}?from=find" if stored else f"/set-preview/{x['lang']}/{quote(x['id'])}"


def _close_sets(q: str, pairs: list[tuple[dict, str | None]], limit: int = 3) -> list[dict]:
    """Sets whose name (or English name) is a close spelling of what was typed, words in any order (#120),
    closest first. The same cutoff as a set name read from the search (smart.read), so plain words aren't
    taken for set names. #152: the quick check the as-you-type suggestions use, not a full comparison per set."""
    by_name: dict[str, list[int]] = {}
    for i, (x, english_name) in enumerate(pairs):
        for n in (x.get("plain_name"), english_name):
            if n:
                by_name.setdefault(n, []).append(i)
    best: dict[int, float] = {}
    for score, n in spelling.alike(q, list(by_name), 0.85, any_order=True):
        for i in by_name[n]:
            best[i] = max(best.get(i, 0.0), score)
    ranked = sorted(best, key=lambda i: (-best[i], i))  # a tie keeps the sets' own order
    return [pairs[i][0] for i in ranked[:limit]]


def _artist_words(artists: list[str]) -> dict[str, str]:
    """Each word of 4 letters or more in an artist's name, pointing at the whole name, so one misspelt word
    ("Komya") still finds the artist."""
    words: dict[str, str] = {}
    for a in artists:
        for w in a.split():
            if len(w) >= 4:
                words.setdefault(w, a)
    return words


def _closest_artist(name: str, artists: list[str], floor: float) -> tuple[float, str] | None:
    """The closest artist to what was typed, as (score, whole name): by the whole name, or for one typed word by
    any one word of the name."""
    found = spelling.closest(name, artists, any_order=True, floor=floor)
    if " " in name.strip() or len(name.strip()) < 4:
        return found
    words = _artist_words(artists)
    one = spelling.closest(name, list(words), floor=floor)
    if one is not None and (found is None or one[0] > found[0]):
        found = (one[0], words[one[1]])
    return found


def _did_you_mean(q: str, name: str, lang: str, close_sets: list) -> dict | None:
    """One suggestion for a search that found little: the closest Pokémon, set or artist name (#120). A name typed
    exactly gives nothing (it's spelt right); a Pokémon wins a tie. Only lists already kept here are used."""
    pools: list[tuple[str, list[str]]] = []
    if web.names.available():
        try:
            if web.names.species_id(name) is not None:
                return None
            pools.append(("pokemon", web.names.english_names()))
        except Exception:
            pass
    by_name: dict[str, dict] = {}
    for x, english_name in close_sets:
        for n in (x.get("plain_name"), english_name):
            if n:
                by_name.setdefault(n, x)
    if by_name:
        pools.append(("set", list(by_name)))
    artists = list(tcgdex.artist_names())  # no api: the list already kept, never a request while searching
    if artists:
        pools.append(("artist", artists))
    best = None
    for kind, names in pools:
        if kind == "artist":
            found = _closest_artist(name, names, 0.75)
        else:
            found = spelling.closest(name, names, any_order=kind != "pokemon", floor=0.75)
        if found is None:
            if any(spelling._plain(n) == spelling._plain(name) for n in names):
                return None  # spelt right as one of these
            continue
        rank = (found[0], kind == "pokemon")
        if best is None or rank > best[0]:
            best = (rank, kind, found[1])
    if best is None:
        return None
    _, kind, guess = best
    if kind == "set":
        x = by_name[guess]
        stored = bool(conn.execute("SELECT 1 FROM sets WHERE set_id = ?", (x["set_id"],)).fetchone())
        return {"name": guess, "kind": "set", "href": _set_href(x, stored)}
    if kind == "artist":
        return {"name": guess, "kind": "artist", "href": "/search?" + urlencode({"q": guess, "lang": lang})}
    return {"name": guess, "kind": "pokemon", "href": "/search?" + urlencode(
        {"q": " ".join([guess] + [w for w in q.split() if w not in name.split()]), "lang": lang})}


def _stored_detail(lang: str):
    """For Find's rarity and type filters: a stored card's rarity and types, so TCGdex is asked
    only about cards that aren't stored here."""
    def lookup(tcgdex_id: str) -> dict | None:
        row = conn.execute("SELECT rarity, types FROM cards WHERE id = ?", (catalog.local_id(lang, tcgdex_id),)).fetchone()
        if row is None or not row["types"]:  # no types stored: TCGdex says what kind of card it is
            return None
        return {"rarity": row["rarity"], "types": [t for t in row["types"].split(",") if t]}
    return lookup


_accent_words: dict = {}


def _accent_queries(query: str, name: str | None) -> list[str]:
    """The search as typed, plus the same with accented spellings of its words ("pokemon" -> "pokémon",
    "flabebe" -> "flabébé"), from stored English card names and Pokémon names."""
    if not name:
        return [query]
    if "words" not in _accent_words or _accent_words["at"] < time.monotonic() - 600:
        words: dict[str, str] = {}
        texts = [r[0] for r in conn.execute("SELECT DISTINCT c.name FROM cards c JOIN sets s ON s.set_id = c.set_id "
                                            "WHERE s.language = 'en'")]
        try:
            texts += web.names.english_names() if web.names.available() else []
        except Exception:
            pass
        for text in texts:
            for word in re.findall(r"[^\W\d_][\w'’.-]*", text or ""):
                plain = display.fold(word)
                if not word.isascii() and plain.isascii():
                    words.setdefault(plain, word)
        _accent_words.update(at=time.monotonic(), words=words)
    swapped = " ".join(_accent_words["words"].get(display.fold(w), w) if w.isascii() else w for w in name.split())
    return [query] + ([query.replace(name, swapped, 1)] if swapped != name else [])


def _our_id(r: dict) -> str:
    return r["id"] if r.get("local") else catalog.local_id(r.get("lang") or "en", r["id"])


def _price_results(results: list[dict], user=None) -> None:
    """Find's tile prices (round 27): the same main price the card page shows, from what's stored (tile_prices).
    A result whose set has no TCGCSV prices yet gets price_pending, and that set is read in the background
    (one read per set); /search/prices fills those tiles in when it's done."""
    rows = [r for r in results if not r.get("_priced")]
    if not rows:
        return
    cards = [{"key": i, "id": _our_id(r), "lang": r.get("lang") or "en", "set_id": None if r.get("local") else r.get("set_id"),
              "set_name": r.get("set_name"), "number": r.get("number"),
              "english": r.get("english") or (r.get("name") if (r.get("lang") or "en") == "en" else None)}
             for i, r in enumerate(rows)]
    try:
        found, waiting = tile_prices.for_cards(conn, cards, user["collection_id"] if user else None)
    except Exception as e:  # no price is better than no results
        log.info("no Find prices: %s", e)
        found, waiting = {}, set()
    waiting_sets = {(lang, set_id) for lang, set_id, _ in waiting}
    chased = {x[0] for x in conn.execute("SELECT DISTINCT card_id FROM wants WHERE user_id = ?",
                                         (user["collection_id"],))} if user else set()
    for i, r in enumerate(rows):
        r["chased"] = cards[i]["id"] in chased
        r["price"] = found.get(i)
        r["price_pending"] = r["price"] is None and ((r.get("lang") or "en"), r.get("set_id")) in waiting_sets and not r.get("local")
        r["_priced"] = True
    for lang, set_id, set_name in waiting:
        _read_set_later(lang, set_id, set_name)
    _waiting_tiles.keep(user, {f"{r.get('lang') or 'en'}|{r['id']}": cards[i] for i, r in enumerate(rows) if r["price_pending"]})


class WaitingTiles:
    """Find's tiles whose set is being read (key 'lang|TCGdex id' -> what tile_prices needs), so /search/prices
    can price them when it's done. A few hundred per collection, for half an hour."""

    KEEP, MOST = 1800, 600

    def __init__(self):
        self.tiles: dict[int, dict[str, tuple[float, dict]]] = {}
        self._lock = threading.Lock()

    def keep(self, user, tiles: dict[str, dict]) -> None:
        if not user or not tiles:
            return
        now = time.monotonic()
        with self._lock:
            mine = self.tiles.setdefault(user["collection_id"], {})
            for key in [k for k, (at, _) in mine.items() if at < now - self.KEEP]:
                del mine[key]
            mine.update({k: (now, v) for k, v in tiles.items()})
            for key in list(mine)[:-self.MOST]:
                del mine[key]

    def get(self, user, keys: list[str]) -> dict[str, dict]:
        with self._lock:
            mine = self.tiles.get(user["collection_id"], {})
            return {k: mine[k][1] for k in keys if k in mine}


_waiting_tiles = WaitingTiles()


@router.get("/search/prices")
def search_prices(k: list[str] = Query([]), user=Depends(current_user)):
    """Prices for Find's "Checking price…" tiles once their sets are read: key -> price as shown, '' for no price
    (the set was read and has none), and keys still waiting are left out."""
    wanted = _waiting_tiles.get(user, k[:200])
    found, waiting = tile_prices.for_cards(conn, [dict(c, key=key) for key, c in wanted.items()], user["collection_id"])
    still = {(lang, set_id) for lang, set_id, _ in waiting}
    out = {}
    for key, c in wanted.items():
        if key in found:
            out[key] = display.money(found[key])
        elif (c["lang"], c["set_id"]) not in still:
            out[key] = ""
    return JSONResponse(out)


def _close_matches(langs: list[str], name: str | None, number: str | None, owned_ids: set,
                   newest=None, user=None) -> dict | None:
    """Nothing was found: cards with the number in other sets whose names are close (any name when only a number
    was typed, newest sets first), and cards with the name in other sets (12 of each). No filters apply."""
    by_number, by_name = [], []
    for one in langs:
        if one == chinese.LANG:
            continue
        client = web.api_for(one)
        try:
            if number:
                briefs = client.search_cards(local_id=search._number_forms(number))
                close = [c for c in briefs if search._same_number(c.get("localId", ""), number)
                         and (not name or display.fold(name) in display.fold(c.get("name"))
                              or spelling._score(name, c.get("name") or "") >= 0.6)]
                by_number += [dict(r, lang=one) for r in search.find_cards(client, number) if r["id"] in {c["id"] for c in close}]
            if name:
                by_name += [dict(r, lang=one) for r in search.find_cards(client, name)]
        except Exception as e:
            log.info("no close matches in %s: %s", one, e)
    if newest and not name:
        by_number.sort(key=newest)
    rows = (by_number[:12], by_name[:12])
    for r in rows[0] + rows[1]:
        r["owned"] = catalog.local_id(r["lang"], r["id"]) in owned_ids
        r["price"] = None
    _price_results(rows[0] + rows[1], user)
    return {"number": rows[0], "name": rows[1]} if rows[0] or rows[1] else None


class FindPages:
    """Find's results kept for a while, so the next 24 can be sent as you scroll."""

    KEEP = 1800

    def __init__(self):
        self.pages: dict[str, dict] = {}
        self._lock = threading.Lock()  # Searches run in several threads at once

    def keep(self, user, results: list[dict], carry: str, lang: str, further: str | None = None) -> str:
        now = time.monotonic()
        token = secrets.token_urlsafe(12)
        with self._lock:
            for old in [t for t, p in self.pages.items() if p["at"] < now - self.KEEP] + list(self.pages)[:-20]:
                self.pages.pop(old, None)
            self.pages[token] = {"at": now, "collection": user["collection_id"], "results": results, "carry": carry, "lang": lang,
                                 "further": further}
        return token

    def get(self, user, token: str) -> dict | None:
        with self._lock:
            page = self.pages.get(token)
        return page if page and page["collection"] == user["collection_id"] else None


_find_pages = FindPages()


@router.get("/search/more")
def search_more(request: Request, t: str = "", offset: int = 0, user=Depends(current_user)):
    """The next 24 of Find's results, priced as they come on screen."""
    page = _find_pages.get(user, t)
    if page is None:
        return HTMLResponse("")  # gone (the app restarted): searching again shows them
    offset = max(0, offset)
    rows = page["results"][offset:offset + search.PAGE]
    _price_results(rows, user)
    return templates.TemplateResponse(request, "_find_page.html", {
        "rows": rows, "carry": page["carry"], "lang": page["lang"], "token": t, "next": offset + search.PAGE,
        "total": len(page["results"]), "more": True, "further": page.get("further")})


def _tagged_results(wanted: list[str], langs: list[str], number, name, translation, set_code: str,
                    owned_ids: set) -> list[dict]:
    """Find with a tag: the stored cards with every tag, narrowed by the name, number and set typed."""
    ids = tags.cards_with(conn, wanted)
    if not ids:
        return []
    rows = conn.execute(
        f"SELECT c.*, s.name AS set_name, s.language, s.printed_total FROM cards c JOIN sets s ON s.set_id = c.set_id "
        f"WHERE c.id IN ({','.join('?' * len(ids))}) AND s.language IN ({','.join('?' * len(langs))}) "
        "ORDER BY s.release_date DESC, c.sort_number", [*ids, *langs]).fetchall()
    names_wanted = [search._fold(n) for n in (name, translation.name if translation else None) if n]
    out = []
    for r in rows:
        if names_wanted and not any(n in search._fold(r["name"]) or n in search._fold(r["twin_name"] or "") for n in names_wanted):
            continue
        if number and not search._same_number(r["number"], number):
            continue
        if set_code and catalog.tcgdex_set_id(r["set_id"]).casefold() != set_code.casefold():
            continue
        out.append({"id": r["id"], "local": True, "lang": r["language"], "number": r["number"], "name": r["name"],
                    "image_url": r["image_url"], "set_id": r["set_id"], "set_name": r["set_name"],
                    "printed_total": r["printed_total"], "rarity": r["rarity"], "owned": r["id"] in owned_ids,
                    "price": None, "english": r["twin_name"]})
    return out[:search.MAX_SET_RESULTS]


def _plain_name(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _read_words(q: str, lang: str) -> "smart.Reading":
    """Find's smart words: set names and codes for this language, printings, shiny, full art,
    vintage, ex/V/…, and your tags."""
    if not q.strip():
        return smart.Reading(q=q, rest=q)
    candidates = []
    for one in _expand(lang):
        try:
            if one == chinese.LANG:
                listed = [{"id": catalog.tcgdex_set_id(r[0]), "plain_name": r[1]} for r in
                          conn.execute("SELECT set_id, name FROM sets WHERE language = ?", (one,))]
            else:
                listed = [{"id": x["id"], "plain_name": x["name"]} for x in web.api_for(one).list_sets()]
        except Exception:
            continue
        for x in listed:
            # Names only in English (what you type); codes in every language.
            candidates.append({"id": x["id"], "plain_name": x["plain_name"] if one == "en" else "", "lang": one,
                               "label": x["plain_name"]})
    english = set()
    if web.names.available():
        try:
            english = {n.lower() for n in web.names.english_names()}
        except Exception:
            pass
    reading = smart.read(q, candidates, tags.mine(conn), is_pokemon=lambda text: text.lower() in english)
    if reading.set and not reading.rest and not (reading.flags or reading.mechanics or reading.tags):
        return smart.Reading(q=q, rest=q)  # just a set's name: Find lists matching sets at the top, as before
    if reading.set and not reading.set.get("plain_name"):  # matched by code: show the set's name on its chip
        reading.chips = [(reading.set["label"] if label == reading.set["id"] else label, rq) for label, rq in reading.chips]
    return reading


@router.get("/search/suggest", response_class=HTMLResponse)
def search_suggest(q: str = "", lang: str = "en", user=Depends(current_user)):
    """Close Pokémon, set and artist names under the Find box as you type (#120; never changes the search by
    itself). Only lists already kept here are used, so typing never waits on another site."""
    reading = _read_words(q, lang) if q.strip() else None
    _, _, name = search.parse_query(reading.rest if reading and reading.any else q)
    if not name:
        return HTMLResponse("")
    chips: list[tuple[str, str]] = []  # (label, href)
    if web.names.available():
        try:
            rest = [w for w in q.split() if w not in name.split()]
            chips += [(n, "/search?" + urlencode({"q": " ".join([n] + rest), "lang": lang}))
                      for n in spelling.suggest(name, web.names.english_names())]
        except Exception:
            pass
    if not (reading and reading.any):
        known = _known_sets(lang)
        chips += [(f"{n} · Set", known[n]) for n in spelling.suggest(name, list(known), n=3, any_order=True)]
        artists = list(tcgdex.artist_names())
        named = spelling.suggest(name, artists, n=2, any_order=True)
        if not named and " " not in name.strip() and len(name.strip()) >= 4:  # one word of a name, e.g. "Komya"
            words = _artist_words(artists)
            named = list(dict.fromkeys(words[w] for w in spelling.suggest(name, list(words), n=2)))
        chips += [(f"{n} · Artist", "/search?" + urlencode({"q": n, "lang": lang})) for n in named]
    if not chips:
        return HTMLResponse("")
    items = "".join(f'<a class="chip" href="{escape(href)}">{escape(label)}</a>' for label, href in chips[:6])
    return HTMLResponse(f'<div class="suggest" role="list" aria-label="Did you mean">{items}</div>')


def _known_sets(lang: str) -> dict[str, str]:
    """Set name -> its link, from the sets stored here (English names for Japanese and Chinese ones) and the English
    set list already downloaded. Never downloads anything, so it's safe while typing."""
    langs = set(_expand(lang))
    found: dict[str, str] = {}
    for r in conn.execute("SELECT set_id, name, english_name, language FROM sets"):
        shown = r["english_name"] or (r["name"] if r["language"] == "en" else None)
        if shown and r["language"] in langs:
            found.setdefault(shown, f"/sets/{r['set_id']}?from=find")
    if "en" in langs:
        for x in getattr(web.api, "_sets", None) or []:  # loaded already, or skipped: never fetched here
            if x.get("name"):
                found.setdefault(x["name"], f"/set-preview/en/{quote(x['id'])}")
    return found


@router.post("/search/recent/remove")
def search_recent_remove(href: str = Form(""), user=Depends(current_user)):
    recent_searches.remove(conn, user["id"], href)
    return RedirectResponse("/search", status_code=303)


@router.post("/search/recent/clear")
def search_recent_clear(user=Depends(current_user)):
    recent_searches.clear(conn, user["id"])
    return RedirectResponse("/search", status_code=303)


@router.post("/search/saved")
def search_save(name: str = Form(""), query: str = Form(""), user=Depends(current_user)):
    try:
        saved_searches.save(conn, user["id"], name, query)
    except ValueError as e:
        return RedirectResponse("/search?" + saved_searches.clean_query(query) + "&saved_error=" + quote(str(e)), status_code=303)
    return RedirectResponse("/search?" + saved_searches.clean_query(query), status_code=303)


@router.post("/search/saved/rename")
def search_saved_rename(name: str = Form(...), new: str = Form(""), user=Depends(current_user)):
    saved_searches.rename(conn, user["id"], name, new)
    return RedirectResponse("/search", status_code=303)


@router.post("/search/saved/delete")
def search_saved_delete(name: str = Form(...), user=Depends(current_user)):
    saved_searches.delete(conn, user["id"], name)
    return RedirectResponse("/search", status_code=303)


ALL = "all"  # Find's default: no language picked, every language grouped by art (#95)
BY_ART = (ALL, "en", "ja", "zh")  # languages shown one tile per art; Korean is searched on its own, as before


def _expand(lang: str) -> list[str]:
    """The languages a Find search covers: every grouped language for ALL, else the picked one's."""
    return list(find_arts.FIND_LANGS) if lang == ALL else tcgdex.expand(lang)


def _loading(lang: str) -> list[str]:
    """With every language: the ones left out because their card catalog isn't complete yet (it's fetched in the
    background meanwhile), so a search never waits on TCGdex for them. English is always searched, as one
    language is today; with the catalog switched off, every language asks TCGdex."""
    if lang != ALL or not card_index.enabled():
        return []
    return [one for one in find_arts.FIND_LANGS
            if one not in ("en", chinese.LANG) and not card_index.ready(web.api_for(one))]


@router.get("/describe", response_class=HTMLResponse)
def describe_pokemon(request: Request, words: str = "", colour: str = "", kind: list[str] = Query([]), lang: str = ALL,
                     user=Depends(current_user)):
    """Find's "Don't know the name?": sprites of the Pokémon that fit what you typed and picked."""
    ctx = {"user": user, "lang": lang if lang in tcgdex.CHOICES or lang == ALL else ALL, "results": [], "state": "ready",
           "asked": bool(words.strip() or colour or any(kind))}
    kind = [k for k in kind if k][:2]  # up to two types; a Pokémon must have both
    if not web.describer.ready():
        job = background.last("describe")
        if job is not None and job.error and not job.running:
            ctx["state"] = "failed"
        else:
            background.start("describe", "Getting the Pokédex for Describe a Pokémon", _build_describe)
            ctx["state"] = "loading"
    elif ctx["asked"]:
        ctx["results"] = [dict(r, sprite=f"/sprites/{r['dex']}.png" if themes.sprite_path(r["dex"], False).exists() else None)
                          for r in web.describer.search(words, colour, kind)]
        ctx["used"] = web.describer.read(words, colour, kind)["chips"]  # typed colour/type/legendary words: chips
    return templates.TemplateResponse(request, "_describe_results.html", ctx)


@router.get("/set-preview/{lang}/{set_id}")
def set_preview(request: Request, lang: str, set_id: str, user=Depends(current_user)):
    """A set from Find that isn't stored here yet, every card in color."""
    if lang not in LANGUAGES:
        raise HTTPException(404)
    ours = catalog.local_id(lang, set_id)
    if conn.execute("SELECT 1 FROM sets WHERE set_id = ?", (ours,)).fetchone():
        return RedirectResponse(f"/sets/{ours}?from=find", status_code=303)
    try:
        data = tcgdex.cached_set(web.api_for(lang), set_id)
    except Exception as e:
        log.warning("couldn't load set %s from TCGdex: %s", set_id, e)
        raise HTTPException(502, "Couldn't load this set from TCGdex. Try again in a minute.")
    cards = [{"id": c["id"], "number": c["localId"], "name": c["name"], "image_url": tcgdex.image_url(c.get("image"))}
             for c in data.get("cards", [])]
    cards.sort(key=lambda c: (search.parse_number(c["number"], 0)[0], c["number"]))
    from .sets import keep_set
    keep_set(user, ours, data.get("name") or set_id, lang, f"/set-preview/{lang}/{quote(set_id)}")
    return templates.TemplateResponse(request, "set_preview.html", {
        "user": user, "set": data, "lang": lang, "cards": cards, "from_find": True,
        "logo": f"{data['logo']}.webp" if data.get("logo") else None,
        "official": (data.get("cardCount") or {}).get("official"),
        "tcgdex_set_url": f"{tcgdex.BASE_URL}/{lang}/sets/{quote(set_id)}",
        "set_sort": _set_sort(request, user), "set_values": _set_values(lang, set_id, data.get("name")),
    })


@router.post("/preview/{lang}/{card_id}/modify")
def preview_modify(lang: str, card_id: str, set_id: str = Form(...), open: str = Form("mod-price"),
                   user=Depends(current_user)):
    """The ⋯ menu on a card that isn't stored yet: load its set, then open the pop-up on its own page."""
    our_card_id = _ensure_card(lang, set_id, card_id)
    pick = open if open in ("mod-price", "mod-links", "mod-picture", "mod-pokemon") else "mod-price"
    return RedirectResponse(f"/cards/{our_card_id}?from=find&open={pick}", status_code=303)


@router.post("/preview/{lang}/{card_id}/link/{site}")
def preview_found_link(lang: str, card_id: str, site: str, set_id: str = Form(...), url: str = Form(...),
                       pc_price: str = Form(""), user=Depends(current_user)):
    """The link pop-up on a Find preview: the card is kept in the catalogue with its link, not added to your cards."""
    if site not in web.LINK_LABELS:
        raise HTTPException(400)
    return _save_found_link(_ensure_card(lang, set_id, card_id), site, url, user, pc_price)


@router.get("/preview/{lang}/{card_id}/cardtrader-check")
def preview_cardtrader_check(lang: str, card_id: str, set_id: str = "", user=Depends(current_user)):
    """#152: a preview's "Checking CardTrader…" asks here instead of loading the whole page each time. Done once the
    set is stored (the preview then opens as the card's page) or the read can't go on."""
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (catalog.local_id(lang, card_id),)).fetchone():
        return web.cardtrader_check_reply(True)
    return web.cardtrader_check_reply(web.ask_cardtrader_preview(lang, set_id, card_id) != "checking")


@router.get("/preview/{lang}/{card_id}")
def preview(request: Request, lang: str, card_id: str, user=Depends(current_user)):
    """A card from search, before it's added. Cards from sets you've loaded
    open their own page instead."""
    our_card_id = catalog.local_id(lang, card_id)
    fix, scan = request.query_params.get("fix"), request.query_params.get("scan")
    # #125: a card whose set the whole catalog has is stored from it at once (no download) and opens as its page.
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (our_card_id,)).fetchone() or web.from_catalog(our_card_id):
        carry = f"?fix={fix}" if fix else (f"?scan={scan}" if scan else "?from=find")
        return RedirectResponse(f"/cards/{our_card_id}{carry}", status_code=303)
    try:
        card = search.preview(web.api_for(lang), card_id)
    except Exception as e:
        log.warning("couldn't load card %s from TCGdex: %s", card_id, e)
        raise HTTPException(502, "Couldn't load this card from TCGdex. Try again in a minute.")
    card_prices, pricing = _prices_for(our_card_id, card, card["detail"])
    # #137 (12 Dec, her pick): every card opened has its set stored in the background, then CardTrader is read for
    # it, so it becomes a card page with full prices. The page never waits; a price already here shows meanwhile.
    cardtrader_check = web.ask_cardtrader_preview(lang, card["set_id"], card_id)
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (our_card_id,)).fetchone():  # loaded at once (tests)
        return RedirectResponse(f"/cards/{our_card_id}?from=find", status_code=303)
    if card_prices:
        cardtrader_check = None
    if not request.headers.get("HX-Request"):  # the price box's refresh isn't a new view
        recent.record(conn, user["id"], our_card_id, card.get("name"), card.get("number"), card.get("image_url"), f"/preview/{lang}/{card_id}")
    links = _links(card, lang, pricing, None, our_card_id)
    flags = {"has_normal": "normal", "has_reverse": "reverse", "has_holo": "holo", "has_first_ed": "firstEdition"}
    card_flags = {flag: bool(card["variants"].get(key)) for flag, key in flags.items()}
    offered = inventory.offered_variants(card_flags, prices.real_variants(card_prices))
    pics = card_pictures._unique(extras.pictures(dict(card, pricing_json=json.dumps(card["detail"].get("pricing"))), None)
                                 + card_pictures.more(conn, our_card_id))
    pics = card_pictures.large(pics)
    picture_waiting = not card_pictures.known(pics) and bool(card_pictures.ask(conn, [our_card_id]) or card_pictures.waiting(conn, our_card_id))
    return templates.TemplateResponse(request, "card.html", {
        **_card_view_extras(request, card, lang, card_prices, offered, [], links),
        "user": user, "card": card, "preview": True, "holdings": [], "chase": None, "notes": [], "history": [],
        "fix_row": _fix_row(user, fix), "scan_fix": _scan_fix(user, scan),
        "prices": card_prices, "cardtrader_check": cardtrader_check,
        "cardtrader_poll": f"/preview/{lang}/{quote(card_id, safe='')}/cardtrader-check?set_id={quote(card['set_id'] or '')}",
        "lang": lang, "tcgdex_card_id": card_id, "tcgdex_set": card["set_id"],
        "tcgdex_links": _tcgdex_links(card, lang, card_id, card["set_id"]),
        "pics": pics, "picture_waiting": picture_waiting, "picture_id": our_card_id,
        "from_find": True, "offered": offered, "extra": None, "extra_price": None, "extra_source": None,
        "site_labels": web.LINK_LABELS,
        "pokemon": _card_pokemon(user, card["name"], lang), "pokemon_sets": chase.followed(conn, user["collection_id"]),
        "card_languages": find_arts.card_languages(conn, user["collection_id"], our_card_id),
        "variants": inventory.VARIANTS, "conditions": inventory.CONDITIONS,
        "condition": request.session.get("entry_condition", "NM"),
        "origins": inventory.ORIGINS, "origin": request.session.get("entry_origin", ""),
    })


@router.post("/search/add")
def search_add(
    request: Request, card_id: str = Form(...), set_id: str = Form(...), lang: str = Form("en"),
    variant: str = Form("normal"), condition: str = Form("NM"), note: str = Form(""), origin: str = Form(""),
    quantity: int = Form(1), paid: str = Form(""), user=Depends(current_user),
):
    """Add a card picked from search, loading its set first if it's new.
    card_id and set_id are TCGdex ids in the given language."""
    if variant not in inventory.VARIANTS or condition not in inventory.CONDITIONS:
        raise HTTPException(400, "Unknown variant or condition.")
    request.session["entry_variant"] = variant
    request.session["entry_condition"] = condition
    our_card_id = _ensure_card(lang, set_id, card_id)
    inventory.adjust(conn, user["collection_id"], our_card_id, variant, condition, max(1, min(quantity, 99)),
                     by=user["id"], origin=origin)
    binder_pockets.fill_chases(conn, user["collection_id"], our_card_id, variant)  # #59: a chase pocket waiting
    if paid.strip():
        spending.set_paid(conn, user["collection_id"], our_card_id, variant, condition, _price(paid))
    _store_price(our_card_id)
    request.session["entry_origin"] = origin if origin in inventory.ORIGINS else ""
    if note.strip():
        notes.add(conn, user["collection_id"], our_card_id, user["id"], note)
    return RedirectResponse(f"/cards/{our_card_id}?added=1", status_code=303)
