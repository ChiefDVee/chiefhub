/* darts.js — wereldranking darts (2026-12-31). build.py zet dit bestand (zonder commentaar) inline, na sheet.js. Data: <script id="data"> (stand van de
   laatste deploy) en daarna /stats/api/darts.json (geschreven door chief_stats_engine.py, geen reload). Bedragen zijn hele ponden. Alles gaat via
   textContent. De HTML van de server toont dezelfde rijen (darts_tables in build.py); de headless test vergelijkt ze. */

/* ---------------------------------------------------------------- rekenkern, zonder DOM */
window.ChiefDartsCalc = (function () {
  "use strict";
  var STEP = 250, LINES = [4, 16, 32, 64], TOP = 100;
  /* 2547500 → "£2,547,500" of "£2.547.500" */
  function money(v, lang) { return (v < 0 ? "−" : "") + "£" + String(Math.abs(v)).replace(/\B(?=(\d{3})+$)/g, lang === "nl" ? "." : ","); }
  function ord(n, lang) { var t = n % 100, u = n % 10; return n + (lang === "nl" ? "e" : t > 10 && t < 14 ? "th" : u === 1 ? "st" : u === 2 ? "nd" : u === 3 ? "rd" : "th"); }
  function plain(s) { s = s.toLowerCase(); return s.normalize ? s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ł/g, "l").replace(/ø/g, "o") : s; }
  function valid(d) { return !!d && d.v === 1 && Array.isArray(d.rows) && d.rows.length >= TOP && Array.isArray(d.games) && Array.isArray(d.prizes) && d.prizes.length === 8 && Array.isArray(d.cuts) && typeof d.updated === "number"; }
  /* de buur in de volledige tabel, enkel binnen de top 100: daarbuiten ontbreken er spelers tussen */
  function near(rows, i, d) { var j = i + d; return i >= 0 && i < TOP && j >= 0 && j < TOP && rows[j] ? rows[j] : null; }
  /* de groep van een plaats in "Wat levert je plaats op?" (kolom a, b of c), daarbuiten geen */
  function group(n) { return n <= 16 ? "a" : n <= 32 ? "b" : n <= 64 ? "c" : ""; }
  /* de tekst voor precies deze plaats bij toernooi id: World Masters en WK zijn niet voor een hele groep gelijk */
  function worth(id, n) {
    return id === "wm" && n > 16 ? (n < 25 ? "g_direct" : "g_wm_c") : id === "wc" && n > 32 ? (n < 41 ? "g_direct" : "g_wc_q") : "g_" + id + "_" + group(n);
  }
  /* welke lijn iemand passeert die van plaats a naar plaats b gaat: de hoogste */
  function crossed(a, b) { return LINES.filter(function (n) { return b <= n && a > n; })[0] || 0; }
  /* wordt er vandaag gespeeld? van 10 minuten voor de eerste match tot alles van die dag gedaan is */
  function on(d, now) { var todo = d.games.filter(function (g) { return g.s === "l" || g.s === "n"; }), t = Math.min.apply(null, d.games.map(function (g) { return g.t; })); return todo.length > 0 && (d.live || (now >= t - 600 && now <= t + 50400)); }
  /* het schema: 0-3 kwartfinales, 4-5 halve finales, 6 finale. real = gespeeld, picks = zelf gekozen → [{a, b, w, fixed}] */
  function bracket(ko, picks) {
    var out = [];
    for (var i = 0; i < 7; i++) {
      var duo = i < 4 ? ko.q[i] : i < 6 ? [out[(i - 4) * 2].w, out[(i - 4) * 2 + 1].w] : [out[4].w, out[5].w], real = ko.w[i] || null;
      var pick = picks[i] && duo.indexOf(picks[i]) >= 0 && duo[0] && duo[1] ? picks[i] : null;
      out.push({ a: duo[0], b: duo[1], w: real || pick, fixed: !!real });
    }
    return out;
  }
  /* {speler: ronde} na het ingevulde schema (5 = kwartfinale … 8 = wereldkampioen) */
  function stages(games) {
    var out = {};
    games.forEach(function (g, i) { var r = i < 4 ? 5 : i < 6 ? 6 : 7; [g.a, g.b].forEach(function (n) { if (n) { out[n] = Math.max(out[n] || 0, r + (g.w === n ? 1 : 0)); } }); });
    return out;
  }
  /* de tabel na de voorspelling. Wie buiten de top 100 staat en zelf niet beweegt, schuift enkel door wie over hem gaat: [{r, t, p}] op volgorde */
  function predict(rows, prizes, stage) {
    var list = rows.map(function (r, i) { return { r: r, i: i, t: stage[r.n] ? r.b + prizes[stage[r.n] - 1] : r.t }; }), moved = list.filter(function (x) { return x.t !== x.r.t; });
    list.forEach(function (x) {
      x.p = moved.indexOf(x) >= 0 ? 1 + list.filter(function (y) { return y.t > x.t; }).length : x.r.p + moved.filter(function (y) { return y.t > x.t && y.r.t <= x.t; }).length;
    });
    return list.sort(function (a, b) { return b.t - a.t || a.i - b.i; });
  }
  /* kan iemand die nog meedoet en onder de lijn staat er nog boven raken? */
  function settled(rows, prizes) { var line = rows[63].t; return !rows.some(function (r, i) { return i > 63 && r["in"] && r.b + prizes[7] > line; }); }
  /* veilig, verliest de kaart, kaart loopt nog een jaar, geen Tour Card */
  function cardKey(r, i) { return i < 64 ? "card_safe" : r.c === 2 ? "card_year" : r.c === 1 ? "card_lost" : "card_none"; }
  function toLine(rows, r, i) { return r.t - rows[i < 64 ? 64 : 63].t; }
  return { STEP: STEP, LINES: LINES, TOP: TOP, money: money, ord: ord, plain: plain, valid: valid, near: near, crossed: crossed, group: group, worth: worth, on: on, bracket: bracket, stages: stages, predict: predict, settled: settled, cardKey: cardKey, toLine: toLine };
})();

