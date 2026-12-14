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
  setTimeout(() => q.focus(), 50);
});

// #125 L1: on a phone the keyboard covers the bottom of the page, where the pick sheet sits, leaving a gap above the
// keyboard and the matches out of sight. While it's open, the page behind it can't scroll, and the sheet fills the
// visible part of the screen, measured again whenever that moves (iOS scrolls the page when the keyboard opens).
(() => {
  const vv = window.visualViewport;
  const sheet = document.getElementById("dg-pick");
  if (!vv || !sheet) return;
  const fit = () => {
    document.documentElement.classList.toggle("dg-picking", sheet.open);
    const keyboard = window.innerHeight - vv.height > 120;
    if (!sheet.open || !keyboard) {
      sheet.classList.remove("on-keyboard");
      sheet.style.top = sheet.style.height = "";
      return;
    }
    sheet.classList.add("on-keyboard");
    sheet.style.top = (vv.offsetTop + 12) + "px";
    sheet.style.height = (vv.height - 12) + "px";
  };
  vv.addEventListener("resize", fit);
  vv.addEventListener("scroll", fit);
  addEventListener("scroll", fit, {passive: true});
  sheet.addEventListener("focusin", () => setTimeout(fit, 50));
  sheet.addEventListener("close", fit);
})();
