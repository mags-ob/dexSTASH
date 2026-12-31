"""Fix files from the workbench's choices (#167): each one is checked as the app checks it, saved in the repo's
data-fixes/ and listed in index.json. The maintainer then opens a pull request with them as usual."""

import json
import re
from pathlib import Path

from app import data_fixes


def slug(card_id: str) -> str:
    """A card id as part of a file name: ja:SV2a-181 -> ja-sv2a-181."""
    return re.sub(r"[^a-z0-9]+", "-", card_id.lower()).strip("-")


def fix_id(kind: str, cards: list[str]) -> str:
    """keep-apart-sv09-117-ja-sv2a-181, cut to the 80 characters a fix id may have."""
    name = ("keep-apart-" if kind == "keep_arts_apart" else "join-") + "-".join(slug(c) for c in cards)
    return name[:80].rstrip("-")


def body(kind: str, cards: list[str], why: str) -> dict:
    return {"format": data_fixes.FORMAT, "type": kind, "cards": list(cards), "why": why.strip()}


def keep_apart(cover: str, picked: list[str], why: str) -> list[tuple[str, dict]]:
    """One file per picked card, each kept apart from the cover. A file keeps every card it names apart from each
    other, so picked twins (the Japanese and Taiwan prints of one card) go in files of their own."""
    return [(fix_id("keep_arts_apart", [cover, p]), body("keep_arts_apart", [cover, p], why)) for p in picked]


def join(cover: str, other: str, why: str) -> list[tuple[str, dict]]:
    return [(fix_id("join_arts", [cover, other]), body("join_arts", [cover, other], why))]


def _text(b: dict) -> str:
    """Laid out like the files written by hand: one field a line, the card list on one line."""
    lines = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in b.items()]
    return "{\n" + ",\n".join(lines) + "\n}\n"


def save(files: list[tuple[str, dict]], folder: Path | None = None) -> list[Path]:
    """Check every file first, then write them all and add them to index.json. Raises ValueError naming what's wrong,
    and writes nothing then."""
    folder = folder or data_fixes.FOLDER
    wrong = []
    for name, b in files:
        wrong += [f"{name}: {p}" for p in data_fixes.problems(name, b)]
        if (folder / f"{name}.json").exists():
            wrong.append(f"{name}: there's already a fix file with this name")
    if wrong:
        raise ValueError("; ".join(wrong))
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for name, b in files:
        path = folder / f"{name}.json"
        path.write_text(_text(b), encoding="utf-8")
        out.append(path)
    index = folder / data_fixes.INDEX
    listed = json.loads(index.read_text(encoding="utf-8")) if index.exists() else []
    listed = sorted(set(listed) | {p.name for p in out})
    index.write_text(json.dumps(listed) + "\n", encoding="utf-8")
    return out
