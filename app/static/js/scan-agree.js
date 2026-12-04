// Agree and finish (#62): Finish trade unlocks once both people have ticked Agree; "All of them" fills each card.
(() => {
  const form = document.getElementById("agree-form"), finish = document.querySelector("[data-finish]");
  const update = () => {
    const boxes = [...form.querySelectorAll("[data-agree]")];
    boxes.forEach(b => {
      b.closest(".ag-ok").querySelector("[data-agree-word]").textContent = b.checked ? "Agreed" : (b.dataset.remote != null ? "On their phone" : "Agree");
    });
    const all = boxes.every(b => b.checked);
    finish.disabled = !all || finish.hasAttribute("data-blocked");
    finish.textContent = all ? "Finish trade" : "Both people agree first";
  };
  form.addEventListener("change", e => {
    if (e.target.matches("[data-binder-all]")) {
      form.querySelectorAll("select[name^='binder-']").forEach(s => { s.value = ""; });
    }
    update();
  });
  update();
  // With the live link the other person agrees on their own phone: ask every few seconds (#62). A change to the
  // trade since this page opened means looking again, so the page reloads.
  const remote = form.querySelector("[data-remote]");
  if (remote) setInterval(async () => {
    if (document.hidden) return;
    try {
      const s = await (await fetch(form.dataset.status, {cache: "no-store"})).json();
      if (String(s.rev) !== form.dataset.rev) { location.reload(); return; }
      remote.checked = s.theirs;
      update();
    } catch (e) { /* try again next time */ }
  }, 3000);
})();
