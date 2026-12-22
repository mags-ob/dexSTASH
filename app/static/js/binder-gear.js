// The binder's gear (#59): a section change comes back with the gear open at Sections.
(() => {
  const gear = document.querySelector("dialog[data-gear-open]");
  if (!gear) return;
  gear.showModal();
  gear.querySelector("#bgear-sections")?.scrollIntoView({block: "start"});
  const u = new URL(location.href);
  for (const k of [...u.searchParams.keys()]) if (k === "sections" || k === "section_error" || k.startsWith("clash_")) u.searchParams.delete(k);
  history.replaceState(history.state, "", u);
})();
