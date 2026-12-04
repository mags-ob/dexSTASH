// The live trade link (#62): the other person's trade screen. Photos send as soon as they're picked; every 3
// seconds the page asks whether the trade changed and draws it again; an ended invite reloads to say why.
(() => {
  const box = document.getElementById("tg-live");
  if (!box) return;
  let pausedUntil = 0;  // not while the camera or photo picker is open, or the page would be drawn under it
  box.addEventListener("click", e => { if (e.target.closest(".tg-btn")) pausedUntil = Date.now() + 60000; });
  box.addEventListener("change", e => {
    if (e.target.matches("[data-tg-photos]") && e.target.files.length) {
      const label = e.target.closest(".tg-btn");
      if (label) label.firstChild.textContent = "Sending…";
      e.target.form.submit();
    }
  });
  const ask = async () => {
    if (document.hidden || Date.now() < pausedUntil) return;
    try {
      const r = await fetch(`${box.dataset.live}?since=${box.dataset.rev}&side=${box.dataset.side}`, { cache: "no-store" });
      if (r.status === 410) { location.reload(); return; }
      if (r.status !== 200) return;
      const data = await r.json();
      box.dataset.rev = data.rev;
      box.innerHTML = data.html;
    } catch (e) { /* offline for a moment: ask again next time */ }
  };
  setInterval(ask, 3000);
})();
