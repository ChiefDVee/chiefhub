/* score.js — ChiefScore (2026-12-30): scorebladen voor wie met echte kaarten of stenen speelt. Eén bron voor de startpagina en elke bladpagina;
   build.py zet dit bestand (zonder commentaar) inline. Alles gebeurt op het toestel: geen request, geen naam of punt in een adres of titel.
   Gegevens van het blad: <script type="application/json" id="sheet"> (uit score/sheets.json), teksten: #i18n (src/score/i18n.json).
   Een nieuw blad = data + teksten; hier staat geen enkele spelnaam. Drie soorten: fixed (vaste spellen), rounds (rondes), boxes (vakken). */

/* ---------------------------------------------------------------- rekenkern, zonder DOM */
window.ChiefScoreCalc = (function () {
  "use strict";
  var MAXR = 100, MINR = 6, LIMIT = 9999;
  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function sum(a) { return (a || []).reduce(function (t, v) { return t + (v || 0); }, 0); }
  function range(n) { var a = [], i; for (i = 0; i < n; i++) { a.push(i); } return a; }
  function variant(sh, st) { return sh.variants ? sh.variants[st.variant] : null; }
  function bucket(sh, st) { return sh.variants ? st.variant : "-"; }
  function data(sh, st) { return st.data[bucket(sh, st)] || {}; }
  function rules(sh, st) {
    var R = sh.rules, out = {}, k, over = st.preset === "own" ? st.own : R.presets[st.preset] || {};
    for (k in R.values) { out[k] = over[k] === undefined ? R.values[k] : over[k]; }
    return out;
  }
  /* wat het hele blad samen oplevert (0 = in evenwicht) */
  function balance(sh, values) {
    return sh.rows.reduce(function (t, row) { return t + rowSum(row, values); }, 0);
  }
  function rowSum(row, values) { return row.parts.reduce(function (t, q) { return t + q.n * values[q.rule]; }, 0); }
  /* de kolom van één speler bij vakken: boven, bonus, extra, totaal (bonus vóór de vermenigvuldiging, zoals ChiefYatzy) */
  function column(v, D, p, c) {
    var up = 0, low = 0, xt = 0;
    v.rows.forEach(function (row) {
      var x = box(D, row.id, p, c);
      if (x !== null) { if (row.upper) { up += x; } else { low += x; } }
    });
    if (extraOpen(v, D, p, c)) { xt = (box(D, "extra", p, c) || 0) * v.extra[1]; }
    var b = up >= v.bonus[0] ? v.bonus[1] : 0;
    return { upper: up, bonus: b, extra: xt, total: up + b + low + xt, weighted: (up + b + low + xt) * v.columns[c] };
  }
  function box(D, id, p, c) { var x = D[id] && D[id][p] ? D[id][p][c] : null; return isNum(x) ? x : null; }
  function extraOpen(v, D, p, c) { return !!v.extra && (box(D, v.extra[0], p, c) || 0) > 0; }
  function calc(sh, st) {
    var P = range(st.np), D = data(sh, st), rows = [], tot = P.map(function () { return 0; }), v = variant(sh, st), all = 0, max = 0, val;
    if (sh.kind === "fixed") {
      val = rules(sh, st);
      rows = sh.rows.map(function (row, r) {
        var x = D[r], filled = !!x && x.some(function (q) { return sum(q) > 0; });
        return { key: String(r), filled: filled, vals: P.map(function (p) {
          return filled ? row.parts.reduce(function (t, q, i) { return t + val[q.rule] * ((x[i] || [])[p] || 0); }, 0) : null;
        }), ok: !filled || row.parts.every(function (q, i) { return sum(x[i]) === q.n; }) };
      });
      max = rows.length;
    } else if (sh.kind === "rounds") {
      var last = 0, keys;
      Object.keys(D).forEach(function (k) { if (k !== "end" && any(D[k])) { last = Math.max(last, +k + 1); } });
      keys = range(Math.min(MAXR, Math.max(last + 1, MINR))).map(String);
      if (sh.end) { keys.push("end"); }
      rows = keys.map(function (k) {
        var x = D[k] || [], filled = any(x);
        return { key: k, filled: filled, vals: P.map(function (p) { return isNum(x[p]) ? x[p] : null; }), ok: !filled || !sh.sum || sumOk(sh, st, x) };
      });
    } else {
      rows = v.rows.map(function (row) {
        var filled = P.some(function (p) { return v.columns.some(function (_m, c) { return box(D, row.id, p, c) !== null; }); });
        return { key: row.id, filled: filled, ok: true, vals: [] };
      });
      P.forEach(function (p) { v.columns.forEach(function (_m, c) {
        tot[p] += column(v, D, p, c).weighted;
        v.rows.forEach(function (row) { max++; if (box(D, row.id, p, c) !== null) { all++; } });
      }); });
    }
    if (sh.kind !== "boxes") {
      rows.forEach(function (row) { if (row.filled) { all++; } row.vals.forEach(function (x, p) { tot[p] += x || 0; }); });
    }
    var low = isLow(sh, st), best = all ? Math[low ? "min" : "max"].apply(null, tot) : null, bad = rows.filter(function (r) { return !r.ok; })[0] || null;
    var over = sh.goals ? Math.max.apply(null, tot) >= st.goal : !!max && all === max;
    return { rows: rows, totals: tot, filled: all, max: max, bad: bad, low: low, over: !!all && over && !bad,
      lead: all ? P.filter(function (p) { return tot[p] === best; }) : [] };
  }
  function any(x) { return !!x && x.some(isNum); }
  /* samen sh.sum, of iemand pakte alles: 0 voor die speler en sh.sum voor elke andere */
  function sumOk(sh, st, x) {
    var v = range(st.np).map(function (p) { return isNum(x[p]) ? x[p] : null; });
    if (v.indexOf(null) >= 0) { return false; }
    if (sum(v) === sh.sum) { return true; }
    return !!sh.all && v.filter(function (n) { return n === 0; }).length === 1 && v.filter(function (n) { return n === sh.sum; }).length === st.np - 1;
  }
  function isLow(sh, st) { return sh.win === "choose" ? !!st.low : sh.win === "low"; }
  function hasPoints(sh, st) {
    return Object.keys(st.data).some(function (b) { return Object.keys(st.data[b]).some(function (k) { return rowUsed(sh, st.data[b][k]); }); });
  }
  function rowUsed(sh, x) {
    return sh.kind === "fixed" ? x.some(function (q) { return sum(q) > 0; }) : sh.kind === "rounds" ? any(x) : x.some(any);
  }
  function playerUsed(sh, st, p) {
    return Object.keys(st.data).some(function (b) { return Object.keys(st.data[b]).some(function (k) {
      var x = st.data[b][k]; return sh.kind === "rounds" ? isNum(x[p]) : sh.kind === "boxes" ? any(x[p]) : false;
    }); });
  }
  /* mag deze waarde in dit vak? */
  function boxOk(row, dice, v) {
    if (v === 0) { return true; }
    if (row.fixed) { return v === row.fixed; }
    if (row.upper) { return v % row.face === 0 && v > 0 && v <= dice * row.face; }
    return v >= row.sum[0] && v <= row.sum[1] && (v - row.sum[0]) % row.sum[2] === 0;
  }
  function fresh(sh, names) {
    var st = { names: range(sh.players[1]).map(function (i) { return name((names || [])[i]); }), np: sh.players[2], data: {}, date: "" };
    if (sh.rules) { st.preset = Object.keys(sh.rules.presets)[0]; st.own = Object.assign({}, sh.rules.values); }
    if (sh.goals) { st.goal = sh.goals[0]; }
    if (sh.variants) { st.variant = Object.keys(sh.variants)[0]; }
    if (sh.win === "choose") { st.low = false; }
    if (sh.title) { st.title = ""; }
    return st;
  }
  function name(v) { return typeof v === "string" ? v.replace(/[\u0000-\u001f]/g, " ").slice(0, 14) : ""; }
  function int(v, a, b) { return isNum(v) && Math.floor(v) === v && v >= a && v <= b; }
  /* bewaarde waarde → altijd een geldig blad: wat niet klopt, valt weg */
  function clean(sh, raw, names) {
    var st = fresh(sh, names), k;
    if (!raw || typeof raw !== "object") { return st; }
    if (Array.isArray(raw.names)) { st.names = st.names.map(function (_n, i) { return name(raw.names[i]); }); }
    if (int(raw.np, sh.players[0], sh.players[1])) { st.np = raw.np; }
    if (typeof raw.date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(raw.date)) { st.date = raw.date; }
    if (sh.rules) {
      if (raw.preset === "own" || (typeof raw.preset === "string" && Object.prototype.hasOwnProperty.call(sh.rules.presets, raw.preset))) { st.preset = raw.preset; }
      for (k in st.own) { if (raw.own && int(raw.own[k], lim(sh, k)[0], lim(sh, k)[1])) { st.own[k] = raw.own[k]; } }
    }
    if (sh.goals && sh.goals.indexOf(raw.goal) >= 0) { st.goal = raw.goal; }
    if (sh.variants && typeof raw.variant === "string" && Object.prototype.hasOwnProperty.call(sh.variants, raw.variant)) { st.variant = raw.variant; }
    if (sh.win === "choose") { st.low = raw.low === true; }
    if (sh.title && typeof raw.title === "string") { st.title = raw.title.slice(0, 24); }
    (sh.variants ? Object.keys(sh.variants) : ["-"]).forEach(function (b) {
      var src = raw.data && typeof raw.data === "object" ? raw.data[b] : null, out = {};
      if (!src || typeof src !== "object") { return; }
      Object.keys(src).forEach(function (key) { var x = cleanRow(sh, sh.variants ? sh.variants[b] : null, st, key, src[key]); if (x) { out[key] = x; } });
      if (Object.keys(out).length) { st.data[b] = out; }
    });
    return st;
  }
  function lim(sh, k) { return sh.rules.values[k] < 0 ? sh.rules.minus : sh.rules.plus; }
  function cleanRow(sh, v, st, key, x) {
    if (!Array.isArray(x)) { return null; }
    var P = range(sh.players[1]), out;
    if (sh.kind === "fixed") {
      var row = /^\d+$/.test(key) ? sh.rows[+key] : null;
      if (!row) { return null; }
      out = row.parts.map(function (q, i) { return P.map(function (p) { return Array.isArray(x[i]) && int(x[i][p], 0, q.n) ? x[i][p] : 0; }); });
      return out.every(function (q, i) { return sum(q) <= row.parts[i].n; }) ? out : null;
    }
    if (sh.kind === "rounds") {
      if (!(key === "end" && sh.end) && !(/^\d{1,2}$/.test(key) && +key < MAXR)) { return null; }
      out = P.map(function (p) { return int(x[p], -LIMIT, LIMIT) ? x[p] : null; });
      return any(out) ? out : null;
    }
    var def = v.rows.filter(function (r) { return r.id === key; })[0];
    if (!def && key !== "extra") { return null; }
    return P.map(function (p) { return v.columns.map(function (_m, c) {
      var n = Array.isArray(x[p]) ? x[p][c] : null;
      return int(n, 0, LIMIT) && (def ? boxOk(def, v.dice, n) : n < v.rows.length) ? n : null;
    }); });
  }
  return { calc: calc, clean: clean, fresh: fresh, rules: rules, balance: balance, rowSum: rowSum, column: column, box: box, extraOpen: extraOpen, boxOk: boxOk,
    variant: variant, bucket: bucket, data: data, hasPoints: hasPoints, playerUsed: playerUsed, isLow: isLow, sum: sum, range: range, isNum: isNum, lim: lim, MAXR: MAXR, LIMIT: LIMIT };
})();

