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

  // #110: Find a match. The search filters a list you tap (any part of the name, any order, any case); tapping one
  // opens a card to confirm, and only its Save match saves. Enter in the search never sends anything.
  document.querySelectorAll(".ds-match").forEach(row => {
    const find = row.querySelector(".ds-find"), confirmCard = row.querySelector(".ds-confirm");
    const search = row.querySelector("[data-search]"), results = row.querySelector("[data-results]");
    const count = row.querySelector("[data-count]");
    const source = row.dataset.source;
    const data = document.getElementById(source === "tcgcsv" ? `ds-sets-tcgcsv-${row.dataset.lang}` : "ds-sets-cardtrader");
    const sets = data ? JSON.parse(data.textContent) : [];
    if (source === "cardtrader") sets.unshift(["", "Not on CardTrader", ""]);
    const label = s => s[2] && source === "cardtrader" && s[0] !== "" ? `${s[1]} (${s[2]})` : s[1];
    const show = () => {
      const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
      const hits = sets.filter(s => words.every(w => `${s[1]} ${s[2]}`.toLowerCase().includes(w)));
      results.replaceChildren(...hits.slice(0, 40).map(s => {
        const li = document.createElement("li"), b = document.createElement("button");
        b.type = "button"; b.className = "ds-result";
        b.textContent = label(s);
        if (s[2] && source === "tcgcsv") { const y = document.createElement("span"); y.className = "muted"; y.textContent = ` · ${s[2]}`; b.append(y); }
        b.addEventListener("click", () => {
          confirmCard.querySelector("[data-value]").value = s[0];
          confirmCard.querySelector("[data-theirs]").textContent = label(s);
          find.hidden = true; confirmCard.hidden = false;
        });
        li.append(b); return li;
      }));
      count.textContent = `${hits.length} of ${sets.length} sets` + (hits.length > 40 ? ", the first 40 shown" : "");
    };
    row.querySelector("[data-find]").addEventListener("click", e => {
      e.currentTarget.hidden = true; find.hidden = false; show(); search.focus();
    });
    search.addEventListener("input", show);
    search.addEventListener("keydown", e => { if (e.key === "Enter") e.preventDefault(); });
    row.querySelector("[data-cancel]").addEventListener("click", e => {
      e.preventDefault(); find.hidden = true; search.value = ""; row.querySelector("[data-find]").hidden = false;
    });
    row.querySelector("[data-change]").addEventListener("click", () => { confirmCard.hidden = true; find.hidden = false; search.focus(); });
  });

  // #110: on Data fixes, saving a match or an Undo takes the place of this page in history instead of adding a
  // step, so Back leaves Data fixes in one go rather than stepping through each saved notice.
  document.querySelectorAll(".ds-confirm, .ds-picked, .ds-undo").forEach(f => f.addEventListener("submit", async e => {
    if (e.defaultPrevented) return;
    e.preventDefault();
    try {
      const r = await fetch(f.action, {method: "POST", body: new FormData(f), credentials: "same-origin"});
      const page = await r.text();
      if (!r.ok) throw new Error(r.status);
      const same = r.url === location.href.split("#")[0];
      location.replace(r.url + (page.includes('id="fix-said"') ? "#fix-said" : "#needs-fix"));
      if (same) location.reload();  // only the # changed, which wouldn't load the page again
    } catch {
      HTMLFormElement.prototype.submit.call(f);  // the plain way still works
    }
  }));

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
