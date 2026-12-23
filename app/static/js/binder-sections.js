// #177 Sections: a tapped page or section replaces this page instead of adding a step to history, so Back
// leaves the Sections screen in one go, and the map keeps its scroll so the next tap is where it was.
(() => {
  const key = "bsx-scroll:" + location.pathname;
  const kept = sessionStorage.getItem(key);
  if (kept !== null) {
    sessionStorage.removeItem(key);
    scrollTo(0, +kept);
  }
  document.addEventListener("click", e => {
    const a = e.target.closest("a[data-bsx-tap]");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    sessionStorage.setItem(key, String(scrollY));
    location.replace(a.href);
  });
})();
