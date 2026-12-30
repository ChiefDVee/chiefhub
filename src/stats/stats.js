/* stats.js — ChiefStats (2026-12-30). build.py zet dit bestand (zonder commentaar) inline. Data: <script id="data"> (stand van de laatste deploy) en
   daarna /stats/api/live.json (op chiefke.com /chiefstats/api/live.json; geschreven door chief_stats_engine.py, geen reload). Getallen zijn gehele
   duizendsten. Alles gaat via textContent. De HTML van de server toont dezelfde rijen (stats_tables in build.py); de headless test vergelijkt ze. */

/* ---------------------------------------------------------------- rekenkern, zonder DOM */
window.ChiefStatsCalc = (function () {
  "use strict";
  /* afstand van een land (low, met clubs clubs) tot een land erboven: coëfficiënt, clubpunten en zeges, als de andere geen punten meer pakt.
     even = de deling komt precies uit: dan sta je gelijk en is er nog één zege nodig om erover te gaan */
  function gap(low, high, clubs) { var d = high - low, p = d * clubs; return clubs ? { gap: d, points: p, wins: Math.floor(p / 2000) + 1, even: p % 2000 === 0 } : { gap: d, points: null, wins: null, even: false }; }
  /* de helft van een aantal duizendsten, exact: 20750 → "10.375" */
  function half(v, lang) { var a = Math.floor(v / 2000), b = ("000" + v % 2000 * 5).slice(-4).replace(/0+$/, ""); return a + (b ? (lang === "nl" ? "," : ".") + b : ""); }
  /* 18 → "18e" of "18th" (1st, 2nd, 3rd, 11th, 21st) */
  function ord(n, lang) { var t = n % 100, u = n % 10; return n + (lang === "nl" ? "e" : t > 10 && t < 14 ? "th" : u === 1 ? "st" : u === 2 ? "nd" : u === 3 ? "rd" : "th"); }
  function win(clubs) { return clubs ? Math.floor(2000 / clubs) : 0; }
  /* 67675 → "67.675"; trim = overbodige nullen weg (punten van een club) */
  function fmt(v, lang, trim) {
    var s = String(Math.abs(v)); while (s.length < 4) { s = "0" + s; }
    var a = s.slice(0, -3), b = s.slice(-3); if (trim) { b = b.replace(/0+$/, ""); }
    return (v < 0 ? "−" : "") + a + (b ? (lang === "nl" ? "," : ".") + b : "");
  }
  /* een stand zonder d (rechtstreekse plaatsen, van vóór 2026-12-30) telt niet: dan blijft die van de pagina staan */
  function valid(d) { return !!d && d.v === 1 && Array.isArray(d.rows) && d.rows.length === 55 && d.rows.every(function (r) { return Array.isArray(r.d); }) && Array.isArray(d.clubs) && Array.isArray(d.games) && Array.isArray(d.labels) && d.labels.length === 5 && typeof d.updated === "number"; }
  /* is er nu een match bezig (of begint er een binnen 10 minuten)? */
  function on(d, now) { return d.games.some(function (g) { return g.s === "l" || (g.s === "n" && now >= g.t - 600 && now <= g.t + 11700); }); }
  function plain(s) { s = s.toLowerCase(); return s.normalize ? s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ø/g, "o").replace(/ı/g, "i") : s; }
  return { gap: gap, half: half, ord: ord, win: win, fmt: fmt, valid: valid, on: on, plain: plain };
})();

