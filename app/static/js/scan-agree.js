// Agree and finish (#62): Finish trade unlocks once both people have ticked Agree; "All of them" fills each card.
(() => {
  const form = document.getElementById("agree-form"), finish = document.querySelector("[data-finish]");
  const update = () => {
    const boxes = [...form.querySelectorAll("[data-agree]")];
    boxes.forEach(b => { b.closest(".ag-ok").querySelector("[data-agree-word]").textContent = b.checked ? "Agreed" : "Agree"; });
    const all = boxes.every(b => b.checked);
    finish.disabled = !all || finish.hasAttribute("data-blocked");
    finish.textContent = all ? "Finish trade" : "Both people agree first";
  };
  form.addEventListener("change", e => {
    if (e.target.matches("[data-binder-all]")) {
      form.querySelectorAll("select[name^='binder-']").forEach(s => { s.value = ""; });
    }
    update();
  });
  update();
})();
