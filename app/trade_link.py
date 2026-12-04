"""The live trade link (#62): the other person in a trade joins on their own phone, with no login.

The owner makes an invite from the trade's Invite sheet: a link (/t/<token>, a 128-bit random token) and a
6-character code, kept only as a scrypt hash. The first phone to enter the right code gets a signed pass cookie
for that link alone, bound to a random device id, so the invite works on that one phone. It ends after 4 hours,
when the trade is finished or deleted, when the owner makes a new one, or after 10 wrong codes in all (counted
in the database, so a restart doesn't reset it).

A guest only ever acts on the other person's side of that one trade (see routes/trade_link.py). Each side's
agreement is kept with the trade's rev and counts only while the rev still matches, so any change clears it.
"""

import hashlib
import hmac
import secrets
import sqlite3
import threading
from datetime import timedelta

from itsdangerous import BadSignature, URLSafeTimedSerializer

from . import clock, db
from .shared import CODE_ALPHABET

CODE_LENGTH = 6
HOURS = 4
MAX_WRONG = 10
MAX_PHOTOS = 300    # photos the guest may send to one trade,
PER_MINUTE = 30     # and in any one minute (the owner's own photos have no limit)
SEEN_SECONDS = 15   # the guest counts as connected while their screen asked this recently
PASS_COOKIE = "dexstash_trade"
UNDO_COOKIE = "dexstash_trade_undo"
_SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1, "dklen": 32}
ENDED = {
    "finished": ("This invite has ended", "The trade was finished. Ask {owner} for a new link if you need one."),
    "deleted": ("This invite has ended", "The trade was deleted. Ask {owner} for a new link if you need one."),
    "replaced": ("This invite has ended", "{owner} made a new invite. Ask {owner} for it."),
    "expired": ("This invite has ended", "It lasts 4 hours. Ask {owner} for a new one."),
    "tries": ("Too many wrong codes", "This invite stopped. Ask {owner} for a new one."),
    "other_phone": ("This invite is open on another phone",
                    "Each invite works on one phone. Ask {owner} for a new one for this phone."),
}

class TooMany(ValueError):
    """The guest reached a photo limit; their phone keeps the photo and tries again later."""


# Finish trade and every change a guest makes take this lock, so the rev Finish checks can't move under it.
lock = threading.RLock()


def normalise(code: str) -> str:
    """'k7q-4zp', 'K7Q 4ZP' and 'K7Q4ZP' are the same code."""
    return "".join(ch for ch in (code or "").upper() if ch.isalnum())[:16]


def pretty(code: str) -> str:
    return f"{code[:3]}-{code[3:]}"


def _hash(code: str, salt: bytes) -> str:
    return hashlib.scrypt(normalise(code).encode(), salt=salt, **_SCRYPT).hex()


def _later(hours: int) -> str:
    return clock.since(timedelta(hours=-hours))


# --- the invite -------------------------------------------------------------------------

def make(conn: sqlite3.Connection, batch: dict) -> tuple[dict, str]:
    """A new invite for a trade (an open one stops: "replaced"). Gives back (invite, code as K7Q-4ZP); only the
    code's hash is kept."""
    code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
    salt = secrets.token_bytes(16)
    with db.transaction(conn):
        _end(conn, batch["id"], "replaced")
        invite_id = conn.execute(
            "INSERT INTO trade_invites (batch_id, token, code_hash, created_at, expires_at) VALUES (?, ?, ?, ?, ?)",
            (batch["id"], secrets.token_urlsafe(16), f"scrypt${salt.hex()}${_hash(code, salt)}", clock.now(),
             _later(HOURS))).lastrowid
    return get(conn, invite_id), pretty(code)


