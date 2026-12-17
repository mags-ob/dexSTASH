// Choose a picture (#59): Paste picture reads the clipboard (or, where the browser won't allow that, takes a
// paste into a box), Upload takes a file; either way the picture goes into the form's file field, shows under
// Check before saving, and is sent as an ordinary upload. A site link opened here fills in Found on.
(() => {
  const form = document.querySelector("[data-bpic-form]");
  const lastLink = "bpic-found-on";
  document.querySelectorAll("[data-found-on]").forEach(a => a.addEventListener("click", () => {
    try { sessionStorage.setItem(lastLink, a.dataset.foundOn); } catch (e) { /* private mode */ }
  }));
  if (!form) return;
  const file = form.querySelector("[data-bpic-file]"), check = form.querySelector("[data-bpic-check]");
  const preview = form.querySelector("[data-bpic-preview]"), found = form.querySelector("[data-bpic-found]");
  const box = form.querySelector("[data-bpic-pastebox]"), help = form.querySelector("[data-bpic-paste-help]");
  const show = blob => {
    const dt = new DataTransfer();
    dt.items.add(new File([blob], blob.name || "pasted.png", { type: blob.type || "image/png" }));
    file.files = dt.files;
    preview.src = URL.createObjectURL(blob);
    check.hidden = false;
    box.hidden = help.hidden = true;
    try { if (!found.value) found.value = sessionStorage.getItem(lastLink) || ""; } catch (e) { /* private mode */ }
    check.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  file.addEventListener("change", () => { if (file.files[0]) show(file.files[0]); });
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
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    canvas.getContext("2d").drawImage(img, 0, 0);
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
    const types = [...item.types].sort((a, b) => b.startsWith("image/") - a.startsWith("image/"));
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
