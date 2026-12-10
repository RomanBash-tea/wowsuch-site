/* WowSuch shell worker - dev-inbox 156. The rules R1-R7 in that spec are the contract. */
var PREFIX = "wowsuch-shell-";
var CACHE = PREFIX + "v1";
/* Set once R6 has seen the site stop shipping this file: from then on this worker answers and stores nothing,
   so the pages it still controls cannot write the cache back after it was dropped. It lives only as long as
   this worker instance; a restarted instance re-learns it through stillShipped() before it stores anything. */
var retired = false;
var shippedCheck = null;

self.addEventListener("install", function () { self.skipWaiting(); });

function dropCaches(keep) {
  return caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) {
      return k.indexOf(PREFIX) === 0 && k !== keep;
    }).map(function (k) { return caches.delete(k); }));
  });
}

self.addEventListener("activate", function (event) {
  event.waitUntil(dropCaches(CACHE).then(function () { return self.clients.claim(); }));
});

/* R1: GET, own origin, no query string, path under /assets/ or exactly /favicon.ico. */
function isShellAsset(request) {
  if (request.method !== "GET") return false;
  var url = new URL(request.url);
  if (url.origin !== self.location.origin) return false;
  if (url.search) return false;
  /* The server decodes %2f, so /assets/..%2fpage would be answered with a page: no encoded or dotted path. */
  if (url.pathname.indexOf("%") !== -1 || url.pathname.indexOf("..") !== -1) return false;
  return url.pathname.indexOf("/assets/") === 0 || url.pathname === "/favicon.ico";
}

/* Second, independent guard before anything is stored: only style, script, image and font bodies. */
function isAssetType(resp) {
  var t = (resp.headers.get("content-type") || "").toLowerCase();
  return t.indexOf("text/css") === 0 || t.indexOf("application/javascript") === 0 ||
    t.indexOf("text/javascript") === 0 || t.indexOf("image/") === 0 || t.indexOf("font/") === 0;
}

function ignore() {}

/* R6: when the site stops shipping this file (404 or 410), drop our caches and unregister.
   Resolves true while the site still ships it (or the answer is unknown: no network, a server error). */
function checkShipped() {
  return fetch("/sw.js", { method: "HEAD", cache: "no-store" }).then(function (resp) {
    if (resp.status !== 404 && resp.status !== 410) return true;
    retired = true;
    return dropCaches(null).catch(ignore)
      .then(function () { return self.registration.unregister(); }).catch(ignore)
      .then(function () { return false; });
  }, function () { return true; });
}

/* Every navigation asks afresh. */
function retireIfRemoved() {
  shippedCheck = checkShipped();
  return shippedCheck;
}

/* Before storing: asked at most once per worker instance, so a worker the browser restarted after a
   removal cannot write the cache back before its next navigation. */
function stillShipped() {
  if (!shippedCheck) shippedCheck = checkShipped();
  return shippedCheck;
}

self.addEventListener("fetch", function (event) {
  var request = event.request;
  /* R2: a navigation is never answered and never stored. */
  if (request.mode === "navigate") { event.waitUntil(retireIfRemoved()); return; }
  if (retired || !isShellAsset(request)) return;
  /* R3: network first; the stored copy only when the fetch itself fails. */
  event.respondWith(
    fetch(request).then(function (resp) {
      if (!retired && resp.status === 200 && resp.type === "basic" && !resp.redirected && isAssetType(resp)) {
        var copy = resp.clone();
        event.waitUntil(stillShipped().then(function (shipped) {
          if (!shipped || retired) return;
          return caches.open(CACHE).then(function (c) { return retired ? null : c.put(request, copy); });
        }));
      }
      return resp;
    }).catch(function () {
      return caches.match(request).then(function (hit) { return hit || Response.error(); });
    })
  );
});
