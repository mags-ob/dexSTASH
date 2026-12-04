// This batch's values come from the page (data-page on the script tag).
const PAGE = JSON.parse(document.currentScript.dataset.page);
// Where it asks and sends: this batch, or on the other person's phone their trade link (#62).
const URLS = Object.assign({piles: `/scans/${PAGE.batch}/piles`, photos: `/scans/${PAGE.batch}/photos`,
  remove: `/scans/${PAGE.batch}/photos/remove`, report: "/scans/camera-problem"}, PAGE.urls || {});
(() => {
  // Sheets: From · Binder and the Add question.
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-open-sheet]");
    if (b) document.getElementById(b.dataset.openSheet).showModal();
  });
  // The note: Edit puts the cursor at its end; Done closes the keyboard (the change saves it).
  document.addEventListener("pointerdown", e => {
    const note = document.querySelector(".bt-note input");
    if (!note) return;
    if (e.target.closest("[data-edit-note]")) {
      e.preventDefault();
      note.focus();
      note.setSelectionRange(note.value.length, note.value.length);
    } else if (e.target.closest("[data-done-note]")) {
      e.preventDefault();
      note.blur();
    }
  });
  // The Invite sheet (#62): opens again after making an invite; Copy link copies its address.
  document.querySelector("dialog.invite-sheet[data-open]")?.showModal();
  document.addEventListener("click", async e => {
    const b = e.target.closest("[data-copy-link]");
    if (!b) return;
    try { await navigator.clipboard.writeText(b.dataset.copyLink); b.textContent = "Copied"; }
    catch (err) { window.prompt("Copy this link", b.dataset.copyLink); }
  });
  document.querySelectorAll("dialog.sheet").forEach(d => d.addEventListener("click", e => { if (e.target === d) d.close(); }));
  const from = document.querySelector(".from-form");
  from?.querySelectorAll("input[name=came]").forEach(r => r.addEventListener("change", () => {
    from.querySelectorAll("[data-came]").forEach(d => d.hidden = d.dataset.came !== from.came.value);
  }));
  from?.querySelectorAll("input[name=to_binder]").forEach(r => r.addEventListener("change", () => {
    const box = from.querySelector("[data-new-binder]");
    box.hidden = from.querySelector("input[name=to_binder]:checked").value !== "new"; box.required = !box.hidden;
  }));

  // #62: the figures, piles and Reading are drawn on the server. Every few seconds the page asks whether any
  // photo changed since the rev it has; only then are they drawn again (with the footer's button).
  const live = document.getElementById("bt-live"), foot = document.getElementById("bt-foot");
  let state = {to_add: PAGE.toAdd, unchecked: PAGE.unchecked, no_price: PAGE.noPrice};
  let busy = false;
  async function refresh() {
    if (document.hidden || busy) return;
    busy = true;
    try {
      const side = new URLSearchParams(location.search).get("side") || PAGE.side;
      const resp = await fetch(`${URLS.piles}?since=${live.dataset.rev}${side ? `&side=${side}` : ""}`,
                               {headers: {"HX-Request": "true"}, cache: "no-store"});
      if (resp.status === 410) { leaving = true; location.reload(); return; }  // the invite ended: the page says why
      // A trade: the camera hides on the other person's side while they add to it on their own phone (#62).
      const cam = document.getElementById("open-cam"), guest = resp.headers.get("X-Guest");
      if (cam && guest) cam.hidden = PAGE.side === "theirs" && guest === "adding";
      // The other person's phone: the owner's switch shows or hides their camera.
      const own = resp.headers.get("X-Camera");
      if (cam && own) cam.hidden = own === "off";
      if (resp.status !== 200) return;
      const data = await resp.json();
      // Keep keyboard focus on the same link or button across the redraw, so it isn't lost mid-tab.
      const had = document.activeElement, inLive = had && (live.contains(had) || foot.contains(had));
      const key = inLive && (had.getAttribute("href") || had.getAttribute("formaction") || had.textContent.trim());
      live.innerHTML = data.html;
      foot.innerHTML = data.foot;
      if (key) {
        const again = [...live.querySelectorAll("a, button"), ...foot.querySelectorAll("a, button")]
          .find(el => (el.getAttribute("href") || el.getAttribute("formaction") || el.textContent.trim()) === key);
        if (again) again.focus({preventScroll: true});
      }
      // A trade changed (on either phone): say the new totals to a screen reader.
      const said = document.getElementById("bt-said"), ahead = live.querySelector(".tr-ahead");
      if (said && ahead) said.textContent = `Trade updated. ${ahead.textContent.replace(/\s+/g, " ").trim()}`;
      live.dataset.rev = data.rev;
      state = data;
      if (data.photos != null) { batchPhotos = data.photos; if (camOpen()) drawShots(); }
    } catch (e) { /* offline for a moment: try again next time */ } finally { busy = false; }
  }
  setInterval(refresh, 3000);
  document.addEventListener("visibilitychange", refresh);

  // Add N to My Stash: asks first when some cards haven't been checked or have no price yet.
  const unchecked = document.getElementById("unchecked-sheet");
  document.addEventListener("click", e => {
    if (!e.target.closest("[data-add-all]")) return;
    if (!state.unchecked.length && !state.no_price) return;
    e.preventDefault();
    const n = state.unchecked.length, np = state.no_price || 0;
    const prices = np ? `${np} card${np !== 1 ? "s have" : " has"} no price yet. ` : "";
    unchecked.querySelector("[data-unchecked-text]").textContent = prices + (n
      ? `${n} of ${state.to_add} card${state.to_add !== 1 ? "s" : ""} ${n === 1 ? "hasn't" : "haven't"} been checked. They'll be added as they show now. Are they all good to add?`
      : "Add them anyway?");
    unchecked.querySelector("[data-check-first]").hidden = !n;
    unchecked.querySelector("[data-add-anyway]").textContent = `Yes, add all ${state.to_add}`;
    unchecked.showModal();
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
    if (camOpen() || !window.dsOverlay) return;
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
    rec.url = rec.url || URLS.photos;
    const kept = rec.batch ? Promise.resolve() : dsPhotos.put(BATCH, rec.id, blob, rec.side, rec.url).catch(() => {});  // private windows can't keep it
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
          if (!resp.ok) status.innerHTML = await resp.text(); else refresh();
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
      const resp = await fetch(URLS.remove, {method: "POST", body, headers: {"HX-Request": "true"}});
      if (resp.status === 404 && tries < 3) setTimeout(() => unsend(shot, tries + 1), 2000);
      else refresh();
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
  let camSide = PAGE.camSide || PAGE.side;  // the other person's phone always scans their own side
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
    if (!URLS.report) return;  // the other person's phone has no Activity log
    fetch(URLS.report, {method: "POST", headers: {"Content-Type": "application/json"},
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
