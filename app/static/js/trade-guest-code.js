// The live trade link (#62): the code typed into six boxes with a dash between, like the owner's Invite sheet.
// One real box sits over them unseen, so typing, pasting and the phone's keyboard all work; the dash is only looks.
(() => {
  const boxes = document.querySelector("[data-code-boxes]"), input = document.querySelector(".tg-code-input");
  if (!boxes || !input) return;
  const cells = [...boxes.querySelectorAll("span:not(.tg-dash)")];
  boxes.hidden = false;
  input.classList.add("over");
  const draw = () => {
    const code = input.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, cells.length);
    if (input.value !== code) input.value = code;
    cells.forEach((c, i) => {
      c.textContent = code[i] || "";
      c.classList.toggle("on", document.activeElement === input && i === Math.min(code.length, cells.length - 1));
    });
  };
  input.addEventListener("input", draw);
  input.addEventListener("focus", draw);
  input.addEventListener("blur", draw);
  draw();
})();
