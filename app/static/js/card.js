  document.addEventListener("click", e => {
    const b = e.target.closest("[data-binder-open]");
    if (!b) return;
    const f = document.getElementById(b.dataset.binderOpen);
    f.hidden = !f.hidden; b.setAttribute("aria-expanded", !f.hidden);
  });
  document.addEventListener("change", e => {
    if (!e.target.matches("[data-binder-pick]")) return;
    const name = e.target.form.querySelector("[name=new_binder]");
    name.hidden = e.target.value !== "new"; name.required = !name.hidden;
  });
// "Why these are one art" (#131): copy the report as plain text.
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-copy-report]");
  if (!b) return;
  const text = document.getElementById(b.dataset.copyReport).value;
  try { await navigator.clipboard.writeText(text); b.textContent = "Copied"; }
  catch { b.textContent = "Couldn't copy"; }
});
