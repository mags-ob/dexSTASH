// Arrange (#59): a tap on a pocket opens its menu (Move or swap, Remove from pocket, Open card; an empty one:
// Choose a card). With a card held the pockets are submit buttons, so this file only keeps the page in step.
(() => {
  const here = document.currentScript.dataset.here;
  const page = () => new URL(location.href).searchParams.get("page") || "1";
  // Every form sends the page being looked at, so after a move the binder opens where you were.
  document.addEventListener("submit", () => document.querySelectorAll("[data-bp-page-field]").forEach(f => { f.value = page(); }), true);
  document.querySelectorAll("dialog[data-bp-open]").forEach(d => d.showModal());
  const menu = document.getElementById("bp-menu");
  if (!menu) return;
  const card = menu.querySelector("[data-bp-menu-card]"), empty = menu.querySelector("[data-bp-menu-empty]");
  document.querySelectorAll("[data-pocket]").forEach(b => b.addEventListener("click", () => {
    const at = b.dataset.pocket, name = b.dataset.name;
    card.hidden = !name;
    empty.hidden = !!name;
    menu.querySelector("[data-bp-menu-title]").textContent = name || "Empty pocket";
    menu.querySelector("[data-bp-pocket-field]").value = at;
    menu.querySelector("[data-bp-move]").href = `${here}?arrange=1&page=${page()}&hold=p${at}`;
    menu.querySelector("[data-bp-open-card]").href = b.dataset.href || "#";
    menu.querySelector("[data-bp-pick]").href = `${here}?arrange=1&page=${page()}&pick=${at}`;
    menu.showModal();
  }));
})();
