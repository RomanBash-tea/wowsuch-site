/* ============================================================
   WowSuch — core.js
   Shared behaviors: nav, reveal, counters, accordion, toast,
   live prices, lead capture, lead form, chat assistant.
   Exposes window.WOW for page scripts.
   ============================================================ */
(function () {
  "use strict";

  /* ---------- feed config (Tea backend, dashboard.html "Fleet & earnings") ---------- */
  var FEED_BASE_URL = "https://zs-mining-dashboards.onrender.com";
  var FEED_ACCOUNT  = "teaSub221";   // demo account (confirmed live on the backend allowlist)
  var WOWSUCH_FEED_TOKEN = "";   // dedicated feed token — INJECTED AT DEPLOY; keep this empty-string placeholder in git, never commit the real value

  /* ---------- utilities ---------- */
  /* This used to return "$" + Math.abs(n), which rendered a
     LOSS AS A GAIN -- silently, with no error and no console warning, just a
     plausible-looking positive number. It was latent rather than live: every
     caller either passed a non-negative balance or wrapped it in its own sign
     logic. Latent is not safe, though: the next caller handed an income figure
     would have shipped that bug, and it is the failure class that survives
     review because it looks like formatting.

     Same three rules as dashboard.html's payoutRowMoney() and village.html's
     signedMoney(), so the three cannot drift apart:
       - the sign is judged on the ROUNDED magnitude, never the raw value, so
         what is shown and what is signed can never disagree;
       - a value that rounds to zero prints NO sign -- -0.001 renders "$0.00",
         not "-$0.00", which reads as a rendering fault rather than a number;
       - the sign sits AHEAD of the unit ("-$1.20", never "$-1.20").
     Unlike payoutRowMoney() this does not prefix "+" on a gain: it is the
     general-purpose formatter, not a ledger-row one.

     A caller that genuinely wants a magnitude calls Math.abs() at its own call
     site, where the intent is visible. */
  function money(n) {
    var num = Number(n) || 0;
    var abs = Math.abs(num);
    var digits = abs < 1000 ? 2 : 0;
    var mag = abs.toLocaleString(undefined, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits
    });
    var roundsToZero = parseFloat(abs.toFixed(digits)) === 0;
    return (num < 0 && !roundsToZero ? "-$" : "$") + mag;
  }
  function whole(n) { return "$" + Math.round(n).toLocaleString(); }
  function hashStr(gh) {
    return gh >= 1
      ? ((gh < 10 ? gh.toFixed(2) : Math.round(gh).toLocaleString()) + " GH/s")
      : (Math.round(gh * 1000).toLocaleString() + " MH/s");
  }
  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function byId(id) { return document.getElementById(id); }
  function fetchJSON(url, opts) {
    return fetch(url, opts).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  /* ---------- footer year ---------- */
  var yr = byId("yr");
  if (yr) yr.textContent = new Date().getFullYear();

  /* ---------- nav ---------- */
  var burger = byId("burger"), navlinks = byId("navlinks");
  if (burger && navlinks) {
    /* The closed menu is visibility:hidden (base.css), so the burger is the only way in:
       it says what it controls and whether that is open. */
    burger.setAttribute("aria-controls", "navlinks");
    var fitMenu = null;  /* set below, once the 1040 px query exists */
    var setOpen = function (open) {
      navlinks.classList.toggle("open", open);
      burger.setAttribute("aria-expanded", open ? "true" : "false");
      if (fitMenu) fitMenu();
    };
    setOpen(navlinks.classList.contains("open"));
    /* shutAt: when a pointerup outside closed the menu. WebKit can send that pointerup to the spot under
       the finger and move the same tap's click onto the nearby burger; without this the burger would
       reopen the menu it just closed. Only a pointer click (detail >= 1) within 400 ms is skipped, so a
       keyboard Enter on the burger always toggles. */
    var shutAt = 0;
    burger.addEventListener("click", function (e) {
      if (e.detail > 0 && Date.now() - shutAt < 400) { shutAt = 0; return; }
      setOpen(!navlinks.classList.contains("open"));
    });
    navlinks.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () {
        if (!a.classList.contains("drop-toggle")) setOpen(false);
      });
    });
    /* Escape closes an open menu and puts focus back on the burger. One Escape closes one layer, the
       one drawn on top: an open chat panel first (escChatFirst), then an open Solutions list inside the
       menu (left to the dropdown's handler below), then the menu. An Escape already handled
       (defaultPrevented) is left alone. */
    document.addEventListener("keydown", function (e) {
      if ((e.key === "Escape" || e.key === "Esc") && navlinks.classList.contains("open") && !e.defaultPrevented) {
        if (escChatFirst(e)) return;
        if (navlinks.querySelector(".has-drop.open")) return;
        e.preventDefault();
        setOpen(false);
        burger.focus();
      }
    });
    /* A click or tap anywhere outside the open menu and the burger closes it. pointerup as well as
       click: Safari on a phone sends no click for a tap on a plain spot (text, background), and a
       touch that turns into a scroll ends in pointercancel, not pointerup, so scrolling keeps it open. */
    var closeOutside = function (e) {
      if (navlinks.classList.contains("open") && !navlinks.contains(e.target) && !burger.contains(e.target)) {
        setOpen(false);
        if (e.type === "pointerup") shutAt = Date.now();
      }
    };
    document.addEventListener("pointerup", closeOutside);
    document.addEventListener("click", closeOutside);
    /* Crossing the 1040 px breakpoint (base.css: a window narrowed, a tablet turned) turns the desktop
       row into the closed panel. Without this the panel's slide-out transition played on the way, so
       the closed menu showed below the header for about 0.3 s; it now jumps straight to its closed place. */
    var mq = window.matchMedia ? window.matchMedia("(max-width: 1040px)") : null;
    /* The open phone menu runs from the header's bottom edge to the price bar's top (the screen's
       bottom on a page without the bar), so its last link can always be scrolled into view above the
       bar, which is drawn over the header's layer. Measured, not a fixed number: the topbar above the
       sticky header moves the header down until the page scrolls, and the bar's height follows its
       text. Re-measured on scroll and resize while the menu is open. */
    var header = burger.closest("header"), bar = document.querySelector(".mobile-cta");
    fitMenu = function () {
      if (!header || !mq || !mq.matches || !navlinks.classList.contains("open")) {
        if (navlinks.style.maxHeight) navlinks.style.maxHeight = "";
        return;
      }
      /* clientHeight: the layout viewport the fixed menu and bar are placed in; innerHeight follows a pinch zoom */
      var top = header.getBoundingClientRect().bottom, bottom = document.documentElement.clientHeight || window.innerHeight;
      if (bar && getComputedStyle(bar).display !== "none") bottom = Math.min(bottom, bar.getBoundingClientRect().top);
      navlinks.style.maxHeight = Math.max(44, Math.floor(bottom - top)) + "px";  /* 44: one link's height */
    };
    window.addEventListener("scroll", fitMenu, { passive: true });
    window.addEventListener("resize", fitMenu);
    fitMenu();
    if (mq) {
      var settle = function () {
        navlinks.style.transition = "none";
        void navlinks.offsetHeight;
        navlinks.style.transition = "";
        /* Narrowed past the line with the focus in the nav row: that row is now the closed, hidden
           phone menu, so the focus goes to the burger, the visible way back in, not the page body. */
        if (mq.matches && !navlinks.classList.contains("open") && navlinks.contains(document.activeElement)) {
          burger.focus({ preventScroll: true });
        }
        fitMenu();
      };
      if (mq.addEventListener) mq.addEventListener("change", settle);
      else if (mq.addListener) mq.addListener(settle);
    }
  }
  /* The chat panel is drawn above the header, its menu and the Solutions list (z-index 201 against
     100), so while it is open the menu's and the dropdown's Escape handlers close the chat first,
     wherever the focus is: the panel is hidden and the focus stays where it is (in the menu or the
     Solutions list, which stay open; moving it to the chat button would let the desktop dropdown's
     focus-out close it too); only a focus with nowhere to be (the body) goes to the chat button. Not by
     clicking the close button: that click would reach the page's outside-click handler and close the
     menu as well. Returns true when it closed the chat. */
  function escChatFirst(e) {
    var cp = byId("chatPanel"), fb = byId("chatFab"), a = document.activeElement;
    if (!cp || !cp.classList.contains("open")) return false;
    e.preventDefault();
    cp.classList.remove("open");
    cp.setAttribute("aria-hidden", "true");
    if (fb && (!a || a === document.body || cp.contains(a))) fb.focus();
    return true;
  }
  document.querySelectorAll(".has-drop").forEach(function (d) {
    var t = d.querySelector(".drop-toggle");
    if (!t) return;
    t.setAttribute("role", "button");
    t.setAttribute("tabindex", "0");
    t.setAttribute("aria-expanded", "false");
    function toggle(e) {
      e.preventDefault(); e.stopPropagation();
      var willOpen = !d.classList.contains("open");
      document.querySelectorAll(".has-drop").forEach(function (o) {
        o.classList.remove("open");
        var ot = o.querySelector(".drop-toggle");
        if (ot) ot.setAttribute("aria-expanded", "false");
      });
      if (willOpen) { d.classList.add("open"); t.setAttribute("aria-expanded", "true"); }
    }
    t.addEventListener("click", toggle);
    t.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") toggle(e); });
    function shut() {
      d.classList.remove("open");
      t.setAttribute("aria-expanded", "false");
    }
    /* The focus leaving the open dropdown (Tab past its last link, Shift+Tab before the toggle)
       closes it; the focus stays where it went. A focus that leaves with no destination (Safari
       skips links on Tab, so Shift+Tab from the toggle leaves the page) is judged a tick later:
       closed if the focus ended outside the dropdown, unless a pointer was just pressed inside it.
       Safari does not focus a pressed link, so that press also takes the focus away with no
       destination, and closing then would hide the link under the pointer before its click.
       Switching to another window keeps the focused element, so it keeps the dropdown open.
       Desktop row only: at 1040 px and below (base.css) the dropdown sits in the phone menu's normal
       flow, so closing it at the press of a link below it moved that link up before its click landed. */
    var narrow = window.matchMedia ? window.matchMedia("(max-width: 1040px)") : null;
    var pressedAt = 0;
    d.addEventListener("pointerdown", function () { pressedAt = Date.now(); });
    d.addEventListener("focusout", function (e) {
      if (!d.classList.contains("open") || (narrow && narrow.matches)) return;
      if (e.relatedTarget) { if (!d.contains(e.relatedTarget)) shut(); return; }
      setTimeout(function () {
        if (d.classList.contains("open") && Date.now() - pressedAt > 600 && !d.contains(document.activeElement)) shut();
      }, 0);
    });
    /* Escape closes it, on the desktop row and in the phone menu alike (there the menu's own handler
       above leaves this Escape to the dropdown, and the menu closes on the next one). The focus goes
       back to the toggle when it was inside the dropdown or had nowhere to be (the body); a focus
       already elsewhere stays there. An Escape the chat panel already handled is left alone. */
    document.addEventListener("keydown", function (e) {
      if ((e.key === "Escape" || e.key === "Esc") && d.classList.contains("open") && !e.defaultPrevented) {
        if (escChatFirst(e)) return;
        var a = document.activeElement;
        e.preventDefault();
        shut();
        if (!a || a === document.body || d.contains(a)) t.focus({ preventScroll: true });
      }
    });
    /* Crossing the 1040 px line in either direction (a window widened or narrowed, a tablet turned)
       closes an open dropdown: the desktop row's floating list and the phone menu's in-flow list are
       different things, and one must not carry over as the other. With the focus on one of the
       list's links it goes to the toggle wherever the toggle shows: widened, or narrowed into a
       phone menu that is open. Narrowed into a closed menu, the menu's own handler above has already
       put it on the burger. */
    if (narrow) {
      var onCross = function () {
        if (!d.classList.contains("open")) return;
        var inside = d.contains(document.activeElement) && document.activeElement !== t;
        var nl = byId("navlinks");
        shut();
        if (inside && (!narrow.matches || (nl && nl.classList.contains("open")))) t.focus({ preventScroll: true });
      };
      if (narrow.addEventListener) narrow.addEventListener("change", onCross);
      else if (narrow.addListener) narrow.addListener(onCross);
    }
  });
  document.addEventListener("click", function (e) {
    if (!e.target.closest(".has-drop")) {
      document.querySelectorAll(".has-drop.open").forEach(function (o) {
        o.classList.remove("open");
        var ot = o.querySelector(".drop-toggle");
        if (ot) ot.setAttribute("aria-expanded", "false");
      });
    }
  });

  /* ---------- scroll reveal ---------- */
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    });
  }, { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach(function (el) { io.observe(el); });

  /* ---------- animated counters ---------- */
  function animateCount(el) {
    var target = parseFloat(el.getAttribute("data-target"));
    var dec = parseInt(el.getAttribute("data-dec") || "0", 10);
    var t0 = null;
    function step(ts) {
      if (!t0) t0 = ts;
      var p = Math.min((ts - t0) / 1400, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      var val = target * eased;
      el.textContent = dec ? val.toFixed(dec) : Math.round(val).toLocaleString();
      if (p < 1) requestAnimationFrame(step);
      else el.textContent = dec ? target.toFixed(dec) : Math.round(target).toLocaleString();
    }
    requestAnimationFrame(step);
  }
  var sIO = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { animateCount(e.target); sIO.unobserve(e.target); }
    });
  }, { threshold: 0.5 });
  document.querySelectorAll(".count").forEach(function (el) { sIO.observe(el); });

  /* ---------- FAQ accordion ---------- */
  document.querySelectorAll(".q > button").forEach(function (btn) {
    btn.setAttribute("aria-expanded", "false");
    btn.addEventListener("click", function () {
      var q = btn.parentElement, ans = q.querySelector(".ans");
      var open = q.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      ans.style.maxHeight = open ? (ans.scrollHeight + 80) + "px" : "0";
    });
  });

  /* ---------- toast ---------- */
  var toast = byId("toast"), toastTimer;
  function showToast(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.classList.remove("show"); }, 5200);
  }

  /* ---------- live prices (CoinGecko, cached 10 min) ---------- */
  var prices = { doge: 0.089, ltc: 47, live: false };
  function broadcastPrices() {
    var el = byId("livePx");
    if (el) {
      el.innerHTML = "⛓ Live prices: <b>DOGE $" + prices.doge.toFixed(4) +
        "</b> · <b>LTC $" + prices.ltc.toFixed(2) + "</b>" +
        "<small>" + (prices.live ? "live market data" : "reference prices") + "</small>";
    }
    document.dispatchEvent(new CustomEvent("wow:prices", { detail: prices }));
  }
  function setPrices(d, l, live) {
    if (d && isFinite(d)) prices.doge = d;
    if (l && isFinite(l)) prices.ltc = l;
    prices.live = !!live;
    broadcastPrices();
  }
  (function fetchPrices() {
    try {
      var cached = sessionStorage.getItem("wowsuch_px");
      if (cached) {
        var c = JSON.parse(cached);
        if (c && Date.now() - c.t < 10 * 60 * 1000) { setPrices(c.d, c.l, true); return; }
      }
    } catch (e) { /* storage unavailable — fall through to fetch */ }
    broadcastPrices();
    try {
      fetch("https://api.coingecko.com/api/v3/simple/price?ids=dogecoin,litecoin&vs_currencies=usd")
        .then(function (r) { return r.json(); })
        .then(function (j) {
          if (j && j.dogecoin && j.litecoin) {
            var d = parseFloat(j.dogecoin.usd), l = parseFloat(j.litecoin.usd);
            setPrices(d, l, true);
            try { sessionStorage.setItem("wowsuch_px", JSON.stringify({ d: d, l: l, t: Date.now() })); } catch (e) {}
          }
        })
        .catch(function () { /* keep reference prices */ });
    } catch (e) { /* fetch unsupported — keep reference prices */ }
  })();

  /* ---------- live feed (Tea mining backend, cached 10 min) ---------- */
  function broadcastFeed(status, data) {
    document.dispatchEvent(new CustomEvent("wow:feed", { detail: { status: status, data: data || null } }));
  }
  function fetchFeed() {
    var cacheKey = "wowsuch_feed_" + FEED_ACCOUNT;
    try {
      var cached = sessionStorage.getItem(cacheKey);
      if (cached) {
        var c = JSON.parse(cached);
        if (c && Date.now() - c.t < 10 * 60 * 1000) { broadcastFeed("success", c.d); return; }
      }
    } catch (e) { /* storage unavailable — fall through to fetch */ }
    var url = FEED_BASE_URL + "/mdi/feed/account-summary?account=" + encodeURIComponent(FEED_ACCOUNT) + "&token=" + encodeURIComponent(WOWSUCH_FEED_TOKEN);
    fetchJSON(url).then(function (j) {
      broadcastFeed("success", j);
      try { sessionStorage.setItem(cacheKey, JSON.stringify({ d: j, t: Date.now() })); } catch (e) {}
    }).catch(function () { broadcastFeed("error", null); });
  }

  /* ---------- lead capture ---------- */
  /* Every submission is written to this browser's localStorage
     FIRST (the console in admin.html still reads that copy) and then POSTed to
     the game service, POST /leads, which stores it in a table only the service
     role can read. saveLead() returns a Promise that always resolves:
       { ok: true }                                   the server answered 2xx
       { ok: false, reason: "rejected" }              HTTP 422 (shape refused)
       { ok: false, reason: "failed" }                anything else: other status,
                                                      network error, timeout
     A caller shows a success text ONLY in its ok branch. The browser copy is not
     a delivery. saveLead(o, { dropOnFail: true }): when a send is made and FAILS,
     the copy is dropped again. Passed by the forms that show a failure text
     (contact, checkout, wallet), because dashboard.html lists every local
     "checkout" entry as an order and such a page has just told the visitor that
     it could not confirm the request arrived; the form keeps the values and a retry writes the copy
     again under the same ref. Those three are the only callers: the payment
     plugin buy.html used to load, which called without it, has been removed. */
  var LEAD_URL = "https://wowsuch-game.onrender.com/leads";
  var LEAD_WARM_URL = "https://wowsuch-game.onrender.com/";
  var LEAD_TIMEOUT_MS = 64000;  /* the "still sending" line says "up to a minute": 64 s, as on the dog page (a cold start measured 36.7 s on 2026-12-06) */
  var LEAD_SLOW_MS = 4000;      /* after this long without an answer the page shows the "still sending" line */
  /* Sources whose submissions are sent to the server. A source not listed keeps
     only the browser copy and resolves { ok: false, reason: "failed" }. "wallet"
     is the wallet page's waitlist form, which is sent like the other two. */
  var LEAD_SEND_SOURCES = { contact: 1, checkout: 1, wallet: 1 };
  var LEAD_MSG = {
    S1: "Request received — our team will reply by email within one business day. Wow.",
    W1: "Sending your request…",
    W2: "Still sending — our server is waking up, and this can take up to a minute.",
    F1: "We could not confirm that your request reached us. Your details are still in the form; please try again a little later.",
    F2: "We could not accept this as written — please check your email address and try again."
  };

  function newRef() {
    try {
      if (window.crypto && typeof window.crypto.randomUUID === "function") return window.crypto.randomUUID();
    } catch (e) { /* fall through */ }
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
      var r = Math.floor(Math.random() * 16);
      return (c === "x" ? r : ((r & 3) | 8)).toString(16);
    });
  }
  function leadPage() {
    var p = (location.pathname.split("/").pop() || "").toLowerCase();
    if (!p) p = "index.html";
    if (!/\.html$/.test(p)) p += ".html";
    return p;
  }
  function honeypotValue() {
    var els = document.querySelectorAll('input[name="hp_confirm"]');
    for (var i = 0; i < els.length; i++) { if (els[i].value) return els[i].value; }
    return "";
  }
  function dropLeadLocally(ref) {
    try {
      var a = JSON.parse(localStorage.getItem("wowsuch_leads") || "[]");
      var kept = a.filter(function (x) { return !(x && x.ref === ref); });
      if (kept.length !== a.length) localStorage.setItem("wowsuch_leads", JSON.stringify(kept));
    } catch (e) { /* private mode or unreadable copy: nothing to drop */ }
  }
  function storeLeadLocally(o) {
    try {
      var a = JSON.parse(localStorage.getItem("wowsuch_leads") || "[]");
      var at = -1;
      for (var i = 0; i < a.length; i++) { if (a[i] && a[i].ref === o.ref) { at = i; break; } }
      if (at >= 0) a[at] = o; else a.push(o);
      localStorage.setItem("wowsuch_leads", JSON.stringify(a));
    } catch (e) { /* private mode — lead not persisted locally */ }
  }
  function str(v) { return v == null ? "" : String(v); }
  function sendLead(o) {
    return new Promise(function (resolve) {
      var done = false, timer = null, ctl = null;
      function finish(r) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        resolve(r);
      }
      try {
        var RESERVED = { ref: 1, source: 1, page: 1, name: 1, email: 1, ts: 1 };
        var fields = {};
        Object.keys(o).forEach(function (k) { if (!RESERVED[k]) fields[k] = str(o[k]); });
        var opts = {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          keepalive: true,
          body: JSON.stringify({
            ref: o.ref, source: o.source, page: o.page, client_ts: o.ts,
            name: str(o.name), email: str(o.email), hp: honeypotValue(), fields: fields
          })
        };
        if (typeof AbortController === "function") { ctl = new AbortController(); opts.signal = ctl.signal; }
        timer = setTimeout(function () {
          if (ctl) { try { ctl.abort(); } catch (e) { /* already settled */ } }
          finish({ ok: false, reason: "failed" });
        }, LEAD_TIMEOUT_MS);
        fetch(LEAD_URL, opts).then(function (r) {
          if (r.ok) finish({ ok: true });
          else finish({ ok: false, reason: r.status === 422 ? "rejected" : "failed" });
        }).catch(function () { finish({ ok: false, reason: "failed" }); });
      } catch (e) { finish({ ok: false, reason: "failed" }); }
    });
  }
  function saveLead(o, opts) {
    var dropOnFail = !!(opts && opts.dropOnFail);
    try {
      o.ts = new Date().toISOString();
      o.page = leadPage();
      o.ref = o.ref || newRef();
      storeLeadLocally(o);
    } catch (e) { /* the send below reports its own outcome */ }
    if (!LEAD_SEND_SOURCES[o && o.source]) return Promise.resolve({ ok: false, reason: "failed" });
    var sent;
    try { sent = sendLead(o); }
    catch (e) { sent = Promise.resolve({ ok: false, reason: "failed" }); }
    return sent.then(function (r) {
      if (dropOnFail && (!r || !r.ok)) dropLeadLocally(o.ref);
      return r;
    });
  }

  /* ---------- lead forms: warm-up, hidden field, field limits ---------- */
  (function leadFormSetup() {
    if (document.querySelector("#leadForm, #coForm, #waForm, [data-tea-checkout]")) {
      /* opaque ping that wakes the free instance while the visitor types; outcome ignored */
      try { fetch(LEAD_WARM_URL, { mode: "no-cors", cache: "no-store" }).catch(function () {}); } catch (e) {}
    }
    ["leadForm", "coForm", "waForm"].forEach(function (id) {
      var f = byId(id);
      if (!f) return;
      var hp = document.createElement("input");
      hp.type = "text";
      hp.name = "hp_confirm";
      hp.tabIndex = -1;
      hp.setAttribute("autocomplete", "off");
      hp.setAttribute("aria-hidden", "true");
      hp.style.cssText = "position:absolute;left:-9999px;width:1px;height:1px;opacity:0";
      f.appendChild(hp);
    });
    var msg = byId("msg"), nm = byId("nm");
    if (msg) msg.setAttribute("maxlength", "2000");
    if (nm) nm.setAttribute("maxlength", "120");
  })();

  /* ---------- quote / contact form ---------- */
  var lead = byId("leadForm");
  if (lead) {
    var leadStatus = byId("leadStatus");
    if (!leadStatus) {
      leadStatus = document.createElement("p");
      leadStatus.className = "form-status";
      leadStatus.id = "leadStatus";
      leadStatus.setAttribute("role", "status");
      lead.appendChild(leadStatus);
    }
    var leadBtn = lead.querySelector('button[type="submit"]');
    var leadBusy = false;
    var leadAttempt = null;  /* { sig, ref } of the last failed attempt (the retry rule) */
    function leadSay(cls, text) {
      leadStatus.className = "form-status" + (cls ? " " + cls : "");
      leadStatus.textContent = text;
    }
    function leadDropAttempt() { leadAttempt = null; }
    lead.addEventListener("input", leadDropAttempt);
    lead.addEventListener("change", leadDropAttempt);
    lead.addEventListener("submit", function (e) {
      e.preventDefault();
      if (leadBusy) return;
      function gv(id) { var el = byId(id); return el ? (el.value || "").trim() : ""; }
      var vals = {
        name: gv("nm"), email: gv("em"), interest: gv("opt"),
        qty: gv("howmany"), country: gv("cty"), message: gv("msg")
      };
      var sig = JSON.stringify(vals);
      if (!leadAttempt || leadAttempt.sig !== sig) leadAttempt = { sig: sig, ref: newRef() };
      leadBusy = true;
      if (leadBtn) leadBtn.setAttribute("disabled", "disabled");
      leadSay("", LEAD_MSG.W1);
      var slow = setTimeout(function () { leadSay("", LEAD_MSG.W2); }, LEAD_SLOW_MS);
      saveLead({
        source: "contact", name: vals.name, email: vals.email, interest: vals.interest,
        qty: vals.qty, country: vals.country, message: vals.message, ref: leadAttempt.ref
      }, { dropOnFail: true }).then(function (res) {
        clearTimeout(slow);
        leadBusy = false;
        if (leadBtn) leadBtn.removeAttribute("disabled");
        if (res && res.ok) {
          var okText = lead.getAttribute("data-lead-ok") || LEAD_MSG.S1;
          leadAttempt = null;
          leadSay("ok", okText);
          showToast(okText);
          lead.reset();
        } else {
          leadSay("err", res && res.reason === "rejected" ? LEAD_MSG.F2 : LEAD_MSG.F1);
        }
      });
    });
  }

  /* ---------- chat assistant ---------- */
  var BASE_KB = [
    { k: ["price", "cost", "how much", "expensive", "$"], a: "A whole Antminer L9 is $4,995. Or rent to own by the chip: one L9 is 288 chips, about $20.83 per chip over 18 months at 0% (min. 12 chips ≈ $13.89/mo). Hosting is a flat $0.079/kWh all-in." },
    { k: ["host", "electric", "power", "kwh", "where", "located", "location", "facility"], a: "Machines run in the United States hosting facility we use — 24/7 monitored with the repair team on the same floor. Hosting is a flat $0.079/kWh all-in on a 1-year term." },
    { k: ["paid", "payout", "pay me", "earn", "income", "coins", "daily"], a: "You're paid daily in LTC + DOGE — the coins you actually mine. A self-custody WowSuch MPC wallet for these payouts is on our roadmap. Pool fee (3%) and hosting are withheld automatically before payout." },
    { k: ["deposit", "security deposit", "setup fee", "fee waived"], a: "No security deposit and no setup fee if WowSuch Pool withholds and forwards your hosting from your daily LTC + DOGE. Prefer to pay hosting yourself? Then a 2-month deposit and a one-time setup fee apply." },
    { k: ["rent", "own", "financing", "finance", "monthly", "18", "interest", "chip", "chips", "payoff", "term", "allowance"], a: "Rent to own is by the chip: an L9 is 288 chips. Rent from 12 chips (≈$13.89/mo), pay them off over 18 months at 0% while they mine, repairs included. At month 18: pay the difference to own the whole L9, walk away, or have your chip shipped as a keepsake." },
    { k: ["buyback", "sell", "resell", "tired", "exit", "get out"], a: "Done mining? Give 90 days notice and we'll broker a sale of your equipment at fair market value, or ship the hardware to you. Your call." },
    { k: ["warranty", "repair", "repairs", "broken", "break", "breaks", "fix", "rma", "offline", "down"], a: "Every L9 carries a 90-day warranty plus 90 more days of free repairs — six months of coverage with original parts and turnaround typically under 14 business days. On rent to own, repairs are included for the full 18-month term." },
    { k: ["serial", "inspect", "inspection", "visit", "tour", "video"], a: "Inspect your machine by video recording any time; proof of serial number comes with every full machine purchase. On-site visits are available to owners of 50+ machines." },
    { k: ["stock", "ship", "shipping", "wait", "delivery", "when"], a: "L9s are in stock and already racked — nothing ships by default. After payment clears, your machine points at your account and is hashing within 1 business day." },
    { k: ["mpc", "wallet", "custody", "keys", "secure", "security"], a: "A WowSuch MPC self-custody wallet — only you would be able to unlock it, we'd never hold your coins — is on our roadmap and not yet open." },
    { k: ["merge", "merged", "both coins", "two coins", "scrypt"], a: "Litecoin and Dogecoin share the Scrypt algorithm, so one L9 merge-mines both at once: same machine, same watts, two reward streams." },
    { k: ["enterprise", "colocation", "colo", "fleet", "bulk"], a: "Bringing 50+ machines or your own fleet? Our enterprise team handles hosting, colocation, repairs, and management — see the Enterprise page or request a quote." },
    { k: ["lease"], a: "Already own miners? Lease them to us: they are hosted, run and repaired for you, and you get paid daily in USDC. See the Lease page for the math." },
    { k: ["software", "whitelabel", "white label", "license", "pool software"], a: "You can license the WowSuch stack — run your own LTC+DOGE mining pool under your brand, deployed in your cloud, with MPC wallets on the roadmap. See the Whitelabel page." },
    { k: ["human", "support", "ticket", "agent", "talk"], a: "Open a support ticket from any form on the site and a human follows up by email — usually within one business day." }
  ];
  var KB = (window.WOW_KB || []).concat(BASE_KB);
  var fab = byId("chatFab"), panel = byId("chatPanel"), chatBody = byId("chatBody"),
      chatChips = byId("chatChips"), chatForm = byId("chatForm"), chatText = byId("chatText"),
      chatClose = byId("chatClose");
  function answer(qtext) {
    var t = qtext.toLowerCase(), best = null, bestScore = 0;
    KB.forEach(function (item) {
      var s = 0;
      item.k.forEach(function (kw) { if (t.indexOf(kw) >= 0) s += kw.length; });
      if (s > bestScore) { bestScore = s; best = item; }
    });
    return best ? best.a : "Good question — I don't have that one memorized. Send it through the quote form and a human will follow up by email. Wow.";
  }
  function addMsg(target, who, text) {
    var m = document.createElement("div");
    m.className = "msg " + who;
    var b = document.createElement("div");
    b.className = "bub";
    b.textContent = text;
    m.appendChild(b);
    target.appendChild(m);
    target.scrollTop = target.scrollHeight;
  }
  var CHIP_QS = ["Price?", "How does rent to own work?", "What if my machine breaks?", "How am I paid?", "Deposit or setup fee?"];
  function wireChat(bodyEl, chipsEl, formEl, inputEl) {
    if (!bodyEl || !formEl) return;
    if (chipsEl && !chipsEl.children.length) {
      CHIP_QS.forEach(function (q) {
        var b = document.createElement("button");
        b.type = "button"; b.textContent = q;
        b.addEventListener("click", function () { ask(q); });
        chipsEl.appendChild(b);
      });
    }
    function ask(q) {
      addMsg(bodyEl, "user", q);
      setTimeout(function () { addMsg(bodyEl, "bot", answer(q)); }, 350);
    }
    formEl.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = (inputEl.value || "").trim();
      if (!v) return;
      inputEl.value = "";
      ask(v);
    });
    addMsg(bodyEl, "bot", "Wow, hi! Ask me about pricing, rent to own, payouts, repairs, hosting — anything. Or tap a chip below.");
  }
  if (fab && panel) {
    function closeChat() {
      panel.classList.remove("open");
      panel.setAttribute("aria-hidden", "true");
      fab.focus();
    }
    fab.addEventListener("click", function () {
      var open = panel.classList.toggle("open");
      panel.setAttribute("aria-hidden", open ? "false" : "true");
      if (open) {
        if (!chatBody.children.length) wireChat(chatBody, chatChips, chatForm, chatText);
        if (chatText) chatText.focus();
      }
    });
    /* One Escape closes one layer: preventDefault marks this Escape as handled, so the menu's and the
       dropdown's document handlers leave an open menu open until the next Escape. */
    panel.addEventListener("keydown", function (e) {
      if (e.key === "Escape" || e.key === "Esc") { e.preventDefault(); closeChat(); }
    });
    if (chatClose) chatClose.addEventListener("click", closeChat);
  }
  /* inline FAQ chat (if present on page) */
  wireChat(byId("fcBody"), byId("fcChips"), byId("fcForm"), byId("fcText"));

  /* ---------- charts ---------- */
  /* This auto-scaled to the series min/max with NO zero
     baseline and filled down to the PLOT FLOOR, so five straight losing nights
     drew as a rising green area -- a shape that says "up and to the right"
     while every value in it is a loss. The axis compounded it: Math.round() on
     a sub-dollar range collapsed all five labels to "0".

     Three fixes, and all three are needed together:
       - zero is forced INTO the domain whenever the series contains a negative
         value, and a visible zero rule is drawn;
       - the area fills FROM THE ZERO LINE rather than the plot floor, split by
         a gradient with a hard stop exactly at zero, so ground below zero
         carries the loss colour and ground above it the gain colour;
       - axis labels carry enough precision for the range, and if they still
         come out identical the precision is raised until they do not.

     `lossFill` is optional so the existing all-positive callers (buy.html's
     difficulty and price charts) are unaffected.

     `ends` is optional too: [left, right], the text under the first and the last
     point. Without it the labels are "12 mo ago" and "now", which is true of
     buy.html's twelve monthly points and of nothing else: the dashboard's points
     are days, so it passes the feed's own dates. */
  var _chartGradSeq = 0;
  function renderChart(svg, data, color, fill, lossFill, ends) {
    if (!svg) return;
    ends = ends || ["12 mo ago", "now"];
    var W = 520, H = 240, pl = 44, pr = 14, pt = 18, pb = 30;
    var min = Math.min.apply(null, data), max = Math.max.apply(null, data);
    var hasNegative = data.some(function (v) { return v < 0; });
    // Forced BEFORE the padding, so the padding cannot push zero back out.
    if (hasNegative) { min = Math.min(min, 0); max = Math.max(max, 0); }
    var range = (max - min) || 1;
    min -= range * 0.12; max += range * 0.12; range = max - min;
    var iw = W - pl - pr, ih = H - pt - pb;
    function X(i) { return pl + i * iw / (data.length - 1); }
    function Y(v) { return pt + (1 - (v - min) / range) * ih; }

    // Enough precision that the five labels are actually different numbers.
    // A run of identical "0"s is what the old Math.round() produced on any
    // sub-dollar range, and it reads as "there is nothing here".
    function axisLabels() {
      for (var d = (range < 1 ? 2 : range < 10 ? 1 : 0); d <= 4; d++) {
        var out = [], seen = {}, dupe = false;
        for (var k = 0; k <= 4; k++) {
          var t = (max - range * k / 4).toFixed(d);
          if (seen[t]) dupe = true;
          seen[t] = 1; out.push(t);
        }
        if (!dupe) return out;
      }
      return null;
    }
    var labels = axisLabels() || ["", "", "", "", ""];

    var g = "";
    for (var k = 0; k <= 4; k++) {
      var gy = pt + ih * k / 4;
      g += '<line x1="' + pl + '" y1="' + gy + '" x2="' + (W - pr) + '" y2="' + gy + '" stroke="#2B1D05" stroke-width="1" opacity="0.12"/>';
      g += '<text x="' + (pl - 6) + '" y="' + (gy + 4) + '" text-anchor="end" font-family="IBM Plex Mono,monospace" font-weight="600" font-size="10" fill="#6A5224" opacity="0.75">' + labels[k] + "</text>";
    }

    // The area's base: the zero line when the series crosses it, the plot floor
    // otherwise (which is the pre-084 behaviour, unchanged for positive series).
    var baseY = hasNegative ? Y(0) : pt + ih;
    var defs = "", areaFill = fill;
    if (hasNegative) {
      var gid = "wowChartSplit" + (++_chartGradSeq);
      var zeroFrac = Math.max(0, Math.min(1, (baseY - pt) / ih));
      var loss = lossFill || "rgba(176,42,42,0.18)";
      defs = '<defs><linearGradient id="' + gid + '" gradientUnits="userSpaceOnUse" x1="0" y1="' + pt + '" x2="0" y2="' + (pt + ih) + '">' +
        '<stop offset="0" stop-color="' + fill + '"/>' +
        '<stop offset="' + zeroFrac.toFixed(4) + '" stop-color="' + fill + '"/>' +
        '<stop offset="' + zeroFrac.toFixed(4) + '" stop-color="' + loss + '"/>' +
        '<stop offset="1" stop-color="' + loss + '"/></linearGradient></defs>';
      areaFill = "url(#" + gid + ")";
      g += '<line x1="' + pl + '" y1="' + baseY.toFixed(1) + '" x2="' + (W - pr) + '" y2="' + baseY.toFixed(1) +
        '" stroke="#2B1D05" stroke-width="1.5" opacity="0.55" stroke-dasharray="4 3"/>';
    }

    var pts = data.map(function (v, i) { return X(i).toFixed(1) + "," + Y(v).toFixed(1); });
    var area = "M" + X(0).toFixed(1) + "," + Y(data[0]).toFixed(1) + " L" + pts.join(" L") +
      " L" + X(data.length - 1).toFixed(1) + "," + baseY.toFixed(1) + " L" + pl + "," + baseY.toFixed(1) + " Z";
    var lx = X(data.length - 1), ly = Y(data[data.length - 1]);
    svg.innerHTML = defs + g +
      '<path d="' + area + '" fill="' + areaFill + '"/>' +
      '<polyline points="' + pts.join(" ") + '" fill="none" stroke="' + color + '" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>' +
      '<circle cx="' + lx.toFixed(1) + '" cy="' + ly.toFixed(1) + '" r="5.5" fill="' + color + '" stroke="#2B1D05" stroke-width="2.5"/>' +
      '<text x="' + pl + '" y="' + (H - 8) + '" font-family="Nunito,sans-serif" font-weight="700" font-size="11" fill="#6A5224">' + esc(ends[0]) + '</text>' +
      '<text x="' + (W - pr) + '" y="' + (H - 8) + '" text-anchor="end" font-family="Nunito,sans-serif" font-weight="700" font-size="11" fill="#6A5224">' + esc(ends[1]) + '</text>';
  }

  /* ---------- site-wide "machines switched off" notice ----------
     The notice lives in its own file so the dog page, which does not load this one, can
     include it too. It shows only while the game says the fleet is declared switched off. */
  if (!document.querySelector('script[src$="assets/js/switched-off.js"]')) {
    var offNote = document.createElement("script");
    offNote.src = "assets/js/switched-off.js";
    offNote.defer = true;
    document.head.appendChild(offNote);
  }

  /* ---------- public API ---------- */
  window.WOW = {
    money: money, whole: whole, hashStr: hashStr, esc: esc,
    saveLead: saveLead, showToast: showToast, renderChart: renderChart,
    prices: prices, fetchJSON: fetchJSON, fetchFeed: fetchFeed,
    leadMsg: LEAD_MSG, leadSlowMs: LEAD_SLOW_MS, newRef: newRef
  };
})();
