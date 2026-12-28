/* Site-wide "machines switched off" notice.

   One notice for the whole site, shown only
   while the machines are DECLARED switched off, and gone the moment they are switched back on.
   The selling pages' "within one business day" lines stay as they are, under the notice.

   The signal is the same one dashboard.html reads: the game service's
   public status answer carries `fleet_dark_declared_since`, an instant set by a human
   (FLEET_DARK_SINCE on the service). It is never guessed from the feed's figures.
   No answer, an error or an unreadable value all mean "not declared": no notice.

   The free game service can sleep, so the first answer may take a while. The last answer is
   kept for this tab's session (at most MAX_AGE_MS old) so the next page shows the notice at
   once; every page still asks again and removes the notice if the answer has changed.

   On a phone (600 px wide and below, the dog page's own phone breakpoint) the reader can make it
   smaller:
   - FOLD: the whole bar is one button; a tap folds it to one line and another tap opens it again.
     The first view in a tab is always the full notice; the folded state lasts for the tab's session,
     kept separately for the dog game and for the rest of the site; it is forgotten when the notice
     goes away (hide()). It snaps, with no animation, and --wow-offnote-h follows it.
   - CLOSE (the dog game only): a close control; once
     closed, the notice stays closed on this device for the same declared switch-off.
   MODE picks between the two for the dog game; SITE_FOLD switches the fold on for the rest of the site.
   The dog game CLOSES (no fold on the dog page), and the rest of the
   site keeps the notice exactly as it was (full, no fold, no close); the fold stays built but dark
   there. A close on the dog page is stored under a key no
   other page reads. Above 600 px the notice looks as it did, except that the dog game in CLOSE mode
   carries the close control at every width.
   PRINT: on the dog page the notice's sentence is also kept, word for word, in the small print at the
   bottom of the Profile tab (#wowSwitchedOffPrint) for as long as the switch-off is declared, closed or not.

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

  /* The dog game's variant: "fold" or "close". */
  var MODE = "close";
  /* The fold on every other page: built, switched off. */
  var SITE_FOLD = false;
  /* The folded line. Empty = TEXT itself, cut by the browser with an ellipsis: no new word.
     Only an approved line goes here. */
  var FOLD_LINE = "";
  /* The close control's accessible name: the word the dog page's own "Close" buttons already carry
     (the doghouse sheet and the Verify sheet), followed by the notice's own words (aria-labelledby), so the
     page's three closes can be told apart by ear with no new word. The control is a drawn
     cross; this word is spoken, never shown. */
  var CLOSE_NAME = "Close";

  var PHONE = "(max-width: 600px)";
  var DOGS = /\/dogs(\.html)?$/.test(location.pathname);
  var CLOSE_MODE = DOGS && MODE === "close";
  var FOLD_ON = DOGS ? MODE === "fold" : SITE_FOLD;
  var FOLD_KEYS = { dogs: "wowsuch_offnote_folded_dogs", site: "wowsuch_offnote_folded_site" };
  var FOLD_KEY = DOGS ? FOLD_KEYS.dogs : FOLD_KEYS.site;
  var CLOSED_KEY = "wowsuch_offnote_closed";  /* localStorage: the declared instant the reader closed */
  var mq = window.matchMedia ? window.matchMedia(PHONE) : null;
  var since = "";

  function isInstant(v) { return typeof v === "string" && /^\d{4}-\d\d-\d\dT/.test(v) && !isNaN(Date.parse(v)); }
  function phone() { return !!(mq && mq.matches); }

  function sGet(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function sSet(k, v) { try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  /* The declared instant closed on this page: null = not closed here; "" = closed before the instant was known (a
     notice shown from an older answer that carried none), kept for the first instant that arrives. The close also
     holds for this page where storage is refused, and only for that instant: a new switch-off shows in full. */
  var closedAt = null;
  function saveClosed(s) { try { if (s) localStorage.setItem(CLOSED_KEY, s); } catch (e) { /* private mode: this page only */ } }
  function closedFor(s) {
    if (closedAt === "" && s) { closedAt = s; saveClosed(s); }
    if (closedAt !== null && closedAt === s) return true;
    try { return !!s && localStorage.getItem(CLOSED_KEY) === s; } catch (e) { return false; }
  }

  function addStyle() {
    if (document.getElementById(ID + "Style")) return;
    var s = document.createElement("style");
    s.id = ID + "Style";
    var I = "#" + ID;
    s.textContent =
      I + "{box-sizing:border-box;width:100%;margin:0;padding:10px 16px;background:#FFF1C9;" +
      "color:#2B1D05;border-bottom:2px solid #2B1D05;font:600 14px/1.45 Nunito,system-ui,sans-serif;" +
      "text-align:center}" +
      I + " .wowOffT{display:inline-block;max-width:960px}" +
      /* the controls: plain buttons that read as part of the bar */
      I + " button{box-sizing:border-box;margin:0;border:0;border-radius:0;background:none;color:inherit;font:inherit;" +
      "cursor:pointer;-webkit-tap-highlight-color:transparent;box-shadow:none}" +
      I + " button:focus-visible{outline:3px solid #2B1D05;outline-offset:-3px;box-shadow:none!important}" +
      I + " svg{display:block;flex:none;fill:none;stroke:#2B1D05;stroke-width:2.5}" +
      /* FOLD (phone only): the whole bar is the button */
      I + ".wowOffFold{padding:0;text-align:left}" +
      I + " .wowOffBtn{display:flex;align-items:center;gap:8px;width:100%;min-height:44px;padding:6px 12px 6px 16px;" +
      "text-align:left;line-height:1.35}" +
      I + " .wowOffBtn .wowOffT{display:block;flex:1 1 auto;min-width:0;max-width:none;text-wrap:pretty}" +
      I + " .wowOffBtn svg{width:12px;height:12px}" +
      I + ".wowOffFolded .wowOffBtn{height:44px;padding:0 12px 0 16px;font-weight:700}" +
      I + ".wowOffFolded .wowOffBtn .wowOffT{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
      I + ".wowOffFolded .wowOffBtn svg{transform:rotate(180deg)}" +
      /* CLOSE (dog game): the text and a 44 px cross at the right edge */
      I + ".wowOffClose{display:flex;align-items:center;justify-content:center;gap:4px;padding-right:0}" +
      I + ".wowOffClose .wowOffT{flex:0 1 auto;min-width:0}" +
      I + " .wowOffX{display:flex;align-items:center;justify-content:center;flex:none;width:44px;height:44px;margin:-10px 0}" +
      "@media " + PHONE + "{" + I + ".wowOffClose{padding:6px 0 6px 16px;text-align:left;line-height:1.35}" +
      I + ".wowOffClose .wowOffT{flex:1 1 auto;text-wrap:pretty}" + I + " .wowOffX{margin:-6px 0}}";
    /* The cross drawing, the same as the dog page's own .xg, so the close stays visible under a dog page kept
       in the browser's cache from before that drawing existed */
    if (CLOSE_MODE) {
      var XG = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 7 7' shape-rendering='crispEdges'%3E" +
        "%3Cpath d='M0 0h2v1H0zM5 0h2v1H5zM0 1h3v1H0zM4 1h3v1H4zM1 2h5v1H1zM2 3h3v1H2zM1 4h5v1H1zM0 5h3v1H0zM4 5h3v1H4zM0 6h2v1H0zM5 6h2v1H5z'/%3E%3C/svg%3E\") 0 0/100% 100% no-repeat";
      s.textContent += I + " .xg{display:block;flex:none;width:14px;height:14px;background:currentColor;-webkit-mask:" + XG + ";mask:" + XG + "}";
    }
    document.head.appendChild(s);
  }

  var SVG = "http://www.w3.org/2000/svg";
  function icon(d) {
    var svg = document.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 12 12");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    var p = document.createElementNS(SVG, "path");
    p.setAttribute("d", d);
    p.setAttribute("stroke-linecap", "square");
    svg.appendChild(p);
    return svg;
  }

  /* The notice's inside, for the current width and variant. Rebuilt only when the width crosses 600 px;
     a fold or an unfold changes a class and one attribute, so the focus stays on the button. */
  function build(el) {
    var focused = el.contains(document.activeElement);
    el.textContent = "";
    el.className = "";
    var t = document.createElement("span");
    t.className = "wowOffT";
    t.id = ID + "Text";
    if (CLOSE_MODE) {
      el.className = "wowOffClose";
      t.textContent = TEXT;
      var x = document.createElement("button");
      x.type = "button";
      x.className = "wowOffX";
      x.id = ID + "X";
      x.setAttribute("aria-label", CLOSE_NAME);
      x.setAttribute("aria-labelledby", x.id + " " + t.id);
      /* the dog page's one cross drawing (dogs.html .xg, a 14 px stepped pixel cross): this variant exists only there */
      var g = document.createElement("span");
      g.className = "xg";
      g.setAttribute("aria-hidden", "true");
      x.appendChild(g);
      x.addEventListener("click", closeIt);
      el.appendChild(t);
      el.appendChild(x);
      if (focused) x.focus({ preventScroll: true });
    } else if (FOLD_ON && phone()) {
      el.className = "wowOffFold";
      var b = document.createElement("button");
      b.type = "button";
      b.className = "wowOffBtn";
      /* the folded line may show FOLD_LINE; the button's name stays the whole notice */
      if (FOLD_LINE) b.setAttribute("aria-label", TEXT);
      b.appendChild(t);
      b.appendChild(icon("M2 8L6 4L10 8"));
      b.addEventListener("click", function () { setFolded(el, !el.classList.contains("wowOffFolded")); });
      el.appendChild(b);
      setFolded(el, sGet(FOLD_KEY) === "1");
      if (focused) b.focus({ preventScroll: true });
    } else {
      t.textContent = TEXT;
      el.appendChild(t);
    }
  }

  function setFolded(el, f) {
    var b = el.querySelector(".wowOffBtn");
    if (!b) return;
    el.classList.toggle("wowOffFolded", f);
    b.setAttribute("aria-expanded", String(!f));
    var t = el.querySelector(".wowOffT");
    t.textContent = f && FOLD_LINE ? FOLD_LINE : TEXT;
    sSet(FOLD_KEY, f ? "1" : null);
    syncHeight();
  }

  /* The topmost open modal dialog (aria-modal, shown), or null. */
  function openModal() {
    var ms = document.querySelectorAll('[aria-modal="true"]'), top = null;
    for (var i = 0; i < ms.length; i++) {
      var m = ms[i];
      // an inert dialog (one under another dialog: the welcome screen under a sheet opened from it) is not the top one
      if (m.getClientRects().length && getComputedStyle(m).visibility === "visible" && !(m.closest && m.closest("[hidden],[inert]"))) top = m;
    }
    return top;
  }

  /* After the close, the focus goes to the next control after the notice that can take it (never the page body). While
     a modal dialog is open the focus stays inside it: its first control that can take it, else the dialog itself. */
  function nextControl(el) {
    var modal = openModal();
    var all = (modal || document).querySelectorAll("a[href],button,input,select,textarea,[tabindex]");
    for (var i = 0; i < all.length; i++) {
      var n = all[i];
      if (n === modal) continue;
      if (!modal && (el.contains(n) || !(el.compareDocumentPosition(n) & 4))) continue;
      if (n.disabled || n.getAttribute("tabindex") === "-1" || (n.closest && n.closest("[inert],[hidden]"))) continue;
      // a control marked data-next acts on one press (it moves a demo day on): never hand it the focus after the close
      if (n.hasAttribute && n.hasAttribute("data-next")) continue;
      // a control marked data-close-skip, or any control inside a region so marked, acts on one press and never takes the
      // focus after the close (the dog page: Walk, Feed, the temporary puppy, Sign out, Try again, and on desktop its side
      // Demo panel with Next day and the player buttons); the focus goes on to the next control that does not
      if (n.closest && n.closest("[data-close-skip]")) continue;
      // an unseen control (visibility hidden: it keeps its box but cannot take the focus) is passed over too
      if (!n.getClientRects().length || getComputedStyle(n).visibility !== "visible") continue;
      return n;
    }
    if (modal) {
      if (!modal.hasAttribute("tabindex")) modal.setAttribute("tabindex", "-1");
      return modal;
    }
    return null;
  }

  function closeIt() {
    var el = document.getElementById(ID);
    if (!el) return;
    var nx = nextControl(el);
    closedAt = since;
    saveClosed(since);
    remove(el);
    if (nx) nx.focus({ preventScroll: true });
  }

  function remove(el) {
    if (el && el.parentNode) el.parentNode.removeChild(el);
    syncHeight();
  }

  /* The dog page's Profile small print: the same TEXT, while a switch-off is declared (shown or closed). */
  function print(on) {
    var p = document.getElementById(ID + "Print");
    if (!p) return;
    p.textContent = on ? TEXT : "";
    p.hidden = !on;
  }

  function show() {
    print(true);
    if (CLOSE_MODE && closedFor(since)) { remove(document.getElementById(ID)); return; }
    if (document.getElementById(ID)) return;
    addStyle();
    var el = document.createElement("div");
    el.id = ID;
    el.setAttribute("role", "note");
    /* The first view in a tab is always the full notice: a folded state is only ever written by a tap,
       so a fresh tab (empty sessionStorage) opens full. */
    build(el);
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
    remove(document.getElementById(ID));
    print(false);
    closedAt = null;
    /* S4: a later switch-off is shown in full, and open, in both parts of the site */
    sSet(FOLD_KEYS.dogs, null);
    sSet(FOLD_KEYS.site, null);
    try { localStorage.removeItem(CLOSED_KEY); } catch (e) { /* private mode */ }
  }

  if (mq) {
    var onWidth = function () { var el = document.getElementById(ID); if (el) { build(el); syncHeight(); } };
    if (mq.addEventListener) mq.addEventListener("change", onWidth);
    else if (mq.addListener) mq.addListener(onWidth);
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

  function remember(declared, s) {
    try { sessionStorage.setItem(KEY, JSON.stringify({ d: declared, s: s || "", t: Date.now() })); } catch (e) { /* private mode */ }
  }

  /* this session's last answer: null (none, too old or unreadable) or {d, s} */
  function recalled() {
    try {
      var v = JSON.parse(sessionStorage.getItem(KEY) || "null");
      if (v && typeof v.t === "number" && Date.now() - v.t >= 0 && Date.now() - v.t < MAX_AGE_MS) return { d: v.d === true, s: typeof v.s === "string" ? v.s : "" };
    } catch (e) { /* unreadable: ask */ }
    return null;
  }

  function start() {
    var r = recalled();
    if (r && r.d) { since = r.s; show(); }
    fetch(STATUS_URL).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (j) {
      var declared = !!(j && isInstant(j.fleet_dark_declared_since));
      since = declared ? j.fleet_dark_declared_since : "";
      remember(declared, since);
      if (declared) show(); else hide();
    }).catch(function () {
      /* No answer is "not declared" for a fresh page; a notice shown from this session's
         last answer stays until an answer says otherwise. */
    });
  }

  if (document.body) start();
  else document.addEventListener("DOMContentLoaded", start);
})();