/* ---------------------------------------------------------------- opslag: twee sleutels, alles in try/catch */
window.ChiefScoreStore = (function () {
  "use strict";
  var K = "chiefscore.sheets", N = "chiefscore.names";
  function get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  function sheets() { var o = get(K); return o && typeof o === "object" && !Array.isArray(o) ? o : {}; }
  return { sheets: sheets, names: function () { var a = get(N); return Array.isArray(a) ? a : []; },
    save: function (id, st) { var o = sheets(); o[id] = st; return put(K, o); },
    saveNames: function (a) { return put(N, a); } };
})();

(function () {
  "use strict";
  if (window.PageLang.leaving()) { return; }                       // op weg naar het adres van de bewaarde taal: hier niets starten
  var C = window.ChiefScoreCalc, STORE = window.ChiefScoreStore, T = window.PageLang.t, D = document;
  function $(id) { return D.getElementById(id); }
  function has(k) { return T(k) !== k; }
  function pick(a, b) { return has(a) ? T(a) : T(b); }
  function fmt(v) { return v === null || v === undefined ? "" : v < 0 ? "\u2212" + Math.abs(v) : String(v); }
  function plus(v) { return v > 0 ? "+" + v : fmt(v); }
  /* element: tekst altijd via textContent */
  function el(tag, attrs, kids) {
    var e = D.createElement(tag), k;
    for (k in attrs || {}) {
      if (k === "text") { e.textContent = attrs[k]; } else if (k === "on") { e.addEventListener("click", attrs[k]); }
      else if (attrs[k] === true) { e.setAttribute(k, ""); } else if (attrs[k] !== false && attrs[k] !== null && attrs[k] !== undefined) { e.setAttribute(k, attrs[k]); }
    }
    (kids || []).forEach(function (c) { if (c) { e.appendChild(c); } });
    return e;
  }
  function show(id, on) { $(id).hidden = !on; }

  /* ---------------------------------------------------------------- kop: ?-sheet, ⌂ (zoals ChiefPick) */
  var help = $("help"), helpBtn = $("btn-help"), homeBtn = $("btn-home"), unsaved = false, homeArm = 0;
  function placeHelp() { D.body.style.setProperty("--chief-gamebar-h", Math.max(0, Math.ceil($("hdr").getBoundingClientRect().bottom)) + "px"); }
  function openHelp() { placeHelp(); help.hidden = false; helpBtn.setAttribute("aria-expanded", "true"); try { $("btn-help-close").focus({ preventScroll: true }); } catch (e) { /* oud */ } }
  function closeHelp() { if (help.hidden) { return; } help.hidden = true; helpBtn.setAttribute("aria-expanded", "false"); try { helpBtn.focus({ preventScroll: true }); } catch (e) { /* oud */ } }
  helpBtn.onclick = function () { if (help.hidden) { openHelp(); } else { closeHelp(); } };
  $("btn-help-close").onclick = closeHelp;
  help.addEventListener("click", function (e) { if (e.target === help) { closeHelp(); } });
  window.addEventListener("resize", function () { if (!help.hidden) { placeHelp(); } });
  function homeCalm() { clearTimeout(homeArm); homeArm = 0; homeBtn.textContent = "\u2302"; homeBtn.classList.remove("chief-btn--confirming"); $("hdr").classList.remove("chief-gamebar--confirming"); }
  homeBtn.addEventListener("click", function (e) {
    if (!help.hidden) { e.preventDefault(); closeHelp(); return; }
    if (unsaved && !homeArm) {                                      // niet bewaard: eerst nog eens tikken
      e.preventDefault(); homeBtn.textContent = T("leave_arm"); homeBtn.classList.add("chief-btn--confirming"); $("hdr").classList.add("chief-gamebar--confirming");
      homeArm = setTimeout(homeCalm, 4000);
    }
  });

  /* ---------------------------------------------------------------- startpagina: welke bladen lopen */
  var src = $("sheet");
  function paintStart() {
    var saved = STORE.sheets();
    D.querySelectorAll("[data-sheet]").forEach(function (a) {
      var id = a.getAttribute("data-sheet"), n = count(saved[id], a.getAttribute("data-kind")), sub = a.querySelector(".tl-s");
      a.classList.toggle("is-busy", n > 0);
      sub.textContent = n ? T("busy", { n: n }) : T(id + "_tile");
    });
  }
  /* ingevulde rijen: enkel lezen, een kapotte waarde telt als 0. Een vast spel met enkel nullen is nog leeg, een 0 in een ronde of vak telt wel. */
  function flat(x) { return Array.isArray(x) ? x.reduce(function (a, y) { return a.concat(flat(y)); }, []) : [x]; }
  function count(raw, kind) {
    try {
      return Math.max.apply(null, [0].concat(Object.keys(raw.data).map(function (b) {
        return Object.keys(raw.data[b]).filter(function (k) { return flat(raw.data[b][k]).some(function (v) { return C.isNum(v) && (v !== 0 || kind !== "fixed"); }); }).length;
      })));
    } catch (e) { return 0; }
  }
  if (!src) {
    window.PageLang.on(function () { homeCalm(); paintStart(); });
    window.addEventListener("pageshow", paintStart);
    D.addEventListener("keydown", function (e) { if (e.key === "Escape") { closeHelp(); } });
    paintStart();
    return;
  }

  /* ---------------------------------------------------------------- bladpagina */
  var SH = JSON.parse(src.textContent), id = SH.id, st = C.clean(SH, STORE.sheets()[id], STORE.names());
  var view = "names", edit = null, who = 0, mode = null, wake = null;
  function save() { var ok = STORE.save(id, st); unsaved = !ok && C.hasPoints(SH, st); show("save-err", !ok); }
  function nm(p) { return st.names[p].trim() || T("player", { n: p + 1 }); }
  function join(a) { return a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " " + T("and") + " " + a[a.length - 1]; }
  function V() { return C.variant(SH, st); }
  function rowData(key, blank) {
    var b = C.bucket(SH, st);
    st.data[b] = st.data[b] || {};
    if (!st.data[b][key]) { st.data[b][key] = blank(); }
    return st.data[b][key];
  }
  function touch() {
    var d = new Date();
    if (!st.date) { st.date = [d.getFullYear(), ("0" + (d.getMonth() + 1)).slice(-2), ("0" + d.getDate()).slice(-2)].join("-"); }
    save();
  }
  /* een knop die nog eens getikt moet worden */
  function arm(btn, key, armKey, fn) {
    var t = 0;
    function calm() { clearTimeout(t); t = 0; btn.textContent = T(key); btn.classList.remove("is-armed"); }
    btn.addEventListener("click", function () {
      if (!t) { btn.textContent = T(armKey); btn.classList.add("is-armed"); t = setTimeout(calm, 4000); return; }
      calm(); fn();
    });
    return calm;
  }
  function chip(label, on, fn, extra) { return el("button", Object.assign({ type: "button", "class": "chip", "aria-pressed": on ? "true" : "false", text: label, on: fn }, extra || {})); }
  function setChips(box, title, list) {
    box.appendChild(el("p", { "class": "opt-t", text: title }));
    box.appendChild(el("div", { "class": "chips" }, list));
  }
  /* de rij opnieuw tekenen en de focus op dezelfde knop houden */
  function keepFocus(fn) {
    var a = D.activeElement, k = a && a.getAttribute ? a.getAttribute("data-k") : null, n;
    fn();
    if (k) { n = D.querySelector('[data-k="' + k + '"]'); if (n && !n.disabled) { try { n.focus({ preventScroll: true }); } catch (e) { /* oud */ } } }
  }
  function stepper(k, n, a, b, text, less, more, fn) {
    return [el("button", { type: "button", "class": "rnd", "data-k": k + "-", "aria-label": less, disabled: n <= a, text: "\u2212", on: function () { fn(n - 1); } }),
      el("b", { "class": "num", text: text }),
      el("button", { type: "button", "class": "rnd", "data-k": k + "+", "aria-label": more, disabled: n >= b, text: "+", on: function () { fn(n + 1); } })];
  }

  /* -------------------------------------------------------- namen en keuzes */
  var npArm = 0;
  function setNp(n) {
    if (n < SH.players[0] || n > SH.players[1]) { return; }
    if (n < st.np && C.playerUsed(SH, st, n)) {
      if (!npArm) { $("np-msg").textContent = T("np_arm", { name: nm(n) }); show("np-msg", true); npArm = setTimeout(npCalm, 4000); return; }
      Object.keys(st.data).forEach(function (b) { Object.keys(st.data[b]).forEach(function (k) {
        var x = st.data[b][k]; x[n] = SH.kind === "boxes" ? SH.variants[b].columns.map(function () { return null; }) : null;
      }); });
    }
    npCalm(); st.np = n; save(); keepFocus(paintNames);
  }
  function npCalm() { clearTimeout(npArm); npArm = 0; show("np-msg", false); }
  function paintNames() {
    var box = $("names"), opts = $("opts"), used = C.hasPoints(SH, st), a = SH.players;
    $("np").replaceChildren();
    show("np-row", a[0] !== a[1]);
    if (a[0] !== a[1]) { stepper("np", st.np, a[0], a[1], String(st.np), T("less_players"), T("more_players"), setNp).forEach(function (e) { $("np").appendChild(e); }); }
    box.replaceChildren();
    C.range(st.np).forEach(function (p) {
      var inp = el("input", { id: "nm" + p, "data-k": "nm" + p, type: "text", maxlength: 14, autocomplete: "off", autocapitalize: "words", spellcheck: "false", enterkeyhint: "next", placeholder: T("player", { n: p + 1 }) });
      inp.value = st.names[p];
      inp.addEventListener("input", function () {
        st.names[p] = inp.value.slice(0, 14);
        var all = STORE.names().slice(0, 6); while (all.length < p) { all.push(""); }
        all[p] = st.names[p]; STORE.saveNames(all.map(function (x) { return typeof x === "string" ? x : ""; })); save();
      });
      inp.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); ($("nm" + (p + 1)) || $("go-fill")).focus(); } });
      box.appendChild(el("div", { "class": "nm" }, [el("label", { "for": "nm" + p, text: T("player", { n: p + 1 }) }), inp]));
    });
    opts.replaceChildren();
    function opt(key, val, label) { return chip(label, st[key] === val, function () { st[key] = val; edit = null; save(); keepFocus(paintNames); }, { "data-k": key + val }); }
    if (SH.variants) { setChips(opts, T("o_variant"), Object.keys(SH.variants).map(function (v) { return opt("variant", v, T("o_" + v)); })); }
    if (SH.goals) { setChips(opts, T("o_goal"), SH.goals.slice().sort(function (x, y) { return x - y; }).map(function (g) { return opt("goal", g, String(g)); })); }
    if (SH.win === "choose") { setChips(opts, T("o_win"), [opt("low", false, T("o_high")), opt("low", true, T("o_low"))]); }
    if (SH.title) {
      var ti = el("input", { id: "game-name", "data-k": "game", type: "text", maxlength: 24, autocomplete: "off", enterkeyhint: "done" });
      ti.value = st.title; ti.addEventListener("input", function () { st.title = ti.value.slice(0, 24); save(); });
      opts.insertBefore(el("div", { "class": "nm nm--wide" }, [el("label", { "for": "game-name", text: T("game_name") }), ti]), opts.firstChild);
    }
    if (SH.rules) {
      setChips(opts, T("o_points"), Object.keys(SH.rules.presets).concat("own").map(function (p) { return opt("preset", p, T("o_" + p)); }));
      if (st.preset === "own") { opts.appendChild(ownPanel()); }
    }
    $("go-fill").textContent = T(used ? "to_resume" : "to_fill");
    show("new-row", used);
    paintStatic();
  }
  function ownPanel() {
    var box = el("div", { "class": "own" }), bal = C.balance(SH, st.own);
    Object.keys(SH.rules.values).forEach(function (k) {
      var l = C.lim(SH, k), label = T("v_" + k);
      box.appendChild(el("div", { "class": "step" }, [el("span", { "class": "who", text: label })].concat(
        stepper("own" + k, st.own[k], l[0], l[1], plus(st.own[k]), T("less", { name: label }), T("more", { name: label }), function (n) { st.own[k] = n; save(); keepFocus(paintNames); }))));
    });
    box.appendChild(el("p", { "class": bal ? "note is-warn" : "note is-ok", id: "own-sum", role: "status", text: bal ? T("own_off", { v: fmt(bal) }) : T("own_ok") }));
    return box;
  }
  /* het lege blad onder de knoppen: gemaakt door build.py, teksten met een waarde erin volgen de taal en de gekozen punten */
  function paintStatic() {
    var val = SH.rules ? C.rules(SH, st) : null;
    D.querySelectorAll("[data-t]").forEach(function (e) {
      var v = JSON.parse(e.getAttribute("data-v") || "{}"), r = e.getAttribute("data-row");
      if (r !== null && val) { v = ruleVars(SH.rows[+r], val); }
      e.textContent = T(e.getAttribute("data-t"), v);
    });
  }
  function ruleVars(row, val) { return { v: plus(val[row.parts[0].rule]), w: row.parts[1] ? plus(val[row.parts[1].rule]) : "" }; }

  /* -------------------------------------------------------- rijnamen */
  function nth(r) { var i = SH.rows[r].id, all = SH.rows.filter(function (x) { return x.id === i; }).length; return all < 2 ? "" : " " + SH.rows.slice(0, r + 1).filter(function (x) { return x.id === i; }).length; }
  function rowName(key) {
    if (SH.kind === "fixed") { return pick("rs_" + SH.rows[+key].id, "r_" + SH.rows[+key].id) + nth(+key); }
    if (SH.kind === "rounds") { return key === "end" ? T("end") : T(SH.row || "round", { n: +key + 1 }); }
    return key === "extra" ? T("extra") : T("r_" + key);
  }
  function rowSub(key) {
    if (SH.kind === "fixed") { var row = SH.rows[+key]; return T(has("ss_" + row.id) ? "ss_" + row.id : "s_" + row.id, ruleVars(row, C.rules(SH, st))); }
    if (SH.kind === "rounds") { return key === "end" ? T("end_sub") : ""; }
    var def = V().rows.filter(function (x) { return x.id === key; })[0];
    return key === "extra" ? T("extra_sub", { v: V().extra[1] }) : def.fixed ? String(def.fixed) : def.sum ? T("sum_short") : "";
  }

  /* -------------------------------------------------------- invullen */
  function status(R) {
    var s = $("st"), one = R.lead.length === 1, names = join(R.lead.map(nm));
    s.classList.toggle("is-bad", !!R.bad);
    if (R.bad) { s.textContent = SH.kind === "fixed" ? T("st_bad_game", { n: +R.bad.key + 1 }) : T("st_bad_round", { n: +R.bad.key + 1 }); return; }
    if (!R.filled) { s.textContent = T("st_tap"); return; }
    s.textContent = R.over ? T(one ? "wins" : "win", { name: names }) :
      (SH.kind === "rounds" ? T("st_rounds", { n: R.filled }) : T(SH.kind === "fixed" ? "st_games" : "st_boxes", { n: R.filled, m: R.max })) + ", " + T(one ? "leads" : "lead", { name: names });
  }
  function cell(label, text, on, cls, fn, k) {
    return el("td", {}, [el("button", { type: "button", "class": "cell" + (on ? " is-on" : "") + (cls || ""), "data-k": k, "aria-label": label + ", " + (text || T("empty")), text: text, on: fn })]);
  }
  function th(name, sub, cls) { return el("th", { scope: "row", "class": cls || "" }, [el("span", { "class": "rn", text: name }), sub ? el("span", { "class": "rs", text: sub }) : null]); }
  function paintFill() {
    var R = C.calc(SH, st), v = V(), multi = !!v && v.columns.length > 1, P = C.range(st.np), DT = C.data(SH, st), head = el("tr"), body = [], lead = R.lead;
    if (who >= st.np) { who = 0; }
    $("fill-h").textContent = st.title && st.title.trim() ? st.title.trim() : T(id + "_name");
    status(R);
    $("tabs").replaceChildren(); show("tabs", multi);
    head.appendChild(el("th", { scope: "col", "class": "c0", text: multi ? "" : T("standing") }));
    function top(name, val, on) { head.appendChild(el("th", { scope: "col", "class": on ? "is-lead" : "" }, [el("span", { "class": "hn", text: name }), el("b", { "class": "ht", text: val })])); }
    if (multi) {
      P.forEach(function (p) { $("tabs").appendChild(el("button", { type: "button", "class": "tab" + (lead.indexOf(p) >= 0 ? " is-lead" : ""), "data-k": "tab" + p, "aria-pressed": p === who ? "true" : "false", on: function () { who = p; edit = null; keepFocus(paintAll); } },
        [el("span", { text: nm(p) }), el("b", { text: fmt(R.totals[p]) })])); });
      v.columns.forEach(function (m, c) { top("\u00d7" + m, fmt(C.column(v, DT, who, c).weighted), false); });
    } else { P.forEach(function (p) { top(nm(p), fmt(R.totals[p]), lead.indexOf(p) >= 0); }); }
    /* kolommen van de tabel: [speler, kolom] */
    var cols = multi ? v.columns.map(function (_m, c) { return [who, c]; }) : P.map(function (p) { return [p, 0]; });
    function lab(q) { return multi ? nm(q[0]) + ", " + T("column", { n: v.columns[q[1]] }) : nm(q[0]); }
    function open(key, q) { return function () { edit = { key: key, p: q[0], c: q[1] }; keepFocus(paintAll); focusIn(); }; }
    R.rows.forEach(function (row) {
      var on = !!edit && edit.key === row.key, name = rowName(row.key), tr = el("tr", { "class": (on ? "is-edit" : "") + (row.ok ? "" : " is-bad") + (SH.kind === "boxes" && row.key === (v.rows[0] || {}).id ? " first" : "") });
      tr.appendChild(th(name, rowSub(row.key)));
      cols.forEach(function (q, i) {
        var x = SH.kind === "boxes" ? C.box(DT, row.key, q[0], q[1]) : row.vals[q[0]];
        tr.appendChild(cell(name + ", " + lab(q), fmt(x), on && SH.kind !== "fixed" && edit.p === q[0] && edit.c === q[1], "", open(row.key, q), row.key + "." + i));
      });
      body.push(tr);
      if (SH.kind === "boxes" && row.key === lastUpper(v)) { body.push(bonusRow(v, DT, cols)); }
    });
    if (v && v.extra && cols.some(function (q) { return C.extraOpen(v, DT, q[0], q[1]); })) {
      var xr = el("tr", { "class": edit && edit.key === "extra" ? "is-edit" : "" }, [th(rowName("extra"), rowSub("extra"))]);
      cols.forEach(function (q, i) {
        if (!C.extraOpen(v, DT, q[0], q[1])) { xr.appendChild(el("td", {})); return; }
        xr.appendChild(cell(T("extra") + ", " + lab(q), fmt(C.column(v, DT, q[0], q[1]).extra || null), !!edit && edit.key === "extra" && edit.p === q[0] && edit.c === q[1], "", open("extra", q), "extra." + i));
      });
      body.push(xr);
    }
    $("thead").replaceChildren(head); $("tbody").replaceChildren.apply($("tbody"), body);
    $("tbl").className = "tbl n" + cols.length + (cols.length > 4 && R.totals.some(function (t) { return fmt(t).length > 4; }) ? " is-long" : "");
  }
  function lastUpper(v) { var u = v.rows.filter(function (r) { return r.upper; }); return u.length ? u[u.length - 1].id : ""; }
  function bonusRow(v, DT, cols) {
    return el("tr", { "class": "bonus" }, [th(T("bonus"), T("bonus_from", { n: v.bonus[0] }))].concat(cols.map(function (q) {
      var c = C.column(v, DT, q[0], q[1]); return el("td", { text: c.bonus ? "+" + c.bonus : c.upper + "/" + v.bonus[0] });
    })));
  }
  function focusIn() {
    var i = edit ? $("in" + edit.p) : null, tr = D.querySelector("#tbody .is-edit");
    if (i && !SH.quick && !SH.all) { try { i.focus({ preventScroll: true }); i.select(); } catch (e) { /* oud */ } }
    if (tr) { tr.scrollIntoView({ block: "nearest" }); }
  }
  function head(title, sub, cls) { $("ed-h").textContent = title; hint(sub, cls); }
  function hint(sub, cls) { $("ed-s").textContent = sub; $("ed-s").className = "ed-s" + (cls ? " " + cls : ""); }
  function change(fn) { fn(); touch(); keepFocus(paintAll); }
  function paintPanel() {
    var box = $("ed-b"); box.replaceChildren(); box.className = "ed-b";
    show("panel", !!edit); show("bar", !edit);
    if (!edit) { return; }
    if (SH.kind === "fixed") { fixedPanel(box); } else if (SH.kind === "rounds") { roundPanel(box); } else { boxPanel(box); }
  }
  function fixedPanel(box) {
    var row = SH.rows[+edit.key], val = C.rules(SH, st), P = C.range(st.np), cur = C.data(SH, st)[edit.key];
    function blank() { return row.parts.map(function () { return C.range(SH.players[1]).map(function () { return 0; }); }); }
    cur = cur || blank();
    head(rowName(edit.key), rowSub(edit.key));
    row.parts.forEach(function (q, i) {
      var n = C.sum(cur[i]);
      if (q.n === 1) {
        box.appendChild(el("p", { "class": "opt-t", text: T("w_" + q.rule) }));
        box.appendChild(el("div", { "class": "chips" }, P.map(function (p) {
          return chip(nm(p), cur[i][p] === 1, function () { change(function () { var x = rowData(edit.key, blank), was = x[i][p]; x[i] = x[i].map(function (_v, z) { return z === p && !was ? 1 : 0; }); }); }, { "data-k": "w" + i + p });
        })));
        return;
      }
      hint(T("dealt", { n: n, m: q.n, what: T("u_" + q.rule) }), n === q.n ? "is-ok" : "is-warn");
      P.forEach(function (p) {
        box.appendChild(el("div", { "class": "step" }, [el("span", { "class": "who", text: nm(p) })].concat(
          stepper("c" + p, cur[i][p], 0, cur[i][p] + q.n - n, String(cur[i][p]), T("less", { name: nm(p) }), T("more", { name: nm(p) }), function (k) { change(function () { rowData(edit.key, blank)[i][p] = k; }); }),
          [el("span", { "class": "pts", text: fmt(cur[i][p] * val[q.rule]) })])));
      });
    });
  }
  /* wat iemand intikt → geheel getal, null (leeg) of undefined (nog geen getal) */
  function parse(s, neg) {
    var t = String(s).replace(/[\u2212\u2013]/g, "-").replace(/\s/g, "");
    if (t === "") { return null; }
    if (!(neg ? /^-?\d{1,4}$/ : /^\d{1,4}$/).test(t)) { return undefined; }
    return +t || 0;
  }
  function numInput(k, v, neg, label, fn) {
    var i = el("input", { id: "in" + k, "data-k": "in" + k, "class": "in", type: "text", inputmode: "numeric", autocomplete: "off", maxlength: 5, "aria-label": label, enterkeyhint: "next" });
    i.value = v === null ? "" : fmt(v);
    i.addEventListener("input", function () { fn(parse(i.value, neg), i); });
    i.addEventListener("keydown", function (e) {
      if (e.key !== "Enter") { return; }
      e.preventDefault(); var all = Array.prototype.slice.call(D.querySelectorAll("#ed-b .in")), n = all[all.indexOf(i) + 1]; if (n) { n.focus(); n.select(); } else { closePanel(); }
    });
    return i;
  }
  function roundHint() {
    var x = (C.data(SH, st)[edit.key] || []).slice(0, st.np), n = C.sum(x);
    if (SH.sum) {
      var row = C.calc(SH, st).rows.filter(function (r) { return r.key === edit.key; })[0];
      hint(T("sum_of", { n: fmt(n), m: SH.sum }), row && row.filled && row.ok ? "is-ok" : "is-warn"); return;
    }
    hint(edit.key === "end" ? T("end_points") : has(id + "_hint") ? T(id + "_hint") : T((SH.row || "round") + "_points"));
  }
  function roundPanel(box) {
    var key = edit.key, x = C.data(SH, st)[key] || [], neg = !!SH.sign;
    function blank() { return C.range(SH.players[1]).map(function () { return null; }); }
    function set(p, v) { change(function () { rowData(key, blank)[p] = v; }); }
    head(rowName(key), ""); roundHint();
    if (SH.quick || SH.all) { box.classList.add("has-quick"); }
    C.range(st.np).forEach(function (p) {
      var v = C.isNum(x[p]) ? x[p] : null, name = nm(p), kids = [el("label", { "class": "who", "for": "in" + p, text: name })], tools = [];
      (SH.quick || []).forEach(function (q) { tools.push(chip(fmt(q), v === q, function () { set(p, v === q ? null : q); }, { "data-k": "q" + p + q, "aria-label": name + ", " + fmt(q) })); });
      if (SH.all) { tools.push(chip(T("all_taken"), v === 0 && C.sum(x) === SH.sum * (st.np - 1), function () { change(function () { var r = rowData(key, blank); C.range(st.np).forEach(function (z) { r[z] = z === p ? 0 : SH.sum; }); }); }, { "data-k": "all" + p, "aria-label": name + ", " + T("all_taken") })); }
      if (neg) {
        tools.push(chip("\u00b1", false, function () { set(p, v ? -v : v); }, { "data-k": "s" + p, "aria-label": T("sign", { name: name }) }));
      }
      tools.push(numInput(p, v, neg, name, function (n) {
        if (n === undefined) { return; }
        rowData(key, blank)[p] = n; v = n; touch(); paintFill(); roundHint();
      }));
      box.appendChild(el("div", { "class": "round" }, kids.concat([el("div", { "class": "tools" }, tools)])));
    });
  }
  function boxPanel(box) {
    var v = V(), key = edit.key, p = edit.p, c = edit.c, def = v.rows.filter(function (r) { return r.id === key; })[0], cur = C.box(C.data(SH, st), key, p, c);
    function blank() { return C.range(SH.players[1]).map(function () { return v.columns.map(function () { return null; }); }); }
    function put(n) { rowData(key, blank)[p][c] = n; }
    var title = nm(p) + ": " + rowName(key) + (v.columns.length > 1 ? " \u00d7" + v.columns[c] : "");
    if (key === "extra") {
      head(title, T("extra_how"));
      box.appendChild(el("div", { "class": "step" }, stepper("x", cur || 0, 0, v.rows.length - 1, String(cur || 0), T("less", { name: T("extra") }), T("more", { name: T("extra") }), function (n) { change(function () { put(n); }); }).concat([el("span", { "class": "pts", text: fmt((cur || 0) * v.extra[1]) })])));
      return;
    }
    if (def.sum) {
      head(title, T("pick_sum"));
      var bad = T(def.sum[2] > 1 ? "sum_bad_step" : "sum_bad", { a: def.sum[0], b: def.sum[1], c: def.sum[2] });
      box.appendChild(el("div", { "class": "tools tools--one" }, [chip("0", cur === 0, function () { change(function () { put(cur === 0 ? null : 0); }); }, { "data-k": "zero" }),
        numInput(p, cur, false, title, function (n, i) {
          var ok = n === null || (n !== undefined && C.boxOk(def, v.dice, n));
          put(ok ? n : null); touch(); paintFill(); i.classList.toggle("is-bad", !ok); hint(ok ? T("pick_sum") : bad, ok ? "" : "is-warn");
        })]));
      return;
    }
    head(title, T(def.upper ? "pick_face" : "pick_fixed"));
    box.appendChild(el("div", { "class": "chips" }, (def.upper ? C.range(v.dice + 1).map(function (n) { return n * def.face; }) : [0, def.fixed]).map(function (n) {
      return chip(String(n), cur === n, function () { change(function () { put(cur === n ? null : n); }); }, { "data-k": "b" + n });
    })));
  }
  function closePanel() { var k = edit, v = V(), b; edit = null; paintAll(); if (k) { b = D.querySelector('#tbody [data-k="' + k.key + "." + (v && v.columns.length > 1 ? k.c : k.p) + '"]'); if (b) { try { b.focus({ preventScroll: true }); } catch (e) { /* oud */ } } } }
  function paintAll() { paintFill(); paintPanel(); }

  /* -------------------------------------------------------- papier: dezelfde bladen voor het voorbeeld en de printer */
  var QRNS = "http://www.w3.org/2000/svg", BUDGET = 730;             // px voor de tabel: past met kop en voet op A4 én US Letter
  function qr() {
    var q = SH.qr[window.PageLang.lang()], s = D.createElementNS(QRNS, "svg"), p = D.createElementNS(QRNS, "path");
    s.setAttribute("viewBox", "-2 -2 " + (q.size + 4) + " " + (q.size + 4)); s.setAttribute("class", "pq"); s.setAttribute("role", "img"); s.setAttribute("aria-label", T("p_qr", { url: q.address }));
    p.setAttribute("d", q.d); s.appendChild(p); return s;
  }
  function pTh(text, cls, extra) { return el("th", Object.assign({ scope: "col", "class": cls || "", text: text }, extra || {})); }
  function pName(p, m) { var t = m === "empty" ? "" : m === "names" ? st.names[p].trim() : nm(p); return pTh(t, "pn" + (t.length > 8 ? " long" : "")); }
  function pRow(label, sub, cells, cls, suits) {
    var h = el("th", { scope: "row" }, [el("span", { "class": "pl", text: label }), suits ? el("span", { "class": "ps" }, [el("i", { "class": "suits", text: "\u2660\u2665\u2666\u2663" }), el("span", { text: " " + T("no_trump") })]) : sub ? el("span", { "class": "ps", text: sub }) : null]);
    return el("tr", { "class": cls || "" }, [h].concat(cells.map(function (c) { return el("td", { "class": c && c.cls ? c.cls : "", text: c && c.cls ? c.t : c || "" }); })));
  }
  function pTable(heads, rows, w0, rh) {
    var t = el("table", { "class": "pt" + (rh < 42 ? " tight" : "") }, [el("thead", {}, heads), el("tbody", {}, rows)]);
    t.style.setProperty("--w0", w0); t.style.setProperty("--rh", rh + "px"); return t;
  }
  function pPage(tables, sub) {
    var title = SH.title && st.title.trim() ? st.title.trim() : T(id + "_name"), q = SH.qr[window.PageLang.lang()], d = mode === "points" ? st.date.split("-") : [];
    return el("section", { "class": "pg" }, [
      el("header", { "class": "ph" }, [el("div", {}, [el("h2", { "class": title.length > 13 ? "long" : "", text: title }), el("p", { text: sub })]),
        el("div", { "class": "pr" }, [el("span", { "class": "pw", text: "Chief" }, [el("span", { text: "ke" })]), el("p", { "class": "pd" }, [el("span", { text: T("p_date") }), el("b", { text: d.length === 3 ? [d[2], d[1], d[0]].join("/") : "" })])])]),
      el("div", { "class": "pb" }, tables),
      el("footer", { "class": "pf" }, [qr(), el("div", { "class": "pa" }, [el("p", { "class": "pp", text: T(id + "_promo") }), el("p", { text: q.address }), el("p", { text: T("p_free") })]),
        el("div", { "class": "pe" }, [el("p", { text: T(id + "_note1") }), el("p", { text: T(id + "_note2") })])])]);
  }
  function paper(m) {
    var pts = m === "points", v = V(), max = SH.players[1], P = C.range(m === "empty" ? (v && v.per_page ? Math.min(max, v.per_page) : max) : st.np);
    var R = C.calc(SH, st), DT = C.data(SH, st), sub = { n: SH.goals ? st.goal : v ? v.dice : "", win: T(st.low ? "o_low" : "o_high") }, line = T(id + "_sub", sub), out = [];
    function val(row, p) { return pts ? fmt(row.vals[p]) : ""; }
    function run(upto) { return P.map(function (p) { return pts ? fmt(R.rows.slice(0, upto).reduce(function (t, r) { return t + (r.vals[p] || 0); }, 0)) : ""; }); }
    if (SH.kind === "fixed") {
      var rule = C.rules(SH, st), rows = [], n = SH.rows.length, dl = SH.dealer ? [""] : [], acc = 0, rh = Math.min(60, Math.floor((BUDGET - 134) / n));
      SH.rows.forEach(function (row, r) {
        var s = C.rowSum(row, rule); acc += s;
        rows.push(pRow((r + 1) + ". " + T("r_" + row.id), T("s_" + row.id, ruleVars(row, rule)), dl.concat(P.map(function (p) { return val(R.rows[r], p); }), [{ cls: "sum", t: plus(s) }]), "", !!row.suits));
        if (SH.subtotal === r + 1) { rows.push(pRow(T("p_sub"), "", dl.concat(run(r + 1), [{ cls: "sum", t: plus(acc) }]), "stand")); }
      });
      rows.push(pRow(T("p_final"), "", dl.concat(run(n), [{ cls: "sum", t: plus(acc) }]), "final"));
      return [pPage([pTable([el("tr", {}, [pTh(T("p_game"), "p0")].concat(SH.dealer ? [pTh(T("p_dealer"), "dl")] : [], P.map(function (p) { return pName(p, m); }), [pTh(T("p_together"), "sum")]))], rows, SH.dealer ? "37%" : "32%", rh)], line)];
    }
    if (SH.kind === "rounds") {
      var used = pts ? R.rows.reduce(function (t, r) { return r.key !== "end" && r.filled ? Math.max(t, +r.key + 1) : t; }, 0) : 0, pages = Math.max(1, Math.ceil(used / 15)), end = R.rows.filter(function (r) { return r.key === "end"; })[0], k, i, idx, list, last;
      for (k = 0; k < pages; k++) {
        list = []; last = k === pages - 1;
        if (k) { list.push(pRow(T("p_carried"), "", run(k * 15), "stand")); }
        for (i = 0; i < 15; i++) {
          idx = k * 15 + i;
          list.push(pRow(String(idx + 1), "", P.map(function (p) { var r = R.rows[idx]; return r && r.key !== "end" ? val(r, p) : ""; })));
          if (i === 4 || i === 9) { list.push(pRow(T("standing"), "", !pts || idx < used ? run(Math.min(idx + 1, R.rows.length - (SH.end ? 1 : 0))) : P.map(function () { return ""; }), "stand")); }
        }
        if (last && SH.end) { list.push(pRow(T("end"), T("end_sub"), P.map(function (p) { return val(end, p); }), "plain")); }
        list.push(last ? pRow(T("p_final"), "", run(R.rows.length), "final") : pRow(T("standing"), "", run((k + 1) * 15), "final"));
        out.push(pPage([pTable([el("tr", {}, [pTh(T(SH.row ? "p_" + SH.row : "p_round"), "p0")].concat(P.map(function (p) { return pName(p, m); })))], list, SH.end ? "20%" : "17%", Math.min(40, Math.floor((BUDGET - 94) / list.length)))], line));
      }
      return out;
    }
    var per = v.per_page || P.length, multi = v.columns.length > 1;
    for (var a = 0; a < P.length; a += per) { out.push(boxPage(P.slice(a, a + per))); }
    return out;
    function boxPage(Q) {
      var cols = [], w0 = multi ? "34%" : "32%", h = Math.min(36, Math.floor((BUDGET - 142 - (multi ? 44 : 0)) / (v.rows.length + 3))), seen = pts;
      Q.forEach(function (p) { v.columns.forEach(function (_m, c) { cols.push([p, c]); }); });
      function heads(t, first) {
        var top = el("tr", {}, [pTh(t, "p0", multi ? { rowspan: 2 } : {})].concat(Q.map(function (p) { var e = first ? pName(p, m) : pTh("", "pn"); if (multi) { e.setAttribute("colspan", v.columns.length); } return e; })));
        return multi ? [top, el("tr", { "class": "mul" }, cols.map(function (q) { return pTh("\u00d7" + v.columns[q[1]], ""); }))] : [top];
      }
      function each(fn) { return cols.map(function (q) { return seen ? fmt(fn(q)) : ""; }); }
      function row(def) { return pRow(T("r_" + def.id), def.fixed ? String(def.fixed) : def.sum ? T(def.of === "all" ? "sum_all" : "sum_used") : "", each(function (q) { return C.box(DT, def.id, q[0], q[1]); })); }
      function col(q) { return C.column(v, DT, q[0], q[1]); }
      var up = v.rows.filter(function (r) { return r.upper; }).map(row), low = v.rows.filter(function (r) { return !r.upper; }).map(row);
      up.push(pRow(T("bonus"), T("bonus_paper", { v: v.bonus[1], n: v.bonus[0] }), each(function (q) { return col(q).bonus || null; })), pRow(T("upper_total"), "", each(function (q) { return col(q).upper + col(q).bonus; }), "stand"));
      if (v.extra) { low.push(pRow(T("extra"), T("extra_sub", { v: v.extra[1] }), each(function (q) { return col(q).extra || null; }))); }
      low.push(pRow(T("p_final"), "", multi ? [] : each(function (q) { return col(q).weighted; }), "final"));
      if (multi) {                                                   // één eindstand per speler, over zijn drie kolommen
        Q.forEach(function (p) { low[low.length - 1].appendChild(el("td", { colspan: v.columns.length, text: seen ? fmt(R.totals[p]) : "" })); });
      }
      return pPage([pTable(heads(T("upper"), true), up, w0, h), pTable(heads(T("lower"), false), low, w0, h)], line);
    }
  }
  function autoMode() { return C.hasPoints(SH, st) ? "points" : st.names.slice(0, st.np).some(function (x) { return x.trim(); }) ? "names" : "empty"; }
  function paintPaper() {
    mode = mode || autoMode();
    var pages = paper(mode), box = $("paper");
    box.replaceChildren.apply(box, pages.map(function (p) { return el("div", { "class": "pv" }, [p]); }));
    zoom();
    $("print-h").textContent = T("print_h", { name: SH.title && st.title.trim() ? st.title.trim() : T(id + "_name") });
    $("modes").replaceChildren.apply($("modes"), ["empty", "names", "points"].map(function (m) { return chip(T("m_" + m), mode === m, function () { mode = m; keepFocus(paintPaper); }, { "data-k": "m" + m }); }));
    $("print-msg").textContent = pages.length === 1 ? T("fits") : T("fits_n", { n: pages.length });
  }
  function zoom() { var w = $("paper").clientWidth; if (w) { $("paper").style.setProperty("--z", w / 794); } }
  window.addEventListener("resize", zoom);
  var oldTitle = null;
  function printTitle() { if (oldTitle === null) { oldTitle = D.title; D.title = T(id + "_doc"); } }
  function printDone() { if (oldTitle !== null) { D.title = oldTitle; oldTitle = null; } }
  window.addEventListener("beforeprint", function () { if (view !== "print") { mode = null; } paintPaper(); printTitle(); });
  window.addEventListener("afterprint", printDone);
  function doPrint() {
    if (/FBAN|FBAV|FB_IAB|Messenger|Instagram/i.test(navigator.userAgent) || typeof window.print !== "function") { $("print-msg").textContent = T("inapp"); return; }
    printTitle(); window.print(); setTimeout(printDone, 3000);
  }

  /* -------------------------------------------------------- schermen; de terugknop van de browser gaat van het blad naar de namen */
  function awake() { try { if (view === "fill" && !wake && navigator.wakeLock) { navigator.wakeLock.request("screen").then(function (w) { wake = w; w.addEventListener("release", function () { wake = null; }); if (view !== "fill") { w.release(); } }, function () {}); } else if (view !== "fill" && wake) { wake.release(); } } catch (e) { /* niet overal */ } }
  D.addEventListener("visibilitychange", function () { if (D.visibilityState === "visible") { awake(); } });
  function screen(v) {
    view = v; edit = null; npCalm(); newCalm(); clearCalm();
    ["names", "fill", "print"].forEach(function (k) { show("v-" + k, k === v); D.body.classList.toggle("is-" + k, k === v); });
    paint(); awake(); window.scrollTo(0, 0);
  }
  function go(v) { try { history[view === "names" ? "pushState" : "replaceState"]({ v: v }, ""); } catch (e) { /* enkel het scherm wisselt */ } screen(v); }
  function toNames() { try { if (history.state && history.state.v) { history.back(); return; } } catch (e) { /* hieronder */ } screen("names"); }
  window.addEventListener("popstate", function (e) { if (e.state && e.state.v) { screen(e.state.v); } else if (view !== "names") { screen("names"); } });
  function paint() { if (view === "names") { paintNames(); } else if (view === "fill") { paintAll(); } else { paintPaper(); } }
  function wipe() { st.data = {}; st.date = ""; edit = null; save(); paint(); }
  $("go-fill").onclick = function () { save(); go("fill"); };
  $("go-print").onclick = $("bar-print").onclick = function () { mode = null; go("print"); };
  $("fill-names").onclick = $("print-names").onclick = toNames;
  $("ed-done").onclick = closePanel;
  $("print-go").onclick = doPrint;
  var newCalm = arm($("go-new"), "new_sheet", "new_arm", wipe), clearCalm = arm($("bar-clear"), "clear", "again", wipe);
  D.addEventListener("keydown", function (e) { if (e.key !== "Escape") { return; } if (!help.hidden) { closeHelp(); } else if (edit) { closePanel(); } });
  /* het cijferklavier van een gsm schuift over het paneel: het blad krimpt mee */
  if (window.visualViewport) {
    var fit = function () { D.body.style.setProperty("--score-h", Math.round(window.visualViewport.height) + "px"); };
    window.visualViewport.addEventListener("resize", fit); fit();
  }
  function link() { var a = $("play-link"); if (a) { a.setAttribute("href", SH.link[window.PageLang.lang()]); } }
  window.PageLang.on(function () { homeCalm(); newCalm(); clearCalm(); npCalm(); link(); paint(); if (view !== "names") { paintStatic(); } });
  /* test/console-haak (headless controle), enkel lezen */
  window.ChiefScore = { state: function () { return JSON.parse(JSON.stringify(st)); }, calc: function () { return C.calc(SH, st); }, sheet: SH, view: function () { return view; } };
  link();
  screen((function () { try { var h = history.state && history.state.v; return h === "fill" || h === "print" ? h : "names"; } catch (e) { return "names"; } })());
})();
