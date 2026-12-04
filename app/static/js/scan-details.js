// The review page (#62). It stays wired when htmx swaps in a new match (the box keeps its listeners).
(() => {
  const box = document.currentScript.parentNode, zero = document.currentScript.dataset.zero;
  if (box.dataset.cvWired) return;
  box.dataset.cvWired = "1";
  const sheet = () => box.querySelector("#find-sheet");
  let picked = null;  // the selected result's form in Find this card

  const pick = button => {
    box.querySelectorAll("[data-find-pick][aria-pressed=true]").forEach(b => b.setAttribute("aria-pressed", "false"));
    button.setAttribute("aria-pressed", "true");
    picked = button.closest("form");
    const use = box.querySelector("[data-find-use]");
    use.disabled = false;
    use.textContent = `Use ${button.dataset.name}`;
  };

  box.addEventListener("click", e => {
    const t = e.target;
    if (t.closest("[data-open-find]")) {
      sheet().showModal();
    } else if (t.closest("[data-set-code]")) {  // a suggested set goes in the Set box and the results follow it
      const input = box.querySelector("[data-set-box]");
      input.value = t.closest("[data-set-code]").dataset.setCode;
      box.querySelector("#sd-sets").replaceChildren();
      const form = input.closest("form"), edited = form.querySelector("input[name=edited]");
      if (edited) edited.value = "code";
      htmx.trigger(form, "submit");
    } else if (t.closest("[data-find-pick]")) {
      pick(t.closest("[data-find-pick]"));
    } else if (t.closest("[data-find-use]")) {
      if (picked) picked.requestSubmit();
    } else if (t.closest("[data-compare]")) {
      // A result big beside your photo; Use this card selects it and uses it.
      const b = t.closest("[data-compare]"), choice = b.closest(".ts-item").querySelector("[data-find-pick]");
      dsLightbox(b.dataset.compare, {photo: b.dataset.photo, use: () => { pick(choice); picked.requestSubmit(); }});
    } else if (t.closest("[data-lightbox]")) {
      dsLightbox(t.closest("[data-lightbox]").dataset.lightbox);
    } else if (t.closest("[data-cv-remove]")) {
      const b = t.closest("[data-cv-remove]");
      if (!b.dataset.armed) {  // asks once: a second tap removes it
        e.preventDefault();
        b.dataset.armed = "1";
        b.textContent = "Tap again to remove it";
      }
    }
  });
  // New results: nothing is selected until a card is tapped again.
  box.addEventListener("htmx:afterSwap", e => {
    if (e.target.id !== "sd-found") return;
    picked = null;
    const use = box.querySelector("[data-find-use]");
    if (use) { use.disabled = true; use.textContent = "Pick a card"; }
  });
  // The price and the line under the name follow the printing and condition picked.
  box.addEventListener("change", e => {
    if (e.target.closest("[data-lang-form]")) { e.target.form.submit(); return; }  // read again in that language
    const form = e.target.closest("#cv-save");
    if (!form || !["variant", "condition"].includes(e.target.name)) return;
    const chip = form.querySelector("input[name=variant]:checked"), price = box.querySelector("[data-cv-price]");
    const cond = form.querySelector("input[name=condition]:checked");
    const dmg = cond?.value === "DMG";
    price.innerHTML = chip?.dataset.price ? `<strong>${dmg ? zero : chip.dataset.price}</strong>` : `<span class="muted">No price</span>`;
    const v = box.querySelector("[data-cv-variant]"), c = box.querySelector("[data-cv-cond]"), l = box.querySelector("[data-cond-label]");
    if (v && chip) v.textContent = chip.dataset.label;
    if (c && cond) c.textContent = cond.value;
    if (l && cond) l.textContent = cond.dataset.label;
  });
})();
