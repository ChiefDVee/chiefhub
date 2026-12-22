/* chat.js — chat in groepen en aan een online tafel (profielen ronde 5, 2026-12-22, CHIEFS_PROFILES.md).
   Identieke kopie per repo (bron 00_SCRIPTS/assets/chiefke_profile/, guard 00_SCRIPTS/tests/test_chiefke_profile_copies.py), met chat.css.
   De server is de dispatcher (21_CHIEFKE/chiefke/chat.py). Deze component staat los van het spel: gaat hier iets mis, dan speelt het spel door.
     ChiefChat.me(me)      me.chat = API-pad als het actieve profiel in een groep zit (server), anders niets. In de spellen roept profile.js (chip)
                           dit aan; op statische pagina's haalt data-status op de script-tag het zelf op (status van de dispatcher)
     ChiefChat.table(t)    t = {url, headers} van de roompas-route van deze tafel (wachtkamer, spel en eindscherm: dezelfde url), null = weg van
                           de tafel. headers = functie → headers van het spel (CSRF + plaats-token). Mag bij elke render: zelfde url = niets
     ChiefChat.close()     paneel dicht · ChiefChat.CFG = tijden (headless test zet ze korter)
   data-anchor = selector van de knop waar 💬 vóór komt (standaard 👤, anders EN|NL, anders ? in de gamebar).
   Aanvragen: één poll voor alle kanalen samen. Open 2 s, dicht aan tafel 8 s, elders 30 s en na 5 min stilte 60 s. Verborgen tabblad: niets.
   Geen groep en geen tafel = geen knop en geen aanvragen.
   Opslag: sessionStorage "chiefke.chat" (getypte tekst + nog niet verstuurde berichten van dit tabblad), localStorage "chiefke.chattab" (laatste
   groep). De roompas enkel in het geheugen en in de header X-Chief-Chat. Tekst en namen enkel via textContent; een webadres wordt geen link. */