(function () {
  "use strict";
  if (window.PageLang.leaving()) { return; }
  var D = document, C = window.ChiefStatsCalc, T = window.PageLang.t, KEY = "chiefstats.country";
  var NAMES = JSON.parse($("names").textContent), API = "/stats/api/live.json";
  var data = JSON.parse($("data").textContent), next = false, bonus = false, open = {}, busy = false;
  var sort = { ranking: ["pos", 1], season: ["pos", 1], clubs: ["points", -1] }, VIEWS = ["ranking", "tonight", "season", "clubs", "how"];

  function $(id) { return D.getElementById(id); }
  function lang() { return window.PageLang.lang(); }
  function name(c) { return (NAMES[c] || {})[lang()] || c; }
  function N(v) { return C.fmt(v, lang()); }
  function P(v) { return C.fmt(v, lang(), true); }
  function el(tag, attrs, kids) {
    var e = D.createElement(tag), k;
    for (k in attrs || {}) { if (k === "text") { e.textContent = attrs[k]; } else if (attrs[k] !== null) { e.setAttribute(k, attrs[k]); } }
    (kids || []).forEach(function (c) { if (c !== null) { e.appendChild(typeof c === "string" ? D.createTextNode(c) : c); } });
    return e;
  }
  /* de stand met de verwachte bonus erbij (engine: projection), of null: dan zijn de knop en de regel weg */
  function proj() { return data.proj && data.proj.rows && data.proj.clubs ? data.proj : null; }
  function place(n) { return lang() === "nl" ? n : C.ord(n, "en"); }
  function row(code) { return data.rows.filter(function (r) { return r.c === code; })[0] || null; }
  function clubsOf(code) { return data.clubs.filter(function (c) { return c[1] === code; }); }

  /* Europese plaatsen: e = samen, d = rechtstreeks, telkens [CL, EL, ECL]. Zonder clubs dit seizoen = geschorst */
  function placesShort(r) { return r.n ? r.e.map(function (n, i) { var d = r.d[i], q = n - d; return [d || "", q ? q + "*" : ""].filter(String).join("+") || "0"; }).join(" · ") : T("pl_banned"); }
  function placesList(r) { return ["cl", "el", "ecl"].map(function (k, i) { var d = r.d[i], q = r.e[i] - d; return [T(k), [d ? T("pl_direct", { n: d }) : "", q ? T("pl_via", { n: q }) : ""].filter(String).join(", ") || T("pl_none")]; }); }
  function placesCell(r) { return el("td", { "class": "w e" }, [r.n ? el("span", { role: "img", "aria-label": placesList(r).map(function (x) { return x.join(": "); }).join(". "), text: placesShort(r) }) : placesShort(r)]); }

  /* -------------------------------------------------------- mijn land */
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  var pick = saved();
  function mine() { var c = pick === null ? (lang() === "nl" ? "BEL" : "") : pick; return NAMES[c] ? c : ""; }
  function countryOptions(sel, first, value) {
    var list = Object.keys(NAMES).sort(function (a, b) { return name(a).localeCompare(name(b), lang()); });
    sel.replaceChildren.apply(sel, [el("option", { value: "", text: first })].concat(list.map(function (c) { return el("option", { value: c, text: name(c) }); })));
    sel.value = value;
  }
  /* een zin met haar som eronder, na een tik */
  function withSum(id, text, why) {
    var b = el("button", { type: "button", "class": "sum", "aria-expanded": open[id] ? "true" : "false", text: text }), w = el("span", { "class": "why", text: why });
    w.hidden = !open[id];
    b.onclick = function () { open[id] = !open[id]; w.hidden = !open[id]; b.setAttribute("aria-expanded", open[id] ? "true" : "false"); };
    return el("div", {}, [b, w]);
  }
  function drawMine() {
    var c = mine(), box = $("mine-card"), r = row(c);
    countryOptions($("mine"), T("mine_none"), c);
    if (!r) { box.replaceChildren(); return; }
    var pos = next ? "np" : "pos", tot = next ? "nt" : "t", s = next ? r.s.slice(1) : r.s;
    var above = data.rows.filter(function (x) { return x[pos] === r[pos] - 1; })[0], below = data.rows.filter(function (x) { return x[pos] === r[pos] + 1; })[0];
    var out = [withSum("m-pos", T(next ? "mine_pos_next" : "mine_pos", { country: name(c), pos: next ? place(r[pos]) : r[pos], total: N(r[tot]) }), s.map(N).join(" + ") + " = " + N(r[tot]))];
    function chase(low, high, id, one, many, vars) {
      var g = C.gap(low[tot], high[tot], low.n);
      if (g.wins === null) { return null; }
      vars.n = g.wins;
      return withSum(id, T(g.wins === 1 ? one : many, vars), T((g.even ? "gap_even" : "gap_sum") + (g.wins === 1 ? "_one" : ""), { high: N(high[tot]), low: N(low[tot]), gap: N(g.gap), clubs: low.n, points: P(g.points), per: C.half(g.points, lang()), n: g.wins }));
    }
    out.push(above ? chase(r, above, "m-up", "mine_up_one", "mine_up", { other: name(above.c), country: name(c) }) : el("p", { text: T("mine_top") }));
    out.push(below ? chase(below, r, "m-down", "mine_down_one", "mine_down", { other: name(below.c), country: name(c) }) : el("p", { text: T("mine_last") }));
    box.replaceChildren.apply(box, out.filter(Boolean));
  }

  /* -------------------------------------------------------- tabellen */
  var COLS = {
    ranking: function () {
      return [["pos", "c_pos", "p"], ["name", "c_country", "l"], ["total", "c_total", "b"]].concat(
        data.labels.map(function (l, i) { return ["s" + i, l, "w", true]; }).slice(next ? 1 : 0), [["in", "c_in", "w"]], next ? [] : [["places", "c_places", "w"]]);
    },
    season: function () { return [["pos", "c_pos", "p"], ["name", "c_country", "l"], ["total", bonus ? "c_bonus" : "c_season", "b"]]; },
    clubs: function () { return [["name", "c_club", "l"], ["country", "c_country", "l"], ["points", "c_points", "b"]]; }
  };
  function value(view, x, k) {
    if (view === "clubs") { return k === "name" ? x[0] : k === "country" ? name(x[1]) : x[2]; }
    if (k === "name") { return name(x.c); }
    if (view === "season" && bonus) { return proj().rows[x.c][k === "pos" ? 1 : 0]; }
    if (k === "pos") { return view === "season" ? x.sp : next ? x.np : x.pos; }
    if (k === "total") { return view === "season" ? x.s[4] : next ? x.nt : x.t; }
    if (k === "in") { return x.a; }
    if (k === "places") { var e = x.e; return e[0] * 10000 + e[1] * 100 + e[2]; }
    return x.s[+k.slice(1)];
  }
  /* de gekozen sortering blijft bewaard, ook als haar kolom er in deze weergave niet is: dan even op plaats */
  function order(view) { return COLS[view]().some(function (c) { return c[0] === sort[view][0]; }) ? sort[view] : ["pos", 1]; }
  function sorted(view, list) {
    var k = order(view)[0], dir = order(view)[1];
    return list.slice().sort(function (a, b) {
      var x = value(view, a, k), y = value(view, b, k), d = typeof x === "string" ? x.localeCompare(y, lang()) : x - y;
      return d * dir || (view === "clubs" ? b[2] - a[2] : value(view, a, "pos") - value(view, b, "pos"));
    });
  }
  function head(view) {
    var by = order(view);
    return el("thead", {}, [el("tr", {}, COLS[view]().map(function (c) {
      var on = by[0] === c[0], b = el("button", { type: "button", text: c[3] ? c[1] : T(c[1]) });
      b.onclick = function () {
        sort[view] = on ? [c[0], -by[1]] : [c[0], c[0] === "pos" || c[0] === "name" || c[0] === "country" ? 1 : -1];
        draw(view);
        var again = $("tb-" + view).querySelector('th[data-k="' + c[0] + '"] button'); if (again) { again.focus({ preventScroll: true }); }
      };
      return el("th", { scope: "col", "class": c[2], "data-k": c[0], "aria-sort": on ? (by[1] > 0 ? "ascending" : "descending") : "none" }, [b]);
    }))]);
  }
  function trend(n) {
    return el("span", { "class": "tr" + (n > 0 ? " tr-u" : n < 0 ? " tr-d" : ""), role: "img", "aria-label": n ? T(n > 0 ? "up_n" : "down_n", { n: Math.abs(n) }) : T("same"), text: n > 0 ? "▲" + n : n < 0 ? "▼" + -n : "" });
  }
  function opener(id, text, label) { return el("button", { type: "button", "class": "open", "aria-expanded": open[id] ? "true" : "false" }, [text, label || null]); }
  function dl(pairs) { return el("dl", {}, pairs.reduce(function (a, p) { return p ? a.concat([el("dt", { text: p[0] }), el("dd", {}, [].concat(p[1]))]) : a; }, [])); }
  function clubList(code) { return el("ul", {}, clubsOf(code).map(function (c) { return el("li", { "class": c[3] ? null : "is-out" }, [el("span", { text: c[0] }), el("span", { text: P(c[2]) })]); })); }
  function division(r) { return P(r.p) + " ÷ " + r.n + " = " + N(r.s[4]); }
  function bonusSum(r) { return "(" + P(r.p) + " + " + P(proj().rows[r.c][2]) + ") ÷ " + r.n; }
  function bonusClubs(code) {
    var got = {};
    proj().clubs.forEach(function (x) { if (x[1] === code) { got[x[0]] = x; } });
    return el("ul", {}, clubsOf(code).sort(function (a, b) { return (got[b[0]] ? got[b[0]][4] : -1) - (got[a[0]] ? got[a[0]][4] : -1); }).map(function (c) {
      var x = got[c[0]];
      return el("li", { text: x ? T("bonus_club", { club: c[0], place: C.ord(x[3], lang()), comp: T(x[2]), points: P(x[4]) }) : T("bonus_club_none", { club: c[0] }) });
    }));
  }
  function seasonDetail(r) {
    if (!r.n) { return dl([[T("d_season"), T("noclubs")]]); }
    return dl(bonus ? [[T("c_bonus"), bonusSum(r) + " = " + N(proj().rows[r.c][0])], [T("d_bonus"), bonusClubs(r.c)]] : [[T("d_season"), division(r)], [T("d_clubs"), clubList(r.c)]]);
  }
  function countryDetail(r) {
    var narrow = el("ul", { "class": "n" }, data.labels.map(function (l, i) { return el("li", {}, [el("span", { text: l }), el("span", { text: N(r.s[i]) })]); }));
    return dl([
      [T("d_total"), [narrow, next ? r.s.slice(1).map(N).join(" + ") + " = " + N(r.nt) : r.s.map(N).join(" + ") + " = " + N(r.t)]],
      [T("d_season"), r.n ? division(r) : T("noclubs")],
      r.n ? [T("d_clubs"), clubList(r.c)] : null,
      r.n ? [T("d_win"), T("win_sum", { clubs: r.n, win: N(C.win(r.n)) })] : null,
      [T("d_summer"), T("summer_sum", { total: N(r.t), first: N(r.s[0]), label: data.labels[0], next: N(r.nt), pos: r.np })],
      next ? null : [T("d_places", { pos: place(r.pos) }), r.n ? el("ul", { "class": "pl" }, placesList(r).map(function (x) { return el("li", {}, [el("span", { text: x[0] }), el("span", { text: x[1].replace(/ (?!\d)/g, "\u00a0") })]); })) : T("pl_banned")]]);
  }
  function clubLine(x) {
    var k = x[0], comp = T(x[1]);
    if (k === "m") { return T("m_sum", { comp: comp, stage: T(x[2]), w: x[3], d: x[4], l: x[5] }); }
    return k === "start" ? T("b_start", { comp: comp }) : k === "rank" ? T("b_rank", { comp: comp, r: x[2] }) : T("b_round", { comp: comp, round: T(x[2]) });
  }
  function clubDetail(c) {
    return el("ul", {}, c[4].map(function (x) { return el("li", {}, [el("span", { text: clubLine(x) }), el("span", { text: N(x[x.length - 1]) })]); })
      .concat([el("li", { "class": "b" }, [el("span", { text: c[4].map(function (x) { return P(x[x.length - 1]); }).join(" + ") + " =" }), el("span", { text: N(c[2]) })])]));
  }
  var CELLS = {
    ranking: function (r, id) {
      return [el("td", { "class": "p" }, [String(next ? r.np : r.pos), next ? null : trend(r.tr)]), el("th", { scope: "row", "class": "l" }, [opener(id, name(r.c))]), el("td", { "class": "b", text: N(next ? r.nt : r.t) })]
        .concat(r.s.slice(next ? 1 : 0).map(function (v) { return el("td", { "class": "w", text: N(v) }); }),
          [el("td", { "class": "w", text: r.a + "/" + r.n })], next ? [] : [placesCell(r)]);
    },
    season: function (r, id) {
      var x = bonus ? proj().rows[r.c] : null, pos = x ? x[1] : r.sp;
      return [el("td", { "class": "p" }, [String(pos), x ? trend(r.sp - pos) : null]), el("th", { scope: "row", "class": "l" }, [opener(id, name(r.c), pos <= 2 ? el("span", { "class": "tag", text: T("extra") }) : null)]),
        el("td", { "class": "b" }, [N(x ? x[0] : r.s[4]), r.n ? el("small", { text: x ? bonusSum(r) : P(r.p) + " ÷ " + r.n }) : null])];
    },
    clubs: function (c, id) {
      return [el("th", { scope: "row", "class": "l" }, [opener(id, c[0], c[3] ? null : el("small", { text: T("club_out") }))]), el("td", { "class": "l", text: name(c[1]) }), el("td", { "class": "b", text: N(c[2]) })];
    }
  };
  function detail(view, x) { return view === "clubs" ? clubDetail(x) : view === "season" ? seasonDetail(x) : countryDetail(x); }
  function draw(view) {
    var tb = $("tb-" + view), old = {}, q = C.plain($("q-" + view).value.trim()), only = $("club-country").value, me = mine(), cols = COLS[view]().length;
    var list = sorted(view, view === "clubs" ? data.clubs : data.rows).filter(function (x) {
      if (view === "clubs") { return (!only || x[1] === only) && (!q || C.plain(x[0] + " " + name(x[1])).indexOf(q) >= 0); }
      return !q || C.plain(name(x.c) + " " + x.c).indexOf(q) >= 0;
    });
    tb.querySelectorAll("tr.r").forEach(function (tr) { old[tr.getAttribute("data-id")] = tr.getBoundingClientRect().top; });
    var body = el("tbody"), focus = D.activeElement && tb.contains(D.activeElement) && D.activeElement.closest("tr.r"), fid = focus && focus.getAttribute("data-id");
    list.forEach(function (x) {
      var code = view === "clubs" ? x[1] : x.c, key = view === "clubs" ? x[0] + "|" + x[1] : x.c, id = view + ":" + key;
      var tr = el("tr", { "class": "r" + (code === me ? " is-mine" : ""), "data-id": key }, CELLS[view](x, id)), more = null;
      function toggle() {
        open[id] = !open[id];
        tr.querySelector(".open").setAttribute("aria-expanded", open[id] ? "true" : "false");
        if (open[id]) { more = make(); tr.after(more); } else if (more) { more.remove(); more = null; }
      }
      function make() { return el("tr", { "class": "d" }, [el("td", { colspan: cols }, [detail(view, x)])]); }
      tr.addEventListener("click", toggle);
      body.appendChild(tr);
      if (open[id]) { more = make(); body.appendChild(more); }
    });
    if (!list.length) { body.appendChild(el("tr", {}, [el("td", { colspan: cols, "class": "l", text: T("nothing") })])); }
    tb.replaceChildren(head(view), body);
    if (fid) { body.querySelectorAll("tr.r").forEach(function (tr) { if (tr.getAttribute("data-id") === fid) { tr.querySelector(".open").focus({ preventScroll: true }); } }); }
    return function slide() {                                   // rijen schuiven van hun oude naar hun nieuwe plaats
      if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return; }
      body.querySelectorAll("tr.r").forEach(function (tr) {
        var was = old[tr.getAttribute("data-id")], d = was === undefined ? 0 : was - tr.getBoundingClientRect().top;
        if (Math.abs(d) > 1 && tr.animate) { tr.animate([{ transform: "translateY(" + d + "px)" }, { transform: "none" }], { duration: 900, easing: "ease-in-out" }); }
      });
    };
  }

  /* -------------------------------------------------------- matchen */
  function date(ts, opt) { return new Intl.DateTimeFormat(lang() === "nl" ? "nl-BE" : "en-GB", opt).format(new Date(ts * 1000)); }
  function isToday() { return data.games.some(function (g) { return new Date(g.t * 1000).toDateString() === new Date().toDateString() || g.s === "l"; }); }
  function drawGames() {
    var today = data.games.length > 0 && isToday();
    $("tonight-h").textContent = !data.games.length ? T("tonight_none") : today ? T("tonight_today") : T("tonight_next", { day: date(data.games[0].t, { weekday: "long", day: "numeric", month: "long" }) });
    $("tonight-note").textContent = T(!data.games.length ? "tonight_note_none" : today ? "tonight_note" : "tonight_note_next");
    $("games").replaceChildren.apply($("games"), data.games.map(function (g) {
      var kids = [el("div", { "class": "g-t" }, [el("b", { text: g.h + " " + (g.r ? g.r[0] + "-" + g.r[1] : "–") + " " + g.a }),
        el("small", { text: T(g.k) + " · " + (g.s === "f" ? T("g_final") : g.s === "x" ? T("g_off") : date(g.t, { hour: "2-digit", minute: "2-digit" })) }),
        g.s === "l" ? el("span", { "class": "live", text: T("live") }) : null])];
      [0, 1].forEach(function (i) {
        var cc = [g.hc, g.ac][i], r = row(cc);
        if (!g.g || !g.g[i] || !r) { return; }
        var draw_ = g.r[0] === g.r[1];
        kids.push(el("div", { "class": "g-p" }, [withSum("g" + g.id + i, "→ " + name(cc) + " +" + N(g.g[i]), T(draw_ ? "g_sum_draw" : "g_sum_win", { p: P(g.p[i]), clubs: r.n }) + " = " + N(g.g[i]))]));
      });
      return el("li", {}, kids);
    }));
  }

  /* -------------------------------------------------------- uitleg, kop en de rest */
  function drawHow() {
    var r = row(mine() || (lang() === "nl" ? "BEL" : "ENG")), v = { country: name(r.c), points: P(r.p), clubs: r.n, season: N(r.s[4]), total: N(r.t), win: N(C.win(r.n)) };
    ["sa", "sb", "sc", "sd", "se"].forEach(function (k, i) { v[k] = N(r.s[i]); });
    $("how-text").querySelectorAll("[data-how]").forEach(function (e) { e.textContent = T(e.getAttribute("data-how"), v); });
  }
  /* knop met twee standen: de tekst wisselt, de breedte is die van de langste (data-alt staat er onzichtbaar bij, zie .swap) */
  function swap(id, on, text) { var a = T(text), b = T("back"); $(id).textContent = on ? b : a; $(id).setAttribute("data-alt", on ? a : b); }
  /* "27 en 28 januari" uit de laatste speeldagen; leeg zolang een ervan niet in de kalender staat */
  function lastDays(p) {
    var ts = Object.keys(p.end).map(function (k) { return p.end[k]; }).sort(), dm = function (t) { return date(t, { day: "numeric", month: "long" }); };
    if (ts.some(function (t) { return !t; })) { return ""; }
    ts = ts.filter(function (t, i) { return !i || dm(t) !== dm(ts[i - 1]); });
    var month = date(ts[0], { month: "long" }), same = ts.every(function (t) { return date(t, { month: "long" }) === month; });
    return " (" + ts.map(function (t, i) { return same && i < ts.length - 1 ? date(t, { day: "numeric" }) : dm(t); }).join(T("and")) + ")";
  }
  function drawBonus() {
    var p = proj(), c = mine(), r = row(c);
    if (!p) { bonus = false; }
    $("bonus").hidden = !p; $("season-when").hidden = !p || bonus; $("bonus-note").hidden = !bonus;
    swap("bonus", bonus, "bonus_btn");
    if (!p) { return; }
    var comps = ["cl", "el", "ecl"].filter(function (k) { return k in p.end; }).map(function (k) { return T(k); });
    $("season-when").textContent = T("season_when", { comps: comps.length > 2 ? comps[0] + ", " + comps.slice(1).join(T("and_the")) : comps.join(T("and_the")), when: lastDays(p) });
    var v = r ? { country: name(c), new: place(p.rows[c][1]), old: place(r.sp) } : null;
    $("bonus-note").replaceChildren.apply($("bonus-note"), [r ? el("strong", { text: v.new === v.old ? T("bonus_mine_same", v) : T("bonus_mine", v) }) : "", " " + T("bonus_note_now")]);
  }
  function drawTop() {
    $("stand").replaceChildren(T("stand", { when: date(data.updated, { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) }), data.live ? el("span", { "class": "live", text: T("live") }) : "");
    swap("next", next, "next");
    $("next-note").hidden = !next; $("legend-places").hidden = next;
    $("next-note").textContent = T("next_note", { old: data.labels[0], year: data.year });
    $("tabs").replaceChildren.apply($("tabs"), VIEWS.map(function (v) {
      var b = el("button", { type: "button", "class": "chip", "aria-current": v === view ? "true" : "false", "data-v": v, text: T("t_" + v) });
      b.onclick = function () { show(v, true); };
      return b;
    }));
  }
  function drawAll(move) {
    drawTop(); drawBonus(); drawMine(); drawGames(); drawHow();
    countryOptions($("club-country"), T("all_countries"), $("club-country").value);
    var slides = ["ranking", "season", "clubs"].map(function (v) { return draw(v); });
    if (move) { slides.forEach(function (f) { f(); }); }
  }
  var view = "ranking";
  function show(v, push) {
    view = VIEWS.indexOf(v) >= 0 ? v : "ranking";
    VIEWS.forEach(function (k) { $(k).classList.toggle("is-on", k === view); });
    $("tabs").querySelectorAll("[data-v]").forEach(function (b) { b.setAttribute("aria-current", b.getAttribute("data-v") === view ? "true" : "false"); });
    if (push) { try { history.replaceState(history.state, "", location.pathname + location.search + (view === "ranking" ? "" : "#" + view)); } catch (e) { /* enkel het scherm wisselt */ } }
  }
  $("mine").onchange = function () { pick = this.value; try { localStorage.setItem(KEY, pick); } catch (e) { /* privémodus */ } drawAll(); };
  $("next").onclick = function () { next = !next; drawTop(); drawMine(); draw("ranking")(); };
  $("bonus").onclick = function () { bonus = !bonus; drawBonus(); draw("season")(); };
  ["ranking", "season", "clubs"].forEach(function (v) { $("q-" + v).addEventListener("input", function () { draw(v); }); });
  $("club-country").onchange = function () { draw("clubs"); };
  window.addEventListener("hashchange", function () { show(location.hash.slice(1)); });

  /* -------------------------------------------------------- live: bij het openen, en elke minuut zolang er gespeeld wordt en de tab zichtbaar is */
  function take(d) { if (!C.valid(d) || d.updated < data.updated) { return false; } data = d; drawAll(true); return true; }
  function load() {
    if (busy) { return; }
    busy = true;
    fetch(API, { cache: "no-cache", credentials: "omit" }).then(function (r) { return r.status === 200 ? r.json() : null; }).then(function (d) { if (d && d.updated !== data.updated) { take(d); } }).catch(function () { /* de stand op de pagina blijft */ }).then(function () { busy = false; });
  }
  function due() { return !D.hidden && C.on(data, Date.now() / 1000); }
  setInterval(function () { if (due()) { load(); } }, 60000);
  D.addEventListener("visibilitychange", function () { if (due()) { load(); } });

  /* -------------------------------------------------------- ?-blad */
  var help = $("help"), helpBtn = $("btn-help");
  function placeHelp() { D.body.style.setProperty("--chief-gamebar-h", Math.max(0, Math.ceil($("hdr").getBoundingClientRect().bottom)) + "px"); }
  function openHelp() { placeHelp(); help.hidden = false; helpBtn.setAttribute("aria-expanded", "true"); $("btn-help-close").focus({ preventScroll: true }); }
  function closeHelp() { if (help.hidden) { return; } help.hidden = true; helpBtn.setAttribute("aria-expanded", "false"); helpBtn.focus({ preventScroll: true }); }
  helpBtn.onclick = function () { if (help.hidden) { openHelp(); } else { closeHelp(); } };
  $("btn-help-close").onclick = closeHelp;
  help.addEventListener("click", function (e) { if (e.target === help) { closeHelp(); } });
  window.addEventListener("resize", function () { if (!help.hidden) { placeHelp(); } });
  D.addEventListener("keydown", function (e) { if (e.key === "Escape") { closeHelp(); } });
  $("btn-home").addEventListener("click", function (e) { if (!help.hidden) { e.preventDefault(); closeHelp(); } });

  window.PageLang.on(function () { drawAll(); });
  /* test/console-haak (headless controle) */
  window.ChiefStats = { data: function () { return data; }, take: take, view: function () { return view; } };
  drawAll();
  show(location.hash.slice(1));
  load();
})();