def get(conn: sqlite3.Connection, invite_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM trade_invites WHERE id = ?", (invite_id,)).fetchone()
    return dict(row) if row else None


def ended_why(invite: dict) -> str | None:
    """Why an invite no longer works, or None while it does."""
    if invite["ended_at"]:
        return invite["ended_why"] or "deleted"
    if invite["expires_at"] <= clock.now():
        return "expired"
    return None


def open_for(conn: sqlite3.Connection, batch_id: int) -> dict | None:
    """The trade's invite that still works, if any."""
    row = conn.execute("SELECT * FROM trade_invites WHERE batch_id = ? AND ended_at IS NULL ORDER BY id DESC LIMIT 1",
                       (batch_id,)).fetchone()
    return dict(row) if row and ended_why(dict(row)) is None else None


def by_token(conn: sqlite3.Connection, token: str) -> dict | None:
    """The invite behind a link, ended or not (the guest is told why it ended)."""
    if not token or len(token) > 64:
        return None
    row = conn.execute("SELECT * FROM trade_invites WHERE token = ?", (token,)).fetchone()
    return dict(row) if row and hmac.compare_digest(row["token"], token) else None


def _end(conn: sqlite3.Connection, batch_id: int, why: str) -> None:
    conn.execute("UPDATE trade_invites SET ended_at = ?, ended_why = ? WHERE batch_id = ? AND ended_at IS NULL",
                 (clock.now(), why, batch_id))


def end(conn: sqlite3.Connection, batch_id: int, why: str) -> None:
    """The trade's open invite stops (finished, deleted)."""
    with db.transaction(conn):
        _end(conn, batch_id, why)


def forget(conn: sqlite3.Connection, batch_id: int) -> None:
    """A deleted trade: its invites and agreements go with it."""
    with db.transaction(conn):
        conn.execute("DELETE FROM trade_invites WHERE batch_id = ?", (batch_id,))
        conn.execute("DELETE FROM trade_agreed WHERE batch_id = ?", (batch_id,))


def check_code(conn: sqlite3.Connection, invite: dict, code: str) -> bool:
    """Whether the code is the invite's. A wrong one counts; the tenth stops the invite."""
    code = normalise(code)
    _, salt, digest = invite["code_hash"].split("$")
    if len(code) == CODE_LENGTH and hmac.compare_digest(_hash(code, bytes.fromhex(salt)), digest):
        return True
    with db.transaction(conn):
        conn.execute("UPDATE trade_invites SET wrong = wrong + 1 WHERE id = ?", (invite["id"],))
        conn.execute("UPDATE trade_invites SET ended_at = ?, ended_why = 'tries' WHERE id = ? AND wrong >= ? "
                     "AND ended_at IS NULL", (clock.now(), invite["id"], MAX_WRONG))
    return False


def tries_left(conn: sqlite3.Connection, invite_id: int) -> int:
    return max(MAX_WRONG - conn.execute("SELECT wrong FROM trade_invites WHERE id = ?", (invite_id,)).fetchone()[0], 0)


def bind(conn: sqlite3.Connection, invite: dict) -> str | None:
    """The right code entered: the invite is this phone's. Gives back its device id, or None when another phone
    already has it."""
    device = secrets.token_urlsafe(16)
    with db.transaction(conn):
        done = conn.execute("UPDATE trade_invites SET device = ? WHERE id = ? AND device IS NULL",
                            (device, invite["id"])).rowcount
    return device if done else None


def set_can_add(conn: sqlite3.Connection, batch_id: int, on: bool) -> None:
    with db.transaction(conn):
        conn.execute("UPDATE trade_invites SET can_add = ? WHERE batch_id = ? AND ended_at IS NULL", (int(on), batch_id))


def seen(conn: sqlite3.Connection, invite: dict) -> None:
    """The guest's screen asked for the trade: they're connected for the next SEEN_SECONDS."""
    with db.transaction(conn):
        conn.execute("UPDATE trade_invites SET seen_at = ? WHERE id = ?", (clock.now(), invite["id"]))


def connected(invite: dict | None) -> bool:
    """The guest's phone has the trade open (and the invite still works)."""
    return bool(invite and invite["device"] and invite["seen_at"] and ended_why(invite) is None
                and invite["seen_at"] >= clock.since(timedelta(seconds=SEEN_SECONDS)))


def joined(invite: dict | None) -> bool:
    """A phone entered the code, so the other person agrees on their own phone."""
    return bool(invite and invite["device"] and ended_why(invite) is None)


# --- the pass ---------------------------------------------------------------------------

def _signer(secret: str, salt: str = "dexstash-trade-pass") -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(secret, salt=salt)


def make_pass(secret: str, invite: dict, device: str) -> str:
    return _signer(secret).dumps({"i": invite["id"], "d": device})


def check_pass(secret: str, invite: dict, cookie: str | None) -> bool:
    """The phone's pass is for this invite and is the phone it was bound to."""
    if not cookie or not invite["device"]:
        return False
    try:
        data = _signer(secret).loads(cookie, max_age=HOURS * 3600)
    except BadSignature:
        return False
    return isinstance(data, dict) and data.get("i") == invite["id"] and \
        hmac.compare_digest(str(data.get("d") or ""), invite["device"])


def pack(secret: str, value) -> str:
    """The guest's Undo and back, signed into their own cookie (they have no session)."""
    return _signer(secret, "dexstash-trade-undo").dumps(value)


def unpack(secret: str, cookie: str | None):
    try:
        return _signer(secret, "dexstash-trade-undo").loads(cookie, max_age=HOURS * 3600) if cookie else None
    except BadSignature:
        return None


# --- agreement --------------------------------------------------------------------------

def agree(conn: sqlite3.Connection, batch_id: int, side: str, rev: int) -> None:
    """One side agrees to the trade as it stands at rev."""
    with db.transaction(conn):
        conn.execute("INSERT INTO trade_agreed (batch_id, side, rev, at) VALUES (?, ?, ?, ?) "
                     "ON CONFLICT (batch_id, side) DO UPDATE SET rev = excluded.rev, at = excluded.at",
                     (batch_id, side, rev, clock.now()))


def agreed(conn: sqlite3.Connection, batch_id: int, side: str, rev: int) -> bool:
    """That side agreed and nothing changed since."""
    row = conn.execute("SELECT rev FROM trade_agreed WHERE batch_id = ? AND side = ?", (batch_id, side)).fetchone()
    return bool(row) and row["rev"] == rev


# --- guest photos -----------------------------------------------------------------------

def photo_refusal(conn: sqlite3.Connection, batch_id: int) -> None:
    """Raises when the guest can't send another photo now: ValueError at the trade's limit, TooMany (try again in a
    minute) when they sent a lot at once."""
    total = conn.execute("SELECT COUNT(*) FROM scans WHERE batch_id = ? AND by_guest = 1", (batch_id,)).fetchone()[0]
    if total >= MAX_PHOTOS:
        raise ValueError(f"A trade takes at most {MAX_PHOTOS} photos from you.")
    recent = conn.execute("SELECT COUNT(*) FROM scans WHERE batch_id = ? AND by_guest = 1 AND created_at >= ?",
                          (batch_id, clock.since(timedelta(minutes=1)))).fetchone()[0]
    if recent >= PER_MINUTE:
        raise TooMany("That's a lot of photos at once. They'll send in a minute.")