(function (W) {
  "use strict";
  var D = W.document, tag = D.currentScript, data = (tag && tag.dataset) || {};
  var CFG = { OPEN_MS: 2000, TABLE_MS: 8000, AWAY_MS: 30000, QUIET_MS: 60000, QUIET_AFTER_MS: 300000, DOWN_OPEN_MS: 15000, TIMEOUT_MS: 8000, RETRY_MS: 30000,
              PASS_EARLY_MS: 60000, CONFIRM_MS: 4000, SIDE_PX: 340, SIDE_MIN: 900 };
  var MAX = 500, KEY = "chiefke.chat", TAB = "chiefke.chattab", ROOM = "room", NEAR = 48;
  var T = {
    en: { chat: "Chat", unread: "{n} new", close: "Close chat", table: "Table", family: "Family", send: "Send", write: "Write a message", guest: "guest",
          empty: "No messages yet.", all_table: "Everyone at this table can read along.", all_group: "Everyone in this group can read along. Messages stay for 30 days.",
          sending: "Sending…", unsent: "Not sent", rate: "Not sent: too many messages, wait a moment", retry: "Retry", drop: "Discard", more: "Earlier messages",
          fresh: "New messages ↓", options: "Message options", del: "Delete", hide: "Hide for everyone", ignore: "Ignore {name}", report: "Report",
          again: "Tap again", again_report: "Tap again: sends this message and the 5 before it to the maker", reported: "Reported, thanks",
          fail: "That didn't work, try again", rate_report: "Too many reports, try again later", ignored: "You ignore {name}", undo: "Undo",
          off: "No connection to the chat, trying again", today: "Today" },
    nl: { chat: "Chat", unread: "{n} nieuw", close: "Chat sluiten", table: "Tafel", family: "Familie", send: "Verstuur", write: "Schrijf een bericht", guest: "gast",
          empty: "Nog geen berichten.", all_table: "Iedereen aan deze tafel kan meelezen.", all_group: "Iedereen in deze groep kan meelezen. Berichten blijven 30 dagen.",
          sending: "Versturen…", unsent: "Niet verstuurd", rate: "Niet verstuurd: te veel berichten, wacht even", retry: "Opnieuw", drop: "Weggooien", more: "Oudere berichten",
          fresh: "Nieuwe berichten ↓", options: "Opties bij dit bericht", del: "Wissen", hide: "Verbergen voor iedereen", ignore: "{name} negeren", report: "Melden",
          again: "Tik nog eens", again_report: "Tik nog eens: dit bericht en de 5 ervoor gaan naar de maker", reported: "Gemeld, bedankt",
          fail: "Dat lukte niet, probeer opnieuw", rate_report: "Te veel meldingen, probeer later opnieuw", ignored: "Je negeert {name}", undo: "Ongedaan maken",
          off: "Geen verbinding met de chat, we proberen opnieuw", today: "Vandaag" }
  };
  var S = { api: null, groups: false, table: null, channels: [], tab: null, open: false, side: false, cache: {}, ignored: {}, timer: null, busy: false,
            again: false, active: Date.now(), down: 0, sentRead: {}, seq: 0 };
  var ui = null, btn = null, badge = null, keep = load();

  /* ------------------------------------------------------------ kleine hulp */
  function lang() { var l = (D.documentElement.lang || "en").slice(0, 2).toLowerCase(); return T[l] ? l : "en"; }
  function t(key, vars) {
    var s = T[lang()][key] || key;
    Object.keys(vars || {}).forEach(function (k) { s = s.replace("{" + k + "}", function () { return vars[k]; }); });
    return s;
  }
  function el(name, cls, text) {
    var e = D.createElement(name);
    if (cls) { e.className = cls; }
    if (text !== undefined) { e.textContent = text; }
    return e;
  }
  function button(cls, text, fn) {
    var b = el("button", cls, text);
    b.type = "button";
    if (fn) { b.addEventListener("click", fn); }
    return b;
  }
  function load() {
    var k = null;
    try { k = JSON.parse(W.sessionStorage.getItem(KEY) || "null"); } catch (e) { k = null; }
    return k && typeof k === "object" && k.draft && k.out ? k : { draft: {}, out: {} };
  }
  function save() { try { W.sessionStorage.setItem(KEY, JSON.stringify(keep)); } catch (e) { /* geen opslag: enkel in het geheugen */ } }
  function lastTab(v) {
    try { if (v === undefined) { return W.localStorage.getItem(TAB); } W.localStorage.setItem(TAB, v); } catch (e) { /* geen opslag */ }
    return null;
  }
  function slot(key) { return key === ROOM ? ROOM + ":" + (S.table ? S.table.url : "") : key; }     // tekst van een andere tafel hoort hier niet
  function pending(key) { return keep.out[slot(key)] || []; }
  function channel(key) { return S.channels.filter(function (c) { return c.key === key; })[0] || null; }
  function newId() {
    var a = new Uint8Array(12), s = "";
    if (W.crypto && W.crypto.getRandomValues) { W.crypto.getRandomValues(a); } else { a[0] = Date.now() & 255; }
    for (var i = 0; i < a.length; i++) { s += ("0" + a[i].toString(16)).slice(-2); }
    return s + (++S.seq).toString(36);
  }

  /* ------------------------------------------------------------ netwerk: nooit een fout naar buiten */
  function http(method, url, body, headers) {
    var h = headers || {}, ctl = typeof AbortController === "function" ? new AbortController() : null;
    var init = { method: method, headers: h, cache: "no-store", credentials: "same-origin" };
    if (method === "POST") { h["Content-Type"] = "application/json"; init.body = JSON.stringify(body || {}); }
    if (ctl) { init.signal = ctl.signal; }
    var timer = ctl ? setTimeout(function () { ctl.abort(); }, CFG.TIMEOUT_MS) : null;
    function done(status, d) { clearTimeout(timer); return { status: status, ok: status >= 200 && status < 300 && !!d, data: d || {} }; }
    return W.fetch(url, init).then(function (r) {
      return r.json().then(function (d) { return done(r.status, d); }, function () { return done(r.status === 200 ? 502 : r.status, null); });
    }).catch(function () { return done(0, null); });
  }
  function call(route, body) {
    var h = {};
    if (S.table && S.table.pass) { h["X-Chief-Chat"] = S.table.pass; }
    if (body) { h["X-Chiefke"] = "1"; }
    return http(body ? "POST" : "GET", S.api + route, body, h);
  }
  /* Roompas: enkel via de route van het spel zelf (daar zit de toegangscontrole). Geen pas (chat uit, enkel bots) of 4xx behalve 409 en 429: niet opnieuw vragen. */
  function pass() {
    var tb = S.table;
    if (!tb || tb.dead || (tb.pass && Date.now() < tb.until) || Date.now() < tb.wait) { return Promise.resolve(); }
    if (tb.asking) { return tb.asking; }
    var h = {}, own = {};
    try { own = tb.headers ? tb.headers() : {}; } catch (e) { own = {}; }
    Object.keys(own).forEach(function (k) { h[k] = own[k]; });
    tb.asking = http("POST", tb.url, {}, h).then(function (r) {
      tb.asking = null;
      if (r.ok && r.data.pass) {
        tb.pass = r.data.pass;
        tb.until = Date.now() + Math.max(1000, r.data.expires_in * 1000 - CFG.PASS_EARLY_MS);
        if (!S.api) { S.api = r.data.api; }
      } else {
        tb.pass = null;
        tb.wait = Date.now() + CFG.RETRY_MS;
        tb.dead = r.ok || r.status >= 400 && r.status < 500 && r.status !== 409 && r.status !== 429;
      }
    });
    return tb.asking;
  }

  /* ------------------------------------------------------------ poll */
  function alive() { return S.groups || !!(S.table && !S.table.dead); }
  function every() {
    var ms = S.open ? CFG.OPEN_MS : S.table && S.table.pass ? CFG.TABLE_MS : Date.now() - S.active > CFG.QUIET_AFTER_MS ? CFG.QUIET_MS : CFG.AWAY_MS;
    return S.down ? Math.min(S.open ? CFG.DOWN_OPEN_MS : CFG.QUIET_MS, Math.max(ms, CFG.OPEN_MS * Math.pow(2, S.down))) : ms;
  }
  function plan(ms) { clearTimeout(S.timer); S.timer = alive() && !D.hidden ? setTimeout(tick, ms === undefined ? every() : ms) : null; }
  function tick() {
    if (S.busy) { S.again = true; return; }
    if (!alive() || D.hidden) { plan(); return; }
    S.busy = true;
    pass().then(function () {
      if (!S.api || !alive() || (!S.groups && !S.table.pass)) { if (!alive()) { S.channels = []; } paint(); return null; }
      var tb = S.table, key = S.open ? S.tab : null, c = key ? cache(key) : null, since = c ? c.rev : 0;
      return call("poll" + (key ? "?open=" + encodeURIComponent(key) + "&since=" + since : "")).then(function (r) {
        if (tb !== S.table) { S.again = true; return; }                        // antwoord van een vorige tafel
        if (!r.ok) { S.down = Math.min(S.down + 1, 6); note(); return; }
        S.down = 0;
        if (tb && tb.pass && r.data.pass === false) { tb.pass = null; tb.wait = tb.lost ? Date.now() + CFG.RETRY_MS : 0; tb.lost = true; S.again = !tb.wait; }
        else if (tb) { tb.lost = false; }
        take(r.data, key, c, since);
      });
    }).catch(function () { S.down = Math.min(S.down + 1, 6); }).then(function () {
      S.busy = false;
      if (S.again) { S.again = false; plan(0); } else { plan(); }
    });
  }
  function cache(key) {
    var k = slot(key);
    if (!S.cache[k]) { S.cache[k] = { rev: 0, v: null, list: [], more: false }; }
    return S.cache[k];
  }
  function take(d, key, c, since) {
    var before = total();
    S.channels = d.channels;
    if (!S.channels.length && !S.table) { S.groups = false; }                  // geen groep meer, of de chat van elke groep staat uit
    if (S.open && !channel(S.tab)) { pick(); S.again = true; paint(); return; }
    if (key && c && d.open === key && S.tab === key && S.open) {
      var head = channel(key);
      if (c.v !== null && head.v !== c.v) { c.rev = 0; c.list = []; c.v = null; S.again = true; draw(true); paint(); return; }   // negeerlijst gewijzigd
      c.v = head.v;
      if (d.ignored) { S.ignored[slot(key)] = d.ignored; }
      if (!since) { c.more = d.more; }
      merge(c, d.messages, !since);
      c.rev = d.rev;
      if (since && d.more) { S.again = true; }
      read(key, head, c);
    }
    if (total() > before) { S.active = Date.now(); }
    paint();
  }
  function merge(c, list, fresh) {
    var add = [], gone = {};
    list.forEach(function (m) { if (m.gone) { gone[m.id] = true; } else { add.push(m); } });
    if (fresh) { c.list = []; }
    c.list = c.list.filter(function (m) { return !gone[m.id]; });
    add.forEach(function (m) { if (!c.list.some(function (x) { return x.id === m.id; })) { c.list.push(m); } });
    c.list.sort(function (a, b) { return a.id - b.id; });
    if (fresh || add.length || Object.keys(gone).length) { draw(fresh); }
  }
  function read(key, head, c) {
    var last = head.last;
    if (!last || !c.list.length || S.sentRead[slot(key)] >= last) { head.unread = 0; return; }
    S.sentRead[slot(key)] = last;
    if (head.unread) { call("read", { channel: key, id: last }); }
    head.unread = 0;
  }
  function total() { return S.channels.reduce(function (n, c) { return n + (S.open && c.key === S.tab ? 0 : c.unread); }, 0); }

  /* ------------------------------------------------------------ knop in de gamebar */
  function anchor() {
    return (data.anchor && D.querySelector(data.anchor)) || D.querySelector(".chief-gamebar__chip") || D.querySelector(".chief-gamebar__actions > .chief-lang")
      || D.querySelector(".chief-gamebar__btn--help") || D.querySelector(".chief-gamebar__btn--home");
  }
  function makeButton() {
    var a = anchor();
    if (btn || !a) { return !!btn; }
    btn = button("chief-chat__btn", undefined, function () { if (S.open) { close(); } else { open(); } });
    btn.id = "btn-chat";
    btn.setAttribute("aria-expanded", "false");
    var icon = el("span", "chief-chat__icon", "\uD83D\uDCAC");
    icon.setAttribute("aria-hidden", "true");
    badge = el("span", "chief-chat__badge");
    btn.appendChild(icon);
    btn.appendChild(badge);
    btn.hidden = true;
    a.parentNode.insertBefore(btn, a);
    if (W.ResizeObserver) { new ResizeObserver(fit).observe(a.parentNode); }   // een knop erbij aan tafel: meteen opnieuw passen
    return true;
  }
  function paint() {
    var show = S.channels.length > 0;
    if (show && !makeButton()) { return; }
    if (!btn) { return; }
    if (!show && S.open) { close(); }
    var n = total();
    if (btn.hidden === show) { btn.hidden = !show; }
    badge.hidden = !n;
    badge.textContent = n > 99 ? "99+" : String(n);
    var label = t("chat") + (n ? ", " + t("unread", { n: n > 99 ? "99+" : n }) : "");
    if (btn.title !== label) { btn.title = label; btn.setAttribute("aria-label", label); }
    if (S.open) { tabs(); note(); }
    fit();
  }
  /* Smalle gsm: past er van het wordmark minder dan een tikvlak naast de knoppen, dan verdwijnt het liever dan "C…" te tonen (⌂ blijft);
     passen de knoppen zelf nog niet (🔊 of ⋯ aan tafel), dan wijkt ⛶. */
  function fit() {
    var bar = btn && btn.closest ? btn.closest(".chief-gamebar") : null, mark = bar ? bar.querySelector(".chief-wordmark") : null;
    if (!mark) { return; }
    bar.classList.remove("chief-chat-nomark", "chief-chat-nofull");
    if (btn.hidden) { return; }
    if (mark.scrollWidth > mark.clientWidth + 1 && mark.clientWidth < 44) { bar.classList.add("chief-chat-nomark"); }
    if (bar.scrollWidth > bar.clientWidth) { bar.classList.add("chief-chat-nofull"); }
  }

  /* ------------------------------------------------------------ paneel */
  function build() {
    if (ui) { return; }
    var u = ui = {};
    u.root = el("section", "chief-chat");
    u.root.id = "chief-chat";
    u.root.setAttribute("role", "dialog");
    u.head = el("div", "chief-chat__head");
    u.tabs = el("div", "chief-chat__tabs");
    u.tabs.setAttribute("role", "tablist");
    u.close = button("chief-chat__x", "✕", close);
    u.head.appendChild(u.tabs);
    u.head.appendChild(u.close);
    u.list = el("div", "chief-chat__list");
    u.list.setAttribute("role", "log");
    u.list.tabIndex = 0;
    u.fresh = button("chief-chat__fresh", undefined, function () { bottom(); });
    u.fresh.hidden = true;
    u.note = el("p", "chief-chat__note");
    u.note.setAttribute("role", "status");
    u.form = el("form", "chief-chat__form");
    u.text = el("textarea", "chief-chat__text");
    u.text.rows = 1;
    u.text.maxLength = MAX;
    u.text.setAttribute("autocomplete", "off");
    u.text.setAttribute("enterkeyhint", fine() ? "send" : "enter");
    u.send = el("button", "chief-chat__send");
    u.send.type = "submit";
    u.form.appendChild(u.text);
    u.form.appendChild(u.send);
    [u.head, u.list, u.fresh, u.note, u.form].forEach(function (n) { u.root.appendChild(n); });
    u.root.hidden = true;
    D.body.appendChild(u.root);
    u.form.addEventListener("submit", function (ev) { ev.preventDefault(); submit(); });
    u.text.addEventListener("input", function () { keep.draft[slot(S.tab)] = u.text.value; save(); grow(); });
    u.text.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing && fine()) { ev.preventDefault(); submit(); }
    });
    ["focus", "blur"].forEach(function (k) { u.text.addEventListener(k, function () { [50, 350, 800].forEach(function (ms) { setTimeout(place, ms); }); }); });   // iOS meldt het toetsenbord soms laat
    u.list.addEventListener("scroll", function () { if (atBottom()) { u.fresh.hidden = true; } });
    // typen in de chat bedient nooit het spel (letters, pijltjes, Esc); de eigen luisteraars hierboven zitten dieper en krijgen het wel
    ["keydown", "keyup", "keypress"].forEach(function (k) {
      u.root.addEventListener(k, function (ev) {
        ev.stopPropagation();
        if (k === "keydown" && ev.key === "Escape") { ev.preventDefault(); close(); btn.focus(); }
      });
    });
    ["pointerdown", "mousedown", "touchstart", "paste", "copy", "cut"].forEach(function (k) {
      u.root.addEventListener(k, function (ev) { ev.stopPropagation(); }, { passive: true });
    });
  }
  function fine() { return !!(W.matchMedia && W.matchMedia("(hover: hover) and (pointer: fine)").matches); }
  function words() {
    ui.root.setAttribute("aria-label", t("chat"));
    ui.close.setAttribute("aria-label", t("close"));
    ui.close.title = t("close");
    ui.fresh.textContent = t("fresh");
    ui.text.placeholder = t("write");
    ui.text.setAttribute("aria-label", t("write"));
    ui.send.textContent = t("send");
  }
  function pick() {
    var last = lastTab();
    S.tab = channel(ROOM) ? ROOM : channel(last) ? last : S.channels.length ? S.channels[0].key : null;
    if (ui && S.tab) { fill(); }
  }
  function fill() {                                                            // tekstveld + lijst van het gekozen kanaal
    ui.text.value = keep.draft[slot(S.tab)] || "";
    grow();
    draw(true);
  }
  function open() {
    if (S.open || !S.channels.length) { return; }
    build();
    S.open = true;
    S.active = Date.now();
    ui.root.hidden = false;
    words();
    dock();
    pick();
    btn.setAttribute("aria-expanded", "true");
    paint();
    bottom();
    if (fine()) { ui.text.focus({ preventScroll: true }); }
    tick();
  }
  function close() {
    if (!S.open) { return; }
    S.open = false;
    S.active = Date.now();
    if (ui.root.contains(D.activeElement)) { D.activeElement.blur(); }
    ui.root.hidden = true;
    undock();
    btn.setAttribute("aria-expanded", "false");
    paint();
    plan();
  }

  /* ------------------------------------------------------------ plaats: naast het bord waar dat past, anders een sheet onder de kop */
  function resized() { try { W.dispatchEvent(new Event("resize")); } catch (e) { /* oude browser: spel volgt bij de volgende render */ } }
  function wide() { return D.documentElement.scrollWidth > D.documentElement.clientWidth + 1; }
  /* Sheet open = de pagina erachter staat vast (iOS schuift haar anders mee met het toetsenbord) en komt bij het sluiten exact terug. */
  function lock(on) {
    if (!!S.bar === on) { return; }
    var root = D.documentElement;
    if (on) {
      S.bar = btn.closest("header") || btn.parentNode;
      S.at = [W.pageXOffset, Math.max(0, W.pageYOffset)];
      root.style.setProperty("--chat-y", -S.at[1] + "px");
    }
    root.classList.toggle("chief-chat-lock", on);
    S.bar.classList.toggle("chief-chat-pin", on);
    if (on) { return; }
    S.bar.style.transform = "";
    S.bar = null;
    W.scrollTo(S.at[0], S.at[1]);
  }
  function dock() {
    var w = D.documentElement.clientWidth, was = wide(), main = D.querySelector("main"), tall = main ? main.scrollHeight : 0;
    ui.root.style.setProperty("--chat-w", CFG.SIDE_PX + "px");
    D.documentElement.style.setProperty("--chat-w", CFG.SIDE_PX + "px");
    S.side = w >= CFG.SIDE_MIN;
    D.documentElement.classList.toggle("chief-chat-side", S.side);
    if (S.side) {
      S.sizing = true;
      resized();
      if ((wide() && !was) || (tall <= W.innerHeight && main && main.scrollHeight > tall + 24 && main.scrollHeight > W.innerHeight)) { S.side = false; }
      if (!S.side) { D.documentElement.classList.remove("chief-chat-side"); resized(); }
      S.sizing = false;
    }
    ui.root.classList.toggle("is-side", S.side);
    ui.root.classList.toggle("is-sheet", !S.side);
    lock(!S.side);
    place();
  }
  function undock() {
    lock(false);
    if (!S.side) { return; }
    S.side = false;
    D.documentElement.classList.remove("chief-chat-side");
    S.sizing = true;
    resized();
    S.sizing = false;
  }
  function place() {
    if (!S.open) { return; }
    var v = W.visualViewport, high = D.documentElement.clientHeight || W.innerHeight, low = 0, seen = v ? Math.max(0, Math.round(v.offsetTop)) : 0;
    var keys = !!v && high - v.height > 120, bar = btn.closest("header") || btn.parentNode;
    if (S.bar) {                                                               // kop bovenaan het zichtbare deel; enkel het toetsenbord mag hem bedekken
      if (!keys && W.pageYOffset) { W.scrollTo(0, 0); }                        // iOS laat de pagina na het toetsenbord soms verschoven staan
      S.bar.style.transform = "";
      var off = (keys || v && v.scale > 1.05 ? 0 : seen) - S.bar.getBoundingClientRect().top;
      if (Math.abs(off) >= 0.5) { S.bar.style.transform = "translateY(" + off + "px)"; }
    }
    var top = Math.max(0, Math.round(bar.getBoundingClientRect().bottom));
    if (v) {                                                                   // iOS-toetsenbord verkleint enkel de visual viewport (zoals feedback.js)
      low = Math.max(0, Math.round(high - v.height - v.offsetTop));
      top = Math.max(top, seen);
      ui.root.classList.toggle("is-tight", v.height - (top - v.offsetTop) < 230);
    }
    var stick = atBottom();
    ui.root.style.top = top + "px";
    ui.root.style.bottom = S.side ? low + "px" : "0px";                        // sheet: vlak tot onderaan, ook achter het toetsenbord
    ui.root.style.paddingBottom = S.side ? "" : low + "px";
    if (stick) { bottom(); }
  }
  function atBottom() { return ui.list.scrollHeight - ui.list.scrollTop - ui.list.clientHeight < NEAR; }
  function bottom() { ui.list.scrollTop = ui.list.scrollHeight; ui.fresh.hidden = true; }
  function grow() {
    ui.text.style.height = "auto";
    ui.text.style.height = Math.min(ui.text.scrollHeight + 2, 132) + "px";
  }

  /* ------------------------------------------------------------ tekenen */
  function label(c) { return c.key === ROOM ? t("table") : c.family ? t("family") : c.name; }
  function tabs() {
    var sig = lang() + JSON.stringify(S.channels.map(function (c) { return [c.key, c.name, c.key === S.tab ? 0 : c.unread]; })) + S.tab;
    if (ui.sig === sig) { return; }
    ui.sig = sig;
    ui.tabs.textContent = "";
    S.channels.forEach(function (c) {
      var on = c.key === S.tab, b = button("chief-chat__tab", undefined, function () { choose(c.key); });
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", on ? "true" : "false");
      b.appendChild(el("span", "chief-chat__tabname", label(c)));
      if (!on && c.unread) { b.appendChild(el("span", "chief-chat__badge", c.unread > 99 ? "99+" : String(c.unread))); }
      ui.tabs.appendChild(b);
    });
  }
  function choose(key) {
    if (key === S.tab) { return; }
    S.tab = key;
    if (key !== ROOM) { lastTab(key); }
    fill();
    bottom();
    paint();
    tick();
  }
  function note(text) {
    if (!ui || !S.open) { return; }
    var s = text || (S.down > 1 ? t("off") : "");
    if (text) { clearTimeout(ui.noteTimer); ui.noteTimer = setTimeout(function () { ui.noteTimer = null; note(); }, 5000); } else if (ui.noteTimer) { return; }
    if (ui.note.textContent !== s) { ui.note.textContent = s; }
  }
  function when(at) {
    var d = new Date(at * 1000);
    return { day: d.toDateString(), date: d.toDateString() === new Date().toDateString() ? t("today") : d.toLocaleDateString(lang(), { weekday: "short", day: "numeric", month: "short" }),
             time: d.toLocaleTimeString(lang(), { hour: "2-digit", minute: "2-digit" }) };
  }
  function draw(fresh) {
    if (!ui || !S.open || !S.tab) { return; }
    var c = cache(S.tab), stick = fresh || atBottom(), old = ui.list.scrollTop, box = D.createDocumentFragment(), day = null, who = null, had = ui.count || 0;
    (S.ignored[slot(S.tab)] || []).forEach(function (i) {
      var row = el("div", "chief-chat__ignored");
      row.appendChild(el("span", "", t("ignored", { name: i.name })));
      row.appendChild(button("chief-chat__act", t("undo"), function () { act("unignore", { channel: S.tab, s: i.s }, this, reset); }));
      box.appendChild(row);
    });
    if (c.more) { box.appendChild(button("chief-chat__act chief-chat__more", t("more"), older)); }
    if (!c.list.length && !pending(S.tab).length) {
      var hint = el("p", "chief-chat__empty", (c.rev ? t("empty") + " " : "") + t(S.tab === ROOM ? "all_table" : "all_group"));
      box.appendChild(hint);
    }
    c.list.forEach(function (m) {
      var w = when(m.at);
      if (w.day !== day) { box.appendChild(el("p", "chief-chat__day", w.date)); day = w.day; who = null; }
      box.appendChild(bubble(m, w, who === m.s));
      who = m.s;
    });
    pending(S.tab).forEach(function (p) { box.appendChild(waiting(p)); });
    ui.list.textContent = "";
    ui.list.appendChild(box);
    ui.count = c.list.length;
    if (stick) { bottom(); } else { ui.list.scrollTop = old; if (c.list.length > had && !fresh) { ui.fresh.hidden = false; } }
  }
  function bubble(m, w, same) {
    var row = el("div", "chief-chat__msg" + (m.me ? " is-me" : "") + (same ? " is-same" : ""));
    row.setAttribute("data-id", m.id);
    if (!m.me && !same) {
      var name = el("p", "chief-chat__name", (m.emoji ? m.emoji + " " : "") + m.name);
      if (m.guest) { name.appendChild(el("span", "chief-chat__guest", t("guest"))); }
      row.appendChild(name);
    }
    var line = el("div", "chief-chat__line"), body = el("div", "chief-chat__bubble");
    body.appendChild(el("span", "chief-chat__body", m.text));
    body.appendChild(el("span", "chief-chat__time", w.time));
    var dots = button("chief-chat__dots", "⋯", function () { S.menu = S.menu === m.id ? null : m.id; draw(); });
    dots.setAttribute("aria-label", t("options"));
    dots.setAttribute("aria-expanded", S.menu === m.id ? "true" : "false");
    line.appendChild(body);
    line.appendChild(dots);
    row.appendChild(line);
    if (S.menu === m.id) { row.appendChild(menu(m)); }
    return row;
  }
  function menu(m) {
    var box = el("div", "chief-chat__menu"), head = channel(S.tab);
    if (m.me) { box.appendChild(twice(t("del"), t("again"), function (b) { act("delete", { id: m.id }, b, drop(m)); })); return box; }
    if (head && head.mod) { box.appendChild(twice(t("hide"), t("again"), function (b) { act("hide", { id: m.id }, b, drop(m)); })); }
    box.appendChild(button("chief-chat__act", t("ignore", { name: m.name }), function () { act("ignore", { id: m.id }, this, reset); }));
    box.appendChild(twice(t("report"), t("again_report"), function (b) { act("report", { id: m.id }, b, function () { S.menu = null; draw(); note(t("reported")); }); }));
    return box;
  }
  function twice(text, again, fn) {                                            // dubbele tik op de knop zelf (zoals elke destructieve knop)
    var armed = null, b = button("chief-chat__act", text, function () {
      if (armed) { clearTimeout(armed); armed = null; fn(b); return; }
      b.textContent = again;
      b.classList.add("is-armed");
      armed = setTimeout(function () { armed = null; b.textContent = text; b.classList.remove("is-armed"); }, CFG.CONFIRM_MS);
    });
    return b;
  }
  function act(route, body, b, ok) {
    b.disabled = true;
    call(route, body).then(function (r) {
      b.disabled = false;
      if (r.ok || r.status === 404) { ok(); } else { note(t(r.status === 429 ? "rate_report" : "fail")); }
    });
  }
  function drop(m) { return function () { var c = cache(S.tab); S.menu = null; c.list = c.list.filter(function (x) { return x.id !== m.id; }); draw(); }; }
  function reset() {                                                           // negeerlijst gewijzigd: elk kanaal opnieuw lezen
    S.menu = null;
    S.cache = {};
    S.ignored = {};
    draw(true);
    tick();
  }
  function older() {
    var key = S.tab, c = cache(key), first = c.list[0];
    if (!first || S.loading) { return; }
    S.loading = true;
    call("poll?open=" + encodeURIComponent(key) + "&before=" + first.id).then(function (r) {
      S.loading = false;
      if (!r.ok || S.tab !== key || cache(key) !== c) { return; }
      var high = ui.list.scrollHeight, top = ui.list.scrollTop;
      c.more = r.data.more;
      c.list = r.data.messages.filter(function (m) { return !m.gone; }).concat(c.list);
      ui.count = c.list.length;
      draw();
      ui.list.scrollTop = top + ui.list.scrollHeight - high;
      ui.fresh.hidden = true;
    });
  }

  /* ------------------------------------------------------------ versturen: getypte tekst gaat nooit verloren */
  function submit() {
    var text = ui.text.value.replace(/^\s+|\s+$/g, ""), k = slot(S.tab);
    if (!text) { return; }
    var p = { cid: newId(), text: text };
    (keep.out[k] = keep.out[k] || []).push(p);
    ui.text.value = "";
    delete keep.draft[k];
    save();
    grow();
    draw();
    bottom();
    deliver(S.tab, k, p);
  }
  function deliver(key, k, p, second) {
    p.state = "busy";
    call("send", { channel: key, cid: p.cid, text: p.text }).then(function (r) {
      if (r.ok) {
        settle(k, p);
        var c = S.cache[k];
        if (c && !r.data.message.gone) { merge(c, [r.data.message], false); }
        S.active = Date.now();
        draw();
        if (S.down) { S.down = 0; tick(); }                                    // de chat is terug: niet wachten op de volgende poging
        return;
      }
      if (r.status === 404 && key === ROOM && !second && S.table) {            // pas net verlopen: één keer een nieuwe
        S.table.pass = null;
        S.table.wait = 0;
        pass().then(function () { deliver(key, k, p, true); });
        return;
      }
      p.state = r.status === 429 ? "rate" : "failed";
      draw();
    });
  }
  function settle(k, p) {
    keep.out[k] = (keep.out[k] || []).filter(function (x) { return x.cid !== p.cid; });
    if (!keep.out[k].length) { delete keep.out[k]; }
    save();
  }
  function waiting(p) {
    var row = el("div", "chief-chat__msg is-me is-waiting"), line = el("div", "chief-chat__line"), body = el("div", "chief-chat__bubble"), key = S.tab, k = slot(key);
    body.appendChild(el("span", "chief-chat__body", p.text));
    line.appendChild(body);
    row.appendChild(line);
    if (p.state === "busy") { row.appendChild(el("p", "chief-chat__state", t("sending"))); return row; }
    var box = el("div", "chief-chat__menu");
    box.appendChild(el("span", "chief-chat__state is-err", t(p.state === "rate" ? "rate" : "unsent")));
    box.appendChild(button("chief-chat__act", t("retry"), function () { deliver(key, k, p); draw(); }));
    box.appendChild(button("chief-chat__act", t("drop"), function () { settle(k, p); draw(); }));
    row.appendChild(box);
    return row;
  }

  /* ------------------------------------------------------------ van buiten */
  function me(m) {
    var api = m && typeof m.chat === "string" && m.chat.charAt(0) === "/" && m.chat.charAt(1) !== "/" ? m.chat : null, was = S.groups;
    var who = m && m.profile ? (m.profile.name || "") + (m.profile.emoji || "") : "";
    if (S.who !== undefined && S.who !== who) {                                // ander profiel op dit toestel: niets van het vorige tonen
      close();
      S.cache = {}; S.ignored = {}; S.sentRead = {}; S.channels = []; was = false;
    }
    S.who = who;
    S.groups = !!api;
    if (api) { S.api = api; }
    if (S.groups !== was) { S.channels = S.channels.filter(function (c) { return c.key === ROOM || S.groups; }); paint(); tick(); }
  }
  function table(tb) {
    var url = tb && tb.url ? tb.url : null;
    if ((S.table ? S.table.url : null) === url) { return; }
    delete S.cache[slot(ROOM)];
    S.table = url ? { url: url, headers: tb.headers, pass: null, until: 0, wait: 0, dead: false } : null;
    S.channels = S.channels.filter(function (c) { return c.key !== ROOM; });
    if (S.open && S.tab === ROOM) { if (S.channels.length) { pick(); } else { S.tab = null; } }
    paint();
    if (url) { tick(); } else { plan(); }
  }
  function wake() { if (!D.hidden) { tick(); } else { plan(); } }

  D.addEventListener("click", function (ev) {                                  // ⌂ sluit eerst enkel de sheet; ? opent zijn eigen sheet
    if (!S.open || S.side || !ev.target.closest) { return; }
    if (ev.target.closest(".chief-gamebar__btn--home")) { ev.preventDefault(); ev.stopImmediatePropagation(); close(); }
    else if (ev.target.closest(".chief-gamebar__btn--help")) { close(); }
  }, true);
  D.addEventListener("visibilitychange", wake);
  W.addEventListener("pageshow", wake);
  W.addEventListener("online", wake);
  W.addEventListener("resize", fit);
  W.addEventListener("resize", function () { if (S.open && !S.sizing) { if (S.side !== D.documentElement.clientWidth >= CFG.SIDE_MIN) { undock(); dock(); } else { place(); } } });
  if (W.visualViewport) { W.visualViewport.addEventListener("resize", place); W.visualViewport.addEventListener("scroll", place); }
  if (W.MutationObserver) {
    new MutationObserver(function () { if (ui && S.open) { words(); draw(); } paint(); }).observe(D.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }
  if (data.status && data.status.charAt(0) === "/" && W.fetch) { http("GET", data.status).then(function (r) { if (r.ok) { me(r.data); } }); }

  function safe(fn) { return function (x) { try { fn(x); } catch (e) { if (W.console) { W.console.warn("chat", e && e.name); } } }; }   // het spel loopt altijd door
  W.ChiefChat = { CFG: CFG, me: safe(me), table: safe(table), open: open, close: close, tick: tick,
                  state: function () { return { open: S.open, side: S.side, tab: S.tab, channels: S.channels, unread: total(), table: !!(S.table && S.table.pass), down: S.down }; } };
})(window);
