// The binder's gear (#59): a section change comes back with the gear open at Sections.
(() => {
  const gear = document.querySelector("dialog[data-gear-open]");
  if (!gear) return;
  gear.showModal();
  gear.querySelector("#bgear-sections")?.scrollIntoView({block: "start"});
  const u = new URL(location.href);
  u.searchParams.delete("sections");
  history.replaceState(history.state, "", u);
})();
