/* page-lang.js — taal en adres van een STATISCHE hubpagina met een NL-adres (2026-12-16; ChiefBingo, ChiefDice, ChiefPick en
   ChiefToday). Zelfde gedrag als lang.js van chiefpuzzle. build.py zet dit bestand (zonder commentaar) inline in de
   <head>, tussen de PAGELANG-markers en vóór de CSS: een omleiding naar het adres van de bewaarde taal gebeurt zo vóór de eerste
   render. Nooit in de HTML bewerken, enkel hier + build.py draaien.
   Op <html> (gevuld door build.py): data-langs="en nl" (= langs in mounts.json), data-lang-base="/bingo/", data-lang-sub=""
   (de pagina zelf) of "updates/". Adres van de eerste taal = de basis, van elke andere taal = basis + "<taal>/".
     - /nl/: altijd NL, schrijft chiefke.lang;
     - standaardadres met een geldige ?lang=: die wint en wordt bewaard (de dispatcher stuurt ?lang=nl zelf al met een 301 door);
     - standaardadres zonder ?lang=: chiefke.lang beslist → location.replace naar dat adres (query en hash blijven).
     Nooit navigator.language. Geen lus: enkel het standaardadres leidt door, en nooit naar zichzelf.
   Teksten: <script type="application/json" id="i18n">{"en": {…}, "nl": {…}}</script> in de pagina = de enige bron, ook voor build.py.
     data-i18n="sleutel" = textContent; data-i18n-aria|title|ph|hint|empty = aria-label|title|placeholder|data-hint|data-empty.
     PageLang.t(sleutel, {naam: waarde}) vult {naam} in. Op de updates-pagina's (geen JSON): data-aria-nl + [data-l] (updates.css).
   PageLang.set(l) wisselt ter plaatse, zonder herladen: chiefke.lang, <html lang>, document.title, vaste teksten, links met
   data-lang-href, EN|NL-knoppen en het adres (replaceState); daarna de functies van PageLang.on(fn) voor alles met een toestand.
   Paden in zo'n pagina zijn altijd absoluut vanaf de root: na replaceState wijst een relatief pad naar iets anders.
   [2026-12-16, ronde 3b] data-lang-to="/dice/" = link naar een andere hubpagina met dezelfde talen (/dice/ of /dice/nl/; pill
   Pick ↔ Dice). build.py vult hem ook in de HTML in. ⌂ blijft "/" (de hub stuurt met chiefke.lang=nl zelf door naar /nl/). */
(function (W) {
  "use strict";
  var D = W.document, H = D.documentElement, LS = "chiefke.lang";
  var LANGS = (H.getAttribute("data-langs") || "en").split(" ");
  var BASE = H.getAttribute("data-lang-base") || "/", SUB = H.getAttribute("data-lang-sub") || "";
  var ATTRS = { aria: "aria-label", title: "title", ph: "placeholder", hint: "data-hint", empty: "data-empty" };
  var current = H.getAttribute("lang"), leaving = false, texts = null, subs = [];

  function ok(l) { return LANGS.indexOf(l) >= 0; }
  function read() { try { return W.localStorage.getItem(LS); } catch (e) { return null; } }
  function save(l) { try { W.localStorage.setItem(LS, l); } catch (e) { /* privémodus */ } }
  function query() {
    try {
      var q = /[?&]lang=([^&#]*)/.exec(W.location.search), v = q ? decodeURIComponent(q[1]) : null;
      return ok(v) ? v : null;
    } catch (e) { return null; }
  }
  function bare() {
    var keep = W.location.search.replace(/^\?/, "").split("&").filter(function (p) { return p && !/^lang(=|$)/.test(p); });
    return keep.length ? "?" + keep.join("&") : "";
  }
  function page(sub, l) {
    l = l || current;
    return BASE + (l === LANGS[0] ? "" : l + "/") + (sub || "");
  }
  function table() {
    if (!texts) {
      var el = D.getElementById("i18n");
      texts = el ? JSON.parse(el.textContent) : {};
    }
    return texts[current] || {};
  }
  function t(key, vars) {
    var s = table()[key];
    if (s === undefined) { return key; }
    return s.replace(/\{([a-z]+)\}/g, function (m, k) { return vars && vars[k] !== undefined ? String(vars[k]) : m; });
  }
  function each(root, sel, fn) {
    var list = root.querySelectorAll(sel), i;
    for (i = 0; i < list.length; i++) { fn(list[i]); }
  }
  function fill(root) {
    each(root, "[data-i18n]", function (e) { e.textContent = t(e.getAttribute("data-i18n")); });
    Object.keys(ATTRS).forEach(function (k) {
      each(root, "[data-i18n-" + k + "]", function (e) { e.setAttribute(ATTRS[k], t(e.getAttribute("data-i18n-" + k))); });
    });
    each(root, "template", function (e) { fill(e.content); });
  }
  function paint() {
    fill(D);
    each(D, "[data-lang-href]", function (e) { e.setAttribute("href", page(e.getAttribute("data-lang-href"))); });
    each(D, "[data-lang-to]", function (e) {
      e.setAttribute("href", e.getAttribute("data-lang-to") + (current === LANGS[0] ? "" : current + "/"));
    });
    each(D, "[data-aria-nl]", function (e) {
      if (!e.hasAttribute("data-aria-en")) { e.setAttribute("data-aria-en", e.getAttribute("aria-label")); }
      e.setAttribute("aria-label", e.getAttribute(current === "nl" ? "data-aria-nl" : "data-aria-en"));
    });
    each(D, ".chief-lang [data-lang]", function (b) {
      var on = b.getAttribute("data-lang") === current;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (on && b.getAttribute("data-title")) { D.title = b.getAttribute("data-title"); }
    });
  }
  function set(l) {
    if (!ok(l) || l === current) { return; }
    current = l;
    save(l);
    H.setAttribute("lang", l);
    paint();
    try {
      W.history.replaceState(W.history.state, "", page(SUB) + bare() + W.location.hash);
    } catch (e) { /* het adres blijft, de tekst wisselt */ }
    subs.forEach(function (fn) { fn(l); });
  }

  if (current !== LANGS[0]) {
    save(current);
  } else {
    var want = query(), stored = read();
    if (want) { save(want); }
    want = want || (ok(stored) ? stored : current);
    if (want !== current) {
      leaving = true;
      H.hidden = true;
      W.location.replace(page(SUB, want) + bare() + W.location.hash);
    }
  }
  D.addEventListener("click", function (ev) {
    var b = ev.target && ev.target.closest ? ev.target.closest(".chief-lang [data-lang]") : null;
    if (b) { set(b.getAttribute("data-lang")); }
  });
  W.PageLang = { lang: function () { return current; }, set: set, setLang: set, t: t, page: page, fill: fill,
    on: function (fn) { subs.push(fn); }, leaving: function () { return leaving; } };
})(window);
