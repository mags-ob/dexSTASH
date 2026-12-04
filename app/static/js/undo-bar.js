// The Undo bar goes after 5 seconds, and the address loses ?undo= so a reload doesn't bring it back.
(() => {
  const bar = document.querySelector("[data-undo-bar]");
  if (!bar) return;
  const url = new URL(location.href);
  if (url.searchParams.has("undo")) {
    url.searchParams.delete("undo");
    history.replaceState(history.state, "", url);
  }
  setTimeout(() => bar.classList.add("gone"), 5000);
  setTimeout(() => bar.remove(), 5400);
})();
