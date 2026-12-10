/* Registers the shell worker - dev-inbox 156. Loaded by village.html and dashboard.html only. */
(function () {
  if (!("serviceWorker" in navigator)) return;
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js").catch(function () { /* the page works without it */ });
  });
})();
