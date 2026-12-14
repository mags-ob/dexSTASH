// dexGRID: tapping an empty square tells the pick sheet which square it is filling, and starts its search afresh.
// Tapping a filled square fills in the Remove sheet with that answer.
document.addEventListener("click", e => {
  const done = e.target.closest("[data-filled]");
  if (done) {
    const sheet = document.getElementById("dg-remove");
    sheet.querySelector("[data-dg-rm-square]").value = done.dataset.filled;
    sheet.querySelector("[data-dg-rm-rules]").textContent = done.dataset.rules;
    sheet.querySelector("[data-dg-rm-name]").textContent = done.dataset.name;
    sheet.querySelector("[data-dg-rm-points]").textContent = "+" + done.dataset.points;
    const link = sheet.querySelector("[data-dg-rm-link]");
    link.href = "/pokemon/" + done.dataset.dex;
    link.textContent = "See " + done.dataset.name;
    return;
  }
  const sq = e.target.closest("[data-square]");
  if (!sq) return;
  const sheet = document.getElementById("dg-pick");
  sheet.querySelector("[data-dg-square]").value = sq.dataset.square;
  sheet.querySelector("[data-dg-rules]").textContent = sq.dataset.rules;
  sheet.querySelector("#dg-msg").textContent = "";
  sheet.querySelector("#dg-results").textContent = "";
  const q = sheet.querySelector("input[name=q]");
  q.value = "";
  // #125 L1: on iPhone where the page behind is scrolled moves the sheet against the keyboard (her test: a gap at the
  // top of the page, the title off screen at the bottom). So while you pick, the page is pinned where it is and can't
  // scroll at all; it's let go, at the same place, when the sheet closes.
  if (!sheet.dataset.backTo) {
    sheet.dataset.backTo = scrollY;
    Object.assign(document.body.style, {position: "fixed", top: -scrollY + "px", left: "0", right: "0"});
  }
  setTimeout(() => q.focus(), 50);
});

// #125 L1: on a phone the sheet sits on the bottom of the part of the screen you can see: right on the keyboard when
// it's open, as tall as what it holds and never taller than that part (only the matches scroll, see grid.css). It's
// placed again whenever that part moves or resizes (iOS slides the keyboard in and pans the screen), and whenever the
// matches change. Nothing here depends on telling whether the keyboard is open: the visible part says it all.
// Adding #vv to the address shows the numbers it works from, to check on a phone.
(() => {
  const vv = window.visualViewport;
  const sheet = document.getElementById("dg-pick");
  if (!vv || !sheet) return;
  const phone = matchMedia("(max-width: 819px)");
  const debug = location.hash === "#vv" && document.body.appendChild(Object.assign(document.createElement("div"), {className: "dg-vv"}));
  const fit = () => {
    document.documentElement.classList.toggle("dg-picking", sheet.open);
    if (!sheet.open || !phone.matches) {
      sheet.classList.remove("dg-phone");
      sheet.style.top = sheet.style.maxHeight = "";
    } else {
      sheet.classList.add("dg-phone");
      sheet.style.maxHeight = Math.floor(vv.height - 12) + "px";
      sheet.style.top = Math.round(Math.max(vv.offsetTop + vv.height - sheet.offsetHeight, vv.offsetTop + 12)) + "px";
    }
    if (debug) {
      const r = sheet.getBoundingClientRect();
      debug.textContent = `inner ${innerHeight} vv ${Math.round(vv.height)}@${Math.round(vv.offsetTop)} scroll ${Math.round(scrollY)}\n` +
        `sheet ${Math.round(r.top)}-${Math.round(r.bottom)} top ${sheet.style.top} max ${sheet.style.maxHeight} sc ${sheet.scrollTop}`;
    }
  };
  // While the keyboard slides in, iOS reports its size late, so keep placing it for a moment after the search box gets focus.
  const settle = () => {
    const end = performance.now() + 900;
    const step = () => { fit(); if (performance.now() < end) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  vv.addEventListener("resize", fit);
  vv.addEventListener("scroll", fit);
  addEventListener("scroll", fit, {passive: true});
  sheet.addEventListener("focusin", settle);
  sheet.addEventListener("input", settle);
  sheet.addEventListener("htmx:afterSwap", settle);
  sheet.addEventListener("scroll", () => { sheet.scrollTop = 0; });  // the sheet itself never scrolls, only its list
  sheet.addEventListener("close", () => {
    fit();
    if (sheet.dataset.backTo) {
      Object.assign(document.body.style, {position: "", top: "", left: "", right: ""});
      scrollTo(0, +sheet.dataset.backTo);
      delete sheet.dataset.backTo;
    }
  });
  if (window.ResizeObserver) new ResizeObserver(fit).observe(sheet.querySelector(".sheet-body"));
  if (debug) setInterval(fit, 500);
})();
