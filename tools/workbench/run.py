"""The data fix workbench (#167), on the maintainer's computer. Not part of the app or its image.

    python tools/workbench/run.py build      # make or update the clean copy (the first run takes hours)
    python tools/workbench/run.py review     # open the review page at http://127.0.0.1:8765
    python tools/workbench/run.py report sv09-117 ja:SV2a-181   # one art, as text

The clean copy lives in workbench-data/ beside the repo's files (git-ignored), or in --data. Fix files are saved in
the repo's data-fixes/, ready for a pull request.
"""

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="run.py", description="The data fix workbench: a clean copy, reviewed by hand.")
    p.add_argument("--data", type=Path, default=ROOT / "workbench-data", help="the clean copy's folder")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="make or update the clean copy")
    b.add_argument("--only", nargs="*", help="only these steps (catalog, catalog:en, names, chinese, tcgplayer, "
                                             "fingerprints, fixes)")
    b.add_argument("--no-chinese", action="store_true", help="leave out the mainland Chinese datasets")
    r = sub.add_parser("review", help="open the review page")
    r.add_argument("--port", type=int, default=8765)
    t = sub.add_parser("report", help="why these cards are one art, as text")
    t.add_argument("cards", nargs="+")
    args = p.parse_args(argv)

    args.data.mkdir(parents=True, exist_ok=True)
    os.environ["DEXSTASH_DB"] = str(args.data / "dexstash.db")  # before the app is imported: every path follows it
    sys.path.insert(0, str(ROOT))
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    from app import db
    if args.command != "build" and db.is_new(db.connect()):
        print(f"No clean copy in {args.data} yet: run build first.")
        return 2
    if args.command == "build":
        from app import pictures
        from app.tcgdex import TCGdex
        from tools.workbench import build
        apis: dict = {}
        conn = db.connect()
        try:
            done = build.build(conn, lambda lang: apis.setdefault(lang, TCGdex(lang)), pictures.Encoder(),
                               only=args.only, chinese_on=not args.no_chinese)
        except build.NotClean as e:
            print(e)
            return 2
        conn.execute("INSERT OR REPLACE INTO app_meta (key, value) VALUES ('workbench_built', ?)",
                     (datetime.now().strftime("%d %b %Y %H:%M"),))
        conn.commit()
        failed = [name for name, summary in done if summary.startswith("failed")]
        print("Done." if not failed else f"Done, but {', '.join(failed)} failed: run build again to retry.")
        return 1 if failed else 0
    if args.command == "review":
        from tools.workbench import review
        review.serve(args.port)
        return 0
    from app import art_report
    conn = db.connect()
    for n, card in enumerate(args.cards):
        print(("\n" + "-" * 60 + "\n") * bool(n) + art_report.text(art_report.explain(conn, card)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
