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
