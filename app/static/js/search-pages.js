// Coming back to Find: load as many pages as were showing, then the page scrolls to where you were.
const perPage = Number(document.currentScript.dataset.page);
window.dsLoadPages = async n => {
  for (let i = 1; i < n; i++) {
    const more = document.querySelector("[data-more]");
    if (!more) return;
    const spot = document.createElement("div");
    more.replaceWith(spot);
    await htmx.ajax("GET", more.getAttribute("hx-get"), {target: spot, swap: "outerHTML"});
  }
};
Object.defineProperty(window, "dsPagesLoaded", {
  get: () => Math.ceil(document.querySelectorAll("#find-grid > :not([data-more])").length / perPage) || 1});
// A deeper step that fails to arrive (the server or network): offer to try it again.
document.addEventListener("htmx:afterRequest", e => {
  const box = e.detail.elt.closest?.("[data-deeper]");
  if (!box || e.detail.successful) return;
  const url = e.detail.pathInfo?.requestPath || box.getAttribute("hx-get");
  box.removeAttribute("hx-trigger");
  box.innerHTML = "";
  const again = document.createElement("button");
  again.type = "button"; again.className = "quiet"; again.textContent = "Couldn't reach TCGdex. Try again";
  again.addEventListener("click", () => htmx.ajax("GET", url, {target: box, swap: "outerHTML"}));
  box.append(again);
});
