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
  form.querySelector("[data-bpic-paste]").addEventListener("click", async () => {
    try {
      for (const item of await navigator.clipboard.read()) {
        const kind = item.types.find(t => t.startsWith("image/"));
        if (kind) { show(await item.getType(kind)); return; }
      }
      help.textContent = "There's no picture on the clipboard. Copy one first, then Paste picture.";
      help.hidden = false;
    } catch (e) {  // no clipboard access here: take an ordinary paste instead
      help.hidden = box.hidden = false;
      box.focus();
    }
  });
  const pasted = e => {
    const item = [...(e.clipboardData?.items || [])].find(i => i.type.startsWith("image/"));
    if (item) { e.preventDefault(); show(item.getAsFile()); }
  };
  box.addEventListener("paste", pasted);
  document.addEventListener("paste", pasted);
})();
