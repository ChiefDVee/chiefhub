/* ref-strip.js — herkomst ?ref=<kanaal> (2026-12-18). Links die Chief zelf op een kanaal zet, dragen ?ref=<kanaal>
   (whitelist: 00_SCRIPTS/engines/chiefke_ref_sources.json); de log-analyzer leest hem uit de serverlog. De pagina doet er
   niets mee: geen cookie, geen localStorage, geen invloed op taal, canonical of og:url. Na het laden haalt dit script
   ref (en enkel ref) uit de adresbalk via history.replaceState, zodat een gedeelde link hem niet doorgeeft; andere
   parameters (lang, pl, start, …) blijven byte-identiek en in dezelfde volgorde, de hash blijft.
   build.py zet dit bestand (zonder commentaar) inline: vooraan in LANGBOOT (hub / en /nl/, vóór de taalomleiding),
   vooraan in PAGELANG (Dice/Bingo/Pick/Today + updates) en in het REFSTRIP-blok van qotd/index.html. Nooit in de HTML
   bewerken, enkel hier + build.py draaien. Zelfde gedrag als ChiefRef in base.js (Flask-sites) en tool-lang.js. */
(function (W) {
  try {
    var L = W.location, s = L.search;
    if (!/[?&]ref(=|&|$)/.test(s)) { return; }
    var q = s.replace(/^\?/, "").split("&").filter(function (p) { return p && !/^ref(=|$)/.test(p); });
    W.history.replaceState(W.history.state, "", L.pathname + (q.length ? "?" + q.join("&") : "") + L.hash);
  } catch (e) { /* geen history (oude browser): ref blijft staan, verder geen gevolg */ }
})(window);
