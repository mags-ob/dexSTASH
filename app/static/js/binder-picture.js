// Choose a picture (#59): Paste picture reads the clipboard (or, where the browser won't allow that, takes a
// paste into a box), Upload takes a file; either way the picture goes into the form's file field, shows under
// Check before saving, and is sent as an ordinary upload. A site link opened here fills in Found on.
(() => {
  const form = document.querySelector("[data-bpic-form]");
  const lastLink = "bpic-found-on";
  document.querySelectorAll("[data-found-on]").forEach(a => a.addEventListener("click", () => {
    try { sessionStorage.setItem(lastLink, a.dataset.foundOn); } catch (e) { /* private mode */ }
  }));
  // Size by the far corner: shade the block the tapped pocket makes, and say its size.
  document.querySelectorAll("[data-bpic-corner]").forEach(grid => {
    const text = grid.parentElement.querySelector("[data-bpic-size-text]");
    const shade = () => {
      const on = grid.querySelector("input:checked");
      const [w, h] = (on ? on.value : "1x1").split("x").map(Number);
      grid.querySelectorAll("[data-size]").forEach(cell => {
        const [c, r] = cell.dataset.size.split("x").map(Number);
        cell.classList.toggle("in", c <= w && r <= h);
      });
      if (text) text.textContent = w === 1 && h === 1 ? "One pocket." : `${w} wide, ${h} tall.`;
    };
    grid.addEventListener("change", shade);
    shade();
  });
  if (!form) return;
  const file = form.querySelector("[data-bpic-file]"), check = form.querySelector("[data-bpic-check]");
  const preview = form.querySelector("[data-bpic-preview]"), found = form.querySelector("[data-bpic-found]");
  const box = form.querySelector("[data-bpic-pastebox]"), help = form.querySelector("[data-bpic-paste-help]");
  // Crop: the picture fills a frame the shape of the cover or the block; drag it and zoom to pick what shows.
  // What's chosen is sent as parts of the picture (x, y, width, height) and cut on the server.
  const frame = form.querySelector("[data-bpic-crop]"), zoom = form.querySelector("[data-bpic-zoom]");
  const cropField = form.querySelector("[data-bpic-crop-field]");
  const view = { x: 0, y: 0, w: 0, h: 0 };
  const shape = () => {
    if (frame.classList.contains("cover")) return 3 / 4;
    const on = form.querySelector("[data-bpic-corner] input:checked");
    const [w, h] = (on ? on.value : "1x1").split("x").map(Number);
    return (w * 63) / (h * 88);
  };
  const fit = () => {
    const img = preview;
    if (!img.naturalWidth) return;
    frame.style.aspectRatio = String(shape());
    const fw = frame.clientWidth, fh = frame.clientHeight;
    const scale = Math.max(fw / img.naturalWidth, fh / img.naturalHeight) * Number(zoom.value);
    view.w = img.naturalWidth * scale;
    view.h = img.naturalHeight * scale;
    view.x = Math.min(0, Math.max(fw - view.w, view.x));
    view.y = Math.min(0, Math.max(fh - view.h, view.y));
    img.style.width = view.w + "px";
    img.style.height = view.h + "px";
    img.style.transform = `translate(${view.x}px, ${view.y}px)`;
    const part = n => Math.max(0, Math.min(1, n)).toFixed(4);
    cropField.value = [part(-view.x / view.w), part(-view.y / view.h), part(fw / view.w), part(fh / view.h)].join(",");
  };
  let drag = null;
  frame.addEventListener("pointerdown", e => {
    drag = { px: e.clientX, py: e.clientY, x: view.x, y: view.y };
    frame.setPointerCapture(e.pointerId);
  });
  frame.addEventListener("pointermove", e => {
    if (!drag) return;
    view.x = drag.x + e.clientX - drag.px;
    view.y = drag.y + e.clientY - drag.py;
    fit();
  });
  ["pointerup", "pointercancel"].forEach(k => frame.addEventListener(k, () => { drag = null; }));
  zoom.addEventListener("input", () => {
    const fw = frame.clientWidth, fh = frame.clientHeight, before = view.w;
    const cx = (fw / 2 - view.x) / before, cy = (fh / 2 - view.y) / view.h;  // keep the middle where it is
    fit();
    view.x = fw / 2 - cx * view.w;
    view.y = fh / 2 - cy * view.h;
    fit();
  });
  form.addEventListener("change", e => { if (e.target.name === "size") { view.x = view.y = 0; fit(); } });
  window.addEventListener("resize", fit);
  form.addEventListener("submit", fit);
  // The picture chosen. iPhone Safari won't always let a page put a pasted picture into the file field, so the
  // form sends it itself (one ordinary upload to this server) instead of trusting the field.
  let chosen = null;
  const looksBroken = blob => {
    help.textContent = `That picture couldn't be shown (${blob.type || "unknown kind"}, ${Math.round(blob.size / 1024)} KB). `
      + "Try Upload from Photos instead.";
    help.hidden = false;
  };
  const show = (blob, again = false, picked = false) => {
    // Whatever was chosen, pasted or uploaded, is sent by the form itself (some iPhone browsers send the file
    // field empty). An uploaded one is left in its field: setting it again can loop on some phones.
    chosen = blob;
    if (!picked) {
      try {
        const dt = new DataTransfer();
        dt.items.add(new File([blob], blob.name || "pasted.png", { type: blob.type || "image/png" }));
        file.files = dt.files;
      } catch (e) { /* not allowed here */ }
    }
    preview.onload = () => { view.x = view.y = 0; zoom.value = "1"; fit(); };
    preview.onerror = async () => {
      if (again) return looksBroken(blob);
      try {  // a kind the browser can read but not show as is (like TIFF): turn it into a PNG
        const bmp = await createImageBitmap(blob);
        const canvas = document.createElement("canvas");
        const k = Math.min(1, 2400 / Math.max(bmp.width, bmp.height));  // phones refuse (or crash on) huge canvases
        canvas.width = Math.round(bmp.width * k);
        canvas.height = Math.round(bmp.height * k);
        canvas.getContext("2d").drawImage(bmp, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(png => (png ? show(png, true) : looksBroken(blob)), "image/png");
      } catch (e) { looksBroken(blob); }
    };
    preview.src = URL.createObjectURL(blob);
    check.hidden = false;
    box.hidden = help.hidden = true;
    try { if (!found.value) found.value = sessionStorage.getItem(lastLink) || ""; } catch (e) { /* private mode */ }
    check.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  // A big phone photo is made smaller here first (at most 2400 pixels a side, as JPEG), so it sends quickly and the
  // phone isn't holding a huge picture; the crop is in parts of the picture, so it still fits.
  const smaller = async blob => {
    if (blob.size < 3 * 1024 * 1024) return blob;
    try {
      const bmp = await createImageBitmap(blob, { imageOrientation: "from-image" });
      const k = Math.min(1, 2400 / Math.max(bmp.width, bmp.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(bmp.width * k);
      canvas.height = Math.round(bmp.height * k);
      canvas.getContext("2d").drawImage(bmp, 0, 0, canvas.width, canvas.height);
      return await new Promise(ok => canvas.toBlob(b => ok(b || blob), "image/jpeg", 0.9));
    } catch (e) {
      return blob;  // the server makes it smaller instead
    }
  };
  form.addEventListener("submit", async e => {
    if (!chosen) return;  // nothing chosen yet: the server says so
    e.preventDefault();
    fit();
    const data = new FormData(form);
    const pic = await smaller(chosen);
    data.set("photo", new File([pic], pic.name || "picture." + (pic.type === "image/jpeg" ? "jpg" : "png"),
                               { type: pic.type || "image/png" }));
    const button = form.querySelector("[data-bpic-check] > button");
    if (button) button.disabled = true;
    try {
      const sent = await fetch(form.action, { method: "POST", body: data });
      location.href = sent.url;
    } catch (err) {
      if (button) button.disabled = false;
      help.textContent = "The picture didn't send. Check the connection and try Save picture again.";
      help.hidden = false;
    }
  });
  file.addEventListener("change", () => { if (file.files[0]) show(file.files[0], false, true); });
  // Safari often offers a copied picture under a name that isn't image/... (or only as a web page bit with an
  // <img> in it), so every type on the clipboard is tried before saying there's no picture.
  // The page may only fetch from this server, so a data: picture is decoded by hand and a blob: one is drawn
  // onto a canvas. A picture on another site is never fetched (core rule 3).
  const fromSrc = async src => {
    const data = /^data:([^;,]*)(;base64)?,(.*)$/s.exec(src || "");
    if (data) {
      const text = data[2] ? atob(data[3]) : decodeURIComponent(data[3]);
      return new Blob([Uint8Array.from(text, c => c.charCodeAt(0))], { type: data[1] });
    }
    if (!/^blob:/.test(src || "")) return null;
    const img = new Image();
    img.src = src;
    await img.decode();
    const canvas = document.createElement("canvas");
    const k = Math.min(1, 2400 / Math.max(img.naturalWidth, img.naturalHeight));
    canvas.width = Math.round(img.naturalWidth * k);
    canvas.height = Math.round(img.naturalHeight * k);
    canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
    return new Promise(done => canvas.toBlob(done, "image/png"));
  };
  const looksLikePicture = async blob => {
    if (blob.type.startsWith("image/")) return true;
    const head = new Uint8Array(await blob.slice(0, 12).arrayBuffer());
    const at = (i, ...bytes) => bytes.every((b, n) => head[i + n] === b);
    return at(0, 0xff, 0xd8) || at(0, 0x89, 0x50, 0x4e, 0x47) || at(0, 0x47, 0x49, 0x46)
      || (at(0, 0x52, 0x49, 0x46, 0x46) && at(8, 0x57, 0x45, 0x42, 0x50)) || at(4, 0x66, 0x74, 0x79, 0x70);
  };
  const fromItem = async item => {
    const rank = t => (t === "image/png" ? 2 : t.startsWith("image/") ? 1 : 0);  // PNG shows everywhere
    const types = [...item.types].sort((a, b) => rank(b) - rank(a));
    for (const kind of types) {
      let blob;
      try { blob = await item.getType(kind); } catch (e) { continue; }
      if (kind === "text/html") {
        const img = new DOMParser().parseFromString(await blob.text(), "text/html").querySelector("img");
        const found = img && await fromSrc(img.getAttribute("src")).catch(() => null);
        if (found) return found;
      } else if (!kind.startsWith("text/") && await looksLikePicture(blob)) {
        return blob;
      }
    }
    return null;
  };
  const askForPaste = text => {
    help.textContent = text;
    help.hidden = box.hidden = false;
    box.focus();
  };
  form.querySelector("[data-bpic-paste]").addEventListener("click", async () => {
    let items;
    try { items = await navigator.clipboard.read(); } catch (e) {
      askForPaste("Your browser didn't let the app read the clipboard. Tap the box below, then press and hold and choose Paste.");
      return;
    }
    const seen = [];
    for (const item of items) {
      seen.push(...item.types);
      const blob = await fromItem(item);
      if (blob) { show(blob); return; }
    }
    // A link to a picture isn't the picture: the app never downloads it, so it has to be saved first.
    askForPaste(seen.length
      ? "The clipboard has a link or text, not the picture itself. Try Paste in the box below. If that doesn't work, "
        + "press and hold the picture, choose Save to Photos, then Upload from Photos."
      : "There's no picture on the clipboard. Copy one first, or tap the box below and choose Paste.");
  });
  const pasted = e => {
    const data = e.clipboardData;
    const item = [...(data?.items || [])].find(i => i.kind === "file");
    const blob = (data?.files || [])[0] || (item && item.getAsFile());
    if (!blob) return;  // no file: let the paste land, the box below catches an <img>
    e.preventDefault();  // has to happen before any wait
    looksLikePicture(blob).then(ok => ok ? show(blob) : askForPaste("That isn't a picture. Copy a photo or drawing, then try again."));
  };
  box.addEventListener("paste", pasted);
  document.addEventListener("paste", e => { if (e.target !== box && !box.contains(e.target)) pasted(e); });
  // Some browsers drop the pasted picture into the box as an <img> instead of handing over a file.
  new MutationObserver(async () => {
    const img = box.querySelector("img");
    if (!img) return;
    const blob = await fromSrc(img.getAttribute("src")).catch(() => null);
    box.textContent = "";
    if (blob) show(blob);
    else askForPaste("That picture came as a link, so the app can't keep it. Press and hold the picture, choose Save to Photos, then Upload from Photos.");
  }).observe(box, { childList: true, subtree: true });
})();
