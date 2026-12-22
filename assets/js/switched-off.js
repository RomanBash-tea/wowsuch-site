/* Site-wide "machines switched off" notice.

   Roman's decision, relayed by the CoS 2026-12-22: option (a) of the marketer's copy ask
   (_for-roman/2026-12-22-wowsuch-marketer/ASK.md). One notice for the whole site, shown only
   while the machines are DECLARED switched off, and gone the moment they are switched back on.
   The selling pages' "within one business day" lines stay as they are, under the notice.

   The signal is the same one dashboard.html reads (spec 158, W2 follow-up): the game service's
   public status answer carries `fleet_dark_declared_since`, an instant set by a human
   (FLEET_DARK_SINCE on the service). It is never guessed from the feed's figures.
   No answer, an error or an unreadable value all mean "not declared": no notice.

   The free game service can sleep, so the first answer may take a while. The last answer is
   kept for this tab's session (at most MAX_AGE_MS old) so the next page shows the notice at
   once; every page still asks again and removes the notice if the answer has changed.

   Loaded by core.js on every page that uses it, and directly by dogs.html. Self-contained:
   it brings its own style so it reads the same on the light pages and the dark dog page. */
(function () {
  "use strict";
  if (window.__wowSwitchedOff) return;
  window.__wowSwitchedOff = true;

  var STATUS_URL = "https://wowsuch-game.onrender.com/";
  var KEY = "wowsuch_fleet_dark";
  var MAX_AGE_MS = 10 * 60 * 1000;
  var ID = "wowSwitchedOff";
  var TEXT = "Our machines are switched off for now, so a machine ordered today will not start " +
    "hashing within one business day. Our team tells you by email when it can start.";

  function isInstant(v) { return typeof v === "string" && /^\d{4}-\d\d-\d\dT/.test(v) && !isNaN(Date.parse(v)); }

  function addStyle() {
    if (document.getElementById(ID + "Style")) return;
    var s = document.createElement("style");
    s.id = ID + "Style";
    s.textContent =
      "#" + ID + "{box-sizing:border-box;width:100%;margin:0;padding:10px 16px;background:#FFF1C9;" +
      "color:#2B1D05;border-bottom:2px solid #2B1D05;font:600 14px/1.45 Nunito,system-ui,sans-serif;" +
      "text-align:center}" +
      "#" + ID + " span{display:inline-block;max-width:960px}";
    document.head.appendChild(s);
  }

  function show() {
    if (document.getElementById(ID)) return;
    addStyle();
    var el = document.createElement("div");
    el.id = ID;
    el.setAttribute("role", "note");
    var span = document.createElement("span");
    span.textContent = TEXT;
    el.appendChild(span);
    /* Directly under the site header, never above it. Below 1040 px the closed menu
       (nav.links) is positioned against the sticky header and hidden by sliding it up 130%
       of its own height, so anything inserted ABOVE the header pushes the header down and
       the closed menu slides into view over the page top (seen 2026-12-22 at 390 px: 105 px
       of menu over the top bar). Under the header the header does not move.
       No header: under the top bar; neither (the dog page): at the very top. */
    var anchor = document.querySelector("header.nav") || document.querySelector(".topbar");
    if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(el, anchor.nextSibling);
    else document.body.insertBefore(el, document.body.firstChild);
    syncHeight();
    /* The height also changes without a window resize: the web font arriving after the notice
       re-wraps it (measured 83 px at insertion, 103 px once Nunito loaded, at 390 px). */
    if (window.ResizeObserver) new ResizeObserver(syncHeight).observe(el);
  }

  function hide() {
    var el = document.getElementById(ID);
    if (el && el.parentNode) el.parentNode.removeChild(el);
    syncHeight();
  }

  /* The notice's height, published as --wow-offnote-h on <html>, so a page whose frame is sized
     to the viewport (the dog page's 100svh phone) can make room for it instead of being pushed
     below the first screen. 0px when there is no notice. */
  function syncHeight() {
    var el = document.getElementById(ID);
    /* getBoundingClientRect, not offsetHeight: the notice's height is fractional (103.19 px at
       390 px) and a rounded-down value leaves the frame a fraction of a pixel too tall. */
    document.documentElement.style.setProperty("--wow-offnote-h", (el ? el.getBoundingClientRect().height : 0) + "px");
  }
  window.addEventListener("resize", syncHeight);

  function remember(declared) {
    try { sessionStorage.setItem(KEY, JSON.stringify({ d: declared, t: Date.now() })); } catch (e) { /* private mode */ }
  }

  function recalled() {
    try {
      var v = JSON.parse(sessionStorage.getItem(KEY) || "null");
      if (v && typeof v.t === "number" && Date.now() - v.t >= 0 && Date.now() - v.t < MAX_AGE_MS) return v.d === true;
    } catch (e) { /* unreadable: ask */ }
    return false;
  }

  function start() {
    if (recalled()) show();
    fetch(STATUS_URL).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (j) {
      var declared = !!(j && isInstant(j.fleet_dark_declared_since));
      remember(declared);
      if (declared) show(); else hide();
    }).catch(function () {
      /* No answer is "not declared" for a fresh page; a notice shown from this session's
         last answer stays until an answer says otherwise. */
    });
  }

  if (document.body) start();
  else document.addEventListener("DOMContentLoaded", start);
})();
