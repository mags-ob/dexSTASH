// #177 Sections: a tapped page or section swaps the map and sheet in place, so the screen doesn't jump, and
// replaces the address instead of adding a step to history, so Back leaves the Sections screen in one go.
// A save or an arrow posts the form as usual; the scroll is kept across that page load.
(() => {
  const key = "bsx-scroll:" + location.pathname;
  const kept = sessionStorage.getItem(key);
  if (kept !== null) {
    sessionStorage.removeItem(key);
    scrollTo(0, +kept);
  }
  const keep = () => sessionStorage.setItem(key, String(scrollY));

  // − and +: three sizes (0 smaller, 1 as drawn, 2 one spread a row), kept for next time on this phone.
  const zoom = document.querySelector("[data-bsx-zoom]");
  let size = Math.min(2, Math.max(0, +(localStorage.getItem("bsx-zoom") ?? 1)));
  const apply = () => {
    document.documentElement.classList.remove("bsx-z0", "bsx-z2");
    if (size !== 1) document.documentElement.classList.add("bsx-z" + size);
    zoom.querySelector('[data-zoom="-1"]').disabled = size === 0;
    zoom.querySelector('[data-zoom="1"]').disabled = size === 2;
  };
  if (zoom) {
    zoom.hidden = false;
    apply();
    zoom.addEventListener("click", e => {
      const b = e.target.closest("[data-zoom]");
      if (!b) return;
      size = Math.min(2, Math.max(0, size + +b.dataset.zoom));
      localStorage.setItem("bsx-zoom", String(size));
      apply();
    });
  }
  let busy = null;
  document.addEventListener("click", async e => {
    const a = e.target.closest("a[data-bsx-tap]");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    const url = a.href;
    busy?.abort();
    busy = new AbortController();
    try {
      const r = await fetch(url, {signal: busy.signal, credentials: "same-origin"});
      const page = new DOMParser().parseFromString(await r.text(), "text/html");
      const fresh = page.getElementById("bsx-body"), body = document.getElementById("bsx-body");
      if (!r.ok || !fresh || !body) throw new Error("no map");
      const y = scrollY;
      body.replaceWith(fresh);
      history.replaceState(history.state, "", r.url || url);
      scrollTo(0, y);
    } catch (err) {
      if (err.name === "AbortError") return;
      keep();
      location.replace(url);  // the plain way still works
    }
  });
  document.addEventListener("submit", e => { if (e.target.closest("#bsx-body, .undo-bar")) keep(); });
})();
