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

// #125 L1: on a phone the keyboard covers the bottom of the page, where the pick sheet sits. While the keyboard is
// open, the sheet sits right on top of it: as tall as what it holds, never taller than the part of the screen you can
// see (the matches then scroll inside it, under its title and search box). It is measured again whenever the visible
// part moves (iOS scrolls the page and slides the keyboard in), and whenever the matches change.
(() => {
  const vv = window.visualViewport;
  const sheet = document.getElementById("dg-pick");
  if (!vv || !sheet) return;
  const list = sheet.querySelector("#dg-results");
  const fit = () => {
    document.documentElement.classList.toggle("dg-picking", sheet.open);
    const keyboard = window.innerHeight - vv.height > 120;
    if (!sheet.open || !keyboard) {
      sheet.classList.remove("on-keyboard");
      sheet.style.top = list.style.maxHeight = "";
      return;
    }
    sheet.classList.add("on-keyboard");
    // Only the list of matches scrolls (her iPhone test: with the whole sheet scrolling, iOS pushed the title and
    // search box off the top). The list gets what's left of the visible part once the title and box are in.
    const rest = sheet.offsetHeight - list.offsetHeight;
    list.style.maxHeight = Math.max(60, vv.height - 12 - rest) + "px";
    const top = vv.offsetTop + vv.height - sheet.offsetHeight;
    sheet.style.top = Math.round(Math.max(top, vv.offsetTop + 12)) + "px";  // never above the visible part
  };
  // While the keyboard slides in, iOS reports its size late, so keep measuring for a moment after the search box gets focus.
  const settle = () => {
    const end = performance.now() + 700;
    const step = () => { fit(); if (performance.now() < end) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  vv.addEventListener("resize", fit);
  vv.addEventListener("scroll", fit);
  addEventListener("scroll", fit, {passive: true});
  sheet.addEventListener("focusin", settle);
  sheet.addEventListener("close", () => {
    fit();
    if (sheet.dataset.backTo) {
      Object.assign(document.body.style, {position: "", top: "", left: "", right: ""});
      scrollTo(0, +sheet.dataset.backTo);
      delete sheet.dataset.backTo;
    }
  });
  if (window.ResizeObserver) new ResizeObserver(fit).observe(sheet.querySelector(".sheet-body"));
})();
