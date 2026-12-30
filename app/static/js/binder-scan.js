// Scan into a binder (#59): while the photo is being read, look again every two seconds.
(() => {
  if (document.querySelector("[data-bs-reading]")) setTimeout(() => location.reload(), 2000);
  // The photo is taken from the field the moment it's chosen, made smaller here (as on the Scan page) and sent by
  // the page itself: some iPhone browsers send the file field empty when the form goes the usual way.
  const form = document.querySelector("[data-bs-photo]");
  const input = form?.querySelector("input[type=file]");
  if (!input) return;
  const smaller = async file => {
    try {
      const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
      const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(bmp.width * k);
      canvas.height = Math.round(bmp.height * k);
      canvas.getContext("2d").drawImage(bmp, 0, 0, canvas.width, canvas.height);
      return await new Promise(ok => canvas.toBlob(b => ok(b || file), "image/jpeg", 0.85));
    } catch (e) {
      return file;  // the server makes it smaller instead
    }
  };
  input.addEventListener("change", async () => {
    const file = input.files[0];
    if (!file) return;
    const label = form.querySelector(".bs-shoot");
    label?.classList.add("ds-working");
    const body = new FormData();
    const pic = await smaller(file);
    body.append("photo", pic === file ? file : new File([pic], "card.jpg", { type: "image/jpeg" }));
    input.value = "";
    try {
      const sent = await fetch(form.action, { method: "POST", body });
      location.href = sent.url;
    } catch (e) {
      label?.classList.remove("ds-working");
      const note = form.querySelector("[data-bs-note]") || form.appendChild(Object.assign(document.createElement("p"), { role: "alert" }));
      note.dataset.bsNote = "";
      note.className = "bpic-error";
      note.textContent = "The photo didn't send. Check the connection and take it again.";
    }
  });
})();
