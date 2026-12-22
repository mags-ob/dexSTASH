(() => {
  // #110: the list page. An old link to a section (#prices, #history, #currency…) goes to the page it's on now.
  const map = document.getElementById("ds-areas");
  if (map) {
    const hash = decodeURIComponent(location.hash.slice(1));
    const area = hash === "log" ? null : JSON.parse(map.textContent)[hash];
    if (hash === "log") location.replace("/account/data/log");
    else if (area) location.replace(`/account/data/${area}${location.search}#${hash}`);
  }

  // A site's switch saves as soon as it's flipped; its Save button is only for a browser without JavaScript.
  document.querySelectorAll("form[data-autosave]").forEach(f => {
    f.querySelector("[data-save]").hidden = true;
    f.addEventListener("change", () => f.requestSubmit());
  });

  // #110: a data fix's Apply lights up only once a choice changed.
  document.querySelectorAll("button[data-apply]").forEach(b => {
    const f = b.form;
    const start = new FormData(f);
    const same = () => [...new FormData(f)].join() === [...start].join();
    b.disabled = true;
    f.addEventListener("change", () => { b.disabled = same(); });
  });

  // #110: a long list of sets to pick from gets a search box above it: any part of the name, any case.
  document.querySelectorAll("select[data-filter]").forEach(sel => {
    const box = document.createElement("input");
    box.type = "search"; box.placeholder = sel.dataset.filter; box.className = "ds-filter";
    box.setAttribute("aria-label", sel.dataset.filter);
    sel.before(box);
    const all = [...sel.options];
    box.addEventListener("input", () => {
      const words = box.value.toLowerCase().split(/\s+/).filter(Boolean);
      const keep = all.filter((o, i) => i === 0 || words.every(w => o.text.toLowerCase().includes(w)));
      sel.replaceChildren(...keep);
      if (keep.length === 2) sel.value = keep[1].value;  // one match: picked, ready to Save
    });
  });

  // Keeping less price history asks first.
  document.querySelectorAll("form[data-keep]").forEach(f => f.addEventListener("submit", e => {
    const old = f.dataset.keep.split(" ").map(Number);
    const now = ["daily", "weekly", "monthly"].map(n => Number(f.elements[n].value) || 999999);
    if (now.some((v, i) => v < old[i]) &&
        !confirm("Keep less price history? Older prices are turned into weekly and monthly averages (or deleted) now, and that can't be undone.")) {
      e.preventDefault(); e.stopImmediatePropagation();
    }
  }, true));
  // Clearing the price history needs CLEAR typed.
  document.querySelectorAll("form[data-type-clear]").forEach(f => f.addEventListener("submit", e => {
    if (f.elements.confirm.value.trim() !== "CLEAR") {
      alert("Type CLEAR to clear the price history.");
      e.preventDefault(); e.stopImmediatePropagation();
    }
  }, true));
})();
