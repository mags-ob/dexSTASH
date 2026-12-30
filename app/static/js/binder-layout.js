// Lay out (#59): a section's option also says which section; the summary and button say how many cards, in
// which order, as the choices change.
(() => {
  const form = document.querySelector(".blay");
  const field = document.querySelector("[data-blay-section]");
  const sum = document.querySelector("[data-blay-sum]"), go = document.querySelector("[data-blay-go]");
  const chases = document.querySelector("[data-blay-chases]"), keep = form.querySelector("input[name=keep_chases][type=checkbox]");
  const cards = n => n + (n === "1" ? " card" : " cards");
  const update = () => {
    const scope = form.querySelector("input[name=scope]:checked"), order = form.querySelector("input[name=order]:checked");
    field.value = scope.dataset.section || "0";
    const n = scope.dataset.count || "0";
    sum.textContent = cards(n) + ", " + order.parentElement.textContent.trim().toLowerCase() + ".";
    go.textContent = "Lay out " + cards(n);
    if (chases && keep) chases.hidden = !keep.checked;
  };
  form.addEventListener("change", update);
  update();
})();
