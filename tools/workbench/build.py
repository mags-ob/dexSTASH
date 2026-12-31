"""The clean copy (#167): the card data as the sources send it and the app's own matching makes it, in a data
folder of its own, with no collection and no hand edits. Every step is the app's own code, at each site's pace
(sites.client()); a later run fetches only what's new, as the app's own updates do."""

import logging
import time

from app import arts, card_index, chinese, data_fixes, db, names, pictures, sites, tcgcsv, upgrades

log = logging.getLogger("dexstash.workbench")
LANGS = ("en", "ja", "zh-tw")  # TCGdex's languages that arts cover; mainland Chinese comes from its datasets


class NotClean(Exception):
    """The data folder holds a collection: the workbench never builds into a server's database."""


def mine(conn) -> list[str]:
    """What in this database belongs to a person (a collection, logins, followed Pokémon, hand fixes)."""
    out = []
    for table, what in (("inventory", "a collection"), ("users", "logins"), ("followed_pokemon", "followed Pokémon"),
                        ("art_fixes", "art fixes made by hand")):
        try:
            if conn.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                out.append(what)
        except Exception:
            pass
    return out


def prepare(conn) -> None:
    """A new database, or the workbench's own from an earlier run; never one with someone's collection."""
    new = db.is_new(conn)
    if not new and mine(conn):
        raise NotClean(f"This data folder has {', '.join(mine(conn))}: point the workbench at a folder of its own.")
    db.init(conn)
    if new:
        upgrades.mark_all(conn)
    for site in ("chinese", "limitless"):  # the same sources an install with them on uses
        sites.set_on(conn, site, True)
    conn.commit()


def steps(conn, api_for, encoder, say, chinese_on: bool = True):
    """(name, what it does) for each step, in order. Each returns a short summary."""
    def catalog(lang):
        def run():
            api = api_for(lang)
            fetched, errors = card_index.build(api, conn, retry_failed=True)
            filled = 0
            while card_index.to_fill(conn, lang):
                got = card_index.fill_details(api, conn, progress=lambda n, total: say(f"  {lang} details {n}/{total}"),
                                              limit=card_index.FILL_EACH)
                if not got:
                    break
                filled += got
            card_index.dex_from_names(conn)
            return f"{fetched} sets, details of {filled} cards" + (f", {len(errors)} not fetched" if errors else "")
        return run

    def chinese_sets():
        return chinese.load_all(conn, only_changed=True)

    def pokemon_names():
        names.Names(db.DB_PATH.parent / "pokemon_species_names.csv").species_id("Pikachu")
        return "Pokémon name list here"

    def tcgplayer():
        tcgcsv.load_groups(conn)
        return f"{tcgcsv.match_sets(conn).get('matched', 0)} sets matched"

    def fingerprints():
        if not pictures.has_model():
            pictures.download_model()
        return pictures.index_sets(conn, encoder, api_for)

    def fixes():
        counts = data_fixes.refresh(conn)
        arts.rebuild(conn)  # every Pokémon again, with the fixes that are on
        return f"fixes: {counts}"

    out = [(f"catalog:{lang}", catalog(lang)) for lang in LANGS]
    out.append(("names", pokemon_names))
    if chinese_on:
        out.append(("chinese", chinese_sets))
    out += [("tcgplayer", tcgplayer), ("fingerprints", fingerprints), ("fixes", fixes)]
    return out


def build(conn, api_for, encoder, say=print, only: list[str] | None = None, chinese_on: bool = True,
          step_list=None) -> list[tuple[str, str]]:
    """Run every step (or only those named), each on its own: one that fails is said and the rest carry on.
    Returns (step, summary or the error) for each."""
    prepare(conn)
    done = []
    for name, run in step_list or steps(conn, api_for, encoder, say, chinese_on):
        if only and not any(name == o or name.startswith(o + ":") for o in only):
            continue
        started = time.monotonic()
        say(f"{name}: started")
        try:
            summary = str(run())
        except Exception as e:  # the next step still runs; the summary says what failed
            log.exception("workbench step %s failed", name)
            summary = f"failed: {e}"
        conn.commit()
        say(f"{name}: {summary} ({time.monotonic() - started:.0f}s)")
        done.append((name, summary))
    return done
