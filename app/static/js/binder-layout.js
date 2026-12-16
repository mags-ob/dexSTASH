// Lay out (#59): a section's option also says which section.
(() => {
  const field = document.querySelector("[data-blay-section]");
  document.querySelectorAll("input[name=scope]").forEach(r => r.addEventListener("change", () => {
    field.value = r.dataset.section || "0";
  }));
})();