(function () {
  "use strict";
  if (window.PageLang.leaving()) { return; }
  var D = document, C = window.ChiefDartsCalc, T = window.PageLang.t, KEY = "chiefstats.player", KEY_IF = "chiefstats.whatif";
  var NAMES = JSON.parse($("names").textContent), API = "/stats/api/darts.json", ROUNDS = ["", "ra", "rb", "rc", "rd", "re", "rf", "rg", "rh"];
  var data = JSON.parse($("data").textContent), open = {}, busy = false, sort = ["pos", 1], view = "ranking";

  function $(id) { return D.getElementById(id); }
  function lang() { return window.PageLang.lang(); }
  function M(v) { return C.money(v, lang()); }
  function place(n) { return C.ord(n, lang()); }
  function el(tag, attrs, kids) {
    var e = D.createElement(tag), k;
    for (k in attrs || {}) { if (k === "text") { e.textContent = attrs[k]; } else if (attrs[k] !== null) { e.setAttribute(k, attrs[k]); } }
    (kids || []).forEach(function (c) { if (c !== null) { e.appendChild(typeof c === "string" ? D.createTextNode(c) : c); } });
    return e;
  }
  function date(ts, opt, tz) { opt.timeZone = tz || "Europe/Brussels"; return new Intl.DateTimeFormat(lang() === "nl" ? "nl-BE" : "en-GB", opt).format(new Date(ts * 1000)); }
  function row(n) { return data.rows.filter(function (r) { return r.n === n; })[0] || null; }
  function store(key, v) { try { if (v === undefined) { return localStorage.getItem(key); } localStorage.setItem(key, v); } catch (e) { /* privémodus: enkel dit bezoek */ } return null; }

  /* een vlag als emoji, met de landnaam voor een screenreader; Noord-Ierland heeft geen emoji */
  function flag(cc) {
    var name = (NAMES[cc] || {})[lang()] || cc.toUpperCase(), sub = /^gb-(eng|sct|wls)$/.exec(cc), s;
    if (!cc) { return null; }
    if (sub) { s = "\uD83C\uDFF4" + ("gb" + sub[1] + "\u007f").split("").map(function (c) { return String.fromCodePoint(0xE0000 + c.charCodeAt(0)); }).join(""); }
    else if (cc.length === 2) { s = cc.toUpperCase().split("").map(function (c) { return String.fromCodePoint(0x1F1E6 + c.charCodeAt(0) - 65); }).join(""); }
    else { return el("span", { "class": "fl fl-t", role: "img", "aria-label": name, text: cc.slice(-3).toUpperCase() }); }
    return el("span", { "class": "fl", role: "img", "aria-label": name, text: s });
  }
  /* vlag en naam naast elkaar: een tweede regel begint onder de naam, niet onder de vlag */
  function who(r, note) { return el("span", { "class": "who" }, [flag(r.cc), el("span", {}, [r.n, note ? el("small", { text: note }) : null])]); }
  function trend(n) {
    return el("span", { "class": "tr" + (n > 0 ? " tr-u" : n < 0 ? " tr-d" : ""), role: "img", "aria-label": n ? T(n > 0 ? "up_n" : "down_n", { n: Math.abs(n) }) : T("same"), text: n > 0 ? "▲" + n : n < 0 ? "▼" + -n : "" });
  }
  function status(r) { return !r.st ? T("s_none") : r["in"] ? T("s_in") : r.st === 8 ? T("s_champion") : T("s_out", { round: T(ROUNDS[r.st]) }); }
  function today() { var now = Date.now() / 1000; return date(now, { year: "numeric" }) + "-" + ("0" + date(now, { month: "numeric" })).slice(-2) + "-" + ("0" + date(now, { day: "numeric" })).slice(-2); }
  /* de peildatums (data.cuts, [id, "2027-01-11" of null] op volgorde): de dag zelf telt nog, daarna is hij voorbij */
  function day(iso) { return date(Date.parse(iso + "T12:00:00Z") / 1000, { day: "numeric", month: "long" }); }
  function past(iso) { return !!iso && today() > iso; }
  function lineText(n) {
    function when(id) { return data.cuts.filter(function (c) { return c[0] === id; })[0][1]; }
    if (n === 16) {                                            // een toernooi waarvan de datum voorbij is valt weg; allebei voorbij = allebei zonder datum
      var left = ["mp", "gp"].filter(function (id) { return !past(when(id)); });
      return T("line_a", { events: (left.length ? left : ["mp", "gp"]).map(function (id) { return T("g_" + id) + (left.length ? " (" + day(when(id)) + ")" : ""); }).join(" " + T("and") + " ") });
    }
    if (n === 32) { return past(when("wc")) ? T("line_b0") : T("line_b", { date: day(when("wc")) }); }
    return T(n === 4 ? "line_p" : "line_c");
  }
  /* de lijn onder plaats n; onder die na 4 een tijdelijke noot, tot haar einddatum */
  function cutRow(n, cols) {
    var note = n === 4 && data.note && today() < data.note.until ? data.note[lang()] : null;
    return el("tr", { "class": "cut" }, [el("td", { colspan: cols }, [el("div", { text: lineText(n) }), note ? el("small", { text: note }) : null])]);
  }
  /* de hoogste lijn die iemand passeert. Enkel de stand na het WK telt voor de Premier League (data.pl) */
  function crossing(a, b) { var n = C.crossed(a, b); return n === 4 && data.pl ? T("k_pl") : n ? T("k_top", { n: n }) : null; }
  function pos(r) { return r.p + (r.q ? "=" : ""); }

  /* -------------------------------------------------------- mijn speler */
  var pick = store(KEY);
  function mine() { return pick === null ? (lang() === "nl" ? data.rows.filter(function (r) { return r.cc === "be"; })[0] : data.rows[0]) || null : row(pick); }
  function drawMine() {
    var r = mine(), sel = $("mine"), i = data.rows.indexOf(r), up = C.near(data.rows, i, -1), down = C.near(data.rows, i, 1);
    var names = data.rows.map(function (x) { return x.n; }).sort(function (a, b) { return a.localeCompare(b, lang()); });
    sel.replaceChildren.apply(sel, [el("option", { value: "", text: T("mine_none") })].concat(names.map(function (n) { return el("option", { value: n, text: n }); })));
    sel.value = r ? r.n : "";
    $("mine-card").replaceChildren.apply($("mine-card"), !r ? [] : [
      el("p", { text: T("mine_pos", { player: r.n, pos: lang() === "nl" ? r.p : place(r.p), total: M(r.t) }) }),
      up ? el("p", { text: T("mine_up", { n: M(up.t - r.t + C.STEP), other: up.n }) }) : i === 0 ? el("p", { text: T("mine_top") }) : "",
      down ? el("p", { text: T("mine_down", { other: down.n, n: M(r.t - down.t) }) }) : ""]);
  }

  /* -------------------------------------------------------- ranking */
  function columns() {
    return [["pos", "c_pos", "p"], ["name", "c_player", "l"], ["total", "c_total", "b"]].concat(data.wc ? [["before", "c_before", "w"], ["wc", "c_wc", "w"], ["status", "c_status", "w"]] : []);
  }
  function value(r, k) { return k === "name" ? r.n : k === "total" ? r.t : k === "before" ? r.b : k === "wc" ? r.w : k === "status" ? r.st * 2 + (r["in"] || 0) : data.rows.indexOf(r); }
  function sorted() {
    if (!columns().some(function (c) { return c[0] === sort[0]; })) { sort = ["pos", 1]; }
    return data.rows.slice().sort(function (a, b) {
      var x = value(a, sort[0]), y = value(b, sort[0]);
      return (typeof x === "string" ? x.localeCompare(y, lang()) : x - y) * sort[1] || value(a, "pos") - value(b, "pos");
    });
  }
  function head() {
    return el("thead", {}, [el("tr", {}, columns().map(function (c) {
      var on = sort[0] === c[0], b = el("button", { type: "button", text: T(c[1]) });
      b.onclick = function () {
        sort = on ? [c[0], -sort[1]] : [c[0], c[0] === "pos" || c[0] === "name" ? 1 : -1];
        draw();
        var again = $("tb-ranking").querySelector('th[data-k="' + c[0] + '"] button'); if (again) { again.focus({ preventScroll: true }); }
      };
      return el("th", { scope: "col", "class": c[2], "data-k": c[0], "aria-sort": on ? (sort[1] > 0 ? "ascending" : "descending") : "none" }, [b]);
    }))]);
  }
  /* "11 januari", met full "peildatum 11 januari"; zonder vaste datum "per toernooi" */
  function cutText(c, full) { var t = c[1] ? day(c[1]) : T("g_each"); return (full ? T("cut_on", { date: t }) : t) + (past(c[1]) ? " " + T("cut_past") : ""); }
  function detail(r) {
    var i = data.rows.indexOf(r), up = C.near(data.rows, i, -1), down = C.near(data.rows, i, 1), out = [];
    function add(k, texts) { if (texts.length) { out.push(el("dt", { text: T(k) })); texts.forEach(function (t) { out.push(el("dd", { text: t })); }); } }
    if (data.wc) { add("d_sum", [r.w ? T("sum_wc", { before: M(r.b), wc: M(r.w).slice(1), total: M(r.t) }) : M(r.t)]); }
    add("d_gap", [up ? T("gap_up", { n: M(up.t - r.t), other: up.n }) : "", down ? T("gap_down", { n: M(r.t - down.t), other: down.n }) : ""].filter(String));
    if (data.wc) { add("d_status", [status(r)]); }
    if (C.group(r.p)) {                                        // een toernooi waarvan de peildatum voorbij is, staat er niet meer bij
      out.push(el("dt", { text: T("g_spot", { n: r.p }) }), el("dd", {}, [el("small", { "class": "if", text: T("g_if") }), el("ul", { "class": "places" }, data.cuts.filter(function (c) { return !past(c[1]); }).map(function (c) {
        return el("li", {}, [el("b", {}, [T("g_" + c[0]), el("small", { text: cutText(c, true) })]), el("span", { text: T(C.worth(c[0], r.p)) })]);
      }))]));
    }
    return el("dl", {}, out);
  }
  function draw() {
    var tb = $("tb-ranking"), old = {}, q = C.plain($("q").value.trim()), me = mine(), cols = columns().length, lines = !q && sort[0] === "pos" && sort[1] > 0;
    var list = sorted().filter(function (r) { return !q || C.plain(r.n + " " + ((NAMES[r.cc] || {})[lang()] || "")).indexOf(q) >= 0; });
    var focus = D.activeElement && tb.contains(D.activeElement) && D.activeElement.closest("tr.r"), fid = focus && focus.getAttribute("data-id"), body = el("tbody");
    tb.querySelectorAll("tr.r").forEach(function (tr) { old[tr.getAttribute("data-id")] = tr.getBoundingClientRect().top; });
    list.forEach(function (r, i) {
      if (lines && i === C.TOP) { body.appendChild(el("tr", { "class": "rest" }, [el("td", { colspan: cols, text: T("rest") })])); }
      var tr = el("tr", { "class": "r" + (r === me ? " is-mine" : ""), "data-id": r.n }, [
        el("td", { "class": "p" }, [pos(r), data.wc ? trend(r.o - r.p) : null]),
        el("th", { scope: "row", "class": "l" }, [el("button", { type: "button", "class": "open", "aria-expanded": open[r.n] ? "true" : "false" }, [who(r)])]),
        el("td", { "class": "b", text: M(r.t) })].concat(data.wc ? [el("td", { "class": "w", text: M(r.b) }), el("td", { "class": "w", text: r.w ? M(r.w) : "–" }), el("td", { "class": "w s", text: status(r) })] : [])), more = null;
      function make() { return el("tr", { "class": "d" }, [el("td", { colspan: cols }, [detail(r)])]); }
      tr.addEventListener("click", function () {
        open[r.n] = !open[r.n];
        tr.querySelector(".open").setAttribute("aria-expanded", open[r.n] ? "true" : "false");
        if (open[r.n]) { more = make(); tr.after(more); } else if (more) { more.remove(); more = null; }
      });
      body.appendChild(tr);
      if (open[r.n]) { more = make(); body.appendChild(more); }
      if (lines && C.LINES.indexOf(i + 1) >= 0) { body.appendChild(cutRow(i + 1, cols)); }
    });
    if (!list.length) { body.appendChild(el("tr", {}, [el("td", { colspan: cols, "class": "l", text: T("nothing") })])); }
    tb.replaceChildren(head(), body);
    if (fid) { body.querySelectorAll("tr.r").forEach(function (tr) { if (tr.getAttribute("data-id") === fid) { tr.querySelector(".open").focus({ preventScroll: true }); } }); }
    return function slide() {                                   // rijen schuiven van hun oude naar hun nieuwe plaats
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return; }
      body.querySelectorAll("tr.r").forEach(function (tr) {
        var was = old[tr.getAttribute("data-id")], d = was === undefined ? 0 : was - tr.getBoundingClientRect().top;
        if (Math.abs(d) > 1 && tr.animate) { tr.animate([{ transform: "translateY(" + d + "px)" }, { transform: "none" }], { duration: 900, easing: "ease-in-out" }); }
      });
    };
  }

  /* -------------------------------------------------------- op het spel */
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  /* 13.45 (Belgische tijd) of 12.45pm (Britse tijd) */
  function hour(ts) {
    var nl = lang() === "nl", t = date(ts, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }, nl ? "Europe/Brussels" : "Europe/London").split(":"), h = Number(t[0]);
    return nl ? t.join(".") : (h % 12 || 12) + (t[1] === "00" ? "" : "." + t[1]) + (h < 12 ? "am" : "pm");
  }
  /* c: at = vast uur, about = na de vorige match, from = begin van de sessie, tbc = nog geen uur (clocks in chief_stats_darts.py) */
  function clock(g) { return g.s === "f" ? T("ended") : g.s === "x" ? T("off") : T(g.c || "tbc", { time: hour(g.t) }); }
  function stakes(name, k, round) {
    var r = row(name);
    return el("div", {}, [el("h3", { text: name }), el("p", { text: T("k_now", { pos: place(r.p), total: M(r.t) }) }), el("dl", {}, k.map(function (x, i) {
      if (i === 1 && round === 7) { return null; }                // de finale winnen = wereldkampioen worden
      var n = r.p - x[1], line = crossing(r.p, x[1]);
      return el("div", {}, [el("dt", { text: T(["k_lose", "k_win", "k_champion"][i]) }), el("dd", {}, [M(x[0]) + " → " + place(x[1]), n > 0 ? trend(n) : null, line ? el("small", { text: line }) : null])]);
    }))]);
  }
  function drawGames() {
    if (!data.games.length) { return; }
    $("stake-h").textContent = cap(date(data.games[0].t, { weekday: "long", day: "numeric", month: "long" }));
    $("games").replaceChildren.apply($("games"), data.games.map(function (g) {
      return el("li", {}, [el("div", { "class": "g-t" }, [el("b", { text: g.h + " " + (g.sc ? g.sc[0] + "-" + g.sc[1] : "–") + " " + g.a }), el("small", { text: cap(T(ROUNDS[g.r])) + (g.s === "l" ? "" : " · " + clock(g)) }),
        g.s === "l" ? el("span", { "class": "live", text: T("live") }) : null]),
      g.k ? el("div", { "class": "g-w" }, [stakes(g.h, g.k[0], g.r), stakes(g.a, g.k[1], g.r)]) : null]);
    }));
  }

  /* -------------------------------------------------------- wat als */
  function picks() { try { var s = JSON.parse(store(KEY_IF) || "null"); return s && s.e === data.label && Array.isArray(s.w) ? s.w.slice(0, 7) : []; } catch (e) { return []; } }
  var chosen = picks();
  function choose(i, n) {
    chosen[i] = chosen[i] === n ? null : n;
    chosen = C.bracket(data.ko, chosen).map(function (g) { return g.fixed ? null : g.w; });       // een keuze die niet meer kan, valt weg
    store(KEY_IF, JSON.stringify({ e: data.label, w: chosen }));
    drawIf(true);
  }
  function simple(id, cols, rows) {
    $(id).replaceChildren(el("thead", {}, [el("tr", {}, cols.map(function (c) { return el("th", { scope: "col", "class": c[1] }, [el("span", { text: T(c[0]) })]); }))]), el("tbody", {}, rows));
  }
  function drawIf(refocus) {
    if (!data.ko) { return; }
    var games = C.bracket(data.ko, chosen), me = mine(), fid = refocus && D.activeElement && D.activeElement.getAttribute("data-m"), wins = C.predict(data.rows, data.prizes, C.stages(games));
    $("ko").replaceChildren.apply($("ko"), [["re", 0, 4], ["rf", 4, 6], ["rg", 6, 7]].map(function (c) {
      return el("section", {}, [el("h3", { text: cap(T(c[0])) })].concat(games.slice(c[1], c[2]).map(function (g, j) {
        var i = c[1] + j;
        return el("div", { "class": "duo", role: "group", "aria-label": cap(T(c[0])) + " " + (j + 1) }, [g.a, g.b].map(function (n, s) {
          var b = el("button", { type: "button", "class": "pickb", "data-m": i + "-" + s, "aria-pressed": n && g.w === n ? "true" : "false", text: n ? n + (g.fixed && g.w === n ? " · " + T("ko_played") : "") : T("tbd") });
          b.disabled = g.fixed || !g.a || !g.b;
          b.onclick = function () { choose(i, n); };
          return b;
        }));
      })));
    }));
    if (fid) { var again = $("ko").querySelector('[data-m="' + fid + '"]'); if (again) { again.focus({ preventScroll: true }); } }
    var out = [];
    wins.filter(function (x, i) { return i < 20 || x.r === me || x.r["in"]; }).forEach(function (x, i) {
      out.push(el("tr", { "class": x.r === me ? "is-mine" : null }, [el("td", { "class": "p" }, [String(x.p), trend(x.r.p - x.p)]), el("th", { scope: "row", "class": "l" }, [who(x.r, C.crossed(x.r.p, x.p) === 4 ? crossing(x.r.p, x.p) : null)]), el("td", { "class": "b", text: M(x.t) })]));
      if (i === 3) { out.push(cutRow(4, 3)); }
    });
    simple("tb-whatif", [["c_pos", "p"], ["c_player", "l"], ["c_total", "b"]], out);
  }
  $("reset").onclick = function () { chosen = []; store(KEY_IF, JSON.stringify({ e: data.label, w: [] })); drawIf(); };

  /* -------------------------------------------------------- Tour Card */
  function drawCard() {
    if (!data.wc) { return; }
    var rows = data.rows, me = mine(), seen = function (r) { return r.p >= 55 && r.p <= 75; };
    function line(r) {
      var i = rows.indexOf(r), d = C.toLine(rows, r, i);
      return el("tr", { "class": r === me ? "is-mine" : null }, [el("td", { "class": "p", text: pos(r) }), el("th", { scope: "row", "class": "l" }, [who(r, T(C.cardKey(r, i)))]), el("td", { "class": "b", text: (d >= 0 ? "+" : "") + M(d) })]);
    }
    var cols = [["c_pos", "p"], ["c_player", "l"], ["c_line", "b"]], out = [], be = rows.filter(function (r) { return r.cc === "be" && !seen(r); });
    rows.forEach(function (r, i) {
      if (seen(r)) { out.push(line(r)); }
      if (i === 63) { out.push(cutRow(64, 3)); }
    });
    simple("tb-card", cols, out);
    simple("tb-be", cols, be.map(line));
    $("be-h").hidden = $("tb-be").hidden = !be.length;
    $("settled").hidden = !C.settled(rows, data.prizes);
  }

  /* -------------------------------------------------------- peildatums in Hoe werkt het: de kolom van de tabel, en klein achter de naam in de blokjes */
  function drawCuts() {
    data.cuts.forEach(function (c) { D.querySelectorAll('[data-cut="' + c[0] + '"]').forEach(function (e) { e.textContent = cutText(c, e.tagName !== "TD"); }); });
  }

  /* -------------------------------------------------------- prijzentabel */
  function drawPrizes() {
    $("prize-h").textContent = T("prize_h", { label: data.label });
    simple("tb-prize", [["c_out", "l"], ["c_prize", "b"]], data.prizes.map(function (v, i) { return el("tr", {}, [el("th", { scope: "row", "class": "l", text: i === 7 ? T("p_win") : cap(T(ROUNDS[i + 1])) }), el("td", { "class": "b", text: M(v) })]); }));
  }

  /* -------------------------------------------------------- kop, tabs en de rest */
  function views() {
    return ["ranking"].concat(data.games.length ? ["stake"] : [], data.ko ? ["whatif"] : [], data.wc && today() < data.until ? ["card"] : [], ["how"]);
  }
  function drawTop() {
    $("stand").replaceChildren(T("stand", { when: date(data.updated, { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) }), data.live ? el("span", { "class": "live", text: T("live") }) : "");
    $("legend").textContent = T(data.wc ? "legend" : "legend_plain");
    $("tabs").replaceChildren.apply($("tabs"), views().map(function (v) {
      var b = el("button", { type: "button", "class": "chip", "aria-current": v === view ? "true" : "false", "data-v": v, text: T("t_" + v) });
      b.onclick = function () { show(v, true); };
      return b;
    }));
  }
  function show(v, push) {
    view = views().indexOf(v) >= 0 ? v : "ranking";
    ["ranking", "stake", "whatif", "card", "how"].forEach(function (k) { $(k).classList.toggle("is-on", k === view); });
    $("tabs").querySelectorAll("[data-v]").forEach(function (b) { b.setAttribute("aria-current", b.getAttribute("data-v") === view ? "true" : "false"); });
    if (push) { try { history.replaceState(history.state, "", location.pathname + location.search + (view === "ranking" ? "" : "#" + view)); } catch (e) { /* enkel het scherm wisselt */ } }
  }
  function drawAll(move) {
    drawMine(); drawGames(); drawIf(); drawCard(); drawCuts(); drawPrizes();
    var slide = draw();
    if (move) { slide(); }
    drawTop(); show(view);
  }
  $("mine").onchange = function () { pick = this.value; store(KEY, pick); drawMine(); draw(); drawIf(); drawCard(); };
  $("q").addEventListener("input", function () { draw(); });
  window.addEventListener("hashchange", function () { show(location.hash.slice(1)); });

  /* -------------------------------------------------------- live: bij het openen, en elke minuut zolang er gespeeld wordt en de tab zichtbaar is */
  function take(d) { if (!C.valid(d) || d.updated < data.updated) { return false; } data = d; chosen = picks(); drawAll(true); return true; }
  function load() {
    if (busy) { return; }
    busy = true;
    fetch(API, { cache: "no-cache", credentials: "omit" }).then(function (r) { return r.status === 200 ? r.json() : null; }).then(function (d) { if (d && d.updated !== data.updated) { take(d); } }).catch(function () { /* de stand op de pagina blijft */ }).then(function () { busy = false; });
  }
  function due() { return !D.hidden && C.on(data, Date.now() / 1000); }
  setInterval(function () { if (due()) { load(); } }, 60000);
  D.addEventListener("visibilitychange", function () { if (due()) { load(); } });

  window.PageLang.on(function () { drawAll(); });
  /* test/console-haak (headless controle) */
  window.ChiefStats = { data: function () { return data; }, take: take, view: function () { return view; } };
  view = location.hash.slice(1) || "ranking";
  drawAll();
  load();
})();
