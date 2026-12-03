// This batch's values come from the page (data-page on the script tag).
const PAGE = JSON.parse(document.currentScript.dataset.page);
(() => {
  const panel = document.getElementById("ts");
  // Tapping a tile loads the card view into the panel, then opens it.
  // An open card view is one step in history, so the phone's back (or an iPhone swipe) closes it
  // instead of leaving the batch. ✕, Cancel and Save take that step off again, so Back never needs two tries.
  let stepped = false;
  panel.addEventListener("close", () => { if (stepped) { stepped = false; history.back(); } });
  addEventListener("popstate", () => {
    if (!stepped) return;
    stepped = false;
    const cancel = panel.querySelector("[data-cv-cancel]");
    if (cancel) cancel.click(); else panel.close();
  });
  document.body.addEventListener("htmx:afterSwap", e => {
    if (e.detail.target === panel && !panel.open) { panel.showModal(); if (!stepped) { history.pushState({ts: 1}, ""); stepped = true; } }
    if (e.detail.target === panel) panel.querySelector(".ts-body")?.scrollTo(0, 0);
  });
  // Save, Cancel and Remove on the last card close it; the grid fetches what changed.
  document.body.addEventListener("scan-picked", () => { if (panel.open) panel.close(); changes(); });
  document.body.addEventListener("scan-changed", () => changes());
  panel.addEventListener("cancel", e => {  // Esc or the phone's back: same as Cancel
    e.preventDefault();
    const cancel = panel.querySelector("[data-cv-cancel]");
    if (cancel) cancel.click(); else panel.close();
  });
  const opening = new URLSearchParams(location.search).get("open");
  if (opening && /^\d+$/.test(opening)) {
    const change = new URLSearchParams(location.search).get("change") === "1" ? "&change=1" : "";
    history.replaceState(null, "", location.pathname + location.hash);
    htmx.ajax("GET", `/scans/item/${opening}/details?open=1${change}`, {target: panel, swap: "innerHTML"});
  }

  // Sheets: From · Binder.
  // (A trade's side summary is drawn again as prices arrive, so its Compare button is found when tapped.)
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-open-sheet]");
    if (b) document.getElementById(b.dataset.openSheet).showModal();
  });
  // Finish trade: "All of them" sets every card's binder.
  document.querySelector("[data-binder-all]")?.addEventListener("change", e => {
    document.querySelectorAll('#finish-sheet select[name^="binder-"]').forEach(s => { s.value = e.target.value; });
  });
  document.querySelectorAll("dialog.sheet").forEach(d => d.addEventListener("click", e => { if (e.target === d) d.close(); }));
  const from = document.querySelector(".from-form");
  from.querySelectorAll("input[name=came]").forEach(r => r.addEventListener("change", () => {
    from.querySelectorAll("[data-came]").forEach(d => d.hidden = d.dataset.came !== from.came.value);
  }));
  from.querySelectorAll("input[name=to_binder]").forEach(r => r.addEventListener("change", () => {
    const box = from.querySelector("[data-new-binder]");
    box.hidden = from.querySelector("input[name=to_binder]:checked").value !== "new"; box.required = !box.hidden;
  }));

  // #62: tiles sit in their review group (Needs attention, Possible duplicates, Needs review, Being read,
  // Reviewed), unsure ones first, then in the order taken; added and deleted ones in the folds below.
  const listEl = document.getElementById("scan-list");
  const GROUPS = ["attention", "dups", "review", "reading", "reviewed"];
  const homes = {added: document.getElementById("rows-added"), deleted: document.getElementById("rows-deleted")};
  for (const g of GROUPS) homes[g] = document.getElementById(`grid-${g}`);
  const idOf = el => +el.id.split("-")[1];
  const keyOf = el => [+(el.dataset.order || 1), idOf(el)];
  const before = (a, b) => { const x = keyOf(a), y = keyOf(b); return x[0] < y[0] || (x[0] === y[0] && x[1] < y[1]); };
  let dups = new Set(PAGE.dups || []);
  function sectionOf(el) {  // a matched tile not saved yet is a possible duplicate when the server says so
    const s = el.dataset.section;
    return (s === "review" || s === "dups") && dups.has(idOf(el)) ? "dups" : s;
  }
  function place(el) {
    if (!el) return;
    const home = homes[sectionOf(el)];
    if (!home) { el.remove(); return; }
    if (el.parentElement === home && (!el.previousElementSibling || before(el.previousElementSibling, el))
        && (!el.nextElementSibling || before(el, el.nextElementSibling))) return;
    const after = [...home.children].find(c => c !== el && before(el, c));
    home.insertBefore(el, after || null);
  }
  let state = {to_add: PAGE.toAdd, unchecked: PAGE.unchecked, no_price: PAGE.noPrice};
  const addAll = document.querySelector("[data-add-all]");
  const shown = el => !PAGE.side || !el.dataset.side || el.dataset.side === (listEl.dataset.show || PAGE.side);
  function summary(c) {
    if (c && c.trade_html) document.getElementById("trade-sum").outerHTML = c.trade_html;
    if (c && c.value_html) document.getElementById("batch-value").outerHTML = c.value_html;
    if (c && addAll) {  // a trade has no Add button
      state = {...c, no_price: c.no_price ?? state.no_price};
      addAll.textContent = `Add ${c.to_add} to My Stash`;
      addAll.disabled = !c.to_add;
    }
    let total = 0;
    for (const g of GROUPS) {  // each group's count, this side's on a trade; an empty group hides
      const n = [...homes[g].children].filter(shown).length, box = document.getElementById(`group-${g}`);
      box.hidden = !n; box.querySelector("[data-n]").textContent = n; total += n;
    }
    for (const key of ["added", "deleted"]) {
      const n = homes[key].children.length, fold = document.getElementById(`fold-${key}`);
      fold.hidden = !n; fold.querySelector("[data-n]").textContent = n;
    }
    document.getElementById("scan-empty").hidden = total > 0;
  }

  async function changes() {
    if (document.hidden) return;
    try {
      const resp = await fetch(`/scans/${PAGE.batch}/changes?since=${listEl.dataset.rev}${PAGE.side ? `&side=${PAGE.side}` : ""}`, {headers: {"HX-Request": "true"}});
      if (resp.headers.get("HX-Redirect")) { location = resp.headers.get("HX-Redirect"); return; }
      if (!resp.ok) return;
      const data = await resp.json();
      for (const row of data.rows) {
        const old = document.getElementById(`scan-${row.id}`);
        // A row changes a few times in its first seconds (waiting, reading, matched). Its photo moves into the new
        // row as it is, so a picture still loading isn't thrown away and started again (it showed only its top).
        const kept = old ? [...old.querySelectorAll('img[src^="/scans/photo/"]')] : [];
        if (old) old.outerHTML = row.html;
        else homes.reading.insertAdjacentHTML("beforeend", row.html);
        const el = document.getElementById(`scan-${row.id}`);
        for (const img of el.querySelectorAll('img[src^="/scans/photo/"]')) {
          const same = kept.find(k => k.getAttribute("src") === img.getAttribute("src") && !k.isConnected);
          if (same) { same.className = img.className; img.replaceWith(same); kept.splice(kept.indexOf(same), 1); }
        }
        htmx.process(el);
        place(el);
      }
      listEl.dataset.rev = Math.max(+listEl.dataset.rev, data.rev);
      if (data.dups) {  // duplicates depend on other tiles too, so every matched tile is looked at again
        dups = new Set(data.dups);
        for (const g of ["review", "dups"]) [...homes[g].children].forEach(place);
      }
      summary(data);
      if (data.photos != null) { batchPhotos = data.photos; if (camOpen()) drawShots(); }
    } catch (e) { /* offline for a moment: try again next time */ }
  }
  setInterval(changes, 3000);
  document.addEventListener("visibilitychange", changes);
  document.body.addEventListener("htmx:afterSettle", e => {
    const id = String(e.detail.target?.id);
    if (id.startsWith("scan-")) { place(document.getElementById(id)); summary(); changes(); }
  });

  // Add N to My Stash: asks first when some cards haven't been checked.
  const unchecked = document.getElementById("unchecked-sheet");
  addAll?.addEventListener("click", e => {
    if (!state.unchecked.length && !state.no_price) return;
    e.preventDefault();
    const n = state.unchecked.length, np = state.no_price || 0;
    const prices = np ? `${np} card${np !== 1 ? "s have" : " has"} no price yet. ` : "";
    unchecked.querySelector("[data-unchecked-text]").textContent = prices + (n
      ? `${n} of ${state.to_add} card${state.to_add !== 1 ? "s" : ""} ${n === 1 ? "hasn't" : "haven't"} been checked. They'll be added as they show now. Are they all good to add?`
      : "Add them anyway?");
    unchecked.querySelector("[data-check-first]").hidden = !n;
    unchecked.querySelector("[data-unchecked-pics]").replaceChildren(...state.unchecked.map(id => {
      const pic = document.querySelector(`#scan-${id} .bt-pic`)?.cloneNode(true) || document.createElement("span");
      pic.querySelectorAll(".bt-name, .bt-price, .bt-ok").forEach(e => e.remove());
      pic.className = "bt-pic";
      return pic;
    }));
    unchecked.querySelector("[data-add-anyway]").textContent = `Yes, add all ${state.to_add}`;
    unchecked.showModal();
  });
  unchecked.querySelector("[data-check-first]").addEventListener("click", () => {
    unchecked.close();
    htmx.ajax("GET", `/scans/item/${state.unchecked[0]}/details?open=1`, {target: panel, swap: "innerHTML"});
  });

  // --- sending photos ---
  const status = document.getElementById("upload-status");
  let queue = Promise.resolve(), pending = 0;

  // Shrink on the phone first: a 1600px JPEG is plenty to read and quick to send.
  // crop, when given, is the part of the picture to keep: {x, y, w, h} in its own pixels.
  async function shrink(source, crop) {
    try {
      const bitmap = source instanceof Blob ? await createImageBitmap(source, {imageOrientation: "from-image"}) : source;
      const full = {x: 0, y: 0, w: bitmap.videoWidth || bitmap.width, h: bitmap.videoHeight || bitmap.height};
      const part = crop || full;
      const scale = Math.min(1, 1600 / Math.max(part.w, part.h));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(part.w * scale);
      canvas.height = Math.round(part.h * scale);
      canvas.getContext("2d").drawImage(bitmap, part.x, part.y, part.w, part.h, 0, 0, canvas.width, canvas.height);
      return await new Promise(ok => canvas.toBlob(b => ok(b || source), "image/jpeg", 0.85));
    } catch (e) {
      return source;  // the server shrinks it instead
    }
  }
  function show() {
    status.textContent = pending ? `Sending ${pending} photo${pending > 1 ? "s" : ""}…` : "Sent. They're read one at a time.";
  }
  // Photos go into this phone's storage the moment Add is tapped, then up one at a time behind a
  // see-through card ("Adding photos 3 of 8"). Leaving asks first; what's left goes up next time this batch opens.
  const BATCH = PAGE.batch;
  let total = 0, sent = 0, stuck = [], over = null;
  // While the camera is open its strip shows each shot's sending; this card waits until it closes.
  const camOpen = () => !document.getElementById("cam").hidden;
  function progress() {
    if (camOpen()) return;
    if (!pending && !stuck.length && !total) return;
    if (!over) over = dsOverlay("", "", {seeThrough: true});
    if (pending) {
      over.spinning(true);
      over.progress(sent, total, `Adding photos ${Math.min(sent + 1, total)} of ${total}`);
      over.note("Please stay on this page until they're all in.");
      return;
    }
    if (stuck.length) {
      over.spinning(false);
      over.progress(sent, total, `${stuck.length} photo${stuck.length > 1 ? "s" : ""} didn't send`);
      over.note("They're saved on this phone. Try again, or leave them for later: they send the next time Scan opens.");
      over.action("Try again", () => { const again = stuck; stuck = []; total = sent = 0; again.forEach(r => send(r.blob, r)); });
      over.second("Later", () => {  // Never stuck behind this card
        const n = stuck.length; stuck = []; total = sent = 0; over.hide(); over = null;
        status.textContent = `${n} photo${n > 1 ? "s are" : " is"} saved on this phone and will send next time.`;
      });
      return;
    }
    over.spinning(false);
    over.progress(total, total, `All ${total} added`);
    over.note("They're read one at a time.");
    const o = over; over = null; total = sent = 0;
    setTimeout(() => { if (!pending && !over) o.hide(); }, 1500);
  }
  // shot: a camera shot in the strip, told when it's sent; one taken out (✕) before it went up is never sent.
  function send(blob, rec, side, shot) {  // rec: a photo kept on the phone from before; side: a trade's side
    pending++; total++; show(); progress();
    rec = rec || {id: shot?.id || dsPhotos.newId(), blob, side};
    const kept = rec.batch ? Promise.resolve() : dsPhotos.put(BATCH, rec.id, blob, rec.side).catch(() => {});  // private windows can't keep it
    queue = queue.then(async () => {
      await kept;
      if (shot?.removed) {
        dsPhotos.remove(rec.id).catch(() => {});
        pending--; total--; show(); progress(); drawShots();
        return;
      }
      if (shot) shot.uploading = true;
      try {
        const resp = await dsPhotos.upload(BATCH, rec);
        if (resp.headers.get("HX-Redirect")) { leaving = true; location = resp.headers.get("HX-Redirect"); return; }
        if (resp.ok || resp.status === 400) {  // in, or not a photo at all: either way it's done with
          dsPhotos.remove(rec.id).catch(() => {});
          if (shot) { shot.state = "sent"; if (shot.removed && resp.ok) unsend(shot); }
          if (!resp.ok) status.innerHTML = await resp.text(); else changes();
        } else stuck.push(rec);
      } catch (e) {
        stuck.push(rec);
      } finally {
        if (shot) shot.uploading = false;
        pending--; sent++; show(); progress(); drawShots();
      }
    });
  }
  // ✕ on a shot the batch already has: it moves to Deleted scans (Put back still works).
  async function unsend(shot, tries = 0) {
    const body = new FormData(); body.append("client_id", shot.id);
    try {
      const resp = await fetch(`/scans/${BATCH}/photos/remove`, {method: "POST", body, headers: {"HX-Request": "true"}});
      if (resp.status === 404 && tries < 3) setTimeout(() => unsend(shot, tries + 1), 2000);
      else changes();
    } catch (e) { if (tries < 3) setTimeout(() => unsend(shot, tries + 1), 2000); }
  }
  // Leaving while photos are sending: the browser's own warning on close or reload, and our question on a tap.
  let leaving = false;
  const leave = document.getElementById("leave-dialog");
  addEventListener("beforeunload", e => { if ((pending || stuck.length) && !leaving) { e.preventDefault(); e.returnValue = ""; } });
  document.addEventListener("click", e => {
    const a = e.target.closest("a[href]");
    if (!a || !(pending || stuck.length) || leaving || a.target || a.getAttribute("href").startsWith("#")) return;
    e.preventDefault(); e.stopImmediatePropagation();
    const n = pending + stuck.length;
    leave.querySelector("[data-leave-n]").textContent = `${n} photo${n > 1 ? "s are" : " is"} still sending`;
    leave.dataset.to = a.href;
    leave.showModal();
  }, true);
  leave.querySelector("[data-stay]").addEventListener("click", () => leave.close());
  leave.querySelector("[data-go]").addEventListener("click", () => { leaving = true; location = leave.dataset.to; });
  // Photos kept from last time go up now.
  if (window.indexedDB && !sessionStorage.getItem("dsPhotosLater"))
    dsPhotos.list(BATCH).then(recs => recs.forEach(r => send(r.blob, r))).catch(() => {});

  // --- the camera ---
  const cam = document.getElementById("cam"), video = cam.querySelector("video");
  const shotsEl = cam.querySelector("[data-shots]"), doneBtn = cam.querySelector("[data-done]");
  const torchBtn = cam.querySelector("[data-torch]"), offMsg = cam.querySelector("[data-cam-off]");
  const offBox = cam.querySelector("[data-cam-off-box]"), retryBtn = cam.querySelector("[data-cam-retry]");
  const big = cam.querySelector("[data-big]");
  let stream = null, shots = [], torch = false, bigIndex = -1;
  // On a trade, the switch at the top says which side the photos go to. Each shot goes to the side it was
  // taken for.
  let camSide = PAGE.side;
  const sideNames = {};
  cam.querySelectorAll("[data-cam-side]").forEach(b => {
    sideNames[b.dataset.camSide] = b.textContent.trim();
    b.addEventListener("click", () => {
      if (b.dataset.camSide === camSide) return;
      camSide = b.dataset.camSide;
      cam.querySelectorAll("[data-cam-side]").forEach(x => x.classList.toggle("on", x === b));
    });
  });

  // The strip: this camera session's shots, each marked sending (a spinner) or sent (an upload arrow).
  // Not a tick: sent isn't read. The batch screen shows the reading.
  let batchPhotos = null;
  function drawShots() {
    if (!shotsEl) return;
    shotsEl.replaceChildren(...shots.map((s, i) => {
      const box = document.createElement("div"); box.className = "cam-shot";
      const img = document.createElement("img"); img.src = s.url; img.alt = `Photo ${i + 1}`;
      img.addEventListener("click", () => { bigIndex = i; big.querySelector("img").src = s.url; big.hidden = false; });
      const del = document.createElement("button"); del.type = "button"; del.className = "del"; del.innerHTML = PAGE.delIcon;
      del.setAttribute("aria-label", `Remove photo ${i + 1} from the batch`);
      del.addEventListener("click", () => drop(i));
      const mark = document.createElement("span");
      mark.className = `cam-mark ${s.state}`;
      mark.innerHTML = s.state === "sent" ? PAGE.sentIcon : '<span class="spin"></span>';
      mark.setAttribute("aria-label", s.state === "sent" ? "Sent" : "Sending");
      box.append(img, del, mark);
      return box;
    }));
    shotsEl.scrollLeft = shotsEl.scrollWidth;
    const sending = shots.filter(s => s.state !== "sent").length;
    const inBatch = (batchPhotos ?? 0) + sending;
    cam.querySelector("[data-count]").textContent = batchPhotos == null ? shots.length : inBatch;
    cam.querySelector("[data-sending]").textContent = sending ? ` · ${sending} sending` : "";
    cam.querySelector("[data-sum-hint]").hidden = !shots.length;
  }
  function drop(i) {  // ✕: out of the batch, sent or not
    const shot = shots[i];
    shot.removed = true;
    if (shot.state === "sent") unsend(shot);  // still to go up: never sent; going up now: taken out once it lands
    URL.revokeObjectURL(shot.url); shots.splice(i, 1); drawShots();
  }
  function keep(blob) {  // a shot goes to the batch the moment it's taken
    const shot = {blob, url: URL.createObjectURL(blob), id: dsPhotos.newId(), state: "sending"};
    shots.push(shot); drawShots();
    send(blob, null, camSide, shot);
  }

  // Why the live camera didn't open, in plain words, and what works instead. After the phone said no,
  // or a second failure, the main button opens the phone's own camera (always works); "Try the live camera
  // again" stays as a smaller button. The outline only shows once the picture is actually playing.
  const phoneBtn = cam.querySelector("[data-cam-phone]"), howTo = cam.querySelector("[data-cam-how]");
  let failures = 0;
  const REASONS = {
    NotAllowedError: "Your phone didn't allow the camera for this app.",
    SecurityError: "Your phone didn't allow the camera for this app.",
    NotReadableError: "The camera is busy: another app or page may be using it.",
    AbortError: "The camera is busy: another app or page may be using it.",
    TrackStartError: "The camera is busy: another app or page may be using it.",
    OverconstrainedError: "The camera couldn't start with these settings.",
    NotFoundError: "No camera was found.",
    BlackVideo: "The camera started, but the picture stayed black.",
  };
  function report(name, detail) {  // to the Activity log: the reason and the browser, never a photo
    fetch("/scans/camera-problem", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({name, detail: String(detail || "").slice(0, 200)})}).catch(() => {});
  }
  function noCamera(why, retry = false, name = "") {
    offMsg.textContent = why;
    offBox.hidden = false;
    const fallback = retry && (name === "NotAllowedError" || name === "SecurityError" || failures >= 2);
    phoneBtn.hidden = !fallback;
    retryBtn.hidden = !retry;
    retryBtn.className = fallback ? "quiet" : "pop";
    retryBtn.lastChild.textContent = fallback ? " Try the live camera again" : " Turn on the camera";
    howTo.hidden = !(name === "NotAllowedError" || name === "SecurityError");
    cam.querySelector(".cam-guide").hidden = true;
  }
  phoneBtn.addEventListener("click", () => cam.querySelector("[data-camera-input]").click());
  const playing = () => new Promise(resolve => {  // a picture, within about 3 seconds
    const t0 = Date.now();
    const check = () => video.videoWidth ? resolve(true) : Date.now() - t0 > 3000 ? resolve(false) : setTimeout(check, 150);
    check();
  });
  function release() {  // hand the camera back to the phone
    stream?.getTracks().forEach(t => t.stop());
    stream = null; torch = false;
    video.srcObject = null;
  }
  const askCamera = () => navigator.mediaDevices.getUserMedia(
    {video: {facingMode: {ideal: "environment"}, width: {ideal: 1920}, height: {ideal: 1080}}, audio: false});
  // The camera sometimes didn't open after browsing for a while. Opening a batch starts the camera
  // as the page loads, which isn't a tap, and iPhones may refuse that without asking; a camera still held by
  // a page left with it on can also be "busy". So: the camera is always let go when the page is left or
  // hidden, a busy camera is tried again once, and when it still won't open, a button asks again from a tap.
  async function start() {
    cam.hidden = false;
    document.documentElement.style.overflow = "hidden";
    offBox.hidden = true;
    cam.querySelector(".cam-guide").hidden = true;  // shown once the picture plays (no blinking)
    if (!navigator.mediaDevices?.getUserMedia) {
      noCamera("The live camera can't open here, because it needs the https address. Tap the shutter to use your phone's camera, one photo at a time.");
      return;
    }
    release();
    let error = null;
    for (let attempt = 0; attempt < 2; attempt++) {
      try {
        stream = await askCamera();
        error = null;
        break;
      } catch (e) {
        error = e;
        if (!["NotReadableError", "AbortError", "TrackStartError"].includes(e?.name)) break;
        await new Promise(r => setTimeout(r, 600));  // busy: give the last user a moment to let go
      }
    }
    if (!error && stream) {
      video.srcObject = stream;
      await video.play().catch(() => {});
      if (!(await playing())) { release(); error = {name: "BlackVideo"}; }
    }
    if (error || !stream) {
      stream = null;
      failures += 1;
      const name = error?.name || "Unknown";
      report(name, `${error?.message || ""} (try ${failures})`);
      noCamera(`${REASONS[name] || "The live camera didn't start."} You can still take photos one at a time with the shutter.`, true, name);
      return;
    }
    failures = 0;
    cam.querySelector(".cam-guide").hidden = false;
    placeGuide();
    const track = stream.getVideoTracks()[0];
    torchBtn.hidden = !(track.getCapabilities?.().torch);
  }
  function stop() {
    release();
    cam.hidden = true; big.hidden = true;
    document.documentElement.style.overflow = "";
    shots.forEach(s => URL.revokeObjectURL(s.url)); shots = []; drawShots();
    if (!pending && !stuck.length) total = sent = 0;  // all in already: nothing to show
    progress();  // anything still sending carries on behind the see-through card
    if (camSide && camSide !== PAGE.side) showSide(camSide);  // back on the side just scanned
  }
  function showSide(side) {  // once the photos are sent
    const go = () => { location = `${location.pathname}?side=${side}`; };
    if (!pending) go(); else queue = queue.then(go);
  }
  retryBtn.addEventListener("click", start);  // a tap: the phone asks again
  addEventListener("pagehide", release);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") release();
    else if (!cam.hidden && !stream) start();  // back in the app with the camera screen open
  });
  // The outline: an exact card shape (63×88), as big as fits inside the live picture.
  const view = cam.querySelector(".cam-view"), guide = cam.querySelector(".cam-guide");
  function placeGuide() {
    const w = view.clientWidth, h = view.clientHeight;
    if (!w || !h) return;
    const gh = Math.min(h * 0.84, w * 0.86 * 88 / 63);
    guide.style.height = `${gh}px`;
    guide.style.width = `${gh * 63 / 88}px`;
  }
  addEventListener("resize", placeGuide);
  // What's inside the outline, in the video's own pixels (the picture is shown with object-fit: cover),
  // plus a small margin so the card's edges aren't cut.
  function guideCrop() {
    const vw = video.videoWidth, vh = video.videoHeight, w = view.clientWidth, h = view.clientHeight;
    const scale = Math.max(w / vw, h / vh), offX = (w - vw * scale) / 2, offY = (h - vh * scale) / 2;
    const g = guide.getBoundingClientRect(), v = view.getBoundingClientRect();
    const margin = 0.04;
    let x = (g.left - v.left - offX) / scale, y = (g.top - v.top - offY) / scale;
    let cw = g.width / scale, ch = g.height / scale;
    x -= cw * margin; y -= ch * margin; cw *= 1 + 2 * margin; ch *= 1 + 2 * margin;
    x = Math.max(0, x); y = Math.max(0, y);
    return {x, y, w: Math.min(cw, vw - x), h: Math.min(ch, vh - y)};
  }
  async function snap() {
    if (!stream || !video.videoWidth) { cam.querySelector("[data-camera-input]").click(); return; }
    const flash = document.createElement("div"); flash.className = "cam-flash"; cam.append(flash);
    setTimeout(() => flash.remove(), 250);
    keep(await shrink(video, guideCrop()));
  }
  async function fromFiles(input) {
    for (const file of input.files) keep(await shrink(file));
    input.value = "";  // so the same button works again straight away
  }
  document.getElementById("open-cam").addEventListener("click", start);
  cam.querySelector("[data-shutter]").addEventListener("click", snap);
  cam.querySelector("[data-cam-close]").addEventListener("click", stop);  // nothing is waiting to be discarded
  cam.querySelector("[data-library]").addEventListener("click", () => cam.querySelector("[data-library-input]").click());
  cam.querySelector("[data-library-input]").addEventListener("change", e => fromFiles(e.target));
  cam.querySelector("[data-camera-input]").addEventListener("change", e => fromFiles(e.target));
  torchBtn.addEventListener("click", async () => {
    try { torch = !torch; await stream.getVideoTracks()[0].applyConstraints({advanced: [{torch}]}); torchBtn.classList.toggle("on", torch); }
    catch (e) { torchBtn.hidden = true; }
  });
  big.querySelector("[data-big-close]").addEventListener("click", () => { big.hidden = true; });
  big.querySelector("[data-big-delete]").addEventListener("click", () => { big.hidden = true; if (bigIndex >= 0) drop(bigIndex); });
  doneBtn.addEventListener("click", stop);
  if (PAGE.camera) { start(); history.replaceState(null, "", location.pathname + (PAGE.side ? `?side=${PAGE.side}` : "")); }
})();
