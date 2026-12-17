// Scan into a binder (#59): while the photo is being read, look again every two seconds.
(() => {
  if (document.querySelector("[data-bs-reading]")) setTimeout(() => location.reload(), 2000);
})();
