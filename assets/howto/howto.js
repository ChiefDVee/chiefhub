/* howto.js — how-to-video in de app (2026-12-15). Bron: 00_SCRIPTS/assets/howto/ in de toolbox; byte-identieke kopie per repo,
   enkel via chief-social.command howto-sync (nooit met de hand). Laden via asset_url, met defer.
   Markup (server of statische pagina):
     <div class="chief-howto" data-howto data-mp4 data-poster data-vtt-en data-vtt-nl data-video-lang="nl|en">   de speler, één per pagina
       <button class="chief-howto__btn" data-howto-play><span aria-hidden>▶</span> <span class="chief-howto__label">…</span></button>
     </div>
     <button class="chief-howto__btn" data-howto-open [data-howto-help="btn-help"]>…</button>   elders op de pagina (landing,
                                                         How to play): opent de ?-sheet via de knop met dat id en start de video
   Nul bytes video vóór de tik: het <video>-element (preload="none", poster) ontstaat pas bij een tik en start meteen.
   Taal = <html lang> (MutationObserver, dus de EN|NL-toggle werkt mee). Nederlandse video in het Engels: EN-ondertitels aan +
   de regel "Video in Dutch, English subtitles"; in elke andere combinatie staan de ondertitels uit (wel te kiezen).
   Sheet dicht of pagina verborgen = pauze. Laden mislukt = inline melding + Retry. Geen externe requests; teksten enkel via textContent. */
(function (W) {
  "use strict";
  var D = W.document;
  var T = {
    en: { open: "How it works", note: "Video in Dutch, English subtitles", fail: "Couldn't load the video", retry: "Retry" },
    nl: { open: "Zo werkt het", note: "", fail: "Video laden lukt niet", retry: "Opnieuw" },
    fr: { open: "Comment ça marche", note: "Vidéo en néerlandais", fail: "Impossible de charger la vidéo", retry: "Réessayer" },
    de: { open: "So funktioniert es", note: "Video auf Niederländisch", fail: "Video konnte nicht geladen werden", retry: "Erneut versuchen" }
  };
  var root = null, sheet = null, video = null, note = null, fail = null, painted = null;

  function lang() {
    var l = (D.documentElement.getAttribute("lang") || "en").slice(0, 2).toLowerCase();
    return T[l] ? l : "en";
  }
  function tx(k) { return T[lang()][k]; }
  function el(tag, cls, text) {
    var n = D.createElement(tag);
    if (cls) { n.className = cls; }
    if (text) { n.textContent = text; }
    return n;
  }
  function dutch() { return root.getAttribute("data-video-lang") !== "en"; }
  function playButton() { return root.querySelector("[data-howto-play]"); }

  /* ------------------------------------------------------------ teksten en ondertitels */
  function subtitles() {
    var i, tr, want = lang() === "en" && dutch();
    for (i = 0; video && i < video.textTracks.length; i++) {
      tr = video.textTracks[i];
      tr.mode = want && tr.language === "en" ? "showing" : "disabled";
    }
  }
  function paint() {
    var list = D.querySelectorAll("[data-howto-play] .chief-howto__label, [data-howto-open] .chief-howto__label"), i;
    for (i = 0; i < list.length; i++) { list[i].textContent = tx("open"); }
    note.textContent = dutch() ? tx("note") : "";
    note.hidden = !note.textContent;
    if (fail) { fail.firstChild.textContent = tx("fail"); fail.lastChild.textContent = tx("retry"); }
    if (video) { video.setAttribute("aria-label", tx("open")); }
    if (painted !== lang()) { painted = lang(); subtitles(); }   // zelfde taal opnieuw gezet: de keuze van de kijker blijft
  }

  /* ------------------------------------------------------------ speler */
  function track(code, label) {
    var src = root.getAttribute("data-vtt-" + code), t;
    if (!src) { return; }
    t = el("track");
    t.kind = "subtitles"; t.srclang = code; t.label = label; t.src = src;
    video.appendChild(t);
  }
  function drop() {                                    // speler weg + lopende download stoppen
    var v = video;
    video = null;
    if (!v) { return; }
    v.pause();
    v.removeAttribute("src");
    v.load();
    if (v.parentNode) { v.parentNode.removeChild(v); }
  }
  function failed() {
    drop();
    fail = el("div", "chief-howto__fail");
    fail.setAttribute("role", "alert");
    fail.appendChild(el("p", "chief-howto__msg", tx("fail")));
    var b = el("button", "chief-howto__btn", tx("retry"));
    b.type = "button";
    b.addEventListener("click", play);
    fail.appendChild(b);
    root.insertBefore(fail, note);
  }
  function build() {
    if (fail) { root.removeChild(fail); fail = null; }
    var v = video = el("video", "chief-howto__video");
    v.controls = true;
    v.preload = "none";
    v.setAttribute("playsinline", "");
    v.setAttribute("aria-label", tx("open"));
    v.poster = root.getAttribute("data-poster");
    track("en", "English");
    track("nl", "Nederlands");
    v.addEventListener("loadedmetadata", subtitles);   // Safari kiest zelf een spoor zodra de metadata er is
    v.addEventListener("error", function () { if (video === v) { failed(); } });
    v.src = root.getAttribute("data-mp4");
    playButton().hidden = true;
    root.insertBefore(v, note);
    subtitles();
  }
  function play() {
    var p;
    if (!video) { build(); }
    p = video.play();
    if (p && p.catch) { p.catch(function () { /* geweigerd of onderbroken: de bediening van de speler staat er */ }); }
    if (root.scrollIntoView) { root.scrollIntoView({ block: "nearest" }); }
  }
  function pause() { if (video && !video.paused) { video.pause(); } }
  function open(ev) {                                  // knop buiten de sheet: eerst de ?-sheet open, dan spelen (zelfde tik)
    var help = D.getElementById(ev.currentTarget.getAttribute("data-howto-help") || "btn-help");
    if (sheet && sheet.hidden && help) { help.click(); }
    play();
  }

  function init() {
    var list, i;
    root = D.querySelector("[data-howto]");
    if (!root || note) { return; }
    sheet = root.closest(".chief-sheet");
    note = el("p", "chief-howto__note");
    root.appendChild(note);
    playButton().addEventListener("click", play);
    list = D.querySelectorAll("[data-howto-open]");
    for (i = 0; i < list.length; i++) { list[i].addEventListener("click", open); }
    paint();
    new W.MutationObserver(paint).observe(D.documentElement, { attributes: true, attributeFilter: ["lang"] });
    if (sheet) {
      new W.MutationObserver(function () { if (sheet.hidden) { pause(); } }).observe(sheet, { attributes: true, attributeFilter: ["hidden"] });
    }
    D.addEventListener("visibilitychange", function () { if (D.hidden) { pause(); } });
    W.addEventListener("pagehide", pause);
  }
  if (D.readyState === "loading") { D.addEventListener("DOMContentLoaded", init); } else { init(); }
})(window);
