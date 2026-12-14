/* Registers the shell worker - dev-inbox 156. Loaded by village.html, dashboard.html and dogs.html only. */
(function () {
  if (!("serviceWorker" in navigator)) return;
  window.addEventListener("load", function () {
    navigator.serviceWorker.register("/sw.js").catch(function () { /* the page works without it */ });
  });
})();
