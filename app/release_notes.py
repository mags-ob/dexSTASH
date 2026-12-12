"""Release notes: each version in CHANGELOG.md, shown on Account and, after an update, on Home.

The changelog is read once and kept in memory. Each login's last-seen version is kept in app_meta
(notes_seen_<user id>), so this needs no database step and an older version still starts.
"""
import html
import re
import sqlite3
from functools import lru_cache
from pathlib import Path

from . import REPO_URL, __version__

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
SHOWN = 3  # versions shown before "Show older versions"
TECHNICAL = "Technical"

_VERSION = re.compile(r"^## (\d+\.\d+\.\d+)\s*$")


def _key(user_id: int) -> str:
    return f"notes_seen_{user_id}"


def _number(version: str) -> tuple:
    """A version as numbers, so 1.10.0 sorts after 1.9.0."""
    return tuple(int(part) for part in version.split("."))


def _link(target: str) -> str:
    """A changelog link as a full address: files in the repository point at GitHub."""
    if re.match(r"^https?://", target):
        return target
    path = re.sub(r"^(\./|/)+", "", target)  # "./docs/x.md" -> "docs/x.md", but ".github/x" stays whole
    return f"{REPO_URL}/blob/main/{path}"


def inline(text: str) -> str:
    """One line of changelog text as safe HTML: bold, code, links and issue numbers; the rest escaped."""
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                 lambda m: f'<a href="{html.escape(_link(html.unescape(m.group(2))))}" target="_blank" '
                           f'rel="noopener">{m.group(1)}</a>', out)
    out = re.sub(r"(?<![\w/&])#(\d+)\b",
                 lambda m: f'<a href="{REPO_URL}/issues/{m.group(1)}" target="_blank" rel="noopener">#{m.group(1)}</a>',
                 out)
    return out


def _blocks(lines: list[str]) -> str:
    """Paragraphs and bullet lists as HTML."""
    parts, items, para = [], [], []

    def flush():
        if para:
            parts.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if items:
            parts.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for line in lines:
        if line.startswith("- "):
            if para:
                flush()
            items.append(line[2:].strip())
        elif not line.strip():
            flush()
        elif items:
            items[-1] += " " + line.strip()  # a bullet that runs on to the next line
        else:
            para.append(line.strip())
    flush()
    return "".join(parts)


def _version(number: str, lines: list[str]) -> dict:
    """One version: its summary, the collector sections and the Technical part."""
    intro, sections, current = [], [], None
    for line in lines:
        if line.startswith("### "):
            current = (line[4:].strip(), [])
            sections.append(current)
        elif current:
            current[1].append(line)
        else:
            intro.append(line)
    paragraphs = [p.strip() for p in "\n".join(intro).split("\n\n") if p.strip()]
    summary = ""
    if paragraphs and not paragraphs[0].startswith("**"):
        summary = " ".join(paragraphs.pop(0).split())
    # Before 1.1.0, update steps sat above the sections; they belong with the technical part.
    technical = [line for p in paragraphs for line in (*p.split("\n"), "")]
    shown = []
    for title, body in sections:
        if title == TECHNICAL:
            technical += body
        else:
            shown.append({"title": title, "html": _blocks(body)})
    return {"version": number, "summary": summary, "summary_html": inline(summary) if summary else "",
            "sections": shown, "technical_html": _blocks(technical)}


def parse(text: str) -> list[dict]:
    """Every released version in a changelog, newest first. Unreleased is left out."""
    versions, number, lines = [], None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if number:
                versions.append(_version(number, lines))
            match = _VERSION.match(line)
            number, lines = (match.group(1) if match else None), []
        elif number:
            lines.append(line)
    if number:
        versions.append(_version(number, lines))
    return sorted(versions, key=lambda v: _number(v["version"]), reverse=True)


@lru_cache(maxsize=1)
def all_versions() -> tuple:
    """The release notes from CHANGELOG.md, newest first; none when the file is missing."""
    try:
        return tuple(parse(CHANGELOG.read_text(encoding="utf-8")))
    except OSError:
        return ()


def for_account() -> dict:
    """What Account shows: the newest few versions, the rest, and the running version."""
    versions = list(all_versions())
    return {"shown": versions[:SHOWN], "older": versions[SHOWN:], "running": __version__}


def running() -> dict | None:
    """The running version's notes, if the changelog has them."""
    return next((v for v in all_versions() if v["version"] == __version__), None)


def seen(conn: sqlite3.Connection, user_id: int) -> str | None:
    """The last version this login has seen the notes for, if any."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (_key(user_id),)).fetchone()
    return row[0] if row else None


def mark_seen(conn: sqlite3.Connection, user_id: int) -> None:
    """Remember that this login has seen the running version's notes."""
    conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                 (_key(user_id), __version__))
    conn.commit()


def forget(conn: sqlite3.Connection, user_id: int) -> None:
    """Drop a removed login's seen version."""
    conn.execute("DELETE FROM app_meta WHERE key = ?", (_key(user_id),))


def notice(conn: sqlite3.Connection, user_id: int) -> dict | None:
    """The running version's notes for Home, when this login hasn't seen them yet; otherwise None."""
    notes = running()
    if not notes:
        return None
    last = seen(conn, user_id)
    try:
        if last and _number(last) >= _number(__version__):
            return None
    except ValueError:
        pass  # a stored value that isn't a version: show the notes
    return notes
