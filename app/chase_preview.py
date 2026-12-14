"""The Chases page's short previews (#125 L15): which single cards, Pokémon and artists come first."""
import random
from datetime import date


def by_drop(items: list[dict], moves: dict[str, float]) -> list[dict]:
    """Single chases, the biggest price drop first; the rest after, in their usual order."""
    dropped = sorted((w for w in items if (moves.get(w["card_id"]) or 0) < 0), key=lambda w: moves[w["card_id"]])
    return dropped + [w for w in items if (moves.get(w["card_id"]) or 0) >= 0]


def family_score(group: list[dict]) -> int:
    """Arts owned across an evolution family; how many arts there are doesn't count."""
    return sum(f.get("arts_owned") or 0 for f in group)


def by_score(groups: list[list[dict]]) -> list[list[dict]]:
    """Families, the most arts owned first (See all)."""
    return sorted(groups, key=family_score, reverse=True)


def daily_mix(groups: list[list[dict]], collection_id: int, day: date) -> list[list[dict]]:
    """The families in a new order each day, the same all day for one collection."""
    mixed = list(groups)
    random.Random(f"{collection_id}:{day.isoformat()}").shuffle(mixed)
    return mixed


def by_owned(artists: list[dict]) -> list[dict]:
    """Artists, the most arts owned first."""
    return sorted(artists, key=lambda a: a.get("arts_owned") or 0, reverse=True)
