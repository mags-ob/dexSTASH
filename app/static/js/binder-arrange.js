// Arrange (#59): a tap on a pocket opens its menu (Move or swap, Remove from pocket, Open card; an empty one:
// Choose a card, Save it for a chase, Arrange pocket by pocket from here; a chase: Move or swap, Remove). With a card held the pockets are submit buttons, so this file only keeps the page in step.
(() => {
  const here = document.currentScript.dataset.here;
  const page = () => new URL(location.href).searchParams.get("page") || "1";
  // Every form sends the page being looked at, so after a move the binder opens where you were.
  document.addEventListener("submit", () => document.querySelectorAll("[data-bp-page-field], [data-bp-page-value]").forEach(f => { f.value = page(); }), true);
  // Pocket by pocket's "This page" names the page in view, which swiping changes.
  document.querySelector('[data-show="bp-guide-start"]')?.addEventListener("click", () => {
    const t = document.querySelector("[data-bp-page-text]");
    if (t) t.textContent = `Page ${page()}, first pocket.`;
  });
  document.querySelectorAll("dialog[data-bp-open]").forEach(d => d.showModal());
  const menu = document.getElementById("bp-menu");
  if (!menu) return;
  const card = menu.querySelector("[data-bp-menu-card]"), empty = menu.querySelector("[data-bp-menu-empty]");
  const pic = menu.querySelector("[data-bp-menu-picture]");
  const layout = Number(document.querySelector("[data-bp]")?.dataset.layout) || 9;
  document.querySelectorAll("[data-pocket]").forEach(b => b.addEventListener("click", () => {
    const at = b.dataset.pocket, name = b.dataset.name, chase = !!b.dataset.chase, picture = !!b.dataset.picture;
    card.hidden = !name || picture;
    empty.hidden = !!name;
    pic.hidden = !picture;
    pic.querySelector("[data-bp-pocket-field]").value = at;
    // The title says which pocket on its page: "Charizard · pocket 6", "Pocket 2 is empty".
    const n = Number(at) % layout + 1;
    menu.querySelector("[data-bp-menu-title]").textContent =
      name ? (chase ? `Saved for a chase: ${name} · pocket ${n}` : `${name} · pocket ${n}`) : `Pocket ${n} is empty`;
    menu.querySelector("[data-bp-open-card]").hidden = chase;
    menu.querySelector("[data-bp-remove-card]").hidden = chase;
    menu.querySelector("[data-bp-remove-chase]").hidden = !chase;
    menu.querySelector("[data-bp-chase-note]").hidden = !chase;
    menu.querySelectorAll("[data-bp-pocket-field]").forEach(f => { f.value = at; });
    menu.querySelector("[data-bp-move]").href = `${here}?arrange=1&page=${page()}&hold=p${at}`;
    menu.querySelector("[data-bp-open-card]").href = b.dataset.href || "#";
    menu.querySelector("[data-bp-pick]").href = `${here}?arrange=1&page=${page()}&pick=${at}`;
    menu.querySelector("[data-bp-chase]").href = `${here}?arrange=1&page=${page()}&chase=${at}`;
    menu.querySelector("[data-bp-guide]").href = `${here}/guide?at=${at}`;
    menu.querySelector("[data-bp-picture]").href = `${here}/pictures?pocket=${at}`;
    menu.querySelector("[data-bp-resize]").href = `${here}/pictures/size?pocket=${at}`;
    menu.showModal();
  }));
  // Go to its pocket (from the picker): the binder opens on its page with this pocket's menu open.
  const opened = new URL(location.href).searchParams.get("open");
  if (opened) document.querySelector(`[data-pocket="${CSS.escape(opened)}"]`)?.click();
})();
