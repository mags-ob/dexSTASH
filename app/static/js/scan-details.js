(() => {
  const box = document.currentScript.parentNode, zero = document.currentScript.dataset.zero;
  if (box.dataset.cvWired) return;  // the panel keeps its listeners when the next card is swapped in
  box.dataset.cvWired = "1";
  const post = (url, values, swap) => htmx.ajax("POST", url, {target: box, swap, values});
  box.addEventListener("click", e => {
    const set = e.target.closest("[data-set-code]");
    if (set) {  // #62: a suggested set goes in the Set box and the results follow it
      const input = box.querySelector("[data-set-box]");
      input.value = set.dataset.setCode;
      box.querySelector("#sd-sets").replaceChildren();
      const form = input.closest("form"), edited = form.querySelector("input[name=edited]");
      if (edited) edited.value = "code";
      htmx.trigger(form, "submit");
      return;
    }
    const item = box.querySelector("#cv-cancel")?.action.replace(/\/cancel$/, "");
    if (e.target.closest("[data-cv-change]")) {
      // The Search tile (#62): the boxes and results take the place of Printing, Condition, Qty and Paid;
      // picking a card brings them back. Tapping it again closes the search.
      const b = e.target.closest("[data-cv-change]"), search = box.querySelector("[data-cv-search]");
      search.hidden = !search.hidden;
      const fields = box.querySelector("#cv-save");
      if (fields) fields.hidden = !search.hidden;
      b.setAttribute("aria-expanded", String(!search.hidden));
      b.classList.toggle("on", !search.hidden);
      if (!search.hidden) search.scrollIntoView({behavior: "smooth", block: "start"});
    } else if (e.target.closest("[data-compare]")) {
      // A possible match big beside your photo; Use this card picks it, as tapping the tile does.
      const b = e.target.closest("[data-compare]"), form = b.closest(".ts-item").querySelector("form");
      dsLightbox(b.dataset.compare, {photo: b.dataset.photo, use: () => form.requestSubmit()});
    } else if (e.target.closest("[data-lightbox]")) {
      dsLightbox(e.target.closest("[data-lightbox]").dataset.lightbox);
    } else if (e.target.closest("[data-cv-cancel]")) {
      e.preventDefault();
      post(`${item}/cancel`, {}, "none");
    } else if (e.target.closest("[data-cv-save]")) {
      e.preventDefault();
      const form = box.querySelector("#cv-save");
      if (!form) return;
      const values = Object.fromEntries(new FormData(form));
      values.next = e.target.closest("[data-cv-save]").value;
      post(`${item}/save`, values, "innerHTML");
    } else if (e.target.closest("[data-cv-remove]")) {
      const b = e.target.closest("[data-cv-remove]");
      if (!b.dataset.armed) {  // asks once: a second tap removes it
        e.preventDefault();
        b.dataset.armed = "1";
        b.textContent = "Tap again to remove it from the batch";
      }
    }
  });
  // The price follows the printing and condition picked.
  box.addEventListener("change", e => {
    const form = e.target.closest("#cv-save");
    if (!form || !["variant", "condition"].includes(e.target.name)) return;
    const chip = form.querySelector("input[name=variant]:checked"), price = box.querySelector("[data-cv-price]");
    const dmg = form.querySelector("input[name=condition]:checked")?.value === "DMG";
    price.innerHTML = chip?.dataset.price
      ? `<strong>${dmg ? zero : chip.dataset.price}</strong><div class="muted"></div>` : `<span class="muted">No price</span>`;
    if (chip?.dataset.price) price.querySelector("div").textContent = chip.dataset.label;
  });
})();
