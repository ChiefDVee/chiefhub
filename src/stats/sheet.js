/* sheet.js — het ?-blad van elke pagina van ChiefStats (startpagina, voetbal, darts). build.py zet het vóór het script van de pagina. */
(function () {
  "use strict";
  if (window.PageLang.leaving()) { return; }
  var D = document;
  function $(id) { return D.getElementById(id); }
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
})();
