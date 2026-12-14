"""Spelling help for Find: close Pokémon names (and set names) for what was typed.
Plain text matching, no AI: how alike the letters are, plus a sound-alike key
(ph→f, c→k, doubled letters once…). It only suggests; it never changes a search."""

import difflib
import functools
import re

_KEY_RULES = [("ph", "f"), ("ck", "k"), ("qu", "kw"), ("x", "ks"), ("c", "k"), ("z", "s"), ("y", "i"),
              ("ee", "i"), ("ea", "i"), ("oo", "u"), ("ou", "u"), ("ie", "i"), ("ai", "a"), ("ah", "a"), ("gh", "g")]


@functools.lru_cache(maxsize=20000)
def _plain(text: str) -> str:
    from .display import fold  # é becomes e instead of being dropped
    return re.sub(r"[^a-z0-9]", "", fold(text).replace("♀", "f").replace("♂", "m"))


@functools.lru_cache(maxsize=20000)
def sound_key(text: str) -> str:
    """'Pikachoo' and 'Pikachu' share a key: 'pikakhu'."""
    s = _plain(text)
    for a, b in _KEY_RULES:
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


def _sorted_words(text: str) -> str:
    """The words in alphabetical order, so 'Evolved Paldea' reads like 'Paldea Evolved'."""
    return " ".join(sorted(text.split(), key=_plain))


def _score(typed: str, name: str, any_order: bool = False) -> float:
    a, b = _plain(typed), _plain(name)
    letters = difflib.SequenceMatcher(None, a, b).ratio()
    sounds = difflib.SequenceMatcher(None, sound_key(typed), sound_key(name)).ratio()
    if any_order and " " in typed.strip():  # set and artist names: the words in any order (#120)
        return max(letters, sounds, _score(_sorted_words(typed), _sorted_words(name)))
    return max(letters, sounds)


def _forms(text: str, any_order: bool) -> tuple[str, ...]:
    """What a name is compared as: its letters and its sound key, and with any_order the same again with its
    words sorted (#120)."""
    forms = (_plain(text), sound_key(text))
    if any_order:
        words = _sorted_words(text)
        forms += (_plain(words), sound_key(words))
    return forms


def _scored(typed: str, names: list[str], any_order: bool, floor: float) -> list[tuple[float, str]]:
    """(score, name) for each name at least floor alike, as _score works it out. A quick upper bound (the same
    letters in any order) skips most names before the slower full comparison, so long lists (every artist) stay
    quick to type in."""
    any_order = any_order and " " in typed.strip()
    matchers = []
    for form in _forms(typed, any_order):
        m = difflib.SequenceMatcher(None)
        m.set_seq2(form)  # the typed side is the one difflib prepares, once
        matchers.append(m)
    found = []
    for name in names:
        best = 0.0
        for m, form in zip(matchers, _forms(name, any_order)):
            m.set_seq1(form)
            if m.real_quick_ratio() >= floor and m.quick_ratio() >= floor:
                best = max(best, m.ratio())
        if best >= floor:
            found.append((best, name))
    return found


def alike(typed: str, names: list[str], floor: float, any_order: bool = False) -> list[tuple[float, str]]:
    """(score, name) for each name at least floor alike, best first, as _score works it out, but quick enough to run
    over every set name on each search (#152): most names are skipped before the full comparison."""
    return sorted(_scored(typed, names, any_order, floor), key=lambda t: -t[0])


def suggest(typed: str, names: list[str], n: int = 5, cutoff: float = 0.7, any_order: bool = False) -> list[str]:
    """The closest names, best first. Names starting with what was typed come first
    (typing 'pika' offers Pikachu); an exact name gives nothing (it's spelt right)."""
    t = _plain(typed)
    if len(t) < 3:
        return []
    if any(_plain(x) == t for x in names):
        return []
    starts = [x for x in names if _plain(x).startswith(t)]
    begun = set(starts)
    scored = sorted(_scored(typed, [x for x in names if x not in begun], any_order, cutoff), reverse=True)
    return (sorted(starts, key=len) + [x for _, x in scored])[:n]


def best(typed: str, names: list[str], cutoff: float = 0.75, any_order: bool = False) -> str | None:
    """One name for "Did you mean …?", or None."""
    found = closest(typed, names, any_order, cutoff)
    return found[1] if found else None


def closest(typed: str, names: list[str], any_order: bool = False, floor: float = 0.0) -> tuple[float, str] | None:
    """The closest name at least floor alike and how alike it is (0 to 1), or None: none that close, what was
    typed is too short, or it's already one of the names (it's spelt right)."""
    t = _plain(typed)
    if len(t) < 3 or any(_plain(x) == t for x in names):
        return None
    return max(_scored(typed, names, any_order, floor), default=None)
