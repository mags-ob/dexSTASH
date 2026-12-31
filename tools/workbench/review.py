"""The review page (#167): a small local web page on the maintainer's computer, arts first. It lists the arts that
look wrong in the clean copy, worst first, and turns each choice into fix files (fixes.py). Fixes can be turned on
and off to see the data with and without them. It listens on 127.0.0.1 only."""

import hashlib
import json
import threading
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from app import art_report, arts, chinese, data_fixes, db, pictures
from tools.workbench import fixes

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"  # never beyond this computer


def fine_key(report: dict) -> str:
    """An art as it stands: a "Fine" stays fine until its cards change."""
    return hashlib.sha1(json.dumps(sorted(c["card_id"] for c in report["cards"])).encode()).hexdigest()[:16]


class State:
    """The flagged arts, worked out once and then again only for the Pokémon a choice changed."""

    def __init__(self, conn, data: Path, folder: Path | None = None):
        self.conn, self.folder = conn, folder or data_fixes.FOLDER
        self.fine_path = data / "fine.json"
        self.fine: set[str] = set(json.loads(self.fine_path.read_text())) if self.fine_path.exists() else set()
        self.lock = threading.Lock()
        self._flagged: list[dict] | None = None

    def skip(self, report: dict) -> bool:
        return fine_key(report) in self.fine

    def flagged(self) -> list[dict]:
        with self.lock:
            if self._flagged is None:
                self._flagged = art_report.flagged(self.conn, skip=self.skip)
            return self._flagged

    def again(self, dexes) -> None:
        """Work the flagged arts out again for these Pokémon only."""
        dexes = set(dexes)
        with self.lock:
            if self._flagged is None:
                return
            kept = [r for r in self._flagged if r["dex"] not in dexes]
            new = art_report.flagged(self.conn, sorted(dexes), skip=self.skip)
            self._flagged = sorted(kept + new, key=lambda r: (r["worst"], r["dex"]))

    def mark_fine(self, key: str, dex: int) -> None:
        self.fine.add(key)
        self.fine_path.write_text(json.dumps(sorted(self.fine)))
        self.again([dex])

    def saved(self, cards: list[str]) -> None:
        """New fix files: read them in, apply them (which groups their Pokémon again), then the list."""
        data_fixes.refresh(self.conn)
        self.again(arts.dex_of(self.conn, cards))


def picture_urls() -> dict[str, str]:
    """card id -> the picture its fingerprint was made from, for the page (Taiwan cards show their Japanese twin)."""
    out = {}
    for lang in pictures.languages():
        for row in pictures.index_for(lang).rows:
            if not row["key"].startswith(("hand:", "scan:")):
                out.setdefault(row["card"], row.get("url") or "")
    for cid in [c for c in out if c.startswith("ja:")]:
        out.setdefault("zh-tw:" + cid[3:], out[cid])
    return out


def make_app(conn, data: Path, folder: Path | None = None) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    templates = Jinja2Templates(directory=str(HERE / "templates"))
    templates.env.filters["pct"] = art_report.pct
    templates.env.filters["line"] = art_report.line
    state = State(conn, data, folder)
    app.state.workbench = state
    urls: dict[str, str] = {}

    def page(request, name, **context):
        if not urls:
            urls.update(picture_urls())
        built = conn.execute("SELECT value FROM app_meta WHERE key = 'workbench_built'").fetchone()
        on = sum(1 for f in data_fixes.listing(conn) if f["on"])
        return templates.TemplateResponse(request, name, dict(context, urls=urls, built=built[0] if built else None,
                                                              fixes_on=on))

    @app.get("/", response_class=HTMLResponse)
    def arts_tab(request: Request, card: str = "", note: str = ""):
        found = art_report.explain(conn, card.strip()) if card.strip() else None
        return page(request, "arts.html", tab="arts", flagged=state.flagged(), found=found, card=card, note=note,
                    key=fine_key)

    @app.post("/keep-apart")
    def keep_apart(cover: str = Form(...), picked: list[str] = Form(default=[]), why: str = Form("")):
        if not picked:
            return _back(cover, "Tick at least one card to keep apart.")
        return _save(fixes.keep_apart(cover, picked, why), [cover, *picked])

    @app.post("/join")
    def join(cover: str = Form(...), other: str = Form(""), why: str = Form("")):
        if not other.strip():
            return _back(cover, "Type the card id to join.")
        return _save(fixes.join(cover, other.strip(), why), [cover, other.strip()])

    def _save(files, cards):
        try:
            paths = fixes.save(files, state.folder)
        except ValueError as e:
            return _back(cards[0], f"Not saved: {e}")
        state.saved(cards)
        return _back(cards[0], "Saved " + ", ".join(p.name for p in paths) + ".")

    def _back(card, note):
        from urllib.parse import urlencode
        return RedirectResponse("/?" + urlencode({"card": card, "note": note}), status_code=303)

    @app.post("/fine")
    def fine(key: str = Form(...), dex: int = Form(...)):
        state.mark_fine(key, dex)
        return RedirectResponse("/", status_code=303)

    @app.get("/fixes", response_class=HTMLResponse)
    def fixes_tab(request: Request):
        return page(request, "fixes.html", tab="fixes", fixes=data_fixes.listing(conn))

    @app.post("/fixes")
    def switch(fix: str = Form(...), on: str = Form(...)):
        rows = {f["id"]: f for f in data_fixes.listing(conn)}
        ids = list(rows) if fix == "*" else [fix]
        data_fixes.choose(conn, {i: on == "1" for i in ids if i in rows})
        state.again(arts.dex_of(conn, [c for i in ids if i in rows for c in rows[i]["ids"]]))
        return RedirectResponse("/fixes", status_code=303)

    @app.get("/chs-img/{collection}/{number}")
    def chs_picture(collection: str, number: str):
        """Mainland Chinese pictures come from the datasets, through the app's own fetch (not kept)."""
        found = chinese.picture(collection, number, keep=False)
        data = found.read_bytes() if isinstance(found, Path) else found
        return Response(data, media_type="image/png")

    return app


def serve(port: int = 8765) -> None:
    import uvicorn
    conn = db.connect()
    app = make_app(conn, db.DB_PATH.parent)
    print(f"Open http://{HOST}:{port} in your browser. Ctrl+C stops it.")
    uvicorn.run(app, host=HOST, port=port, log_level="warning")
