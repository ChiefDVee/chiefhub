#!/usr/bin/python3
# ============================================================
# Script Name : build.py
# Author      : Devriendt Chief
# Datum       : 2026-10-18
# Last Run    : $(date +'%Y-%m-%d %H:%M:%S')
#
# NOTICE: Internal System Chiefbase/Chiefmobile.
# APOCALYPSE WARNING: Apocalypse alert if misconfigured.
# © Devriendt Chief – Private Internal Tool
#
# Genereert de tegels en de JSON-LD in index.html uit apps.json,
# tussen <!-- APPS:START -->/<!-- APPS:END --> en
# <!-- JSONLD:START -->/<!-- JSONLD:END -->, en meta/og/twitter-description (één vaste tekst, max 155,
# niet uit apps.json) tussen <!-- META:START -->/<!-- META:END -->. Statische HTML zodat
# crawlers en AI-fetchers (geen JS) de beschrijvingen zien.
# Idempotent: zelfde apps.json → identieke index.html.
# [2026-11-20] apps.json = {"sections": [{id, title}], "apps": [...]}; elke app heeft een verplicht `section`
# (bekende sectie-id). Volgorde = sectievolgorde, daarbinnen apps.json-volgorde; lege sectie = niet gerenderd.
# JSON-LD volgt dezelfde (getoonde) volgorde.
#
# [2026-11-26] Updates ronde 2: leest LOKAAL alle changelog-JSON's (CHANGELOGS hieronder = de enige plek met de paden,
# ook die in de andere repo's: ../16_CHIEFJINX/… enz.), valideert ze (chief_updates.py, kopie per repo) en schrijft:
#   - index.html tussen <!-- LATEST:START -->/<!-- LATEST:END -->: blok "Latest updates" = max. één entry per spel
#     (de nieuwste; gelijke datum → de eerste in het bestand), datum aflopend (gelijke datum → spelnaam), de LATEST_N
#     bovenste, met spelnaam + link naar de updates-pagina; enkel Engels; geen runtime-requests (statische HTML);
#     [2026-11-26] was eerst de LATEST_N nieuwste entries over alle spellen (één spel kon het blok vullen);
#   - dice/updates/index.html en bingo/updates/index.html ("What's new", Engels zoals het spel) volledig, behalve het
#     footerblok tussen de CHIEF-FOOTER-markers (dat blijft van chief-brand-sync en wordt overgenomen);
#   - in dice/ en bingo/index.html tussen <!-- UPDLINK:START -->/<!-- UPDLINK:END --> (in de ?-sheet): link "What's new" +
#     updates.js met data-latest (bolletje op ?).
#   Ontbreekt of faalt een bronbestand → luid falen (exit 2), ook bij --check.
#
# [2026-11-27] Doelmodus (chiefke-app ronde A): --target chiefke --out <map> [--urlmap <mounts.json>] schrijft een
# VOLLEDIGE kopie van de hub voor www.chiefke.com in <map> (nooit in deze repo): dice/ bingo/ qotd/ → chiefdice/
# chiefbingo/ chiefqotd/, elke product-URL (oud domein) → https://www.chiefke.com/chief<naam>/…, chiefke.com en
# fees.chiefke.com → www.chiefke.com(/chieffees/), root-paden "/dice/" → "/chiefdice/", sitemap.xml → sitemap-hub.xml
# (de app serveert /sitemap.xml als index en /robots.txt zelf). Bron van oud → nieuw = de mountmap van de chiefke-repo
# (standaard ../21_CHIEFKE/chiefke/mounts.json: "origin", "products", "sites"); geen tweede kopie hier.
# Gegenereerde blokken komen uit dezelfde generatie als de Pages-build (kaarten met de nieuwe URL's, zodat ook de
# getoonde host klopt). Schrijven per bestand atomisch; bestanden die niet meer in de uitvoer horen worden gemeld,
# nooit gewist. Zonder --target: exact het gedrag van vroeger (Pages-uitvoer byte-identiek, guard in de chiefke-tests).
# [2026-12-10, ronde E] GitHub Pages is uit: "Pages-modus/-uitvoer/-build" in dit bestand = de bronmodus zonder --target
# (de bestanden in deze repo, bron voor de doelbuild); enkel de doelbuild (--target chiefke) gaat live op www.chiefke.com.
# [2026-11-27, ronde B] Links BINNEN de site zijn in de doelmodus pad-relatief vanaf de root (href/src/action in HTML:
# https://www.chiefke.com/chiefdaily/ → /chiefdaily/), zodat ze op elke host werken (lokaal, www). Enkel
# canonical en <link rel=alternate>, og:*, twitter:*, JSON-LD, sitemaps en de QOTD-deellink (permalink) blijven
# absoluut https://www.chiefke.com/… (guard: 21_CHIEFKE/tests/test_sitebuild.py scant alle HTML van de doelbuild).
# [2026-11-27, ronde C] Productstatus uit de mountmap (products.<n>.status): enkel "live"-producten worden naar
# /chief<naam>/ herschreven. "legacy"-producten (draaien nog op hun oude domein) houden in de doelbuild hun oude URL
# (kaart, getoonde host, Latest updates, JSON-LD) — zo linkt de hub niet naar een 302 en klapt hij in ronde D vanzelf
# om (status → live + deploy = sitebuild). Status ontbreekt of ongeldig = exit 2. Pages-uitvoer ongewijzigd.
# [2026-12-25, nieuwe hub] Eén pagina met vier schermen: de startpagina, #friends, #solo en #help (VIEWS, zelfde ankers in EN en NL). Blokken:
# HEADER (wordmark · 👤 · EN|NL · ?), FRONT (links: vraag + drie knoppen, of voor wie al speelde melding, Verder spelen, dagstand, groep),
# APPS (de vier schermen: tegels per groep, "Met vrienden" in drie stappen, "Alleen", zes antwoorden), LATEST, FOLLOW, ALSO, WHAT, WHY,
# HUBDATA (inline JSON voor de hub-JS) en TODAYCORE (src/today-core.js, byte-identiek met today/index.html). LANGBOOT zet vóór de eerste render
# het scherm en de stand op <html> (view_boot_js); src/hub-running.js toont Verder spelen direct na zijn rijen. Teksten: HUB_TEXT + HUB_TEXT_NL.
# apps.json per app: section, name, url, short, tag, desc, points; plain (gewone naam) op elke kaart behalve ChiefToday; op een tegel ook line
# (≤ LINE_MAX), group (together|solo|table), solo (cards|puzzles|tiles, enkel together + solo), players + play_online (enkel together); "tile": false =
# enkel JSON-LD en sitemap (ChiefToday); alles met tekst ook als *_nl. Een tegel = elke kaart buiten een compacte sectie (sections[].compact: naam in
# "Ook van Chief", blijft in JSON-LD). Volgorde: TILE_ORDER en SOLO_ORDER. together = exact guest_online (chief_social_extra.json, als die lokaal
# bestaat). Optioneel: play_now ("/chief…"-pad dat een gast meteen laat spelen, enige query ?start=1; voedt "Verras me"), continue_key +
# continue_pattern (localStorage-sleutel van een lopend spel + regex op de waarde, die nooit getoond wordt). Elke afwijking → exit 2 (check_tiles).
# In de HTML linkt alles naar de landing; ?start=… staat enkel in data-go en in #hub-data (robots starten geen spel).
# [2026-12-01 og-cachebust] Elke og:image, og:image:secure_url, twitter:image en JSON-LD "image" in elke HTML van de hub
# krijgt ?v=<eerste 10 hex van de sha256 van het beeld> (zelfde schema als chief_assets.file_version / asset_url() van de
# Flask-sites): crawlers (Facebook, X, LinkedIn, Slack) cachen een beeld per URL, een vervangen beeld onder dezelfde
# naam bleef oud. Pad en bestandsnaam blijven; enkel de query. Canonical, og:url en deellinks krijgen nooit ?v=.
# Pages-modus: index.html, dice/bingo/today/qotd en de updates-pagina's (elk HTML-bestand met og:image) → --check
# bewaakt de hash (beeld gewijzigd = stale). Doelmodus: target_files stempelt elk HTML-bestand vóór de URL-herschrijving.
# og_versioner() is ook de stempel van de fees-uitvoer in 21_CHIEFKE/chiefke/sitebuild.py (geen tweede implementatie).
# Beeld ontbreekt of host onbekend → exit 2.
# [2026-12-05, beelden] src/thumbs/<sleutel>.svg (handgemaakt, ChiefTiles/ChiefCards-stijl, kleuren enkel var(--chief-*), geen
# hex/<text>/href/id/externe URL, ≤ THUMB_MAX per stuk) en src/steps/ (de drie tekeningen van "Met vrienden", zelfde controle): build.py zet wat de
# pagina gebruikt als <symbol id="th-<sleutel>"> in één verborgen sprite (THUMBS-markers, ≤ THUMBS_TOTAL_MAX; herhaalde style-attributen → gedeelde
# klassen, share_styles); elk beeld = <svg …><use href="#th-<sleutel>"/></svg> (aria-hidden). Elke tegel heeft verplicht een eigen beeld:
# geen, een onbekend of een dubbel beeld → exit 2 (thumb_duplicates). De groepen en omschrijvingen in src/today-core.js dienen ChiefToday (parse_core).
# [2026-12-05, privacy] Centrale privacyverklaring + gebruiksvoorwaarden: privacy/, terms/, nl/privacy/, nl/terms/
# (index.html) uit src/legal/<doc>.<en|nl>.html (LEGAL_* hieronder; canonical + hreflang en/nl/x-default absoluut op
# https://www.chiefke.com, footerblok van chief-brand-sync blijft staan). --check bewaakt ze mee; ontbrekend fragment → exit 2.
# [2026-12-05, NL-hub /nl/ (P11 fase 1, vervroegd)] build.py schrijft naast index.html (EN, x-default) ook nl/index.html
# (NL) uit DEZELFDE bron (index.html = template: elk gegenereerd blok in de taal van de pagina, relatieve paden ../, footer
# van chief-brand-sync blijft). Eén NL-bron: kaart- en sectieteksten in apps.json (short_nl, tag_nl, desc_nl, points_nl per
# app, title_nl per sectie; verplicht, ontbreekt er één → exit 2, ook met --check: nooit een stille EN-fallback op /nl/);
# alle UI-teksten in HUB_TEXT_NL (zelfde sleutels als HUB_TEXT, anders exit 2); Today-groepen/-items uit
# src/today-core.js ([EN, NL]); Latest updates = de nl-zin uit de changelogs. chief-social leest de NL-sectiekoppen uit
# apps.json (title_nl), niet meer uit een eigen config. Nieuwe blokken: LANGBOOT (taalscript vóór de eerste render: EN-pagina
# met geldige ?lang=nl → /nl/ (vangnet; de dispatcher geeft al een 301), ?lang=en → chiefke.lang=en, geen ?lang= en
# chiefke.lang "nl" → location.replace("/nl/"…); NL-pagina schrijft chiefke.lang=nl; EN|NL-toggle wisselt van URL met hash
# en schrijft chiefke.lang, nooit Accept-Language), HEAD (title, canonical naar zichzelf, hreflang en/nl/x-default,
# og:url/og:title/twitter:title, og:locale) en WHY. Links naar een spel op /nl/ gaan naar zijn NL-adres, anders met lang=nl (lang_url); JSON-LD op /nl/ = NL-omschrijvingen + inLanguage "nl". Manifest blijft één
# (scope /, start_url /: de redirect regelt de taal). ⌂ en wordmark op /nl/privacy/ en /nl/terms/ → /nl/.
# [2026-12-07, beeld per Today-rij] elk item in SOURCES (src/today-core.js) heeft verplicht een thumb-sleutel (6e veld):
# src/thumbs/<sleutel>.svg (hergebruik van het beeld van een tegel) of src/thumbs/today/<sleutel>.svg (enkel voor rijen). Zonder
# sleutel of zonder bestand → exit 2 (ook --check). src/thumbs/today/daily-<kind>.svg = byte-identieke kopie van
# 20_CHIEFLETTERS/chiefletters/web/static/daily/thumbs/<kind>.svg (enige bron, nooit met de hand): een gewone build kopieert
# ze als de bron lokaal bestaat, --check vergelijkt ze dan (verschil → exit 2); --target leest enkel de kopieën (op PA
# mag een nieuwere chiefletters de hub-build niet breken). today/index.html heeft een eigen sprite (THUMBS-markers,
# enkel de item-thumbs). Sprite-budget THUMBS_TOTAL_MAX 50 → 72 KB.
# [2026-12-09, ChiefPick] pick/ = statische hub-site zoals dice/today (eigen pagina in CHANGELOGS, tweetalig via BILINGUAL).
# [2026-12-10, geen dev-commentaar] De inline CSS/JS van de gegenereerde pagina's komt uit src/ en wordt in de UITVOER
# ontdaan van commentaar (strip_js/strip_css; bronbestanden blijven ongemoeid): TODAYCORE (src/today-core.js), HUBCSS +
# HUBJS (src/hub.css, src/hub.js en src/hub-running.js → index.html + nl/index.html), PAGECSS + PAGEJS (src/today-page.css/.js → today/).
# Gestript: /* … */ buiten strings/regex/template literals (/*! … */ blijft) en // enkel als volledige regel (nooit // midden
# in een regel). De today-core-check vergelijkt met de gestripte bron (zelfde functie). Guard: tests/test_hub_no_dev_comments.py.
# [2026-12-15, volglinks] FOLLOW-blok: drie links naar de Chiefke-kanalen (Facebook,
# YouTube, TikTok; FOLLOW). Enkel gewone <a href>, geen embeds, widgets,
# logo's of parameters in de URL ("No tracking" moet waar blijven). ALSO_EXTERNAL = externe pills achteraan in "Also by Chief"
# (nu enkel THE INVISIBLE SYSTEM): bewust NIET in apps.json (dat voedt chief-social, hub-post en JSON-LD). Geen naam,
# geen https:// of een query in een van beide tabellen → exit 2, ook met --check (check_links).
# [2026-12-16, NL-adres van een statische pagina] Een sites-regel met "langs": ["en", "nl"] in mounts.json (dice, bingo, pick, today) →
# build.py maakt naast <map>/index.html (EN, de bron, met de hand bewerkt) ook <map>/nl/index.html en <map>/nl/updates/index.html
# (volledig gegenereerd, nooit met de hand). Eén tekstbron per pagina: <script type="application/json" id="i18n">{"en": {…},
# "nl": {…}}</script>; de browser (src/page-lang.js, inline in het PAGELANG-blok) en build.py lezen hetzelfde blok. build.py vult
# data-i18n (tekst), data-i18n-aria|title|ph|hint|empty (attributen) en data-lang-href (adres) in de taal van de pagina in, zodat
# de HTML ook zonder JS klopt, en schrijft het HEADMETA-blok (title, description, canonical, hreflang, og, twitter). Andere
# sleutels of {plaatshouders} in één taal, een lege tekst, een onbekende sleutel in de markup of in T("…"), geen meta_title of
# meta_desc, of langs zonder i18n-blok (en omgekeerd) → exit 2 met de sleutel. Nieuwe pagina (Pick, Today) → stappen in
# 06_NOTES/SCRIPTS/CHIEFS_CHIEFHUB_COMMAND.md.
# [2026-12-20, P45] short/short_nl zegt wat het spel eigen maakt en begint nooit met het woord van de eigen tag
# (check_short → exit 2). Latest updates: zelfde datum + zelfde tekst in de taal van de pagina = één nieuwtje met alle spelnamen,
# pas daarna LATEST_N (latest_entries).
# [2026-12-28, toolspagina] /tools/ en /nl/tools/ (tools_pages): grote tegels met uitleg voor de tools in TOOL_ORDER, alles uit apps.json (plain, desc,
# points, thumb), CSS in src/tools.css. Een app uit TOOL_SECTIONS (bitcoin, tools) die niet in TOOL_ORDER staat, of een tool zonder thumb → exit 2
# (check_tools). De startpagina linkt ernaar onder "Ook van Chief" en houdt haar eigen sprite (used_thumbs: enkel tegels en stappen).
# Gebruik : /usr/bin/python3 build.py [--check]
#           /usr/bin/python3 build.py --target chiefke --out <map> [--urlmap <pad>] [--check]
#           --check = enkel controleren of index.html, het Latest-blok, de UPDLINK-blokken en de updates-pagina's
#           up-to-date zijn (met --target: of <map> exact de doeluitvoer bevat)
# Exit    : 0 = ok/up-to-date, 1 = --check: iets verouderd,
#           2 = apps.json, markers, een changelog of de urlmap ongeldig/ontbrekend, of usage
# ============================================================
import datetime
import hashlib
import html
import json
import os
import re
import sys
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chief_updates  # noqa: E402  (kopie per repo, zelfde inhoud)

APPS_JSON = os.path.join(HERE, "apps.json")
INDEX = os.path.join(HERE, "index.html")
INDEX_NL = os.path.join(HERE, "nl", "index.html")      # [2026-12-05] NL-hub /nl/, gegenereerd uit index.html
HUB_LANGS = ("en", "nl")
HUB_SRC_ORIGIN = "https://www.chiefke.com"             # [ronde E] canonical/og/JSON-LD-basis = www (geen Pages meer)
HUB_PATH = {"en": "/", "nl": "/nl/"}
HUB_LOCALE = {"en": "en_US", "nl": "nl_BE"}
PAGE_TITLE = {"en": "Chiefke — free games & daily puzzles", "nl": "Chiefke — gratis spellen & dagpuzzels"}
# [2026-11-27 hubnav] hub-PWA: manifest.webmanifest (gegenereerd, --check bewaakt hem) met id/scope/start_url "/", zodat
# een geïnstalleerde chiefke.com alle spellen in hetzelfde venster opent. Kleuren = --chief-bg uit de brand-sync-kopie
# van de tokens (nooit een getypte hex); iconen = de bestaande hub-set (chief_icon_engine.py --site hub, 192/512
# maskable-safe). Elk spel houdt zijn eigen manifest met scope = eigen pad (/chief<spel>/).
MANIFEST = os.path.join(HERE, "manifest.webmanifest")
TOKENS = os.path.join(HERE, "assets", "brand", "chief-tokens.css")
MANIFEST_NAME = "Chief"
MANIFEST_ICONS = (("icon-192.png", "192x192"), ("icon-512.png", "512x512"))
REQUIRED = ("name", "section", "short", "url", "tag", "category", "desc", "points")
REQUIRED_NL = ("short_nl", "tag_nl", "desc_nl", "points_nl")   # [2026-12-05] NL-hub: verplicht, geen EN-fallback
SECTION_ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
# [2026-11-21] Eén vaste beschrijving voor <meta name="description">, og:description én twitter:description,
# max META_MAX tekens (Google/WhatsApp kappen ±155 af). Bewust NIET uit apps.json: groeit niet mee met nieuwe apps.
# [2026-12-01] tijdloos (geen app-namen/aantallen); was "Small tools, no accounts, no strings: free card games, …"
# [2026-12-05, P7] "No app" → "No app store": de spellen installeren zich wél als app (PWA), enkel niet via een store.
META_DESCRIPTION = ("Free card, word, dice and logic games plus daily puzzles in your browser. "
                    "No app store, no account.")
# NL-tegenhanger: meta/og/twitter-description van /nl/ (NL-hub, 2026-12-05)
META_DESCRIPTION_NL = ("Gratis kaart-, woord-, dobbel- en logicaspellen plus dagpuzzels in je browser. "
                       "Geen app store, geen account.")
NAME_PREFIX = "Chief"
META_DESC = {"en": META_DESCRIPTION, "nl": META_DESCRIPTION_NL}
META_MAX = 155
# [2026-11-26] Changelogs: (id, spelnaam, pad t.o.v. 14_CHIEFHUB, updates-URL, eigen pagina op chiefke.com of None).
# Eén config voor alle paden; tie-break bij gelijke datum in "Latest updates" = spelnaam (niet deze volgorde).
CHANGELOGS = (
    ("jinx", "ChiefJINX", "../16_CHIEFJINX/chiefjinx/web/changelog/jinx.json", "https://www.chiefke.com/chiefjinx/updates/", None),
    ("yatzy", "ChiefYatzy", "../17_CHIEFYATZY/chiefyatzy/web/changelog/yatzy.json", "https://www.chiefke.com/chiefyatzy/updates/", None),
    ("pairs", "ChiefPairs", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/pairs.json", "https://www.chiefke.com/chiefpairs/updates/", None),
    ("rami", "ChiefRami", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/rami.json", "https://www.chiefke.com/chieframi/updates/", None),
    ("mahjong", "ChiefMahjong", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/mahjong.json",
     "https://www.chiefke.com/chiefmahjong/updates/", None),
    ("solitaire", "ChiefSolitaire", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/solitaire.json",
     "https://www.chiefke.com/chiefsolitaire/updates/", None),
    ("hearts", "ChiefHearts", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/hearts.json",
     "https://www.chiefke.com/chiefhearts/updates/", None),
    ("kingen", "ChiefKingen", "../18_CHIEFSHUFFLE/chiefshuffle/web/changelog/kingen.json",
     "https://www.chiefke.com/chiefkingen/updates/", None),
    ("words", "ChiefWords", "../20_CHIEFLETTERS/chiefletters/web/changelog/words.json", "https://www.chiefke.com/chiefwords/updates/", None),
    ("daily", "ChiefDaily", "../20_CHIEFLETTERS/chiefletters/web/changelog/daily.json", "https://www.chiefke.com/chiefdaily/updates/", None),
    ("count", "ChiefCount", "../09_CHIEFCOUNT/changelog/count.json", "https://www.chiefke.com/chiefcount/updates/", None),
    # [2026-11-30] chiefpuzzle ronde 2: geen oud domein → meteen de chiefke-URL (doelbuild maakt hem pad-relatief)
    ("bits", "ChiefBits", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/bits.json", "https://www.chiefke.com/chiefbits/updates/", None),
    ("stars", "ChiefStars", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/stars.json",
     "https://www.chiefke.com/chiefstars/updates/", None),
    ("six", "ChiefSix", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/six.json", "https://www.chiefke.com/chiefsix/updates/", None),
    ("nine", "ChiefNine", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/nine.json", "https://www.chiefke.com/chiefnine/updates/", None),
    ("code", "ChiefCode", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/code.json", "https://www.chiefke.com/chiefcode/updates/", None),
    ("dice", "ChiefDice", "changelog/dice.json", "https://www.chiefke.com/chiefdice/updates/", "dice"),
    ("bingo", "ChiefBingo", "changelog/bingo.json", "https://www.chiefke.com/chiefbingo/updates/", "bingo"),
    ("today", "ChiefToday", "changelog/today.json", "https://www.chiefke.com/chieftoday/updates/", "today"),
    ("pick", "ChiefPick", "changelog/pick.json", "https://www.chiefke.com/chiefpick/updates/", "pick"),    # [2026-12-09] tool, EN|NL
    ("score", "ChiefScore", "changelog/score.json", "https://www.chiefke.com/chiefscore/updates/", "score"),  # [2026-12-30] scorebladen
    ("stats", "ChiefStats", "changelog/stats.json", "https://www.chiefke.com/chiefstats/updates/", "stats"),  # [2026-12-30] landenranking
)
# [2026-11-28] ChiefToday is tweetalig (EN|NL, gedeelde chiefke.lang): zijn updates-pagina en de UPDLINK in de ?-sheet krijgen
# beide talen in de server-HTML ([data-l="en"|"nl"], updates.css kiest via <html lang>) + EN|NL-toggle. [2026-12-16] dice/bingo
# horen hier NIET in: zij hebben een eigen NL-adres (langs in mounts.json, zie page_langs) en nemen page-lang.js. Taalregel = die van de sites: geldige ?lang= > localStorage
# chiefke.lang > en; title/description/canonical/og blijven Engels.
BILINGUAL = frozenset()   # [2026-12-16, ronde 3b] today + pick hebben nu een eigen NL-adres (langs) en nemen page-lang.js zoals dice/bingo
# window.ChiefHubI18n = {lang(), setLang()} voor updates.js (data-i18n) op de tweetalige updates-pagina's
LANG_JS = ('window.ChiefHubI18n=(function(){var K="chiefke.lang",cur="en";function ok(v){return v==="en"||v==="nl"}'
           'var u=null;try{var m=/[?&]lang=([^&#]*)/.exec(location.search);u=m?decodeURIComponent(m[1]):null}catch(e){}'
           'if(ok(u)){cur=u;try{localStorage.setItem(K,u)}catch(e){}}else{try{var s=localStorage.getItem(K);if(ok(s))cur=s}catch(e){}}'
           # [2026-12-07] aria-labels volgen de taal: EN in aria-label, NL in data-aria-nl (bi_aria)
           'function A(){document.querySelectorAll("[data-aria-nl]").forEach(function(e){if(!e.dataset.ariaEn)'
           'e.dataset.ariaEn=e.getAttribute("aria-label");e.setAttribute("aria-label",cur==="nl"?e.dataset.ariaNl:e.dataset.ariaEn)})}'
           'document.documentElement.lang=cur;document.addEventListener("DOMContentLoaded",A);'
           'return{lang:function(){return cur},setLang:function(l){if(!ok(l))return;cur=l;'
           'try{localStorage.setItem(K,l)}catch(e){}document.documentElement.lang=l;A();'
           'try{if(/[?&]lang=/.test(location.search))history.replaceState(history.state,"",location.pathname+'
           'location.search.replace(/([?&]lang=)[^&#]*/,"$1"+l)+location.hash)}catch(e){}}}})();')
LATEST_N = 6   # [2026-12-15, P21] 5 → 6 (hub v2, 2026-11-30: 5)
# ---------------------------------------------------------------------- hub v2 fase 1 (2026-11-30)
TODAY_CORE = os.path.join(HERE, "src", "today-core.js")     # enige bron van de dailies (SOURCES, streak, ophalen)
TODAY_PAGE = os.path.join(HERE, "today", "index.html")
# [2026-12-10] inline CSS/JS van de gegenereerde pagina's: bron in src/, uitvoer zonder commentaar (strip_js/strip_css)
INLINE_SOURCES = {"HUBCSS": ("style", os.path.join(HERE, "src", "hub.css")),
                  "HUBJS": ("script", os.path.join(HERE, "src", "hub.js")),
                  "PAGECSS": ("style", os.path.join(HERE, "src", "today-page.css")),
                  "PAGEJS": ("script", os.path.join(HERE, "src", "today-page.js")),
                  "HOFJS": ("script", os.path.join(HERE, "src", "today-hof.js")),
                  "TOOLSCSS": ("style", os.path.join(HERE, "src", "tools.css")),
                  "SCORECSS": ("style", os.path.join(HERE, "src", "score", "score.css")),
                  "SCOREJS": ("script", os.path.join(HERE, "src", "score", "score.js")),
                  "STATSCSS": ("style", os.path.join(HERE, "src", "stats", "stats.css")),
                  "STATSJS": ("script", os.path.join(HERE, "src", "stats", "stats.js")),
                  "SHEETJS": ("script", os.path.join(HERE, "src", "stats", "sheet.js")),
                  "STARTCSS": ("style", os.path.join(HERE, "src", "stats", "start", "start.css")),
                  "DARTSCSS": ("style", os.path.join(HERE, "src", "stats", "darts", "darts.css")),
                  "DARTSJS": ("script", os.path.join(HERE, "src", "stats", "darts", "darts.js"))}
HUB_TODAY_TIMEOUT_MS = 2500     # Today-blok op de hub: harde bovengrens per bron (ChiefToday zelf: 8 s)
CONTINUE_MAX = 3
# [2026-12-25] De tegels. Volgorde op één plek: TILE_ORDER (startpagina en "Met vrienden") en SOLO_ORDER (scherm Alleen); een spel in apps.json dat
# hier ontbreekt (of omgekeerd) = exit 2. Een spel dat enkel Nederlands is (langs ["nl"] in mounts.json) staat op de Engelse hub als laatste van zijn groep.
GROUPS = ("together", "solo", "table")       # apps[].group; together = exact guest_online (check_together)
SOLO = ("cards", "puzzles", "tiles")         # apps[].solo
TILE_ORDER = {
    "together": ("ChiefKingen", "ChiefHearts", "ChiefRami", "ChiefJINX", "ChiefYatzy", "ChiefWords", "ChiefPairs"),
    "solo": ("ChiefSolitaire", "ChiefMahjong", "ChiefDaily", "ChiefBits", "ChiefStars", "ChiefSix", "ChiefNine", "ChiefCode"),
    "table": ("ChiefDice", "ChiefBingo", "ChiefPick", "ChiefScore"),
}
SOLO_ORDER = {
    "cards": ("ChiefSolitaire", "ChiefKingen", "ChiefHearts", "ChiefRami", "ChiefJINX", "ChiefPairs"),
    "puzzles": ("ChiefDaily", "ChiefBits", "ChiefStars", "ChiefSix", "ChiefNine", "ChiefCode"),
    "tiles": ("ChiefMahjong", "ChiefYatzy", "ChiefWords"),
}
# [2026-12-28] De toolspagina /tools/: welke tools, in deze volgorde (check_tools). Droge quotes en The Invisible System staan er bewust niet op.
TOOL_ORDER = ("ChiefPick", "ChiefScore", "ChiefStats", "ChiefStats Darts", "ChiefMix", "ChiefDCA", "ChiefFees", "ChiefCount")
TOOL_SECTIONS = ("bitcoin", "tools")         # elke app uit deze secties hoort in TOOL_ORDER
GROUP_ID = {"together": "together", "solo": "alone", "table": "table"}       # id van de groep op de startpagina (#solo is het scherm)
OLD_ANCHORS = {"together": ("cards", "words", "board"), "solo": ("puzzles",), "table": ("dice",)}      # ankers van de vroegere secties (redirects)
VIEWS = ("friends", "solo", "help")          # de schermen naast de startpagina = ankers, gelijk in beide talen
LINE_MAX = 17                                # tekens van line/line_nl: past op één lijn van een tegel
TILE_FIELDS = ("line", "line_nl", "group", "solo", "players", "play_online")
GONE_FIELDS = ("tags", "in_rails", "cta", "cta_nl")
GROUPS_MAX = 3                               # groepen op de groepskaart
TODAY_PATH = "/chieftoday/"      # ChiefToday = alle dailies samen: de enige app zonder tegel buiten de compacte secties ("tile": false)
GUEST_ONLINE_REL = "../00_SCRIPTS/engines/chief_social_extra.json"     # bron van guest_online, relatief aan CHANGELOG_BASE
RUNNING_SRC = os.path.join(HERE, "src", "hub-running.js")              # Verder spelen: inline direct na de rijen
# [2026-11-30, play now random] enige toegelaten query = "?start=1" (directe start op de spellanding), aan het einde
PLAY_NOW_RE = re.compile(r"^/chief[a-z0-9-]+/[A-Za-z0-9/_.=&-]*(\?start=1)?$")
CONTINUE_KEY_RE = re.compile(r"^chief[a-z0-9]+\.[a-z0-9_]+$")
CONTINUE_KEY_DENY = re.compile(r"family|code|token|profile|nick|room|dev|session|auth", re.I)
CONTINUE_PATTERN_RE = re.compile(r"^\^\[[A-Za-z0-9-]+\]\{\d{1,2},\d{1,2}\}\$$")   # bv. ^[a-z0-9]{6,32}$ (JS + Python)
# Alle zichtbare hubteksten op één plek, letterlijk uit de goedgekeurde schets (2026-12-25); {n} = het aantal dagpuzzels (dailies.json, build.py),
# andere {plaatshouders} vult build.py (spelers) of hub.js in. Enkel wat een gast kan, "online" enkel bij de spellen in guest_online, geen merknamen.
# group_only = de enige plaats die zegt dat een lid nu altijd een groepstafel maakt (met gasten via de link). rooms_* = spellen en open kamers van mijn groepen.
HUB_TEXT = {
    "me_label": "Your profile",
    "lang_label": "Language",
    "help_label": "How does it work?",
    "hero_line1": "Free games.",
    "hero_line2": "No account needed.",
    "hero_lead": "Cards, words, dice and puzzles. Right in your browser.",
    "how_title": "How do you want to play?",
    "friends": "With friends",
    "friends_sub": "Send a link, play and chat together",
    "solo": "Solo",
    "solo_sub": "Against bots, start right away",
    "today": "Today's puzzles",
    "today_new": "{n} new ones every day",
    "pick_title": "Or pick a game yourself",
    "all_title": "All games",
    "g_together": "Together or against bots",
    "g_together_sub": "All of them online too, with table chat",
    "g_solo": "On your own",
    "g_solo_sub": "New puzzles every day, or free play",
    "g_table": "Around the table",
    "g_table_sub": "Handy when you're sitting together",
    "w_friends": "With friends?",
    "w_friends_sub": "Open a room and send the link. They only type their name.",
    "w_today_sub": "{n} new ones every day, the same for everyone.",
    "random": "No idea? Surprise me",
    "random_sub": "We pick a game and you start right away.",
    "random_short": "Surprise me",
    "random_short_sub": "No idea? We pick.",
    "back": "Back",
    "close": "Close",
    "friends_lead": "Everyone on their own phone, tablet or computer.",
    "step1": "Pick a game",
    "step1_sub": "Type your name and open a room.",
    "step2": "Send the link",
    "step2_sub": "They tap it and type their name. That's all.",
    "step3": "Play and chat together",
    "step3_sub": "Not enough people? Add bots.",
    "no_account": "Nobody needs an account.",
    "group_only": "You play with your group. Anyone who isn't in it yet taps your link and just types a name.",
    "which": "Which game?",
    "one_device": "Sitting together?",
    "one_device_sub": "Most games also work on one device, taking turns.",
    "players": "{a} players",
    "players_range": "{a} to {b} players",
    "grp_title": "Do you play together often?",
    "grp_text": "With a free profile you can make a group. Your tables and results stay, and you can chat between games too. A name is enough, and it's optional.",
    "grp_text_profile": "Make a group and invite them with a link. Your tables and results stay, and you can chat between games too.",
    "grp_profile": "Make a profile",
    "grp_new": "Make a group",
    "grp_what": "What is a group?",
    "grp_members": "{n} members",
    "grp_member1": "1 member",
    "grp_family": "Family",
    "grp_chat": "Chat",
    "grp_invite": "Invite someone",
    "who": "Who are you playing with?",
    "play": "Play together",
    "rooms_none": "No game going on right now",
    "rooms_with": "with {names}",
    "rooms_turn": "your turn",
    "rooms_own": "{game} · your room is waiting for players",
    "rooms_open": "Open",
    "rooms_line": "{game} · {host} is waiting · {n} free",
    "rooms_join": "Join",
    "solo_lead": "Pick a game and start. No other people needed.",
    "s_cards": "Cards",
    "s_cards_sub": "Solitaire on your own, the rest against bots",
    "s_puzzles": "Puzzles",
    "s_puzzles_sub": "New every day, or free play",
    "s_tiles": "Tiles and letters",
    "s_tiles_sub": "On your own or against bots",
    "t_today": "Today",
    "t_today_sub": "{n} new puzzles",
    "bots_note": "Too strong or too weak? In every game you choose how good the bots are.",
    "help_lead": "Six questions, six short answers",
    "q1": "Does it cost anything?",
    "a1": "No. No ads, no subscription, nothing to install.",
    "q2": "Do I need an account?",
    "a2": "No. You can play right away, also together with friends. If you want to keep your results, there is a free profile: a name is enough, no email or password.",
    "q3": "How do I play with friends?",
    "a3": "Tap With friends, pick a game and send the link. They tap it, type their name and sit at your table.",
    "q4": "Can we chat too?",
    "a4": "Yes. Every online table has 💬. In a group you can chat even when nobody is playing.",
    "q5": "What is a group?",
    "a5": "The people you always play with, with your own stats and chat. A room is one table of one game. If you are in more than one group, you choose who to play with each time.",
    "q6": "I don't know the rules",
    "a6": "Every game has its own ? with the rules, and usually a short video too.",
    "help_friends": "Play with friends",
    "help_solo": "Play solo",
    "help_all": "Show all games",
    "again_title": "Continue playing",
    "again_go": "Continue",
    "today_done": "{k} of {m} done",
    "today_all": "All {m} done ✓",
    "today_streak": "{n} days in a row",
    "today_streak1": "1 day in a row",
    "new_title": "Start something new",
    "latest_title": "Latest news",
    "follow_title": "Follow Chiefke",
    "also_title": "Also by Chief",
    "tools_link": "All tools explained →",
    "what_title": "What is what? Every game in short",
    "why_title": "Why these exist",
    "why_p1": "Everyone I know — me included — was going mad from the ads. Pop-ups, banners, \"watch this video to continue\", \"create an account first\". Just to roll some dice or play a game of cards.",
    "why_p2": "So I built my own. Some started as games for my daughter, some as tools I needed myself. I put them online because sooner or later everybody runs into ad rage, so you might as well use them too.",
    "why_p3": "No ads. No required account. No trackers. Only the data needed to make things work — there's nothing here worth harvesting anyway. Free, and they stay free. That's the whole business model.",
}
# [2026-12-05, NL-hub /nl/] De enige NL-bron voor de UI-teksten; zelfde sleutels als HUB_TEXT (anders exit 2). Tegel- en sectieteksten: apps.json (*_nl).
HUB_TEXT_NL = {
    "me_label": "Jouw profiel",
    "lang_label": "Taal",
    "help_label": "Hoe werkt het?",
    "hero_line1": "Gratis spelletjes.",
    "hero_line2": "Geen account nodig.",
    "hero_lead": "Kaarten, woorden, dobbelstenen en puzzels. Meteen in je browser.",
    "how_title": "Hoe wil je spelen?",
    "friends": "Met vrienden",
    "friends_sub": "Stuur een link, speel en chat samen",
    "solo": "Alleen",
    "solo_sub": "Tegen bots, je begint meteen",
    "today": "Puzzels van vandaag",
    "today_new": "Elke dag {n} nieuwe",
    "pick_title": "Of kies zelf een spel",
    "all_title": "Alle spellen",
    "g_together": "Samen of tegen bots",
    "g_together_sub": "Allemaal ook online, met chat aan tafel",
    "g_solo": "Op je eentje",
    "g_solo_sub": "Elke dag nieuwe puzzels, of vrij spelen",
    "g_table": "Voor aan tafel",
    "g_table_sub": "Handig als jullie samen zitten",
    "w_friends": "Met vrienden?",
    "w_friends_sub": "Open een kamer en stuur de link door. Zij typen enkel hun naam.",
    "w_today_sub": "Elke dag {n} nieuwe, voor iedereen dezelfde.",
    "random": "Geen idee? Verras me",
    "random_sub": "We kiezen een spel en je begint meteen.",
    "random_short": "Verras me",
    "random_short_sub": "Geen idee? Wij kiezen.",
    "back": "Terug",
    "close": "Sluiten",
    "friends_lead": "Ieder op zijn eigen gsm, tablet of computer.",
    "step1": "Kies een spel",
    "step1_sub": "Typ je naam en open een kamer.",
    "step2": "Stuur de link",
    "step2_sub": "Zij tikken erop en typen hun naam. Meer is het niet.",
    "step3": "Speel en chat samen",
    "step3_sub": "Te weinig volk? Zet er bots bij.",
    "no_account": "Niemand heeft een account nodig.",
    "group_only": "Jij speelt met je groep. Wie er nog niet bij is, tikt op je link en typt enkel een naam.",
    "which": "Welk spel?",
    "one_device": "Zit je samen?",
    "one_device_sub": "De meeste spellen gaan ook op één toestel, om beurten.",
    "players": "{a} spelers",
    "players_range": "{a} tot {b} spelers",
    "grp_title": "Spelen jullie vaker samen?",
    "grp_text": "Met een gratis profiel maak je een groep. Dan blijven jullie tafels en uitslagen staan en chatten jullie ook tussendoor. Een naam volstaat, en het moet niet.",
    "grp_text_profile": "Maak een groep en nodig hen uit met een link. Dan blijven jullie tafels en uitslagen staan en chatten jullie ook tussendoor.",
    "grp_profile": "Maak een profiel",
    "grp_new": "Maak een groep",
    "grp_what": "Wat is een groep?",
    "grp_members": "{n} leden",
    "grp_member1": "1 lid",
    "grp_family": "Familie",
    "grp_chat": "Chat",
    "grp_invite": "Nodig iemand uit",
    "who": "Met wie speel je?",
    "play": "Speel samen",
    "rooms_none": "Nu geen spel bezig",
    "rooms_with": "met {names}",
    "rooms_turn": "jouw beurt",
    "rooms_own": "{game} · jullie kamer wacht nog op spelers",
    "rooms_open": "Openen",
    "rooms_line": "{game} · {host} wacht · {n} vrij",
    "rooms_join": "Doe mee",
    "solo_lead": "Kies een spel en begin. Andere mensen zijn niet nodig.",
    "s_cards": "Kaarten",
    "s_cards_sub": "Patience op je eentje, de rest tegen bots",
    "s_puzzles": "Puzzels",
    "s_puzzles_sub": "Elke dag nieuw, of vrij spelen",
    "s_tiles": "Stenen en letters",
    "s_tiles_sub": "Op je eentje of tegen bots",
    "t_today": "Vandaag",
    "t_today_sub": "{n} nieuwe puzzels",
    "bots_note": "Te sterk of te slap? Bij elk spel kies je zelf hoe goed de bots zijn.",
    "help_lead": "Zes vragen, zes korte antwoorden",
    "q1": "Kost het iets?",
    "a1": "Nee. Geen reclame, geen abonnement, niets te installeren.",
    "q2": "Heb ik een account nodig?",
    "a2": "Nee. Je speelt meteen, ook samen met vrienden. Wil je je uitslagen bewaren, dan is er een gratis profiel: een naam volstaat, zonder e‑mail of wachtwoord.",
    "q3": "Hoe speel ik met vrienden?",
    "a3": "Tik op Met vrienden, kies een spel en stuur de link door. Zij tikken erop, typen hun naam en zitten aan je tafel.",
    "q4": "Kunnen we ook chatten?",
    "a4": "Ja. Aan elke online tafel staat 💬. In een groep chat je ook als er niemand speelt.",
    "q5": "Wat is een groep?",
    "a5": "Je vaste speelmaten, met een eigen stand en chat. Een kamer is één tafel van één spel. Zit je in meer dan één groep, dan kies je telkens met wie je speelt.",
    "q6": "Ik ken de regels niet",
    "a6": "Elk spel heeft zijn eigen ? met de regels, en meestal ook een korte video.",
    "help_friends": "Speel met vrienden",
    "help_solo": "Speel alleen",
    "help_all": "Toon alle spellen",
    "again_title": "Verder spelen",
    "again_go": "Verder",
    "today_done": "{k} van {m} klaar",
    "today_all": "Alle {m} klaar ✓",
    "today_streak": "{n} dagen op rij",
    "today_streak1": "1 dag op rij",
    "new_title": "Iets nieuws beginnen",
    "latest_title": "Laatste nieuwtjes",
    "follow_title": "Volg Chiefke",
    "also_title": "Ook van Chief",
    "tools_link": "Alle tools, met uitleg →",
    "what_title": "Wat is wat? Elk spel in het kort",
    "why_title": "Waarom deze spellen bestaan",
    "why_p1": "Iedereen die ik ken, ikzelf incluis, werd gek van de advertenties. Pop-ups, banners, \"bekijk deze video om verder te gaan\", \"maak eerst een account aan\". Gewoon om wat dobbelstenen te gooien of een spelletje kaart te spelen.",
    "why_p2": "Dus maakte ik ze zelf. Sommige begonnen als spelletjes voor mijn dochter, andere als tools die ik zelf nodig had. Ik zette ze online, want vroeg of laat krijgt iedereen er genoeg van, dus gebruik ze gerust ook.",
    "why_p3": "Geen advertenties. Geen verplicht account. Geen trackers. Enkel de gegevens die nodig zijn om alles te laten werken — er valt hier toch niets te rapen. Gratis, en dat blijft zo. Dat is het hele verdienmodel.",
}
HUB_TEXTS = {"en": HUB_TEXT, "nl": HUB_TEXT_NL}
# teksten die hub.js zelf nodig heeft (#hub-data); al de rest staat in de HTML
JS_TEXTS = ("today_new", "today_done", "today_all", "today_streak", "today_streak1", "group_only", "grp_text_profile", "grp_new", "grp_members",
            "grp_member1", "grp_family", "grp_chat", "grp_invite", "who", "play", "rooms_none", "rooms_line", "rooms_join", "rooms_with", "rooms_turn", "rooms_own", "rooms_open", "again_go")
# [2026-12-15] Chiefke-kanalen onderaan: (naam, URL). Zelfde URL's als de volgrij in de footer (brand-sync).
FOLLOW = (
    ("Facebook", "https://www.facebook.com/playchiefgames"),
    ("YouTube", "https://www.youtube.com/@playchiefgames"),
    ("TikTok", "https://www.tiktok.com/@playchiefgames"),
)
# [2026-12-15] externe pills achteraan in de rij "Ook van Chief", nooit in apps.json
ALSO_EXTERNAL = (
    {"name": "The Invisible System", "url": "https://www.youtube.com/@invisiblesystemai"},
)
PLAIN_HTTPS_RE = re.compile(r"^https://[a-z0-9.-]+/[^?#\s]*$")     # gewone link: https, geen query of anker
STEPS_DIR = os.path.join(HERE, "src", "steps")           # [2026-12-25] de drie tekeningen van "Met vrienden", zelfde controle als de spelbeelden
STEPS = ("step-pick", "step-link", "step-play")
THUMBS_DIR = os.path.join(HERE, "src", "thumbs")
THUMB_MAX = 6 * 1024              # bytes per bronbestand
ROW_THUMBS_DIR = os.path.join(THUMBS_DIR, "today")       # [2026-12-07] beelden die enkel een Today-rij gebruikt
DAILY_THUMB_PREFIX = "daily-"                            # daily-<kind>.svg = kopie uit chiefletters (DAILY_THUMBS_REL)
DAILY_THUMBS_REL = "../20_CHIEFLETTERS/chiefletters/web/static/daily/thumbs"     # relatief aan CHANGELOG_BASE
THUMBS_TOTAL_MAX = 72 * 1024      # bytes voor de volledige inline sprite (2026-12-07: 50 → 72 KB, beeld per Today-rij)
THUMB_VIEWBOX = "0 0 96 64"
THUMB_KEY_RE = re.compile(r"^[a-z][a-z0-9-]*$")
THUMB_HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s">' % THUMB_VIEWBOX
DAILY_THUMB_HEAD = '<svg viewBox="%s">' % THUMB_VIEWBOX   # chiefletters-vorm: geen xmlns, kleuren als attribuut (CSP daar)
GROUP_DESC_MAX = 40
ITEM_DESC_MAX = 30
ICONS = {   # lijniconen, viewBox 24×24
    "friends": '<circle cx="9" cy="8" r="3.6"/><path d="M2.5 20c.6-3.9 3.2-6 6.5-6s5.9 2.1 6.5 6"/><path d="M16.2 4.7a3.6 3.6 0 0 1 0 6.6"/>'
               '<path d="M18.2 14.5c1.9.9 3 2.8 3.3 5.5"/>',
    "solo": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c.7-4.3 3.6-6.5 7.5-6.5s6.8 2.2 7.5 6.5"/>',
    "today": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 2.8v4M16 2.8v4"/><path d="M8.6 14.9l2.3 2.2 4.5-4.4"/>',
    "go": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "back": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "down": '<path d="M6 9l6 6 6-6"/>',
}
# basis voor de relatieve CHANGELOGS-paden; CHIEF_HUB_CHANGELOG_BASE enkel voor tests (build op een kopie in 05_TMP)
CHANGELOG_BASE = os.environ.get("CHIEF_HUB_CHANGELOG_BASE") or HERE
FOOTER_RE = re.compile(r"<!-- CHIEF-FOOTER:START -->.*?<!-- CHIEF-FOOTER:END -->", re.S)
EMPTY_FOOTER = "<!-- CHIEF-FOOTER:START -->\n<!-- CHIEF-FOOTER:END -->"


# [2026-12-22, P49] geen witte flits: dit blok staat byte-identiek op elke pagina zonder CSP die inline <style> blokkeert, direct na
# <meta charset> en vóór elk script en stylesheet. De hex is letterlijk (de tokens zijn nog niet geladen; uitzondering in CLAUDE.md).
# Bewust zonder @view-transition: tijdens zo'n overgang (±0,3 s) komen tikken niet aan (gemeten in Chrome).
# Zelfde tekst in chieffees, chiefmix, chiefdca en chiefke (error.html); bewaker = first_paint_problems in chiefke_dispatch_check.py.
FIRST_PAINT = ('<meta name="color-scheme" content="dark">\n'
               '<style>@media screen{html{background:#0a0a0a}}</style>')
CHARSET_RX = re.compile(r'<meta charset="utf-8">(\r?\n)', re.I)


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(2)


def load_apps():
    """→ [(section, [apps])] in getoonde volgorde; lege secties vallen weg."""
    try:
        with open(APPS_JSON, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        fail("apps.json: %s" % e)
    if not isinstance(data, dict):
        fail('apps.json must be an object {"sections": [...], "apps": [...]}')
    sections, apps = data.get("sections"), data.get("apps")
    if not isinstance(sections, list) or not sections:
        fail("apps.json: sections must be a non-empty list")
    if not isinstance(apps, list) or not apps:
        fail("apps.json: apps must be a non-empty list")
    ids = []
    for i, sec in enumerate(sections):
        if not isinstance(sec, dict) or not sec.get("id") or not sec.get("title"):
            fail("apps.json sections[%d] needs id + title" % i)
        if not SECTION_ID_RE.match(sec["id"]):
            fail("apps.json sections[%d] id %r: lowercase a-z, 0-9, -" % (i, sec["id"]))
        if sec["id"] in ids:
            fail("apps.json sections[%d] duplicate id %r" % (i, sec["id"]))
        if "compact" in sec and not isinstance(sec["compact"], bool):
            fail("apps.json sections[%d] (%s) compact must be true/false" % (i, sec["id"]))
        if not isinstance(sec.get("title_nl"), str) or not sec["title_nl"].strip():
            fail("apps.json sections[%d] (%s) missing title_nl (NL-hub /nl/: no English fallback)" % (i, sec["id"]))
        ids.append(sec["id"])
    for i, app in enumerate(apps):
        if not isinstance(app, dict):
            fail("apps.json apps[%d] must be an object" % i)
        missing = [k for k in REQUIRED if not app.get(k)]
        if missing:
            fail("apps.json apps[%d] missing: %s" % (i, ", ".join(missing)))
        if app["section"] not in ids:
            fail("apps.json apps[%d] (%s) unknown section %r (known: %s)" % (i, app["name"], app["section"], ", ".join(ids)))
        if not re.match(r"^https://", app["url"]):
            fail("apps.json apps[%d] url must start with https://" % i)
        if not isinstance(app["points"], list) or not 1 <= len(app["points"]) <= 3:
            fail("apps.json apps[%d] points must be a list of 1-3 strings" % i)
        missing_nl = [k for k in REQUIRED_NL if not app.get(k)]
        if missing_nl:
            fail("apps.json apps[%d] (%s) missing NL field(s): %s (NL-hub /nl/: no English fallback)"
                 % (i, app["name"], ", ".join(missing_nl)))
        if (not isinstance(app["points_nl"], list) or not 1 <= len(app["points_nl"]) <= 3
                or not all(isinstance(p, str) and p.strip() for p in app["points_nl"])):
            fail("apps.json apps[%d] (%s) points_nl must be a list of 1-3 strings" % (i, app["name"]))
        check_hub_fields(i, app)
    thumbs = load_thumbs()
    compact_ids = {sec["id"] for sec in sections if sec.get("compact")}
    for i, app in enumerate(apps):
        if is_tile(app, compact_ids) and not app.get("thumb"):
            fail("apps.json apps[%d] (%s): tile in section %r needs a thumb (src/thumbs/<key>.svg; known: %s)"
                 % (i, app["name"], app["section"], ", ".join(sorted(thumbs))))
        if "thumb" in app and app["thumb"] not in thumbs:
            fail("apps.json apps[%d] (%s) thumb %r: no src/thumbs/<key>.svg (known: %s)" % (i, app["name"], app["thumb"], ", ".join(sorted(thumbs))))
    dup = thumb_duplicates(apps, compact_ids)
    if dup:
        fail("apps.json: game cards share a thumb (each game card needs its own src/thumbs/<key>.svg): %s"
             % "; ".join("%s → %s" % (k, ", ".join(v)) for k, v in sorted(dup.items())))
    check_tiles(apps, compact_ids)
    check_tools(apps)
    for i, app in enumerate(apps):
        if app["section"] not in compact_ids:
            check_short(i, app)
    if not any(a.get("play_now") for a in apps):
        fail("apps.json: no app with play_now (\"Surprise me\" needs at least one direct-start path)")
    groups = [(sec, [a for a in apps if a["section"] == sec["id"]]) for sec in sections]
    return [(sec, grp) for sec, grp in groups if grp]


def app_path(app):
    """https://www.chiefke.com/chiefbits/ → /chiefbits/"""
    return re.sub(r"^https://[^/]+", "", app["url"])


def is_tile(app, compact_ids):
    return app["section"] not in compact_ids and app.get("tile", True)


def text_ok(v, longest=None):
    return isinstance(v, str) and bool(v.strip()) and v == v.strip() and (longest is None or len(v) <= longest)


def check_tiles(apps, compact_ids):
    """[2026-12-25] De velden van een tegel (plain, line, group, solo, players, play_online) + de volgorde in TILE_ORDER en SOLO_ORDER. Fout → exit 2."""
    for i, app in enumerate(apps):
        where, path, group = "apps.json apps[%d] (%s)" % (i, app["name"]), app_path(app), app.get("group")
        gone = [k for k in GONE_FIELDS if k in app]
        if gone:
            fail("%s field(s) that no longer exist: %s" % (where, ", ".join(gone)))
        if "tile" in app and (app["tile"] is not False or path != TODAY_PATH):
            fail('%s "tile": only false, and only for ChiefToday' % where)
        if app.get("tile", True):
            for k in ("plain", "plain_nl"):
                if not text_ok(app.get(k)):
                    fail("%s needs %s: the everyday name (NL-hub /nl/: no English fallback)" % (where, k))
        if not is_tile(app, compact_ids):
            extra = [k for k in TILE_FIELDS if k in app]
            if extra:
                fail("%s %s: only on a tile" % (where, ", ".join(extra)))
            continue
        for k in ("line", "line_nl"):
            if not text_ok(app.get(k), LINE_MAX):
                fail("%s needs %s: what you do, max %d characters" % (where, k, LINE_MAX))
        if group not in GROUPS:
            fail("%s group %r (known: %s)" % (where, group, ", ".join(GROUPS)))
        if group == "table":
            if "solo" in app:
                fail("%s solo: not in group table" % where)
        elif app.get("solo") not in SOLO:
            fail("%s solo %r (known: %s): the place on the Solo screen" % (where, app.get("solo"), ", ".join(SOLO)))
        if group == "together":
            p = app.get("players")
            if not (isinstance(p, list) and len(p) == 2 and all(type(n) is int for n in p) and 2 <= p[0] <= p[1]):
                fail("%s players %r: [min, max] of an online room" % (where, p))
            for k, want in (("play_online", path + "?start=online"), ("play_now", path + "?start=1")):
                if app.get(k) != want:
                    fail("%s %s %r: must be %s" % (where, k, app.get(k), want))
        else:
            extra = [k for k in ("players", "play_online") if k in app]
            if extra:
                fail("%s %s: only in group together" % (where, ", ".join(extra)))
    tiles = [a for a in apps if is_tile(a, compact_ids)]
    for what, order, key in (("TILE_ORDER", TILE_ORDER, "group"), ("SOLO_ORDER", SOLO_ORDER, "solo")):
        for g, names in order.items():
            have = [a["name"] for a in tiles if a.get(key) == g]
            if sorted(have) != sorted(names):
                fail("%s[%r] in build.py differs from apps.json (missing: %s; extra: %s)"
                     % (what, g, ", ".join(sorted(set(have) - set(names))) or "-", ", ".join(sorted(set(names) - set(have))) or "-"))
    lost = sorted(daily_paths() - {app_path(a) for a in tiles})
    if lost:
        fail("no tile for the daily path(s) of today-core SOURCES: %s" % ", ".join(lost))
    check_together(tiles)


def check_tools(apps):
    """[2026-12-28] TOOL_ORDER = de toolspagina: elke app uit TOOL_SECTIONS staat erin, elke naam bestaat één keer en heeft een thumb. Fout → exit 2."""
    by = {a["name"]: a for a in apps}
    lost = [a["name"] for a in apps if a["section"] in TOOL_SECTIONS and a["name"] not in TOOL_ORDER]
    if lost:
        fail("apps.json: %s in section %s but not in TOOL_ORDER (build.py, page /tools/)" % (", ".join(lost), "/".join(TOOL_SECTIONS)))
    unknown = [n for n in TOOL_ORDER if n not in by]
    if unknown or len(set(TOOL_ORDER)) != len(TOOL_ORDER):
        fail("TOOL_ORDER in build.py: not in apps.json: %s; or a double name" % (", ".join(unknown) or "-"))
    bare = [n for n in TOOL_ORDER if not by[n].get("thumb")]
    if bare:
        fail("apps.json: %s in TOOL_ORDER needs a thumb (src/thumbs/<key>.svg)" % ", ".join(bare))


def first_word(text):
    m = re.search(r"\w+", text)
    return m.group(0).casefold() if m else ""


def check_short(i, app):
    """[2026-12-20, P45] short/short_nl mag niet met het eerste woord van tag/tag_nl beginnen (exit 2): chief-social zet ze naast elkaar."""
    for k, t in (("short", "tag"), ("short_nl", "tag_nl")):
        if first_word(app[k]) == first_word(app[t]):
            fail("apps.json apps[%d] (%s) %s %r starts with its own tag word (%s %r): say what makes the game special"
                 % (i, app["name"], k, app[k], t, app[t]))


def check_together(tiles):
    """group together = exact guest_online (chief_social_extra.json, toolbox). Bron niet lokaal (PA, losse clone) → geen vergelijking."""
    path = os.path.normpath(os.path.join(CHANGELOG_BASE, GUEST_ONLINE_REL))
    if not os.path.isfile(path):
        return
    try:
        with open(path, encoding="utf-8") as f:
            guest = set(json.load(f)["guest_online"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        fail("guest_online (%s): %s" % (path, e))
    have = {a["name"].lower() for a in tiles if a["group"] == "together"}
    if have != guest:
        fail("group together differs from guest_online (missing: %s; extra: %s)"
             % (", ".join(sorted(guest - have)) or "-", ", ".join(sorted(have - guest)) or "-"))


def thumb_duplicates(apps, compact_ids):
    """[2026-12-05] {thumb: [namen]} voor elke thumb dat bij ≥ 2 apps buiten de compacte secties staat. Enkel voor
    apps.json: de rijen van ChiefToday mogen het beeld van een tegel hergebruiken."""
    seen = {}
    for app in apps:
        if app["section"] not in compact_ids and app.get("thumb"):
            seen.setdefault(app["thumb"], []).append(app["name"])
    return {k: v for k, v in seen.items() if len(v) > 1}


def check_hub_fields(i, app):
    """[2026-11-30, hub v2] play_now + continue_key/continue_pattern (optioneel) → fail (exit 2) bij een ongeldige waarde."""
    where = "apps.json apps[%d] (%s)" % (i, app.get("name"))
    if "play_now" in app:
        p = app["play_now"]
        if not isinstance(p, str) or not PLAY_NOW_RE.match(p) or "//" in p or "target" in p.lower():
            fail("%s play_now %r: path on chiefke.com starting with /chief…/, no host, no target, only query ?start=1" % (where, p))
    has_key, has_pat = "continue_key" in app, "continue_pattern" in app
    if has_key != has_pat:
        fail("%s continue_key and continue_pattern go together" % where)
    if has_key:
        k, pat = app["continue_key"], app["continue_pattern"]
        if not isinstance(k, str) or not CONTINUE_KEY_RE.match(k) or CONTINUE_KEY_DENY.search(k.split(".", 1)[1]):
            fail("%s continue_key %r: chief<game>.<name>, never a family/code/token/profile key" % (where, k))
        if not isinstance(pat, str) or not CONTINUE_PATTERN_RE.match(pat):
            fail("%s continue_pattern %r: form ^[chars]{min,max}$" % (where, pat))


def compact_apps(groups):
    """Apps in compacte secties (rij "Also by Chief"), in sectie- en apps.json-volgorde."""
    return [a for sec, grp in groups if sec.get("compact") for a in grp]


def flat(groups):
    return [a for _, grp in groups for a in grp]


_DIR_LANGS = {}      # [2026-12-16] {map: (pad op www, [talen])} van de hubpagina's (sites in mounts.json), samen met _LANG_PATHS
_OWN_LANG = {}       # [2026-12-16, ronde 2b] {productpad: taal} van een spel dat op zijn eigen pad niet Engels is (langs ["nl"]: ChiefKingen)
_MAP_PATH = []                                                       # [2026-12-30] mountmap uit --urlmap (main_target), anders die naast de hub
_LANG_PATHS = {}                                                     # cache van lang_paths(); main_target zet hem uit --urlmap


def load_lang_paths(path):
    """[2026-12-16, Nederlands ronde 1] {taal: [productpad, …]} uit products.<n>.langs van de mountmap (21_CHIEFKE, enige bron
    van "welk product heeft een NL-adres"; nooit hier een lijst). Enkel de niet-standaardtalen van de hub."""
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        rows = cfg["products"] + cfg.get("sites", [])                 # [2026-12-16] ook statische sites (dice, bingo)
        out = {l: [p["path"] for p in rows if l in (p.get("langs") or ["en"])[1:]] for l in HUB_LANGS if l != "en"}
        _OWN_LANG.clear()
        _OWN_LANG.update({p["path"]: p["langs"][0] for p in rows if (p.get("langs") or ["en"])[0] != "en"})
        _DIR_LANGS.clear()
        for s in cfg.get("sites", []):
            langs = s.get("langs") or ["en"]
            if s.get("site") == "hub" and s.get("dir"):
                if langs[0] != "en" or any(l not in HUB_LANGS for l in langs) or len(set(langs)) != len(langs):
                    fail("mountmap %s: %s langs %r: begint met en, enkel %s" % (path, s["path"], langs, "/".join(HUB_LANGS)))
                _DIR_LANGS[s["dir"]] = (s["path"], list(langs))
        return out
    except (OSError, ValueError, KeyError, TypeError, IndexError) as e:
        fail("mountmap %s: %s" % (path, e))


def lang_paths(lang):
    if not _LANG_PATHS:
        _LANG_PATHS.update(load_lang_paths(os.path.join(CHANGELOG_BASE, "..", "21_CHIEFKE", "chiefke", "mounts.json")))
    return _LANG_PATHS.get(lang, [])


def page_langs(own):
    """[2026-12-16] talen met een eigen adres van een hubpagina (dice, bingo, …): langs van zijn sites-regel, standaard ["en"]."""
    lang_paths("nl")
    return _DIR_LANGS.get(own, (None, ["en"]))[1]


LANG_PAGE_RX = re.compile(r"((?:https://www\.chiefke\.com)?)(/chief[a-z0-9]+/)((?:(?!nl/)[a-z]+/)?(?:[?#].*)?)")


def lang_url(url, lang):
    """[2026-12-05, NL-hub] link vanaf /nl/ naar een spel; EN ongewijzigd. [2026-12-16] Een product met een eigen adres in die
    taal (langs in mounts.json) → rechtstreeks <pad>nl/… (landing, updates/ en elke subpagina <naam>/, query en #anker blijven); elk ander product
    (en elk ander pad) → lang=nl erbij (vóór een #anker). Zelfde regel in de JS: langPath() in src/today-core.js.
    [ronde 2b] Een spel dat op zijn eigen pad al in die taal is (ChiefKingen: nl) → de URL zelf; vanaf de Engelse hub → lang=en erbij."""
    lang_paths("nl")                                                   # laadt de mountmap (ook _OWN_LANG)
    m = LANG_PAGE_RX.fullmatch(url)
    own = _OWN_LANG.get(m.group(2), "en") if m else "en"
    if lang == own:
        return url
    if m and m.group(2) in lang_paths(lang):
        return "%s%s%s/%s" % (m.group(1), m.group(2), lang, m.group(3))
    base, sep, frag = url.partition("#")
    return base + ("&" if "?" in base else "?") + "lang=" + lang + sep + frag


def check_texts():
    """HUB_TEXT_NL heeft exact de sleutels van HUB_TEXT (geen ontbrekende NL-tekst, geen verweesde)."""
    a, b = set(HUB_TEXT), set(HUB_TEXT_NL)
    if a != b:
        fail("HUB_TEXT_NL: sleutels verschillen van HUB_TEXT (ontbreekt: %s; extra: %s)"
             % (", ".join(sorted(a - b)) or "-", ", ".join(sorted(b - a)) or "-"))
    ph = lambda v: sorted(re.findall(r"\{(\w+)\}", v))
    for k in sorted(a):                                             # [2026-12-25] zelfde plaatshouders in beide talen, geen lege tekst
        if not text_ok(HUB_TEXT[k]) or not text_ok(HUB_TEXT_NL[k]) or ph(HUB_TEXT[k]) != ph(HUB_TEXT_NL[k]):
            fail("HUB_TEXT %s: lege tekst of andere {plaatshouders} in EN en NL" % k)
    for lang in HUB_LANGS:
        if len(META_DESC[lang]) > META_MAX:
            fail("meta description %s is %d chars (max %d)" % (lang, len(META_DESC[lang]), META_MAX))


def check_links():
    """[2026-12-15] FOLLOW + ALSO_EXTERNAL: elk veld ingevuld (EN én NL), URL = gewone https-link zonder query → anders exit 2."""
    for name, url in FOLLOW:
        if not PLAIN_HTTPS_RE.match(url):
            fail("FOLLOW %s: url must be a plain https:// link without query: %r" % (name, url))
    for i, row in enumerate(ALSO_EXTERNAL):
        if not text_ok(row.get("name")):
            fail("ALSO_EXTERNAL[%d] missing: name" % i)
        if not PLAIN_HTTPS_RE.match(row["url"]):
            fail("ALSO_EXTERNAL[%d] (%s): url must be a plain https:// link without query: %r" % (i, row["name"], row["url"]))


def render_meta(nl, indent, lang="en"):
    if len(META_DESC[lang]) > META_MAX:
        fail("META_DESCRIPTION (%s) is %d chars (max %d)" % (lang, len(META_DESC[lang]), META_MAX))
    d = html.escape(META_DESC[lang], quote=False).replace('"', "&quot;")  # apostrof letterlijk
    return nl.join([
        indent + '<meta name="description" content="%s">' % d,
        indent + '<meta property="og:description" content="%s">' % d,
        indent + '<meta name="twitter:description" content="%s">' % d,
    ])


def unprefixed(apps):
    return [a["name"] for a in apps if not (a["name"].startswith(NAME_PREFIX) and len(a["name"]) > len(NAME_PREFIX))]


def tr(obj, key, lang):
    """Veld in de taal van de pagina: EN = key, NL = key_nl (verplicht, load_apps)."""
    return obj[key] if lang == "en" else obj[key + "_" + lang]


# [2026-12-01] Officiële profielen van chiefke.com voor zoekmachines: enkel als sameAs in een Organization-blok (JSON-LD,
# tweede script na de ItemList); de zichtbare links staan apart in FOLLOW en in de footer (brand-sync). Een link is geen extern request.
ORG_NAME = "Chiefke"
SAME_AS = ["https://x.com/ChiefXBelgium", "https://www.facebook.com/playchiefgames"]


def software_item(app, url, lang):
    """schema.org-regel van één app (JSON-LD van de hub en van de toolspagina)."""
    return {
        "@type": "SoftwareApplication",
        "name": app["name"],
        "url": url,
        "description": tr(app, "desc", lang),
        "applicationCategory": app["category"],
        "operatingSystem": "Web",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
    }


def render_jsonld(apps, nl, indent, lang="en"):
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": ORG_NAME,
        "url": "https://www.chiefke.com/",
        "sameAs": SAME_AS,
    }
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": PAGE_TITLE[lang],   # [2026-12-01] was "Chief's Tools"
        "url": HUB_SRC_ORIGIN + HUB_PATH[lang],
    }
    if lang != "en":                                   # [2026-12-05, NL-hub] EN-blok byte-identiek aan vroeger
        data["inLanguage"] = lang
    data.update({
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": software_item(app, app["url"], lang),
            }
            for i, app in enumerate(apps)
        ],
    })
    lines = []
    for block in (data, org):     # ItemList eerst (tests en guards lezen het eerste blok), dan Organization
        body = json.dumps(block, ensure_ascii=False, indent=2).replace("</", "<\\/")
        lines += ['<script type="application/ld+json">'] + body.split("\n") + ["</script>"]
    return nl.join(indent + l for l in lines)


def load_changelogs():
    """→ [(cfg, data)] in CHANGELOGS-volgorde; ontbrekend of ongeldig → fail (exit 2)."""
    out = []
    for cfg in CHANGELOGS:
        gid, name, rel, url, own = cfg
        path = os.path.normpath(os.path.join(CHANGELOG_BASE, rel))
        if not os.path.isfile(path):
            fail("changelog %s ontbreekt: %s" % (gid, path))
        try:
            data = chief_updates.load(path, gid)
        except chief_updates.ChangelogError as exc:
            fail(str(exc))
        out.append((cfg, data))
    return out


def newest_entries(logs):
    """Eén entry per spel: de nieuwste (gelijke datum → de eerste in het bestand); daarna datum aflopend, gelijke datum →
    spelnaam (A→Z). → [(cfg, entry)]"""
    rows = []
    for cfg, data in logs:
        if not data["entries"]:
            continue
        newest = max(e["date"] for e in data["entries"])
        ent = next(e for e in data["entries"] if e["date"] == newest)
        rows.append((cfg, ent))
    rows.sort(key=lambda r: r[0][1])                     # spelnaam A→Z (stabiele sort: tie-break bij gelijke datum)
    rows.sort(key=lambda r: r[1]["date"], reverse=True)  # datum aflopend
    return rows


def latest_entries(logs, lang="en", n=LATEST_N):
    """[2026-12-20, P45] newest_entries met dezelfde datum én dezelfde tekst in lang samengevoegd (ongeacht de soort: die van het
    eerste spel telt), daarna de n bovenste. → [([cfg, …], entry)]; het eerste spel levert de link."""
    merged = {}                                          # dict houdt de volgorde: een groep staat op de plaats van zijn eerste spel
    for cfg, ent in newest_entries(logs):
        merged.setdefault((ent["date"], ent[lang].strip()), ([], ent))[0].append(cfg)
    return list(merged.values())[:n]


# ---------------------------------------------------------------------- de pagina: vier schermen (2026-12-25)
def T(key, lang="en"):
    """Zichtbare tekst uit HUB_TEXT; {n} = het aantal dagpuzzels (dailies.json)."""
    return html.escape(HUB_TEXTS[lang][key].replace("{n}", str(daily_count())), quote=False)


def A(key, lang="en"):
    """Dezelfde tekst als attribuutwaarde."""
    return html.escape(HUB_TEXTS[lang][key], quote=True)


def daily_count():
    """Aantal dagpuzzels = het aantal regels in dailies.json (enige bron)."""
    rows = load_dailies().get("dailies")
    if not isinstance(rows, list) or not rows:
        fail("dailies.json: dailies ontbreekt of is leeg")
    return len(rows)


def icon(name, size, cls="icon"):
    """Lijnicoon (decoratief); lijn, dikte en kleur in hub.css (.icon)."""
    return '<svg class="%s" viewBox="0 0 24 24" width="%d" height="%d" aria-hidden="true">%s</svg>' % (cls, size, size, ICONS[name])


def render_lang_toggle(lang):
    """[2026-12-05, NL-hub] EN|NL = twee links (elke taal zijn eigen URL); LANGBOOT schrijft chiefke.lang en neemt het #anker mee."""
    return '<nav class="hub-lang" aria-label="%s">%s</nav>' % (html.escape(HUB_TEXTS[lang]["lang_label"]), "".join(
        '<a href="%s" hreflang="%s" lang="%s" data-lang="%s"%s>%s</a>'
        % (HUB_PATH[l], l, l, l, ' aria-current="page"' if l == lang else "", l.upper()) for l in HUB_LANGS))


NOTICE = os.path.join(HERE, "notice.json")
NOTICE_MAX = 32                                                       # langer past niet naast het wordmark op een gsm
NOTICE_PATH_RX = re.compile(r"/(?:[a-z0-9][a-z0-9-]*/)*(?:#[a-z][a-z0-9-]*)?")


def load_notice():
    """[2026-12-22, P51] Korte melding op de vrije lijn van de gsm-kop: notice.json = {"en", "nl", "path", "until"} (until = laatste dag, verplicht).
    {} of twee lege teksten = geen melding (→ None). Verlopen is geen fout: hub.js toont hem dan niet meer, ook zonder nieuwe build."""
    try:
        with open(NOTICE, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        fail("notice.json: %s" % e)
    if not isinstance(d, dict) or set(d) - {"en", "nl", "path", "until"} or not all(isinstance(v, str) for v in d.values()):
        fail("notice.json must be an object with only the texts en, nl, path, until")
    texts = [d.get(k, "").strip() for k in HUB_LANGS]
    if not any(texts):
        return None
    if not all(texts):
        fail("notice.json: en and nl are both required (no English fallback)")
    if max(len(x) for x in texts) > NOTICE_MAX:
        fail("notice.json: text longer than %d chars" % NOTICE_MAX)
    if not NOTICE_PATH_RX.fullmatch(d.get("path", "")):
        fail("notice.json: path must be an internal path like /chieftoday/updates/: %r" % d.get("path"))
    try:
        ok = datetime.datetime.strptime(d.get("until", ""), "%Y-%m-%d").strftime("%Y-%m-%d") == d["until"]
    except ValueError:
        ok = False
    if not ok:
        fail("notice.json: until must be a date YYYY-MM-DD: %r" % d.get("until"))
    return dict(d, en=texts[0], nl=texts[1])


def render_notice(indent, lang):
    d = load_notice()
    if d is None:
        return []
    return [indent + '<a class="hub-note" id="hub-note" href="%s">%s</a>'
            % (html.escape(lang_url(d["path"], lang)), html.escape(d[lang], quote=False))]


def render_header(nl, indent, lang="en"):
    """Kop: wordmark · 💬 (chat.js zet hem vóór #hub-me) · 👤 · EN|NL · ?. De plaats van 👤 ligt vast vanaf de eerste render: een gewone link naar het
    profielscherm; hub.js vult emoji, naam en ?return= in en maakt hem onzichtbaar als de server geen profielen heeft."""
    return nl.join([
        indent + '<header class="top">',
        indent + '  <div class="wrap top-in">',
        indent + '    <a class="wordmark" href="%s" data-home>chief<span>ke</span></a>' % HUB_PATH[lang],
        indent + '    <div class="top-right">',
        indent + '      <a class="hub-me" id="hub-me" href="%s" aria-label="%s" title="%s">👤</a>' % (profile_path(), A("me_label", lang), A("me_label", lang)),
        indent + "      " + render_lang_toggle(lang),
        indent + '      <a class="hub-help" href="#help" aria-label="%s" title="%s"><span aria-hidden="true">?</span> '
                 '<span class="hub-help-text" aria-hidden="true">%s</span></a>' % (A("help_label", lang), A("help_label", lang), T("help_label", lang)),
        indent + "    </div>",
        indent + "  </div>",
        indent + "</header>",
    ])


# Taalscript in <head>, vóór CSS en eerste render. Geen Accept-Language: zonder ?lang= en zonder opgeslagen keuze = EN.
def langboot_js(lang, nl_path="/nl/", nav=".hub-lang"):
    """Taalgedrag van een pagina met een eigen adres per taal (hub, toolspagina); nl_path = het NL-adres, nav = de EN|NL-links."""
    save = ('(function(){var K="chiefke.lang";function s(v){try{localStorage.setItem(K,v)}catch(e){}}'
            'document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest('
            '"' + nav + ' a[data-lang]"):null;if(!a)return;s(a.getAttribute("data-lang"));if(location.hash){'
            'e.preventDefault();location.href=a.getAttribute("href")+location.hash}});')
    if lang != "en":
        return save + 's("%s")})();' % lang
    return (save + 'var q=null;try{var m=/[?&]lang=([^&#]*)/.exec(location.search);q=m?decodeURIComponent(m[1]):null}catch(e){}'
            'if(q==="nl"){var r=location.search.replace(/([?&])lang=[^&#]*&?/,"$1").replace(/[?&]$/,"");'
            'location.replace("' + nl_path + '"+r+location.hash);return}'
            'if(q==="en"){s("en");return}'
            'var v=null;try{v=localStorage.getItem(K)}catch(e){}'
            'if(v==="nl")location.replace("' + nl_path + '"+location.search+location.hash)})();')


REF_STRIP_SRC = os.path.join(HERE, "src", "ref-strip.js")


def ref_strip_js():
    """[2026-12-18, herkomst] src/ref-strip.js zonder commentaar, op één regel: haalt ?ref= na het laden uit de adresbalk.
    Vooraan in LANGBOOT (vóór de taalomleiding: /nl/ krijgt dan geen ref mee) en PAGELANG, en in REFSTRIP (qotd/)."""
    body = strip_js(read_text(REF_STRIP_SRC))
    one = " ".join(ln.strip() for ln in body.splitlines() if ln.strip())
    if not one or "</script" in one.lower() or "<!--" in one or "ref" not in one:
        fail("REFSTRIP: src/ref-strip.js ontbreekt, is leeg of bevat </script of <!--")
    return one


def view_boot_js(apps):
    """[2026-12-25] Vóór de eerste render op <html>, zodat er niets verspringt: class js, data-view (scherm uit het #anker), data-who (back = er staat een
    localStorage-sleutel chief<spel>.… van een spel uit together of solo op dit toestel; enkel de namen worden gelezen, niets bewaard of verstuurd),
    data-note (de melding uit notice.json is nog geldig, datum van het toestel) en, voor wie al speelde, data-group + --hub-group-h: de hoogte van de
    groepskaart bij het vorige bezoek (chiefhub.group_h, enkel een getal in px; hub.js schrijft het), zodat die plaats al vrij is. [2026-12-26] Idem
    data-whos + --hub-who-h voor "Met wie speel je?" (chiefhub.who_h). #friends-<groep> (Speel samen) is hetzelfde scherm als #friends."""
    names = "|".join(app_path(a).strip("/")[len("chief"):] for g in ("together", "solo") for a in tiles_of(apps, g, "nl"))
    note, js = load_notice(), ""
    if note:
        js = ('var t=new Date();if([t.getFullYear(),("0"+(t.getMonth()+1)).slice(-2),("0"+t.getDate()).slice(-2)].join("-")<="%s")'
              'd.setAttribute("data-note","");' % note["until"])
    return ('(function(){var d=document.documentElement,w="new",i,m=/^#(%s)$/.exec(location.hash.replace(/^#friends-.+/,"#friends"));d.classList.add("js");'
            'd.setAttribute("data-view",m?m[1]:"home");try{for(i=0;i<localStorage.length;i++)if(/^chief(%s)\\./.test(localStorage.key(i)))'
            '{w="back";break}if(w==="back")[["group",""],["who","s"]].forEach(function(p){var h=localStorage.getItem("chiefhub."+p[0]+"_h");'
            'if(/^[1-9][0-9]{1,2}$/.test(h)){d.style.setProperty("--hub-"+p[0]+"-h",h+"px");d.setAttribute("data-"+p[0]+p[1],"")}})}catch(e){}d.setAttribute("data-who",w);%s})();' % ("|".join(VIEWS), names, js))


def render_langboot(nl, indent, lang="en", apps=()):
    return indent + "<script>%s%s%s</script>" % (ref_strip_js(), langboot_js(lang), view_boot_js(apps))


def render_refstrip(nl, indent):
    return indent + "<script>%s</script>" % ref_strip_js()


def render_head(nl, indent, lang="en"):
    """[2026-12-05, NL-hub] title, canonical (naar zichzelf), hreflang-paar + x-default, og:url/og:title/twitter:title, og:locale."""
    a = html.escape
    title = html.escape(PAGE_TITLE[lang], quote=False)
    url = HUB_SRC_ORIGIN + HUB_PATH[lang]
    other = [l for l in HUB_LANGS if l != lang]
    lines = ["<title>%s</title>" % title,
             '<link rel="canonical" href="%s">' % a(url)]
    lines += ['<link rel="alternate" hreflang="%s" href="%s">' % (hl, a(HUB_SRC_ORIGIN + HUB_PATH[l]))
              for hl, l in (("en", "en"), ("nl", "nl"), ("x-default", "en"))]
    lines += ['<meta property="og:type" content="website">',
              '<meta property="og:url" content="%s">' % a(url),
              '<meta property="og:title" content="%s">' % title,
              '<meta name="twitter:title" content="%s">' % title,
              '<meta property="og:locale" content="%s">' % HUB_LOCALE[lang]]
    lines += ['<meta property="og:locale:alternate" content="%s">' % HUB_LOCALE[l] for l in other]
    return nl.join(indent + l for l in lines)


def today_url(lang):
    return html.escape(lang_url("https://www.chiefke.com" + TODAY_PATH, lang))


def render_choice(key, href, sub, lang, extra=""):
    return ('<a class="choice choice--%s%s" href="%s">%s<span class="choice-text"><span class="choice-name">%s</span> <span class="choice-sub">%s</span></span>%s</a>'
            % (key, extra, href, icon(key, 30), T(key, lang), T(sub, lang), icon("go", 20, "icon choice-go")))


def render_continue(apps, lang):
    """Eén verborgen rij per app met continue_key (volgorde = die van de tegels); src/hub-running.js toont er hoogstens CONTINUE_MAX."""
    rows = [app for g in GROUPS for app in tiles_of(apps, g, lang) if app.get("continue_key")]
    return "".join('<li data-key="%s" data-re="%s" data-game="%s" hidden><a class="again-row" href="%s">%s <b>%s</b> <span>%s</span>%s</a></li>'
                   % (html.escape(app["continue_key"]), html.escape(app["continue_pattern"]), html.escape(app["name"]),
                      html.escape(lang_url(app["url"], lang)), thumb_svg(app["thumb"], "again-img"), html.escape(tr(app, "plain", lang), quote=False),
                      T("again_go", lang), icon("go", 20)) for app in rows)


def render_front(apps, nl, indent, lang="en"):
    """Linkerkolom (op een gsm de bovenkant van de startpagina): voor een nieuwe bezoeker kop + drie knoppen, voor wie al speelde de melding,
    Verder spelen, de dagstand, zijn groep en "Iets nieuws beginnen". Welke stand geldt, zet LANGBOOT vóór de eerste render op <html>."""
    first = html.escape(lang_url(landing_of_random(apps), lang))
    i = indent + "  "
    return nl.join([indent + '<div class="side">'] + render_notice(i, lang) + [
        i + '<section class="hero">',
        i + '  <h1><span>%s</span> <span class="hero-l2">%s</span></h1>' % (T("hero_line1", lang), T("hero_line2", lang)),
        i + '  <p class="hero-lead">%s</p>' % T("hero_lead", lang),
        i + "</section>",
        i + '<section class="again" id="continue">',
        i + '  <h2 class="again-title">%s</h2>' % T("again_title", lang),
        i + '  <ul class="stack again-list" id="continue-list" data-max="%d">%s</ul>' % (CONTINUE_MAX, render_continue(apps, lang)),
        i + "</section>",
        i + "<script>%s</script>" % strip_js(read_text(RUNNING_SRC)).strip().replace("\n", nl),
        i + '<section class="again" id="today-card">',
        i + '  <a class="card" href="%s"><span class="card-head">%s <b>%s</b>%s</span><span class="bar" aria-hidden="true"><i id="today-bar"></i></span>'
            '<span class="card-foot"><span id="today-count">%s</span> <span id="today-streak"></span></span></a>'
        % (today_url(lang), icon("today", 26), T("today", lang), icon("go", 20), T("today_new", lang)),
        i + "</section>",
        i + '<section class="again" id="group"><div class="card" id="group-card"></div></section>',
        i + '<section class="stack" id="how">',
        i + '  <h2 class="section-title t-new">%s</h2>' % T("how_title", lang),
        i + '  <h2 class="section-title t-back">%s</h2>' % T("new_title", lang),
        i + '  <div class="choices">',
        i + "    " + render_choice("friends", "#friends", "friends_sub", lang, " is-hot"),
        i + "    " + render_choice("solo", "#solo", "solo_sub", lang),
        i + "    " + render_choice("today", today_url(lang), "today_new", lang).replace('<a class="', '<a id="today" class="', 1),
        i + "  </div>",
        i + '  <div class="new-pills"><div class="pill-row"><a class="pill-link is-hot" href="#friends">%s</a> <a class="pill-link" href="#solo">%s</a> '
            '<a class="pill-link" href="%s" data-random>%s</a></div></div>' % (T("friends", lang), T("solo", lang), first, T("random_short", lang)),
        i + "</section>",
        indent + "</div>",
    ])


def tiles_of(apps, group, lang):
    """De tegels van één groep in de volgorde van TILE_ORDER; een spel dat enkel in een andere taal bestaat (langs ["nl"]) komt achteraan."""
    lang_paths("nl")                                                   # laadt de mountmap (ook _OWN_LANG)
    by = {a["name"]: a for a in apps}
    rows = [by[n] for n in TILE_ORDER[group]]
    return sorted(rows, key=lambda a: _OWN_LANG.get(app_path(a), lang) != lang)      # stabiel: enkel dat spel verhuist


def landing_of_random(apps):
    """Landing van het eerste spel met play_now: "Verras me" zonder JavaScript (met JavaScript kiest hub.js)."""
    return next(a["url"] for g in GROUPS for a in tiles_of(apps, g, "en") if a.get("play_now"))


def players_text(app, lang):
    a, b = app["players"]
    return T("players" if a == b else "players_range", lang).replace("{a}", str(a)).replace("{b}", str(b))


def render_tile(app, how, lang):
    """how = home (landing), friends (data-go = play_online) of solo (data-go = play_now als dat rechtstreeks start). href = altijd de landing."""
    go = app.get("play_online") if how == "friends" else app.get("play_now") if how == "solo" and app.get("play_now", "").endswith("?start=1") else None
    line = players_text(app, lang) if how == "friends" else html.escape(tr(app, "line", lang), quote=False)
    return ('<li><a class="tile" href="%s"%s>%s<span class="tile-name">%s</span> <span class="tile-line">%s</span></a></li>'
            % (html.escape(lang_url(app["url"], lang)), ' data-go="%s"' % html.escape(lang_url(go, lang)) if go else "",
               thumb_svg(app["thumb"], "tile-img"), html.escape(tr(app, "plain", lang), quote=False), line))


def text_tile(cls, title, text, lang, href=None, extra="", attr=""):
    """Tegel zonder beeld: een link, of zonder href een gewone mededeling."""
    tag, note = ("a", "") if href else ("div", " tile--note")
    return '<li class="%s"><%s class="tile tile--text%s%s"%s%s><b>%s</b> <span>%s</span></%s></li>' % (
        cls, tag, note, extra, ' href="%s"' % href if href else "", attr, T(title, lang), T(text, lang), tag)


def render_group(nl, i, title, tiles, lang, sub=None, gid=None, anchors=(), h="h3", cls="group-title"):
    """Kop + tegels. anchors = oude ankers van de vroegere secties (redirects van /chiefshuffle/ enz.), plaats zonder ruimte."""
    return [i + '<div class="group"%s>%s<div class="group-head"><%s class="%s">%s</%s>%s</div>'
            % (' id="%s"' % gid if gid else "", "".join('<span class="at" id="%s"></span>' % x for x in anchors), h, cls, T(title, lang), h,
               ' <p class="muted small">%s</p>' % T(sub, lang) if sub else ""),
            i + '  <ul class="tiles">'] + [i + "    " + t for t in tiles] + [i + "  </ul>", i + "</div>"]


def render_back(lang, cls="back"):
    """"Terug" op een gsm, "Alle spellen" op een breed scherm (hub.css kiest)."""
    return '<a class="%s" href="%s" data-back>%s<span class="small-view">%s</span> <span class="wide-view">%s</span></a>' % (
        cls, HUB_PATH[lang], icon("back", 18), T("back", lang), T("all_title", lang))


def render_step(i, n, lang):
    return i + '<li class="step">%s<div><h3><b>%d</b> %s</h3><p>%s</p></div></li>' % (
        thumb_svg(STEPS[n - 1], "step-img"), n, T("step%d" % n, lang), T("step%d_sub" % n, lang))


def render_views(apps, nl, indent, lang="en"):
    """Rechterkolom: de vier schermen. LANGBOOT en hub.js tonen er één (html[data-view]); zonder JavaScript staan ze onder elkaar."""
    by, i, i2 = {a["name"]: a for a in apps}, indent + "  ", indent + "    "
    first = html.escape(lang_url(landing_of_random(apps), lang))
    home = {g: [render_tile(a, "home", lang) for a in tiles_of(apps, g, lang)] for g in GROUPS}
    solo = {s: [render_tile(by[n], "solo", lang) for n in SOLO_ORDER[s]] for s in SOLO}
    home["together"].append(text_tile("is-wide not-wide", "w_friends", "w_friends_sub", lang, "#friends", " tile--hot"))
    # [2026-12-29] acht tegels: gsm 3 × 3 met de korte tekst, tablet 2 × 5, breed 7 + 1 met een brede tegel ernaast (nooit een tegel alleen)
    home["solo"].append(text_tile("is-narrow not-mid-up", "t_today", "t_today_sub", lang, today_url(lang)))
    home["solo"].append(text_tile("is-wide-2 is-wide-6 only-mid-up", "today", "w_today_sub", lang, today_url(lang)))
    home["table"].append(text_tile("is-wide-2 is-wide-4 only-mid-up", "random", "random_sub", lang, first, "", " data-random"))
    solo["cards"].append(text_tile("is-narrow only-wide", "random_short", "random_short_sub", lang, first, " tile--hot", " data-random"))
    solo["puzzles"].append(text_tile("is-narrow is-row", "t_today", "t_today_sub", lang, today_url(lang)))
    out = [indent + '<div class="panel">',
           i + '<section class="view view--home" id="games">',
           i2 + '<h2 class="section-title pick-title"><span class="t-new">%s</span><span class="t-back">%s</span></h2>' % (T("pick_title", lang), T("all_title", lang))]
    for g in GROUPS:
        out += render_group(nl, i2, "g_" + g, home[g], lang, "g_%s_sub" % g, GROUP_ID[g], OLD_ANCHORS[g])
    out += [i + "</section>",
            i + '<section class="view view--friends" id="friends">',
            i2 + '<div class="view-top">%s' % render_back(lang),
            i2 + '  <div class="view-head"><h2 class="view-title" tabindex="-1">%s</h2><p class="muted">%s</p></div></div>' % (T("friends", lang), T("friends_lead", lang)),
            i2 + '<ol class="steps">'] + [render_step(i2 + "  ", n, lang) for n in (1, 2, 3)] + [
            i2 + "</ol>",
            i2 + '<p class="check" id="no-account">%s<span>%s</span></p>' % (icon("check", 22), T("no_account", lang)),
            i2 + '<section id="friends-who"></section>']
    out += render_group(nl, i2, "which", [render_tile(a, "friends", lang) for a in tiles_of(apps, "together", lang)]
                        + [text_tile("is-wide not-wide", "one_device", "one_device_sub", lang)], lang, h="h2", cls="section-title")
    out += [i2 + '<section class="card" id="friends-card"><div><h2>%s</h2><p class="muted small" id="grp-text">%s</p></div><div class="pill-row">'
                 '<a class="pill-link" id="grp-go" href="%s">%s</a> <a class="text-link" href="#help">%s</a></div></section>'
            % (T("grp_title", lang), T("grp_text", lang), profile_path(), T("grp_profile", lang), T("grp_what", lang)),
            i + "</section>",
            i + '<section class="view view--solo" id="solo">',
            i2 + '<div class="view-top">%s' % render_back(lang),
            i2 + '  <div class="view-head"><h2 class="view-title" tabindex="-1">%s</h2><p class="muted">%s</p></div></div>' % (T("solo", lang), T("solo_lead", lang)),
            i2 + '<a class="btn-random" href="%s" data-random><span>%s</span>%s</a>' % (first, T("random", lang), icon("go", 20))]
    for s in SOLO:
        out += render_group(nl, i2, "s_" + s, solo[s], lang, "s_%s_sub" % s)
    out += [i2 + '<p class="muted small">%s</p>' % T("bots_note", lang),
            i + "</section>",
            i + '<section class="view view--help" id="help">',
            i2 + '<div class="view-top">%s<a class="close small-view" href="%s" data-back aria-label="%s" title="%s">%s</a>'
            % (render_back(lang, "back wide-view"), HUB_PATH[lang], A("close", lang), A("close", lang), icon("close", 18)),
            i2 + '  <div class="view-head"><h2 class="view-title" tabindex="-1">%s</h2><p class="muted wide-view">%s</p></div></div>' % (T("help_label", lang), T("help_lead", lang)),
            i2 + '<div class="faq">']
    out += [i2 + "  <div><h3>%s</h3><p>%s</p></div>" % (T("q%d" % n, lang), T("a%d" % n, lang)) for n in range(1, 7)]
    out += [i2 + "</div>",
            i2 + '<div class="pill-row"><a class="pill-link is-hot" href="#friends">%s</a> <a class="pill-link" href="#solo">%s</a> '
                 '<a class="pill-link wide-view" href="%s" data-home>%s</a></div>' % (T("help_friends", lang), T("help_solo", lang), HUB_PATH[lang], T("help_all", lang)),
            i + "</section>",
            indent + "</div>"]
    return nl.join(out)


def render_fold(nl, indent, fid, title, body, lang, cls="", opened=False):
    """Uitklapblok onderaan (<details>): werkt ook zonder JavaScript."""
    return nl.join([indent + '<details class="fold%s" id="%s"%s><summary><h2>%s</h2>%s</summary>' % (cls, fid, " open" if opened else "", T(title, lang), icon("down", 18))]
                   + [indent + "  " + b for b in body] + [indent + "</details>"])


def render_latest(logs, nl, indent, lang="en"):
    """De zes nieuwtjes: in de HTML open (breed scherm, zonder JavaScript), hub.js klapt het blok op een gsm dicht. Breed: enkel de eerste drie (hub.css)."""
    e, a = lambda s: html.escape(s, quote=False), html.escape
    rows = []
    for cfgs, ent in latest_entries(logs, lang):
        rows.append('  <li><a class="latest-item" href="%s"><b>%s</b> <time datetime="%s">%s</time> <span>%s</span></a></li>'
                    % (a(lang_url(cfgs[0][3], lang)), " · ".join(e(cfg[1]) for cfg in cfgs), a(ent["date"]), e(chief_updates.fmt_date(ent["date"], lang)),
                       e(ent[lang].strip())))
    return render_fold(nl, indent, "latest", "latest_title", ['<ol class="fold-body">'] + rows + ["</ol>"], lang, " fold--news", True)


def render_what(apps, nl, indent, lang="en"):
    """"Wat is wat?": elke tegel met gewone naam, Chief-naam en desc (ook de tekst voor zoekmachines)."""
    e = lambda s: html.escape(s, quote=False)
    rows = ['  <li><a href="%s"><b>%s (%s)</b> %s</a></li>' % (html.escape(lang_url(a["url"], lang)), e(tr(a, "plain", lang)), e(a["name"]), e(tr(a, "desc", lang)))
            for g in GROUPS for a in tiles_of(apps, g, lang)]
    return render_fold(nl, indent, "what", "what_title", ['<ul class="fold-body">'] + rows + ["</ul>"], lang)


def render_why(nl, indent, lang="en"):
    """Blok "Waarom deze spellen bestaan"."""
    return render_fold(nl, indent, "why", "why_title", ['<div class="fold-body">'] + ["  <p>%s</p>" % T("why_p%d" % n, lang) for n in (1, 2, 3)] + ["</div>"], lang)


def play_now_list(apps):
    """[(naam, pad)] van de apps met play_now ("Verras me")."""
    return [(a["name"], a["play_now"]) for a in apps if a.get("play_now")]


def render_pills(nl, indent, sid, title, rows, lang, after=None):
    """Rij met enkel namen. rows = [(naam, URL, extern)]; after = regel onder de rij."""
    return nl.join([indent + '<section id="%s"><h2>%s</h2>' % (sid, T(title, lang)), indent + '  <ul class="pill-row">']
                   + [indent + '    <li><a class="pill-link" href="%s"%s>%s</a></li>'
                      % (html.escape(url), ' target="_blank" rel="noopener"' if ext else "", html.escape(name, quote=False)) for name, url, ext in rows]
                   + [indent + "  </ul>"] + ([indent + "  " + after] if after else []) + [indent + "</section>"])


def render_follow(nl, indent, lang="en"):
    """[2026-12-15] De Chiefke-kanalen: gewone externe links."""
    return render_pills(nl, indent, "follow", "follow_title", [(n, u, True) for n, u in FOLLOW], lang)


def own_address(app, lang):
    """→ (URL, heeft een adres in die taal). [2026-12-17, ronde 3c] een tool met een adres in die taal (langs in mounts.json) →
    rechtstreeks; Count en QOTD blijven Engels."""
    m = LANG_PAGE_RX.fullmatch(app["url"])                         # [2026-12-31] ook een subpagina van een product (/chiefstats/darts/)
    if lang == "en" or not m or m.group(2) not in lang_paths(lang):
        return app["url"], lang == "en"
    return lang_url(app["url"], lang), True


def render_also(apps, nl, indent, lang="en"):
    """"Ook van Chief": de gewone naam van elke app in een compacte sectie, daarna ALSO_EXTERNAL; eronder de link naar de toolspagina."""
    rows = [(tr(app, "plain", lang), own_address(app, lang)[0], False) for app in apps] + [(r["name"], r["url"], True) for r in ALSO_EXTERNAL]
    return render_pills(nl, indent, "also", "also_title", rows, lang,
                        '<a class="text-link" href="%s">%s</a>' % (tools_path(lang), T("tools_link", lang)))


def hub_data(apps, origin=None, lang="en"):
    """Inline JSON voor de hub-JS: "Verras me", de teksten die het script zelf nodig heeft, time-out en statuspad.
    [2026-12-05, NL-hub] /nl/: URL's via lang_url (NL-adres of lang=nl), teksten uit HUB_TEXT_NL; de taal van de pagina = <html lang>."""
    texts = {k: HUB_TEXTS[lang][k] for k in JS_TEXTS}
    texts["today_new"] = texts["today_new"].replace("{n}", str(daily_count()))
    out = {
        "play_now": [{"name": n, "url": lang_url(p, lang)} for n, p in play_now_list(apps)],
        "timeout": HUB_TODAY_TIMEOUT_MS,
        "groups_max": GROUPS_MAX,
        "t": texts,
    }
    prefix = dispatcher_prefix()              # [profielen ronde 3] enkel in stand "on" een emoji op 👤 en de groepskaart (hub.js account)
    if prefix:
        out["status"] = prefix + "/api/status"
        out["rooms"], out["games"] = open_rooms(apps, lang)
    return out


def open_rooms(apps, lang):
    """[2026-12-25] ([API-adres per app], {pad van het spel: gewone naam}) voor de open kamers in de groepskaart. Welke apps dat zijn, staat enkel in
    de mountmap (apps.<app>.open_rooms). Groepen uit = niets."""
    cfg = urlmap()
    keys = {k: a["open_rooms"] for k, a in cfg.get("apps", {}).items() if a.get("open_rooms")} if cfg.get("groups") == "on" else {}
    paths = {p["path"] for p in cfg.get("products", []) if p["app"] in keys}
    return list(keys.values()), {app_path(a): tr(a, "plain", lang) for a in apps if app_path(a) in paths}


def profile_path():
    """Adres van het profielscherm in de HTML: exact het pad, zonder query (de dispatch-check telt enkel dat niet als lek). Geen mountmap
    (testkopie) = het gewone pad."""
    return (dispatcher_prefix() or "/chiefke") + "/profile/"


def urlmap():
    """De mountmap van de chiefke-app, of None zonder mountmap naast de hub (een kopie van build.py in een testsandbox)."""
    base = os.environ.get("CHIEF_HUB_CHANGELOG_BASE")   # tests op een kopie: de echte hub → de echte mountmap (read-only)
    path = os.path.join(base, "..", "21_CHIEFKE", "chiefke", "mounts.json") if base else DEFAULT_URLMAP
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as exc:
        fail("mountmap %s onleesbaar (%s)" % (path, exc))


def dispatcher_prefix():
    """[profielen ronde 3] dispatcher_prefix uit de mountmap (enige bron) voor 👤, de groepskaart en de links naar het profielscherm.
    Geen mountmap naast de hub (een kopie van build.py in een testsandbox) = None: dan vraagt de hub niets op.
    Mountmap zonder geldige prefix = exit 2."""
    cfg = urlmap()
    if cfg is None:
        return None
    prefix = cfg.get("dispatcher_prefix")
    if not (isinstance(prefix, str) and prefix.startswith("/") and not prefix.startswith("//") and not prefix.endswith("/")):
        fail("mountmap: ongeldige dispatcher_prefix %r" % (prefix,))
    return prefix


def render_hubdata(apps, origin, nl, indent, lang="en"):
    body = json.dumps(hub_data(apps, origin, lang), ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    return indent + '<script type="application/json" id="hub-data">%s</script>' % body


def read_core():
    try:
        with open(TODAY_CORE, encoding="utf-8", newline="") as f:
            core = f.read()
    except OSError as e:
        fail("today-core ontbreekt of is onleesbaar: %s" % e)
    if "</script" in core.lower() or "<!--" in core or not core.strip():
        fail("today-core: leeg, of bevat </script of <!-- (zou de markers breken)")
    return core.rstrip("\n")


# [2026-12-21, profielen ronde 4c] GROUPS en SOURCES in src/today-core.js komen uit 21_CHIEFKE/chiefke/dailies.json (enige bron van de
# dailies, ook voor de Hall of Fame in de dispatcher). build.py schrijft ze; --check = 1 (verouderd) en --target = exit 2 als ze afwijken.
_DAILIES = {}
CORE_TABLES_RE = re.compile(r"const GROUPS=\[\n.*?\n\];\nconst SOURCES=\[\n.*?\n\];", re.S)


def load_dailies(path=None):
    """dailies.json naast de mountmap (CHIEF_HUB_DAILIES: enkel tests). main_target geeft het pad naast --urlmap."""
    if not _DAILIES:
        path = os.environ.get("CHIEF_HUB_DAILIES") or path or os.path.join(CHANGELOG_BASE, "..", "21_CHIEFKE", "chiefke", "dailies.json")
        try:
            with open(path, encoding="utf-8") as f:
                _DAILIES.update(json.load(f))
        except (OSError, ValueError) as e:
            fail("dailies %s ontbreekt of is onleesbaar: %s" % (path, e))
    return _DAILIES


def core_tables(data):
    """GROUPS + SOURCES als JS, in de vorm die parse_core leest."""
    def j(v):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    try:
        groups = ",\n".join("  {id:%s,thumb:%s,title:%s,desc:%s}" % tuple(j(g[k]) for k in ("id", "thumb", "title", "desc")) for g in data["groups"])
        out = []
        for s in data["sources"]:
            rows = [d for d in data["dailies"] if d["source"] == s["id"]]
            grp = {d["group"] for d in rows}
            if len(grp) != 1:
                fail("dailies: bron %s: alle dailies horen in precies één groep" % s["id"])
            a, dyn, b = s["link"].partition("{id}")
            link = ('id=>%s+id+%s' % (j(a), j(b))) if dyn else "()=>%s" % j(a)
            head = [("id", s["id"]), ("group", grp.pop()), ("name", s.get("name")) if "name" in s else ("title", s["title"]), ("short", s["short"]),
                    ("api", s["api"]), ("home", s["home"]), ("family", s["family"]), ("pl", s["pl"])] + ([("unit", s["unit"])] if "unit" in s else [])
            items = ",\n          ".join(j([d["id"]] + d["name"] + d["desc"] + [d["thumb"]]) for d in rows)
            out.append("  {%s,\n   items:[%s],link:%s}" % (",".join("%s:%s" % (k, j(v)) for k, v in head), items, link))
    except (KeyError, TypeError) as e:
        fail("dailies: veld ontbreekt of ongeldig: %r" % e)
    return "const GROUPS=[\n%s\n];\nconst SOURCES=[\n%s\n];" % (groups, ",\n".join(out))


def sync_core(core, data):
    """src/today-core.js met de tabellen uit dailies.json."""
    if len(CORE_TABLES_RE.findall(core)) != 1:
        fail("today-core: GROUPS + SOURCES niet gevonden (vorm: const GROUPS=[ … ]; const SOURCES=[ … ];)")
    return CORE_TABLES_RE.sub(lambda _m: core_tables(data), core, count=1)


def render_daily_links(nl, indent):
    """Lijst zonder JavaScript op ChiefToday: één link per product met een daily (naam uit apps.json)."""
    names = {app_path(a): a["name"] for a in flat(load_apps())}
    out = []
    for path in daily_paths(ordered=True):
        if path not in names:
            fail("today-core: geen kaart in apps.json voor %s" % path)
        out.append('<a href="%s" data-lang-product>%s</a>' % (html.escape(path), html.escape(names[path])))
    return indent + '<p class="ns-links">%s</p>' % " · ".join(out)


GROUP_LINE_RE = re.compile(r'\{id:"([a-z][a-z0-9-]*)",thumb:"([a-z][a-z0-9-]*)",title:\["([^"]+)","([^"]+)"\],desc:\["([^"]+)","([^"]+)"\]\}')
ITEM_RE = re.compile(r'\["([a-z0-9]+)","([^"]+)","([^"]+)","([^"]+)","([^"]+)","([a-z][a-z0-9-]*)"\]')


def parse_core(core=None):
    """[2026-12-05] GROUPS + SOURCES uit src/today-core.js (vorm: één regel per groep, één blok per bron) → (groups, sources):
    groups = [{id, thumb, title, desc}] (GROUPS-volgorde), sources = [{id, group, items: [(id, en, nl, desc_en, desc_nl, thumb)]}].
    Fout (bron zonder/met onbekende group, lege groep, item zonder omschrijving of thumb, te lange tekst, onbekende thumb) → exit 2."""
    core = read_core() if core is None else core
    mg = re.search(r"const GROUPS=\[\n(.*?)\n\];", core, re.S)
    ms = re.search(r"const SOURCES=\[\n(.*?)\n\];", core, re.S)
    if not mg or not ms:
        fail("today-core: GROUPS of SOURCES ontbreekt (vorm: const GROUPS=[ … ]; const SOURCES=[ … ];)")
    lines = [l.strip().rstrip(",") for l in mg.group(1).split("\n") if l.strip()]
    groups, thumbs, row_thumbs = [], load_thumbs(), load_row_thumbs()
    for l in lines:
        m = GROUP_LINE_RE.fullmatch(l)
        if not m:
            fail("today-core: GROUPS-regel onleesbaar (verwacht {id,thumb,title:[EN,NL],desc:[EN,NL]}): %s" % l[:90])
        g = {"id": m.group(1), "thumb": m.group(2), "title": [m.group(3), m.group(4)], "desc": [m.group(5), m.group(6)]}
        if g["id"] in [x["id"] for x in groups]:
            fail("today-core: GROUPS dubbele id %r" % g["id"])
        if g["thumb"] not in thumbs:
            fail("today-core: groep %s: thumb %r ontbreekt in src/thumbs/" % (g["id"], g["thumb"]))
        for t in g["desc"]:
            if len(t) > GROUP_DESC_MAX:
                fail("today-core: groep %s: omschrijving %r is %d tekens (max %d)" % (g["id"], t, len(t), GROUP_DESC_MAX))
        groups.append(g)
    if not groups:
        fail("today-core: GROUPS is leeg")
    gids = [g["id"] for g in groups]
    sources = []
    for chunk in re.split(r"\n(?=  \{id:)", ms.group(1)):
        sid = re.match(r'\s*\{id:"([a-z0-9]+)"', chunk)
        if not sid:
            fail("today-core: SOURCES-blok onleesbaar: %s" % chunk[:90])
        grp = re.findall(r'\bgroup:"([a-z0-9-]+)"', chunk)
        if len(grp) != 1:
            fail("today-core: bron %s heeft geen (of meer dan één) group — elke daily hoort in precies één groep van GROUPS" % sid.group(1))
        if grp[0] not in gids:
            fail("today-core: bron %s: onbekende group %r (GROUPS: %s)" % (sid.group(1), grp[0], ", ".join(gids)))
        mi = re.search(r"items:\[(.*?)\]\],", chunk, re.S)
        if not mi:
            fail("today-core: bron %s: items onleesbaar" % sid.group(1))
        body = mi.group(1) + "]"
        items = [m.groups() for m in ITEM_RE.finditer(body)]
        if not items or len(items) != body.count('["'):
            fail("today-core: bron %s: elk item = [id, naam EN, naam NL, omschrijving EN, omschrijving NL, thumb]" % sid.group(1))
        for it in items:
            if it[5] not in row_thumbs:
                fail("today-core: item %s/%s: thumb %r ontbreekt in src/thumbs/ en src/thumbs/today/" % (sid.group(1), it[0], it[5]))
            for t in it[3:5]:
                if len(t) > ITEM_DESC_MAX:
                    fail("today-core: item %s/%s: omschrijving %r is %d tekens (max %d)" % (sid.group(1), it[0], t, len(t), ITEM_DESC_MAX))
        sources.append({"id": sid.group(1), "group": grp[0], "items": items})
    empty = [g for g in gids if not any(s["group"] == g for s in sources)]
    if empty:
        fail("today-core: groep zonder daily: %s" % ", ".join(empty))
    return groups, sources


LINK_RE = re.compile(r'\blink:(?:id|\(\))=>((?:"[^"]*"|id)(?:\+(?:"[^"]*"|id))*)\}')


def daily_paths(core=None, ordered=False):
    """[2026-12-20, fase 2] {productpad} (ordered: [productpad] in de volgorde van SOURCES) van elke daily in SOURCES (link per item, bv. id=>"/chief"+id+"/") = de tag daily."""
    core = read_core() if core is None else core
    sources = parse_core(core)[1]
    links = LINK_RE.findall(core)
    if len(links) != len(sources):
        fail("today-core: link onleesbaar bij %d van de %d bronnen (vorm: link:id=>\"/chief\"+id+\"/\")" % (len(sources) - len(links), len(sources)))
    out, order = set(), []
    for src, expr in zip(sources, links):
        for it in src["items"]:
            url = "".join(it[0] if p == "id" else p.strip('"') for p in re.findall(r'"[^"]*"|id', expr))
            m = re.match(r"/chief[a-z0-9]+/", url)
            if not m:
                fail("today-core: bron %s: link %r begint niet met /chief…/" % (src["id"], url))
            out.add(m.group(0))
            order += [m.group(0)] if m.group(0) not in order else []
    return order if ordered else out


# ---------------------------------------------------------------------- thumbs (2026-12-05)
_THUMBS = None
_ROW_THUMBS = None


def read_thumbs(folder):
    """{sleutel: inhoud zonder buitenste <svg>} uit één map; elke regel geschonden → exit 2."""
    out = {}
    if not os.path.isdir(folder):
        fail("thumbs: map %s ontbreekt" % os.path.relpath(folder, HERE))
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".svg"):
            continue
        key, path = name[:-4], os.path.join(folder, name)
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        daily = folder == ROW_THUMBS_DIR and key.startswith(DAILY_THUMB_PREFIX)
        problems = thumb_problems(key, text, daily)
        if problems:
            fail("thumb %s: %s" % (os.path.relpath(path, THUMBS_DIR), "; ".join(problems)))
        out[key] = text.strip()[len(DAILY_THUMB_HEAD if daily else THUMB_HEAD):-len("</svg>")]
    return out


def load_thumbs():
    """src/thumbs/*.svg: de tegels (en rijen van ChiefToday die het beeld van een tegel hergebruiken)."""
    global _THUMBS
    if _THUMBS is None:
        _THUMBS = read_thumbs(THUMBS_DIR)
    return _THUMBS


def load_row_thumbs():
    """[2026-12-07] alles wat een Today-rij mag gebruiken: src/thumbs/ + src/thumbs/today/ (dubbele sleutel → exit 2)."""
    global _ROW_THUMBS
    if _ROW_THUMBS is None:
        main_set, rows = load_thumbs(), read_thumbs(ROW_THUMBS_DIR)
        both = sorted(set(main_set) & set(rows))
        if both:
            fail("thumbs: sleutel zowel in src/thumbs/ als in src/thumbs/today/: %s" % ", ".join(both))
        _ROW_THUMBS = dict(main_set, **rows)
    return _ROW_THUMBS


def daily_thumbs(check):
    """[2026-12-07] src/thumbs/today/daily-<kind>.svg = byte-identieke kopie uit chiefletters. Bron niet lokaal → niets (de
    kopieën zelf worden door parse_core geëist). check → verschil/ontbrekend/wees = exit 2; anders kopiëren (wees = exit 2)."""
    src_dir = os.path.normpath(os.path.join(CHANGELOG_BASE, DAILY_THUMBS_REL))
    if not os.path.isdir(src_dir):
        return
    hint = "run /usr/bin/python3 build.py (bron = chiefletters, nooit met de hand)"
    names = sorted(n for n in os.listdir(src_dir) if n.endswith(".svg"))
    for name in names:
        rel = DAILY_THUMB_PREFIX + name
        with open(os.path.join(src_dir, name), "rb") as f:
            data = f.read()
        path, old = os.path.join(ROW_THUMBS_DIR, rel), None
        if os.path.isfile(path):
            with open(path, "rb") as f:
                old = f.read()
        if old == data:
            continue
        if check:
            fail("thumb today/%s %s — %s" % (rel, "ontbreekt" if old is None else "verschilt van chiefletters", hint))
        write_bytes_atomic(path, data)
        print("synced src/thumbs/today/%s" % rel)
    have = [n for n in os.listdir(ROW_THUMBS_DIR) if n.startswith(DAILY_THUMB_PREFIX) and n.endswith(".svg")] \
        if os.path.isdir(ROW_THUMBS_DIR) else []
    orphans = sorted(n for n in have if n[len(DAILY_THUMB_PREFIX):] not in names)
    if orphans:
        fail("thumb today/%s: geen bron meer in chiefletters" % ", ".join(orphans))


def thumb_problems(key, text, daily=False):
    """Regels voor één thumb-bron (ook gebruikt door de tests) → [probleem, …]. daily = kopie uit chiefletters: zonder
    xmlns en kleuren als attribuut i.p.v. style (CSP daar); de rest is gelijk."""
    p = []
    head = DAILY_THUMB_HEAD if daily else THUMB_HEAD
    t = text.strip()
    if not THUMB_KEY_RE.match(key):
        p.append("sleutel: a-z, 0-9, -")
    if len(text.encode("utf-8")) > THUMB_MAX:
        p.append("%d bytes (max %d)" % (len(text.encode("utf-8")), THUMB_MAX))
    if not (t.startswith(head) and t.endswith("</svg>")) or t.count("<svg") != 1:
        p.append("moet %s…</svg> zijn (één svg)" % head)
    body = t[len(head):]
    if re.search(r"#[0-9a-fA-F]{3,8}\b", t):
        p.append("hex-kleur (enkel var(--chief-*))")
    if re.search(r"<(text|tspan|script|style|image|foreignObject|use|a)\b", body, re.I):
        p.append("verboden element (text/script/style/image/use/a …)")
    if re.search(r"https?://|href|\bid=|url\(|@import|<!--|\bon[a-z]+=", body, re.I):
        p.append("externe URL/href/id/url()/commentaar/event-handler")
    if re.search(r"\bclass\s*=", body):
        p.append("class-attribuut (klassen maakt share_styles in build.py)")
    if daily:
        if re.search(r"\bstyle\s*=", body):
            p.append("style-attribuut (chiefletters-vorm: enkel fill/stroke=\"var(--chief-…)\")")
        colours = re.findall(r"\b(?:fill|stroke)\s*=\s*[\"']([^\"']*)", body)
    else:
        if re.search(r"\b(fill|stroke)\s*=", body):
            p.append("kleur als attribuut (enkel style=\"fill:var(--chief-…)\")")
        colours = re.findall(r"(?:fill|stroke)\s*:\s*([^;\"]+)", body)
    for c in colours:
        if c.strip() != "none" and not re.fullmatch(r"var\(--chief-[a-z0-9-]+\)", c.strip()):
            p.append("kleur %r niet via var(--chief-*)" % c.strip())
            break
    return p


def item_thumbs(sources):
    """[2026-12-07] thumb-sleutels van alle Today-items."""
    return {it[5] for s in sources for it in s["items"]}


def used_thumbs(apps):
    """Gebruikte sleutels op de hub in vaste volgorde (sorted): de tegels en de drie stappen."""
    return sorted({a["thumb"] for a in apps if a.get("group")} | set(STEPS))


def render_thumbs(apps, nl, indent):
    """Sprite van de hub (EN + NL)."""
    return render_sprite(used_thumbs(apps), nl, indent, dict(load_thumbs(), **read_thumbs(STEPS_DIR)))


def render_today_thumbs(nl, indent):
    """[2026-12-07] sprite van ChiefToday: enkel de beelden van de items."""
    return render_sprite(sorted(item_thumbs(parse_core()[1])), nl, indent)


def share_styles(bodies):
    """[2026-12-20, fase 2] Slankere sprite: elke style="…" die in de sprite ≥ 2 keer voorkomt → klasse ts<n> met één CSS-regel.
    Zelfde declaraties, zelfde beeld; de bronnen in src/thumbs/ blijven ongewijzigd. → (bodies, css)"""
    seen = {}
    for b in bodies:
        for st in re.findall(r' style="([^"]*)"', b):
            seen[st] = seen.get(st, 0) + 1
    names = {st: "ts%d" % i for i, st in enumerate(sorted((x for x in seen if seen[x] > 1), key=lambda x: (-seen[x], x)))}
    out = [re.sub(r' style="([^"]*)"', lambda m: ' class="%s"' % names[m.group(1)] if m.group(1) in names else m.group(0), b)
           for b in bodies]
    return out, "".join(".%s{%s}" % (n, st) for st, n in names.items())


def render_sprite(keys, nl, indent, thumbs=None):
    """Eén verborgen sprite met een <symbol> per gebruikte thumb (enkel deze pagina; ≤ THUMBS_TOTAL_MAX)."""
    thumbs = thumbs or load_row_thumbs()
    missing = [k for k in keys if k not in thumbs]
    if missing:
        fail("thumbs ontbreken: %s" % ", ".join(missing))
    bodies, css = share_styles([thumbs[k] for k in keys])
    lines = [indent + '<svg class="thumb-sprite" width="0" height="0" aria-hidden="true" focusable="false">']
    if css:
        lines.append(indent + "  <style>%s</style>" % css)
    lines += [indent + '  <symbol id="th-%s" viewBox="%s">%s</symbol>' % (k, THUMB_VIEWBOX, b) for k, b in zip(keys, bodies)]
    lines.append(indent + "</svg>")
    out = nl.join(lines)
    if len(out.encode("utf-8")) > THUMBS_TOTAL_MAX:
        fail("thumbs: inline sprite %d bytes (max %d)" % (len(out.encode("utf-8")), THUMBS_TOTAL_MAX))
    return out


def thumb_svg(key, cls):
    """Eén beeld uit de sprite (decoratief)."""
    return ('<svg class="%s" viewBox="%s" aria-hidden="true" focusable="false"><use href="#th-%s"/></svg>'
            % (cls, THUMB_VIEWBOX, html.escape(key)))


# ---------------------------------------------------------------------- commentaar uit de uitvoer (2026-12-10)
JS_REGEX_BEFORE = set("(,=:[!&|?{};+-*%<>~^")
JS_REGEX_KEYWORDS = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw", "instanceof",
                     "yield", "await"}
IDENT_CHAR_RE = re.compile(r"[A-Za-z0-9_$]")


def _line_start(out):
    """Index in out (lijst van stukken, samengevoegd) van het begin van de huidige regel + of die tot nu toe leeg is."""
    text = "".join(out)
    i = text.rfind("\n") + 1
    return text, i, not text[i:].strip()


def _drop_comment(out, src, j, inline_join):
    """Commentaar src[..j) weggelaten. Stond het alleen op zijn regel (enkel witruimte ervoor en erna), dan verdwijnt de
    hele regel (inclusief regeleinde); anders blijft de rest van de regel staan (spatie als twee woorden zouden plakken)."""
    text, ls, blank_before = _line_start(out)
    k = j
    while k < len(src) and src[k] in " \t":
        k += 1
    if blank_before and (k >= len(src) or src[k] == "\n"):
        return [text[:ls]], min(k + 1, len(src))
    if not inline_join:
        return [text], j
    prev = text[-1:] if text else ""
    nxt = src[j:j + 1]
    if prev and nxt and IDENT_CHAR_RE.match(prev) and IDENT_CHAR_RE.match(nxt):
        return [text, " "], j
    if k < len(src) and src[k] == "\n":
        return [text.rstrip(" \t")], k
    return [text], j


def strip_js(src):
    """/* … */ (behalve /*! … */) en volledige-regel-// uit JS; strings, template literals (met ${…}) en regex-literals
    blijven onaangeroerd, // midden in een regel ook. Enkel voor de UITVOER, nooit op een bronbestand."""
    out, i, n = [], 0, len(src)
    prev_sig = ""            # laatste betekenisvolle teken/woord (regex of deling?)
    tpl = []                 # stapel open ${ in template literals: diepte van { binnen de expressie
    while i < n:
        c = src[i]
        two = src[i:i + 2]
        if two == "/*" and src[i:i + 3] != "/*!":
            j = src.find("*/", i + 2)
            if j < 0:
                fail("strip_js: niet-afgesloten /* … */")
            out, i = _drop_comment(out, src, j + 2, True)
            continue
        if two == "//":
            j = src.find("\n", i)
            j = n if j < 0 else j
            text, ls, blank_before = _line_start(out)
            if blank_before:
                out, i = [text[:ls]], min(j + 1, n)
            else:
                out.append(src[i:j])
                i = j
            continue
        if two == "/*":                                   # /*! … */ = licentie: verbatim
            j = src.find("*/", i + 2)
            if j < 0:
                fail("strip_js: niet-afgesloten /*! … */")
            out.append(src[i:j + 2])
            i = j + 2
            continue
        if c in "'\"":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                elif src[j] == "\n":
                    fail("strip_js: string zonder einde op dezelfde regel")
                j += 1
            out.append(src[i:j + 1])
            i, prev_sig = j + 1, c
            continue
        if c == "`" or (c == "}" and tpl and tpl[-1] == 0):
            if c == "}":
                tpl.pop()
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "`":
                    break
                if src[j:j + 2] == "${":
                    break
                j += 1
            if j >= n:
                fail("strip_js: template literal zonder einde")
            if src[j] == "`":
                out.append(src[i:j + 1])
                i, prev_sig = j + 1, "`"
            else:
                out.append(src[i:j + 2])
                tpl.append(0)
                i, prev_sig = j + 2, "{"
            continue
        if c == "/":
            word = prev_sig
            if prev_sig == "" or prev_sig in JS_REGEX_BEFORE or word in JS_REGEX_KEYWORDS:
                j, cls = i + 1, False
                while j < n:
                    if src[j] == "\\":
                        j += 2
                        continue
                    if src[j] == "\n":
                        fail("strip_js: regex-literal zonder einde op dezelfde regel")
                    if src[j] == "[":
                        cls = True
                    elif src[j] == "]":
                        cls = False
                    elif src[j] == "/" and not cls:
                        break
                    j += 1
                j += 1
                while j < n and IDENT_CHAR_RE.match(src[j]):
                    j += 1                                # vlaggen
                out.append(src[i:j])
                i, prev_sig = j, "/re"
                continue
            out.append(c)
            i, prev_sig = i + 1, c
            continue
        if IDENT_CHAR_RE.match(c):
            j = i
            while j < n and IDENT_CHAR_RE.match(src[j]):
                j += 1
            out.append(src[i:j])
            i, prev_sig = j, src[i:j]
            continue
        if tpl:
            if c == "{":
                tpl[-1] += 1
            elif c == "}":
                tpl[-1] -= 1
        out.append(c)
        if not c.isspace():
            prev_sig = c
        i += 1
    if tpl:
        fail("strip_js: ${ zonder einde in een template literal")
    return "".join(out)


def strip_css(src):
    """/* … */ (behalve /*! … */) uit CSS; tekst tussen quotes (content:"…", url("…")) blijft."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if src[i:i + 2] == "/*":
            j = src.find("*/", i + 2)
            if j < 0:
                fail("strip_css: niet-afgesloten /* … */")
            if src[i:i + 3] == "/*!":
                out.append(src[i:j + 2])
                i = j + 2
            else:
                out, i = _drop_comment(out, src, j + 2, True)
            continue
        if c in "'\"":
            j = i + 1
            while j < n and src[j] != c and src[j] != "\n":
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


CORE_LANG_SLOT = "const NL_PATHS=[];"
CORE_OWN_SLOT = "const OWN_LANG={};"


def stripped_core():
    """src/today-core.js zoals hij in de pagina's staat: zonder commentaar (de byte-identiek-check vergelijkt hiermee).
    [2026-12-16] NL_PATHS = de producten met een eigen NL-adres, ingevuld uit langs in mounts.json (geen lijst in src/).
    [2026-12-24] OWN_LANG idem: de spellen met één adres in een andere taal dan Engels."""
    core = strip_js(read_core()).rstrip("\n")
    nl_paths = lang_paths("nl")                                      # laadt ook _OWN_LANG
    for slot, value in ((CORE_LANG_SLOT, nl_paths), (CORE_OWN_SLOT, _OWN_LANG)):
        if core.count(slot) != 1:
            fail("today-core: verwacht precies één regel %s" % slot)
        core = core.replace(slot, "%s%s;" % (slot[:-3], json.dumps(value, separators=(",", ":"))))
    return core


def render_core(nl, indent):
    """src/today-core.js zonder commentaar (strip_js; regeleinden van de pagina) in een <script> zonder attributen."""
    core = stripped_core().replace("\r\n", "\n").replace("\n", nl)
    return indent + "<script>" + nl + core + nl + indent + "</script>"


def read_inline(name):
    """Bron van een HUBCSS/HUBJS/PAGECSS/PAGEJS-blok (src/), luid falen als hij ontbreekt of de pagina zou breken."""
    tag, path = INLINE_SOURCES[name]
    try:
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        fail("%s: %s" % (name, e))
    if ("</%s" % tag) in text.lower() or "<!--" in text or not text.strip():
        fail("%s: %s is leeg, of bevat </%s of <!-- (zou de markers breken)" % (name, os.path.relpath(path, HERE), tag))
    return text


def render_inline(name):
    """Renderer voor replace_block: <style>/<script> met de bron uit src/ zonder commentaar."""
    tag, _path = INLINE_SOURCES[name]
    strip = strip_css if tag == "style" else strip_js

    def render(nl, indent):
        body = strip(read_inline(name)).rstrip("\n").replace("\r\n", "\n").replace("\n", nl)
        return indent + "<%s>" % tag + nl + body + nl + indent + "</%s>" % tag
    return render


def core_block(text):
    """Inhoud tussen de TODAYCORE-markers (voor de één-bron-test en --check)."""
    m = re.search(r"<!-- TODAYCORE:START -->(.*?)<!-- TODAYCORE:END -->", text, re.S)
    return m.group(1) if m else None


def bi(en, nl_text, bilingual):
    """Tekst in beide talen ([data-l], updates.css) of enkel Engels (escaped)."""
    e = lambda s: html.escape(s, quote=False)
    if not bilingual:
        return e(en)
    return '<span data-l="en">%s</span><span data-l="nl">%s</span>' % (e(en), e(nl_text))


def bi_aria(nl_text, two):
    """[2026-12-07] NL-tegenhanger van een aria-label op een tweetalige updates-pagina (LANG_JS wisselt); anders niets."""
    return ' data-aria-nl="%s"' % html.escape(nl_text) if two else ""


def render_updlink(cfg, data, nl, indent):
    """Link "What's new" in de ?-sheet van dice/bingo (enkel Engels) / today (EN + NL) + updates.js (bolletje op ?)."""
    gid, name, rel, url, own = cfg
    multi = len(page_langs(own)) > 1
    link = bi(chief_updates.TEXTS["en"]["link"], chief_updates.TEXTS["nl"]["link"], own in BILINGUAL or multi).replace("'", "&#39;")
    return nl.join([
        indent + '<a id="upd-link" class="chief-upd-link" href="/%s/updates/"%s>%s</a>'
        % (own, ' data-lang-href="updates/"' if multi else "", link),
        indent + '<script src="%sassets/updates/updates.js" data-game="%s" data-latest="%s" defer></script>'
        % ("/" if multi else "../", gid, chief_updates.latest(data)),
    ])


def render_updates_page(cfg, data, footer, lang="en"):
    """Volledige statische pagina <own>/updates/index.html (Engels zoals het spel; BILINGUAL: EN + NL in de HTML met
    EN|NL-toggle); footerblok = dat van chief-brand-sync. title/description/canonical/og altijd Engels.
    [2026-12-16] Pagina met een NL-adres (page_langs): lang = "nl" → <own>/nl/updates/index.html met NL title, description,
    canonical, og en aria-labels; beide talen staan in beide pagina's ([data-l]) en page-lang.js wisselt ter plaatse."""
    gid, name, rel, url, own = cfg
    langs = page_langs(own)
    multi = len(langs) > 1
    root = "/" if multi else "../../"                                   # na replaceState mag geen pad van het adres afhangen
    home = "/%s/%s" % (own, "" if lang == "en" else lang + "/")
    url = lang_url(url, lang) if multi else url
    e = lambda s: html.escape(s, quote=False)
    a = html.escape
    two = own in BILINGUAL or multi
    ctx = chief_updates.page_context(data, name)
    t = ctx["upd_t"]["en"]
    tn = ctx["upd_t"]["nl"]

    def B(key):
        return bi(t[key], tn[key], two)

    def L(obj):
        return bi(obj["en"], obj["nl"], two)

    def aria(en, nl_text):
        """aria-label in de taal van de pagina; tweetalig: beide varianten erbij voor het wisselen."""
        if not multi:
            return ' aria-label="%s"%s' % (a(en), bi_aria(nl_text, two))
        return ' aria-label="%s" data-aria-en="%s" data-aria-nl="%s"' % (a(nl_text if lang == "nl" else en), a(en), a(nl_text))

    def to(sub):
        return ' data-lang-href="%s"' % sub if multi else ""
    descs = {"en": chief_updates.description(name, data), "nl": "%(about)s %(launched)s." % tn}
    titles = {"en": "What's new in %s" % name, "nl": "Nieuw in %s" % name}
    desc, title = descs[lang], titles[lang]
    og = own if lang == "en" else "%s-%s" % (own, lang)
    icons = root + "assets/icons/%s/" % own
    lines = [
        "<!doctype html>",
        html_tag(own, lang, "updates/") if multi else '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        '<meta name="theme-color" content="#0a0a0a">',
        "<!-- GENERATED by build.py uit changelog/%s.json (enkel het footerblok komt van chief-brand-sync) -->" % gid,
    ] + ([render_pagelang("\n", "")] if multi else []) + [
        '<link rel="icon" href="%sfavicon.ico" sizes="16x16 32x32 48x48">' % icons,
    ] + (['<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">' % icons]       # [2026-11-28] enkel als die bestaat
         if os.path.isfile(os.path.join(HERE, "assets", "icons", own, "favicon.svg")) else []) + [
        '<link rel="icon" type="image/png" sizes="32x32" href="%sfavicon-32.png">' % icons,
        '<link rel="apple-touch-icon" href="%sapple-touch-icon.png">' % icons,
        "<title>%s</title>" % e(title),
        '<meta name="description" content="%s">' % a(desc),
        '<link rel="canonical" href="%s">' % a(url),
    ] + (hreflang_lines(cfg[3], langs) + og_locale_lines(lang, langs) if multi else []) + [
        '<meta property="og:type" content="website">',
        '<meta property="og:url" content="%s">' % a(url),
        '<meta property="og:title" content="%s">' % a(title),
        '<meta property="og:description" content="%s">' % a(desc),
        '<meta property="og:site_name" content="chiefke">',
        '<meta property="og:image" content="https://www.chiefke.com/assets/og/%s.png">' % og,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:site" content="@ChiefXBelgium">',
        '<meta name="twitter:title" content="%s">' % a(title),
        '<meta name="twitter:description" content="%s">' % a(desc),
        '<meta name="twitter:image" content="https://www.chiefke.com/assets/og/%s.png">' % og,
    ] + ['<link rel="stylesheet" href="%sassets/%s">' % (root, f) for f in
         ("brand/chief-tokens.css", "brand/chief-gamebar.css", "brand/chief-footer.css", "updates/updates.css")] + [
        "<style>",
        "html{color-scheme:dark}",
        "body{margin:0;background:var(--chief-bg);color:var(--chief-text);font-family:var(--chief-font-body);"
        "min-height:100vh;min-height:100dvh;display:flex;flex-direction:column;overflow-x:hidden}",
        ".chief-wordmark span{color:var(--chief-accent)}",
        "</style>",
    ] + (["<script>%s</script>" % LANG_JS] if two and not multi else []) + [
        '<script src="%sassets/updates/updates.js" data-game="%s" data-latest="%s" data-page="updates"%s defer></script>'
        % (root, gid, chief_updates.latest(data), ' data-i18n="ChiefHubI18n"' if two and not multi else ""),
        "</head>",
        "<body>",
        '<header class="chief-gamebar">',
        '  <a class="chief-wordmark" href="%s"%s>Chief<span>%s</span></a>' % (home, to(""), e(name[len(NAME_PREFIX):])),
        '  <div class="chief-gamebar__actions">',
    ] + (['    <div class="chief-lang" role="group"%s>%s</div>' % (aria("Language", "Taal"), "".join(
        '<button type="button" data-lang="%s" aria-pressed="%s"%s>%s</button>'
        % (l, "true" if l == lang else "false", ' data-title="%s"' % a(titles[l]) if multi else "", l.upper())
        for l in HUB_LANGS))] if two else []) + [
        '    <button id="btn-help" class="chief-gamebar__btn chief-gamebar__btn--help" type="button"%s '
        'aria-haspopup="dialog" aria-controls="help">?</button>' % aria("How to play", "Hoe speel je" if not multi else "Hoe werkt het"),
        '    <a id="btn-home" class="chief-gamebar__btn chief-gamebar__btn--home" href="%s"%s aria-label="%s">⌂</a>' % (home, to(""), a(name)),
        "  </div>",
        "</header>",
        "",
        '<main class="upd">',
        "  <h1>%s</h1>" % B("title"),
        '  <p class="upd-about">%s</p>' % B("about"),
    ]
    for m in ctx["upd_months"]:
        lines += ['  <section class="upd-month" aria-labelledby="m-%s">' % m["key"],
                  '    <h2 id="m-%s">%s</h2>' % (m["key"], L(m)),
                  '    <ol class="upd-list">']
        for ent in m["entries"]:
            lines += ['      <li class="upd-entry">',
                      '        <div class="upd-meta"><time class="upd-date" datetime="%s">%s</time>'
                      '<span class="upd-kind upd-kind--%s">%s</span></div>'
                      % (a(ent["date"]), L(ent["day"]), ent["kind"], L(ent["label"])),
                      '        <p class="upd-text">%s</p>' % L(ent),
                      "      </li>"]
        lines += ["    </ol>", "  </section>"]
    lines += [
        '  <p class="upd-launched">%s</p>' % B("launched"),
        "</main>",
        "",
        '<div id="help" class="chief-sheet" hidden>',
        '  <div class="chief-sheet__box" role="dialog" aria-modal="true" aria-labelledby="help-title">',
        '    <div class="chief-sheet__head"><h2 id="help-title">%s</h2><button id="btn-help-close" class="chief-gamebar__btn" '
        'type="button"%s>✕</button></div>' % (B("title"), aria("Close", "Sluiten")),
        '    <p class="upd-sheet-text">%s</p>' % B("about"),
        '    <a class="chief-upd-link" href="%s"%s>%s</a>' % (home, to(""), B("back")),
        "  </div>",
        "</div>",
        footer,
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------- privacy + terms (2026-12-05)
# Centrale privacyverklaring en gebruiksvoorwaarden voor heel chiefke.com: /privacy/ + /terms/ (EN, x-default) en
# /nl/privacy/ + /nl/terms/ (NL), elk een eigen indexeerbare URL met hreflang ertussen. Bron = één HTML-fragment per
# document en taal in src/legal/<doc>.<taal>.html (src/ gaat niet mee naar de doeluitvoer); titel, description en datum
# hier in LEGAL_META. De pagina's krijgen de gedeelde footer van chief-brand-sync (pagina's in footer.pages van doel hub,
# het blok tussen de CHIEF-FOOTER-markers blijft staan, zoals bij de updates-pagina's). EN|NL = twee links (elke taal
# zijn URL) die chiefke.lang zetten; ⌂ = de hub in de taal van de pagina ("/" of "/nl/", NL-hub 2026-12-05). Inventaris achter de tekst: 06_NOTES/SCRIPTS/CHIEFS_PRIVACY.md.
LEGAL_SRC = os.path.join(HERE, "src", "legal")
LEGAL_ORIGIN = "https://www.chiefke.com"
LEGAL_UPDATED = ("2026-12-31", {"en": "Last updated: 31 December 2026", "nl": "Laatst bijgewerkt: 31 december 2026"})   # [ChiefStats darts]
LEGAL_DOCS = ("privacy", "terms")
LEGAL_LANGS = ("en", "nl")
LEGAL_META = {   # (h1 + og-titel, <title>, meta description ≤ META_MAX, in de taal van de pagina)
    ("privacy", "en"): ("Privacy statement", "Privacy — chiefke.com",
                        "How chiefke.com handles your data: no account needed, no ads, no analytics, no tracking. "
                        "Only what the games need to work."),
    ("privacy", "nl"): ("Privacyverklaring", "Privacy — chiefke.com",
                        "Hoe chiefke.com met je gegevens omgaat: geen account nodig, geen advertenties, geen analytics, "
                        "geen tracking. Enkel wat de spellen nodig hebben."),
    ("terms", "en"): ("Terms of use", "Terms — chiefke.com",
                      "The short terms of use for the free games and tools on chiefke.com: free, as is, fair use, Belgian law."),
    ("terms", "nl"): ("Gebruiksvoorwaarden", "Voorwaarden — chiefke.com",
                      "De korte gebruiksvoorwaarden voor de gratis spellen en tools op chiefke.com: gratis, zoals ze zijn, "
                      "eerlijk gebruik, Belgisch recht."),
}
LEGAL_HOME = {"en": "All games", "nl": "Alle spellen"}
LEGAL_LOCALE = {"en": "en_US", "nl": "nl_BE"}
LEGAL_JS = ('document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest('
            '".chief-lang a[data-lang]"):null;if(a){try{localStorage.setItem("chiefke.lang",a.getAttribute("data-lang"))}'
            'catch(x){}}});')
LEGAL_COMMENT = re.compile(r"\A\s*<!--.*?-->\s*", re.S)


def legal_path(doc, lang):
    """URL-pad van een legal-pagina: EN = /<doc>/, NL = /nl/<doc>/."""
    return ("/%s/" % doc) if lang == "en" else ("/nl/%s/" % doc)


def legal_file(doc, lang):
    return os.path.join(HERE, *[x for x in legal_path(doc, lang).split("/") if x]) + os.sep + "index.html"


def legal_fragment(doc, lang):
    """src/legal/<doc>.<taal>.html zonder het doc-commentaar bovenaan; ontbreekt of leeg → exit 2."""
    p = os.path.join(LEGAL_SRC, "%s.%s.html" % (doc, lang))
    try:
        with open(p, encoding="utf-8") as f:
            text = LEGAL_COMMENT.sub("", f.read(), count=1).strip("\n")
    except OSError as e:
        fail("legal: %s" % e)
    if not text.strip():
        fail("legal: %s is leeg" % os.path.relpath(p, HERE))
    if re.search(r"<script\b|\bsrc\s*=", text, re.I):
        fail("legal: %s: geen scripts of ingeladen bronnen in een fragment" % os.path.relpath(p, HERE))
    return text


def static_head(lang, paths, note, h1, title, desc, img):
    """[2026-12-28] <!doctype> t/m twitter:image van een statische pagina met een adres per taal (legal, tools). paths = {taal: pad};
    canonical, hreflang en og absoluut op www; note = waar de pagina vandaan komt."""
    if len(desc) > META_MAX:
        fail("%s: description > %d tekens" % (paths[lang], META_MAX))
    a = html.escape
    url = LEGAL_ORIGIN + paths[lang]
    up = "../" * (paths[lang].strip("/").count("/") + 1)
    return [
        "<!doctype html>",
        '<html lang="%s">' % lang,
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        '<meta name="theme-color" content="#0a0a0a">',
        "<!-- GENERATED by build.py uit %s (enkel het footerblok komt van chief-brand-sync) -->" % note,
        '<link rel="icon" href="%sfavicon.ico" sizes="16x16 32x32 48x48">' % up,
        '<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">' % up,
        '<link rel="icon" type="image/png" sizes="32x32" href="%sfavicon-32.png">' % up,
        '<link rel="apple-touch-icon" href="%sapple-touch-icon.png">' % up,
        "<title>%s</title>" % html.escape(title, quote=False),
        '<meta name="description" content="%s">' % a(desc),
        '<link rel="canonical" href="%s">' % a(url),
    ] + ['<link rel="alternate" hreflang="%s" href="%s">' % (hl, a(LEGAL_ORIGIN + paths[l]))
         for hl, l in (("en", "en"), ("nl", "nl"), ("x-default", "en"))] + [
        '<meta property="og:type" content="website">',
        '<meta property="og:url" content="%s">' % a(url),
        '<meta property="og:title" content="%s">' % a(h1),
        '<meta property="og:description" content="%s">' % a(desc),
        '<meta property="og:site_name" content="chiefke">',
        '<meta property="og:locale" content="%s">' % LEGAL_LOCALE[lang],
        '<meta property="og:image" content="https://www.chiefke.com/assets/og/%s">' % img,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:site" content="@ChiefXBelgium">',
        '<meta name="twitter:title" content="%s">' % a(h1),
        '<meta name="twitter:description" content="%s">' % a(desc),
        '<meta name="twitter:image" content="https://www.chiefke.com/assets/og/%s">' % img,
    ] + ['<link rel="stylesheet" href="%sassets/brand/chief-%s.css">' % (up, x) for x in ("tokens", "gamebar", "footer")]


def static_bar(lang, paths):
    """Kop van zo'n pagina: wordmark, EN|NL (twee links) en ⌂ naar de hub in de taal van de pagina."""
    return [
        '<header class="chief-gamebar">',
        '  <a class="chief-wordmark" href="%s">chief<span>ke</span></a>' % HUB_PATH[lang],     # [NL-hub] /nl/ op NL
        '  <div class="chief-gamebar__actions">',
        '    <nav class="chief-lang" aria-label="%s">%s</nav>' % ("Language" if lang == "en" else "Taal", "".join(
            '<a href="%s" hreflang="%s" lang="%s" data-lang="%s"%s>%s</a>'
            % (paths[l], l, l, l, ' aria-current="page"' if l == lang else "", l.upper()) for l in LEGAL_LANGS)),
        '    <a id="btn-home" class="chief-gamebar__btn chief-gamebar__btn--home" href="%s" aria-label="%s" title="%s">⌂</a>'
        % (HUB_PATH[lang], LEGAL_HOME[lang], LEGAL_HOME[lang]),
        "  </div>",
        "</header>",
        "",
    ]


def render_legal_page(doc, lang, footer):
    """Volledige statische pagina <doc>/index.html of nl/<doc>/index.html."""
    h1, title, desc = LEGAL_META[(doc, lang)]
    paths = {l: legal_path(doc, l) for l in LEGAL_LANGS}
    up = "../" * (paths[lang].strip("/").count("/") + 1)
    lines = static_head(lang, paths, "src/legal/%s.%s.html" % (doc, lang), h1, title, desc, "chiefke.png") + [
        '<link rel="stylesheet" href="%sassets/legal/legal.css">' % up,
        "</head>",
        "<body>",
    ] + static_bar(lang, paths) + [
        '<main class="legal">',
        "<h1>%s</h1>" % html.escape(h1, quote=False),
        '<p class="legal-updated"><time datetime="%s">%s</time></p>' % (LEGAL_UPDATED[0], html.escape(LEGAL_UPDATED[1][lang], quote=False)),
        legal_fragment(doc, lang),
        "</main>",
        "",
        footer,
        "<script>%s</script>" % LEGAL_JS,
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(lines)


def with_old_footer(path, render):
    """→ (pad, oude inhoud of None, nieuwe inhoud); render(footerblok): het bestaande blok blijft (chief-brand-sync)."""
    old = read_text(path) or None
    m = FOOTER_RE.search(old or "")
    return path, old, render(m.group(0) if m else EMPTY_FOOTER)


def build_legal_page(doc, lang):
    return with_old_footer(legal_file(doc, lang), lambda footer: render_legal_page(doc, lang, footer))


def legal_pages():
    return [build_legal_page(d, l) for d in LEGAL_DOCS for l in LEGAL_LANGS]


# ---------------------------------------------------------------------- toolspagina /tools/ + /nl/tools/ (2026-12-28)
TOOLS_META = {   # (h1 + og-titel, <title>, meta description ≤ META_MAX); "online" enkel in de <title>
    "en": ("Tools", "Free online tools, no sign-up | Chiefke",
           "Free tools in your browser: a random picker, score sheets, a football ranking, text and file encryption, Bitcoin DCA and fees, and a blackjack trainer."),
    "nl": ("Tools", "Gratis online tools, zonder account | Chiefke",
           "Gratis tools in je browser: loting, scorebladen, een voetbalranking, bestanden versleutelen, Bitcoin-DCA en -fees, en een blackjack-trainer."),
}
TOOLS_TEXT = {
    "en": {"lead": "Free, no account needed.", "open": "Open", "other": "In English"},
    "nl": {"lead": "Gratis en zonder account.", "open": "Openen", "other": "In het Engels"},
}
TOOLS_OG = {"en": "tools.png", "nl": "tools-nl.png"}


def tools_path(lang):
    return "/tools/" if lang == "en" else "/%s/tools/" % lang


def render_tool(app, lang):
    """Eén grote tegel = één link naar de landing in de taal van de pagina. Geen adres in die taal → klein "In het Engels"."""
    e = lambda x: html.escape(x, quote=False)
    url, own = own_address(app, lang)
    key, tx = app["thumb"], TOOLS_TEXT[lang]
    return ['<li><a class="tool" href="%s"%s aria-labelledby="tool-%s" aria-describedby="tool-%s-desc">'
            % (html.escape(url), "" if own else ' hreflang="en"', key, key),
            "  " + thumb_svg(key, "tool-img"),
            '  <h2 class="tool-name" id="tool-%s">%s</h2>' % (key, e(tr(app, "plain", lang))),
            '  <p class="tool-desc" id="tool-%s-desc">%s</p>' % (key, e(tr(app, "desc", lang))),
            '  <ul class="tool-points">%s</ul>' % "".join("<li>%s</li>" % e(x) for x in tr(app, "points", lang)),
            '  <div class="tool-foot"><span class="tool-btn">%s</span>%s</div>'
            % (e(tx["open"]), "" if own else ' <span class="tool-note">%s</span>' % e(tx["other"])),
            "</a></li>"]


def render_tools_page(apps, lang, footer):
    """Volledige statische pagina tools/index.html of nl/tools/index.html; apps = de tools in TOOL_ORDER."""
    h1, title, desc = TOOLS_META[lang]
    paths = {l: tools_path(l) for l in LEGAL_LANGS}
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": LEGAL_ORIGIN + paths[lang], "description": desc,
          "inLanguage": lang, "isAccessibleForFree": True, "publisher": {"@type": "Organization", "name": ORG_NAME, "url": LEGAL_ORIGIN + "/"},
          "mainEntity": {"@type": "ItemList", "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "item": software_item(app, own_address(app, lang)[0], lang)} for i, app in enumerate(apps)]}}
    lines = static_head(lang, paths, "apps.json + src/tools.css", h1, title, desc, TOOLS_OG[lang])
    lines += ["<script>%s%s</script>" % (ref_strip_js(), langboot_js(lang, paths["nl"], ".chief-lang")),
              render_inline("TOOLSCSS")("\n", ""),
              '<script type="application/ld+json">', json.dumps(ld, ensure_ascii=False, indent=2).replace("</", "<\\/"), "</script>",
              "</head>",
              "<body>",
              render_sprite(sorted(a["thumb"] for a in apps), "\n", "", load_thumbs())] + static_bar(lang, paths)
    lines += ['<main class="tools-page">',
              "<h1>%s</h1>" % html.escape(h1, quote=False),
              '<p class="tools-lead">%s</p>' % html.escape(TOOLS_TEXT[lang]["lead"], quote=False),
              '<ul class="tools">'] + [x for app in apps for x in render_tool(app, lang)] + ["</ul>", "</main>", "", footer, "</body>", "</html>", ""]
    return "\n".join(lines)


def tools_pages(groups):
    """→ [(pad, oud, nieuw)] voor /tools/ en /nl/tools/."""
    by = {a["name"]: a for a in flat(groups)}
    apps = [by[n] for n in TOOL_ORDER]
    return [with_old_footer(os.path.join(HERE, *tools_path(l).strip("/").split("/"), "index.html"),
                            lambda footer, l=l: render_tools_page(apps, l, footer)) for l in LEGAL_LANGS]


def updates_page_path(own, lang="en"):
    return os.path.join(HERE, own, *([] if lang == "en" else [lang]), "updates", "index.html")


def build_updates_pages(cfg, data):
    """[2026-12-16] de updates-pagina in elke taal met een eigen adres."""
    return [build_updates_page(cfg, data, l) for l in page_langs(cfg[4])]


def build_updates_page(cfg, data, lang="en"):
    """→ (pad, oude inhoud of None, nieuwe inhoud); het bestaande footerblok blijft (chief-brand-sync)."""
    path = updates_page_path(cfg[4], lang)
    old = None
    footer = EMPTY_FOOTER
    if os.path.isfile(path):
        with open(path, encoding="utf-8", newline="") as f:
            old = f.read()
        m = FOOTER_RE.search(old)
        if m:
            footer = m.group(0)
    return path, old, render_updates_page(cfg, data, footer, lang)


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = os.path.join(os.path.dirname(path), "." + os.path.basename(path) + ".partial")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    if os.path.exists(path):
        os.chmod(tmp, os.stat(path).st_mode)
    os.replace(tmp, path)


def token_value(name):
    """Waarde van een --chief-*-token uit de brand-sync-kopie (de bron is 11_CHIEF_ASSETS/brand/chief-tokens.css)."""
    try:
        with open(TOKENS, encoding="utf-8") as f:
            css = f.read()
    except OSError as e:
        fail("tokens: %s" % e)
    m = re.search(r"%s\s*:\s*([^;]+);" % re.escape(name), css)
    if not m:
        fail("tokens: %s ontbreekt in %s" % (name, os.path.relpath(TOKENS, HERE)))
    return m.group(1).strip()


def render_manifest():
    """manifest.webmanifest van de hub (scope /). Idempotent: zelfde tokens → identieke bytes."""
    for icon, _ in MANIFEST_ICONS:
        if not os.path.isfile(os.path.join(HERE, icon)):
            fail("manifest: icoon %s ontbreekt (chief_icon_engine.py --site hub)" % icon)
    bg = token_value("--chief-bg")
    icons = [{"src": "/" + icon, "sizes": size, "type": "image/png", "purpose": purpose}
             for purpose in ("any", "maskable") for icon, size in MANIFEST_ICONS]
    data = {"id": "/", "name": MANIFEST_NAME, "short_name": MANIFEST_NAME, "start_url": "/", "scope": "/",
            "display": "standalone", "background_color": bg, "theme_color": bg, "icons": icons}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def read_text(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def replace_block(src, name, render, nl):
    pat = re.compile(r"(<!-- %s:START -->)(.*?)(\n?)([ \t]*)(<!-- %s:END -->)" % (name, name), re.S)
    matches = pat.findall(src)
    if len(matches) != 1:
        fail("index.html: expected exactly 1 %s:START/END marker pair, found %d" % (name, len(matches)))
    indent = pat.search(src).group(4)
    return pat.sub(lambda m: m.group(1) + nl + render(nl, indent) + nl + indent + m.group(5), src)


# ---------------------------------------------------------------------- og-beelden met ?v= (2026-12-01)
OG_HASH_LEN = 10      # = chief_assets.HASH_LEN van de Flask-sites (sha256-prefix van de inhoud)
OG_HOSTS = ("chiefke.com", "www.chiefke.com")
OG_META_RX = re.compile(r'(<meta\s+(?:property="og:image(?::secure_url)?"|name="twitter:image")\s+content=")'
                        r'(https://[^"?#]+)(?:\?v=[0-9a-f]*)?(")')
OG_LDBLOCK_RX = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
OG_LDIMG_RX = re.compile(r'("image"\s*:\s*")(https://[^"?#]+)(?:\?v=[0-9a-f]*)?(")')


class OgImageError(ValueError):
    """og-beeld ontbreekt of hoort niet bij deze site."""


def og_versioner(root, hosts, prefix=""):
    """→ stamp(text): ?v=<inhoudshash> op elke og:image(:secure_url), twitter:image en JSON-LD "image"-URL. De URL
    (https://<host in hosts>/<prefix><pad>) wijst naar <root>/<pad>; hash één keer per bestand. Idempotent (oude ?v=
    vervangen). [ronde E] prefix = pad van de site op de host zonder / vooraan (fees: "chieffees/")."""
    root = os.path.abspath(root)
    cache = {}

    def version(url):
        host, _, path = url[len("https://"):].partition("/")
        if host not in hosts or not path.startswith(prefix):
            raise OgImageError("og-beeld op een vreemde host (verwacht %s/%s): %s" % ("|".join(hosts), prefix, url))
        path = path[len(prefix):]
        f = os.path.normpath(os.path.join(root, *path.split("/")))
        if not f.startswith(root + os.sep) or not os.path.isfile(f):
            raise OgImageError("og-beeld ontbreekt: %s → %s" % (url, f))
        if f not in cache:
            with open(f, "rb") as fh:
                cache[f] = hashlib.sha256(fh.read()).hexdigest()[:OG_HASH_LEN]
        return cache[f]

    def sub(m):
        return m.group(1) + m.group(2) + "?v=" + version(m.group(2)) + m.group(3)

    def stamp(text):
        text = OG_META_RX.sub(sub, text)
        return OG_LDBLOCK_RX.sub(lambda b: b.group(1) + OG_LDIMG_RX.sub(sub, b.group(2)) + b.group(3), text)
    return stamp


def hub_og_stamp():
    """Stempel voor de hub-bronnen (https://chiefke.com/… en www → deze repo); OgImageError = exit 2."""
    inner = og_versioner(HERE, OG_HOSTS)

    def stamp(text):
        try:
            return inner(text)
        except OgImageError as e:
            fail(str(e))
    return stamp


def og_pages():
    """Elk HTML-bestand van de hub met og:image (Pages-modus), zonder repo-/bronmappen."""
    out = []
    for base, subdirs, files in os.walk(HERE):
        subdirs[:] = sorted(d for d in subdirs if d not in TARGET_SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            if name.endswith(".html"):
                p = os.path.join(base, name)
                if 'property="og:image"' in read_text(p):
                    out.append(p)
    return out


# ---------------------------------------------------------------------- cache-busting eigen statics (ronde E, P5)
# [2026-12-10, ronde E] Elke eigen static krijgt in de DOELUITVOER ?v=<eerste 10 hex van de sha256 van het uitvoerbestand>
# (zelfde schema als asset_url()/chief_assets.file_version van de Flask-sites en de og-stempel): in HTML elke
# <script src> en <link rel=stylesheet|modulepreload|preload href> naar een .js/.css, in CSS elke url(...) naar een eigen
# bestand (fonts, beelden). Eerst de CSS (hun inhoud verandert door de font-stempels), dan de HTML (hash van de gestempelde
# CSS). Externe URL's, data: en onbekende bestanden blijven ongemoeid (de live-check van chief-deploy faalt dan op de
# HTML). De dispatcher serveert HTML met no-cache en een static met ?v= met max-age 1 jaar (immutable). Ook de stempel
# van de fees-uitvoer (21_CHIEFKE/chiefke/sitebuild.py): geen tweede implementatie.
ASSET_HASH_LEN = 10
ASSET_TAG_RX = re.compile(r"<(script|link)\b[^>]*>", re.I)
ASSET_REL_RX = re.compile(r"""\brel\s*=\s*["']([^"']*)["']""", re.I)
ASSET_ATTR_RX = r"""(\b%s\s*=\s*)(["'])([^"']+)\2"""
ASSET_HOWTO_RX = re.compile(r"""(\sdata-(?:mp4|poster|vtt-en|vtt-nl)=)(["'])([^"']+)\2""")   # [2026-12-15] how-to-video (howto.js)
CSS_URL_RX = re.compile(r"""url\(\s*(["']?)([^"')\s]+)\1\s*\)""")


def asset_stamper(files, prefix="/", origin="https://www.chiefke.com"):
    """files = {pad in de uitvoer (relatief, /): bytes}, geserveerd onder prefix (hub "/", fees "/chieffees/").
    → nieuwe dict met ?v=<hash> op elke eigen .js/.css-verwijzing in HTML, op data-mp4/-poster/-vtt-* van de how-to-speler
    en op elke eigen url() in CSS. Idempotent."""
    out = dict(files)
    origin = origin.rstrip("/")

    def resolve(base_rel, ref):
        """→ pad van het doelbestand in files, of None (extern, data:, onbekend)."""
        u = ref.split("#", 1)[0].split("?", 1)[0]
        if not u or u.startswith(("data:", "mailto:", "javascript:")):
            return None
        if u.startswith(origin + "/"):
            u = u[len(origin):]
        elif re.match(r"(?:https?:)?//", u, re.I):
            return None
        if u.startswith("/"):
            if not u.startswith(prefix):
                return None
            rel = u[len(prefix):]
        else:
            rel = os.path.normpath(os.path.join(os.path.dirname(base_rel), u)).replace(os.sep, "/")
        return rel if rel in out else None

    def with_v(ref, rel):
        """ref met ?v=<hash> (een bestaande v= vervangen, andere parameters en #anker blijven)."""
        rest, hsh, frag = ref.partition("#")
        main, _q, query = rest.partition("?")
        params = [x for x in query.split("&") if x and not x.startswith("v=")]
        params.append("v=" + hashlib.sha256(out[rel]).hexdigest()[:ASSET_HASH_LEN])
        return main + "?" + "&".join(params) + hsh + frag

    for rel in sorted(k for k in out if k.endswith(".css")):
        text = out[rel].decode("utf-8")

        def css_sub(m, rel=rel):
            target = resolve(rel, m.group(2))
            if target is None or target.endswith(".css"):
                return m.group(0)
            return "url(%s%s%s)" % (m.group(1), with_v(m.group(2), target), m.group(1))
        out[rel] = CSS_URL_RX.sub(css_sub, text).encode("utf-8")
    for rel in sorted(k for k in out if k.endswith(".html")):
        text = out[rel].decode("utf-8")

        def tag_sub(m, rel=rel):
            tag, kind = m.group(0), m.group(1).lower()
            if kind == "link":
                r = ASSET_REL_RX.search(tag)
                if not r or not ({"stylesheet", "modulepreload", "preload"} & set(r.group(1).lower().split())):
                    return tag
                attr = "href"
            else:
                attr = "src"

            def attr_sub(a):
                ref = a.group(3)
                target = resolve(rel, ref)
                if target is None or not target.endswith((".js", ".css")):
                    return a.group(0)
                return a.group(1) + a.group(2) + with_v(ref, target) + a.group(2)
            return re.sub(ASSET_ATTR_RX % attr, attr_sub, tag, count=1, flags=re.I)
        text = ASSET_TAG_RX.sub(tag_sub, text)

        def howto_sub(m, rel=rel):
            target = resolve(rel, m.group(3))
            return m.group(0) if target is None else m.group(1) + m.group(2) + with_v(m.group(3), target) + m.group(2)
        out[rel] = ASSET_HOWTO_RX.sub(howto_sub, text).encode("utf-8")
    return out


# ---------------------------------------------------------------------- doelmodus (chiefke-app, 2026-11-27)
TARGETS = ("chiefke",)
DEFAULT_URLMAP = os.path.join(HERE, "..", "21_CHIEFKE", "chiefke", "mounts.json")
# niet in de doeluitvoer: repo-/buildbestanden, Pages-config, en wat de chiefke-app zelf serveert (robots, sitemap-index)
TARGET_SKIP_FILES = {"CNAME", "README.md", "build.py", "chief_updates.py", "apps.json", "notice.json", "robots.txt", "sitemap.xml"}
TARGET_SKIP_DIRS = {".git", "__pycache__", "changelog", "src"}   # src/ = bron die build.py inlinet (today-core.js)
TARGET_TEXT = (".html", ".js", ".css", ".json", ".xml", ".txt", ".webmanifest", ".svg")


def load_urlmap(path):
    """→ (origin, [(oude URL, nieuwe URL)], {oude map: nieuwe map}) uit de mountmap van de chiefke-repo."""
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        origin = cfg["origin"].rstrip("/")
        # [2026-11-27, ronde C] enkel producten met status "live" worden herschreven; "legacy" houdt zijn oude URL
        # (kaarten, Latest updates en JSON-LD wijzen rechtstreeks naar het oude domein tot ronde D)
        for p in cfg["products"]:
            if p.get("status") not in ("legacy", "live"):
                fail("urlmap %s: product %s zonder geldige status (legacy|live)" % (path, p.get("path")))
        # [2026-11-30] een product zonder oud domein (chiefpuzzle: "old" null) heeft niets te herschrijven
        pairs = [(p["old"], origin + p["path"]) for p in cfg["products"] if p["status"] == "live" and p.get("old")]
        # [2026-12-10, ronde E / P8] "old" is optioneel voor een statische site (ChiefPick, ChiefToday: nooit een oude URL)
        pairs += [(s["old"], origin + s["path"]) for s in cfg["sites"] if s.get("old")]
        dirs = {s["dir"]: s["path"].strip("/") for s in cfg["sites"] if s.get("dir") and s.get("site") == "hub"}
    except (OSError, ValueError, KeyError, TypeError) as e:
        fail("urlmap %s: %s" % (path, e))
    for old, new in pairs:
        if not (old.startswith("https://") and old.endswith("/") and new.startswith("https://") and new.endswith("/")):
            fail("urlmap: oude en nieuwe URL moeten https:// zijn en op / eindigen: %s → %s" % (old, new))
    return origin, pairs, dirs


def url_rewriter(pairs, dirs):
    """Eén pass (geen dubbele vervanging): elke oude URL (met én zonder www., ook zonder afsluitende / als het pad
    / is) → nieuwe URL, langste pad eerst; root-paden "/<map>/" van de hub → "/<nieuwe map>/"."""
    alts, target = [], {}
    for old, new in sorted(pairs, key=lambda p: -len(p[0])):
        host, _, path = old[len("https://"):].partition("/")
        host = host[4:] if host.startswith("www.") else host
        key = (host, "/" + path)
        target[key] = new
        rx = r"https://(?:www\.)?%s/%s" % (re.escape(host), re.escape(path))
        if path == "":
            rx += r"|https://(?:www\.)?%s(?![\w./-])" % re.escape(host)
        alts.append((rx, new))
    big = re.compile("|".join("(%s)" % rx for rx, _ in alts))
    news = [n for _, n in alts]
    dir_rx = re.compile(r"""(?<=["'(=])/(%s)(?=[/"'?#])""" % "|".join(re.escape(d) for d in sorted(dirs, key=len, reverse=True))) if dirs else None

    def rewrite(text):
        def sub(m):
            for i, n in enumerate(news):
                if m.group(i + 1) is not None:
                    return n if m.group(i + 1).endswith("/") else n.rstrip("/") + ("/" if n.count("/") > 3 else "")
            return m.group(0)
        out = big.sub(sub, text)
        if dir_rx is not None:
            out = dir_rx.sub(lambda m: "/" + dirs[m.group(1)], out)
        return out
    return rewrite


TAG_RX = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*)\b[^>]*>")
SEO_LINK_REL = re.compile(r"""\brel\s*=\s*["']?\s*(canonical|alternate)\b""", re.I)


def link_relativizer(origin):
    """[2026-11-27, ronde B] → functie(html) die href/src/action naar <origin>/… pad-relatief maakt (vanaf de root),
    behalve in <link rel="canonical|alternate">. og/twitter (content=), JSON-LD ("url": …) en tekst blijven absoluut."""
    attr_rx = re.compile(r"""(\b(?:href|src|action)\s*=\s*)(["'])%s(/[^"']*)?\2""" % re.escape(origin.rstrip("/")))

    def tag(m):
        t = m.group(0)
        if m.group(1).lower() == "link" and SEO_LINK_REL.search(t):
            return t
        return attr_rx.sub(lambda a: a.group(1) + a.group(2) + (a.group(3) or "/") + a.group(2), t)

    return lambda text: TAG_RX.sub(tag, text)


def target_files(generated, rewrite, dirs, relativize=None):
    """→ {relatief pad in de uitvoer: bytes}: elk bestand van de hub (min TARGET_SKIP_*), gegenereerde inhoud waar
    build.py die maakt, tekstbestanden herschreven, mappen hernoemd; sitemap.xml → sitemap-hub.xml.
    [og-cachebust] HTML: og-beelden gestempeld (?v=) vóór de herschrijving (bron-URL's → bestanden in deze repo)."""
    out = {}
    stamp = hub_og_stamp()
    seen = set()
    for base, subdirs, files in os.walk(HERE):
        rel_base = os.path.relpath(base, HERE)
        subdirs[:] = sorted(d for d in subdirs if d not in TARGET_SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            if name.startswith(".") or name.endswith(".partial") or name.endswith(".pyc"):
                continue
            if rel_base == "." and name in TARGET_SKIP_FILES:
                continue
            src = os.path.join(base, name)
            seen.add(src)
            rel = os.path.normpath(os.path.join(rel_base, name))
            parts = rel.split(os.sep)
            if parts[0] in dirs:
                parts[0] = dirs[parts[0]]
            dest = "/".join(parts)
            if src in generated:
                data = generated[src].encode("utf-8")
            else:
                with open(src, "rb") as f:
                    data = f.read()
            if name.endswith(TARGET_TEXT):
                text = data.decode("utf-8")
                if name.endswith(".html"):
                    text = stamp(text)
                text = rewrite(text)
                if relativize is not None and name.endswith(".html"):
                    text = relativize(text)
                data = text.encode("utf-8")
            out[dest] = data
    for src in sorted(set(generated) - seen):                       # [2026-12-05] gegenereerd, nog niet in de repo (nl/)
        rel = os.path.relpath(src, HERE).replace(os.sep, "/")
        head, sep, rest = rel.partition("/")
        rel = dirs.get(head, head) + sep + rest                     # [2026-12-16] ook hier dice/ → chiefdice/
        text = generated[src]
        if src.endswith(".html"):
            text = stamp(text)
        text = rewrite(text)
        if relativize is not None and src.endswith(".html"):
            text = relativize(text)
        out[rel] = text.encode("utf-8")
    sm = os.path.join(HERE, "sitemap.xml")
    if os.path.isfile(sm):
        with open(sm, encoding="utf-8", newline="") as f:
            out["sitemap-hub.xml"] = rewrite(f.read()).encode("utf-8")
    return asset_stamper(out, "/")                                  # [ronde E] ?v= op eigen statics (P5)


def write_bytes_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = os.path.join(os.path.dirname(path), "." + os.path.basename(path) + ".partial")
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def build_target(generated, out_dir, urlmap, check, groups_for_target):
    """Doeluitvoer schrijven (of --check). generated = {pad in de hub: nieuwe inhoud} van de doel-generatie."""
    origin, pairs, dirs = load_urlmap(urlmap)
    rewrite = url_rewriter(pairs, dirs)
    files = target_files(generated, rewrite, dirs, link_relativizer(origin))
    out_dir = os.path.abspath(out_dir)
    if out_dir == HERE or out_dir.startswith(HERE + os.sep):
        fail("--out mag niet in de hub-repo liggen (%s)" % out_dir)
    stale, extra = [], []
    for rel, data in sorted(files.items()):
        p = os.path.join(out_dir, *rel.split("/"))
        old = None
        if os.path.isfile(p):
            with open(p, "rb") as f:
                old = f.read()
        if old != data:
            stale.append(rel)
    if os.path.isdir(out_dir):
        for base, subdirs, names in os.walk(out_dir):
            for n in names:
                rel = os.path.relpath(os.path.join(base, n), out_dir).replace(os.sep, "/")
                if rel not in files and not n.endswith(".partial"):
                    extra.append(rel)
    for rel in sorted(extra):
        print("NOTE: %s staat in %s maar hoort niet meer bij de doeluitvoer (niet gewist)" % (rel, out_dir))
    if check:
        if stale:
            for rel in stale:
                print("stale: %s — run build.py --target chiefke --out %s" % (rel, out_dir), file=sys.stderr)
            return 1
        print("doeluitvoer up-to-date: %s (%d bestanden)" % (out_dir, len(files)))
        return 0
    for rel in stale:
        write_bytes_atomic(os.path.join(out_dir, *rel.split("/")), files[rel])
    print("doelbuild chiefke ok: %s (%d bestanden, %d geschreven, origin %s)" % (out_dir, len(files), len(stale), origin))
    return 0


def parse_args(argv):
    a = {"check": False, "target": None, "out": None, "urlmap": DEFAULT_URLMAP}
    i = 0
    while i < len(argv):
        x = argv[i]
        if x == "--check":
            a["check"] = True
        elif x in ("--target", "--out", "--urlmap") and i + 1 < len(argv):
            a[x[2:]] = argv[i + 1]
            i += 1
        else:
            fail("usage: build.py [--check] [--target chiefke --out <map> [--urlmap <mounts.json>]] (onbekend: %s)" % x)
        i += 1
    if a["target"] is not None and (a["target"] not in TARGETS or not a["out"]):
        fail("usage: --target %s vereist --out <map>" % "|".join(TARGETS))
    if a["out"] and a["target"] is None:
        fail("usage: --out enkel samen met --target")
    return a


def build_index(src, groups, logs, origin=None, lang="en"):
    """index.html (lang en) of nl/index.html (lang nl, zie build_index_nl): alle gegenereerde blokken in de taal van de pagina
    (tegels enkel voor niet-compacte secties; JSON-LD = alle apps)."""
    apps = flat(groups)
    nl = "\r\n" if "\r\n" in src else "\n"
    check_texts()                                                    # [2026-12-05] NL-teksten compleet, anders exit 2
    check_links()                                                    # [2026-12-15] FOLLOW + ALSO_EXTERNAL geldig, anders exit 2
    parse_core()                                                     # [2026-12-05] groepen geldig, anders exit 2
    out = replace_block(src, "LANGBOOT", lambda n, i: render_langboot(n, i, lang, apps), nl)
    out = replace_block(out, "HEAD", lambda n, i: render_head(n, i, lang), nl)
    out = replace_block(out, "THUMBS", lambda n, i: render_thumbs(apps, n, i), nl)
    out = replace_block(out, "HEADER", lambda n, i: render_header(n, i, lang), nl)
    out = replace_block(out, "FRONT", lambda n, i: render_front(apps, n, i, lang), nl)
    out = replace_block(out, "APPS", lambda n, i: render_views(apps, n, i, lang), nl)
    out = replace_block(out, "FOLLOW", lambda n, i: render_follow(n, i, lang), nl)
    out = replace_block(out, "ALSO", lambda n, i: render_also(compact_apps(groups), n, i, lang), nl)
    out = replace_block(out, "WHAT", lambda n, i: render_what(apps, n, i, lang), nl)
    out = replace_block(out, "WHY", lambda n, i: render_why(n, i, lang), nl)
    out = replace_block(out, "JSONLD", lambda n, i: render_jsonld(apps, n, i, lang), nl)
    out = replace_block(out, "META", lambda n, i: render_meta(n, i, lang), nl)
    out = replace_block(out, "LATEST", lambda n, i: render_latest(logs, n, i, lang), nl)
    out = replace_block(out, "HUBDATA", lambda n, i: render_hubdata(apps, origin, n, i, lang), nl)
    out = replace_block(out, "TODAYCORE", render_core, nl)
    out = replace_block(out, "HUBCSS", render_inline("HUBCSS"), nl)                # [2026-12-10] src/hub.css, zonder commentaar
    out = replace_block(out, "HUBJS", render_inline("HUBJS"), nl)                  # [2026-12-10] src/hub.js, zonder commentaar
    return out


HTML_LANG_RX = re.compile(r'<html lang="[a-z]+">')
REL_ATTR_RX = re.compile(r"""(\s(?:href|src)=")(?![a-zA-Z][a-zA-Z0-9+.-]*:|/|#|\.\./)([^"]+")""")


def up_one(text):
    """Relatieve href/src (favicon.ico, assets/…, manifest.webmanifest) één map hoger voor nl/index.html; absolute paden,
    #ankers, schema's (https:, mailto:, data:) en ../ blijven. Enkel in tags (ook <script src>), nooit in scripttekst of JSON."""
    out, pos = [], 0
    for m in SCRIPT_BLOCK_RX.finditer(text):
        body = text.index(">", m.start()) + 1
        out.append(TAG_RX.sub(lambda t: REL_ATTR_RX.sub(r"\1../\2", t.group(0)), text[pos:body]))
        out.append(text[body:m.end()])
        pos = m.end()
    out.append(TAG_RX.sub(lambda t: REL_ATTR_RX.sub(r"\1../\2", t.group(0)), text[pos:]))
    return "".join(out)


SCRIPT_BLOCK_RX = re.compile(r"<script\b[^>]*>.*?</script>", re.S | re.I)


def build_index_nl(src, groups, logs, origin=None, existing=None):
    """[2026-12-05, NL-hub] nl/index.html uit dezelfde template als index.html: blokken in het NL, <html lang="nl">,
    relatieve paden één map hoger; het footerblok = dat van de bestaande nl/index.html (chief-brand-sync), anders dat van
    index.html (zelfde brand-sync-footer, de hub-footer is taalonafhankelijk)."""
    out = build_index(src, groups, logs, origin, lang="nl")
    if len(HTML_LANG_RX.findall(out)) != 1:
        fail("index.html: verwacht precies één <html lang=\"…\">")
    out = HTML_LANG_RX.sub('<html lang="nl">', out, count=1)
    out = up_one(out)
    m = FOOTER_RE.search(existing or "")
    if m:
        out = FOOTER_RE.sub(lambda _x: m.group(0), out, count=1)
    return out


def with_first_paint(path, text):
    """Elke HTML-pagina (gegenereerd of met de hand, ook qotd/): het FIRST_PAINT-blok direct na <meta charset>, precies één keer."""
    if not path.endswith(".html"):
        return text
    m = CHARSET_RX.search(text)
    if not m:
        fail("%s: geen <meta charset=\"utf-8\"> op een eigen regel" % os.path.relpath(path, HERE))
    block = FIRST_PAINT.replace("\n", m.group(1)) + m.group(1)
    text = text.replace(block, "")
    m = CHARSET_RX.search(text)
    return text[:m.end()] + block + text[m.end():]


# ---------------------------------------------------------------------- statische pagina met een NL-adres (2026-12-16)
PAGE_LANG_SRC = os.path.join(HERE, "src", "page-lang.js")
# [2026-12-16, ronde 3b] JSON-LD van een pagina met een NL-adres: in HEADMETA, per taal (url, description, inLanguage, og-beeld
# van die taal). Naam = de spelnaam uit CHANGELOGS, description = meta_desc uit het i18n-blok. Pagina zonder regel = geen JSON-LD.
PAGE_LD = {
    "pick": {"type": "WebApplication", "extra": {"applicationCategory": "UtilitiesApplication", "operatingSystem": "Web",
                                                 "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}},
    "today": {"type": "WebPage", "extra": {"isAccessibleForFree": True}},
}
PAGE_LD["score"] = PAGE_LD["pick"]                                    # [2026-12-30] zelfde soort: gratis tool in de browser
PAGE_LD["stats"] = {"type": "WebPage", "extra": {"isAccessibleForFree": True}}
I18N_RX = re.compile(r'<script type="application/json" id="i18n">(.*?)</script>', re.S)
I18N_VAR_RX = re.compile(r"\{([a-z]+)\}")
I18N_ATTRS = (("aria", "aria-label"), ("title", "title"), ("ph", "placeholder"), ("hint", "data-hint"), ("empty", "data-empty"))
I18N_TEXT_RX = re.compile(r'(<([a-zA-Z][a-zA-Z0-9]*)\b[^>]*\sdata-i18n="([^"]+)"[^>]*>)([^<]*)(</\2>)')
I18N_N_RX = re.compile(r'(<[a-z]+\b[^>]*\sdata-i18n-n="([^"]+)" data-n="(\d+)"[^>]*>)([^<]*)(?=</)')       # tekst met {n}, beginwaarde in data-n
I18N_JS_RX = re.compile(r"""(?<![\w.])T\(\s*"([^"]+)"\s*[,)]""")
PAGE_HTML_RX = re.compile(r"<html\b[^>]*>")


def html_tag(own, lang, sub):
    """<html>-tag van een pagina met een adres per taal (leest page-lang.js)."""
    return '<html lang="%s" data-langs="%s" data-lang-base="/%s/" data-lang-sub="%s">' % (lang, " ".join(page_langs(own)), own, sub)


def hreflang_lines(url, langs):
    """hreflang per taal + x-default (= de eerste taal); url = het adres zonder taal."""
    return ['<link rel="alternate" hreflang="%s" href="%s">' % (hl, html.escape(lang_url(url, l)))
            for hl, l in [(l, l) for l in langs] + [("x-default", langs[0])]]


def og_locale_lines(lang, langs):
    return ['<meta property="og:locale" content="%s">' % HUB_LOCALE[lang]] + [
        '<meta property="og:locale:alternate" content="%s">' % HUB_LOCALE[l] for l in langs if l != lang]


def render_pagelang(nl, indent):
    """src/page-lang.js zonder commentaar. Het id houdt "het eerste <script> zonder attributen" = het script van de pagina."""
    body = strip_js(read_text(PAGE_LANG_SRC)).strip("\n")
    if not body.strip() or "</script" in body.lower() or "<!--" in body:
        fail("PAGELANG: src/page-lang.js ontbreekt, is leeg of bevat </script of <!--")
    body = ref_strip_js() + "\n" + body                           # [2026-12-18] ?ref= weg vóór de taalomleiding
    return indent + '<script id="page-lang">' + nl + body.replace("\n", nl) + nl + indent + "</script>"


def page_texts(rel, src, langs):
    """Het i18n-blok van een pagina, gecontroleerd: zelfde sleutels en {plaatshouders} in elke taal, geen lege tekst, en elke
    sleutel uit de markup en uit T("…") bestaat. Anders exit 2 met de sleutel."""
    blocks = I18N_RX.findall(src)
    if len(blocks) != 1:
        fail("%s: langs in mounts.json zegt %s, dus precies één i18n-blok verwacht (gevonden: %d)" % (rel, "/".join(langs), len(blocks)))
    try:
        texts = json.loads(blocks[0])
    except ValueError as e:
        fail("%s: i18n-blok is geen geldige JSON: %s" % (rel, e))
    if sorted(texts) != sorted(langs):
        fail("%s: i18n-blok heeft talen %s, mounts.json zegt %s" % (rel, "/".join(sorted(texts)), "/".join(sorted(langs))))
    keys = set().union(*(set(texts[l]) for l in langs)) | {"meta_title", "meta_desc"}
    for k in sorted(keys):
        for l in langs:
            v = texts[l].get(k)
            if not isinstance(v, str) or not v.strip():
                fail("%s: i18n-tekst %s.%s ontbreekt of is leeg" % (rel, l, k))
            if set(I18N_VAR_RX.findall(v)) != set(I18N_VAR_RX.findall(texts[langs[0]].get(k) or "")):
                fail("%s: i18n-tekst %s.%s heeft andere {plaatshouders} dan %s.%s" % (rel, l, k, langs[0], k))
    for l in langs:
        if len(texts[l]["meta_desc"]) > META_MAX:
            fail("%s: i18n-tekst %s.meta_desc is %d tekens (max %d)" % (rel, l, len(texts[l]["meta_desc"]), META_MAX))
    markup = SCRIPT_BLOCK_RX.sub("", src)
    used = set(re.findall(r'\sdata-i18n(?:-[a-z]+)?="([^"]+)"', markup)) | set(I18N_JS_RX.findall(src))
    for k in sorted(used - keys):
        fail("%s: sleutel %s wordt gebruikt maar staat niet in het i18n-blok" % (rel, k))
    if len(I18N_TEXT_RX.findall(markup)) != len(re.findall(r'\sdata-i18n="', markup)):
        fail("%s: een element met data-i18n mag enkel tekst bevatten (geen tags erin)" % rel)
    return texts


def render_headmeta(cfg, texts, langs, lang, nl, indent, sub="", title=None, og=None):
    """title, description, canonical naar zichzelf, hreflang + x-default, og/twitter en og:locale in de taal van de pagina.
    [2026-12-30] sub = "kingen/": een subpagina met een eigen adres (ChiefScore), title = haar korte naam in og en JSON-LD, og = haar eigen beeld."""
    gid, name, rel, upd_url, own = cfg
    a = html.escape
    base = upd_url[:-len("updates/")] + sub
    name = title or name
    url, desc = a(lang_url(base, lang)), a(texts[lang]["meta_desc"])
    img = "https://www.chiefke.com/assets/og/%s.png" % ((og or own) if lang == langs[0] else "%s-%s" % (og or own, lang))
    icons = "/assets/icons/%s/" % own
    svg = os.path.isfile(os.path.join(HERE, "assets", "icons", own, "favicon.svg"))
    lines = ['<link rel="icon" href="%sfavicon.ico" sizes="16x16 32x32 48x48">' % icons] + (
        ['<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">' % icons] if svg else []) + [
        '<link rel="icon" type="image/png" sizes="32x32" href="%sfavicon-32.png">' % icons,
        '<link rel="icon" type="image/png" sizes="192x192" href="%sicon-192.png">' % icons,
        '<link rel="apple-touch-icon" href="%sapple-touch-icon.png">' % icons,
        "<title>%s</title>" % html.escape(texts[lang]["meta_title"], quote=False),
        '<meta name="description" content="%s">' % desc,
        '<link rel="canonical" href="%s">' % url] + hreflang_lines(base, langs) + [
        '<meta property="og:type" content="website">',
        '<meta property="og:url" content="%s">' % url,
        '<meta property="og:title" content="%s">' % a(name),
        '<meta property="og:description" content="%s">' % desc,
        '<meta property="og:site_name" content="chiefke">'] + og_locale_lines(lang, langs) + [
        '<meta property="og:image" content="%s">' % img,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % a(name),
        '<meta name="twitter:image" content="%s">' % img,
        '<meta name="twitter:site" content="@ChiefXBelgium">']
    ld = PAGE_LD.get(own)
    if ld:                                                             # [ronde 3b] JSON-LD in de taal van de pagina
        doc = {"@context": "https://schema.org", "@type": ld["type"], "name": name, "url": lang_url(base, lang),
               "description": texts[lang]["meta_desc"], "inLanguage": lang}
        doc.update(ld.get("extra", {}))
        doc["image"] = img
        doc["publisher"] = {"@type": "Organization", "name": "Chiefke", "url": "https://chiefke.com/"}
        lines += ['<script type="application/ld+json">', json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
                  "</script>"]
    return nl.join(indent + l for l in lines)


def localize(cfg, src, texts, langs, lang, sub="", title=None, og=None):
    """Eén pagina in één taal uit de template (<own>/index.html): <html>-tag, HEADMETA, PAGELANG, vaste teksten en attributen,
    data-lang-href en de EN|NL-knoppen. Scripts blijven byte-identiek. Idempotent: EN → EN verandert niets."""
    own = cfg[4]
    nl = "\r\n" if "\r\n" in src else "\n"
    tx = texts[lang]
    home = "/%s/%s" % (own, "" if lang == langs[0] else lang + "/")

    def put(tag, attr, value):
        new, n = re.subn(r'(\s%s=")[^"]*(")' % re.escape(attr), lambda m: m.group(1) + html.escape(value) + m.group(2), tag, count=1)
        if n != 1:
            fail("%s/index.html: attribuut %s ontbreekt in %s" % (own, attr, tag[:120]))
        return new

    def attrs(m):
        tag = m.group(0)
        for k, attr in I18N_ATTRS:
            key = re.search(r'\sdata-i18n-%s="([^"]+)"' % k, tag)
            if key:
                tag = put(tag, attr, tx[key.group(1)])
        sub = re.search(r'\sdata-lang-href="([^"]*)"', tag)
        if sub:
            tag = put(tag, "href", home + sub.group(1))
        to = re.search(r'\sdata-lang-to="/([a-z]+)/"', tag)                 # [ronde 3b] pill naar een andere hubpagina (Pick ↔ Dice)
        if to:
            if lang not in page_langs(to.group(1)):
                fail("%s/index.html: data-lang-to /%s/ heeft geen adres in %s (langs in mounts.json)" % (own, to.group(1), lang))
            tag = put(tag, "href", "/%s/%s" % (to.group(1), "" if lang == langs[0] else lang + "/"))
        elif re.search(r"\sdata-lang-product\b", tag):                    # [ronde 3b] link naar een product: adres in die taal (lang_url)
            href = re.search(r'\shref="(/chief[a-z0-9]+/[^"]*)"', tag)
            if not href:
                fail("%s/index.html: data-lang-product zonder href=\"/chief<naam>/…\": %s" % (own, tag[:120]))
            tag = put(tag, "href", lang_url(href.group(1), lang))
        elif "data-lang-to=" in tag:
            fail("%s/index.html: data-lang-to verwacht \"/<map>/\": %s" % (own, tag[:120]))
        btn = re.search(r'\sdata-lang="([a-z]+)"', tag)
        if btn:
            tag = put(tag, "aria-pressed", "true" if btn.group(1) == lang else "false")
            tag = re.sub(r'\sdata-title="[^"]*"', "", tag)[:-1] + ' data-title="%s">' % html.escape(texts[btn.group(1)]["meta_title"])
        return tag

    def markup(part):
        part = I18N_N_RX.sub(lambda m: m.group(1) + html.escape(tx[m.group(2)].replace("{n}", m.group(3)), quote=False), part)
        part = I18N_TEXT_RX.sub(lambda m: m.group(1) + html.escape(tx[m.group(3)], quote=False) + m.group(5), part)
        return TAG_RX.sub(attrs, part)
    out = replace_block(src, "HEADMETA", lambda n, i: render_headmeta(cfg, texts, langs, lang, n, i, sub, title, og), nl)
    out = replace_block(out, "PAGELANG", render_pagelang, nl)
    out, n = PAGE_HTML_RX.subn(lambda m: html_tag(own, lang, sub), out, count=1)
    parts, pos = [], 0
    for m in SCRIPT_BLOCK_RX.finditer(out):
        parts += [markup(out[pos:m.start()]), m.group(0)]
        pos = m.end()
    out = "".join(parts) + markup(out[pos:])
    if lang != langs[0]:
        out = re.sub(r"\A(<!doctype html>)(\r?\n)", lambda m: m.group(0) + "<!-- GENERATED by build.py from %s — never "
                     "edit by hand (footer: chief-brand-sync) -->" % ("src/%s/" % own if own in ("score", "stats") else own + "/index.html") + m.group(2), out, count=1, flags=re.I)
    return out


# ---------------------------------------------------------------------- ChiefScore (2026-12-30): scorebladen
# Alles onder score/ (behalve sheets.json, het manifest en de footerblokken) is gegenereerd: de startpagina en per blad een eigen pagina, EN + NL.
# Bronnen: score/sheets.json (bladen + punten), src/score/{page.tmpl,score.css,score.js,i18n.json} en src/score/qr/<spel>-<taal>.svg.
# Een blad toevoegen = een regel in sheets.json + teksten + lang_subs in mounts.json, geen code → 06_NOTES/SCRIPTS/CHIEFS_SCORE.md.
SCORE_DATA = os.path.join(HERE, "score", "sheets.json")
SCORE_SRC = os.path.join(HERE, "src", "score")
SCORE_KINDS = ("fixed", "rounds", "boxes")
SCORE_TEXTS = ("name", "tile", "about", "sub", "promo", "note1", "note2", "doc", "title", "desc", "rule1")
SCORE_REF = "blad"                                                     # ?ref= in de QR-code (chiefke_ref_sources.json)
SCORE_ORIGIN = "https://www.chiefke.com"
SCORE_QR_RX = re.compile(r'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 (\d+) \1" data-url="([^"]+)"><path d="([Mhvz0-9 -]+)"/></svg>\n')


def score_json(path, what):
    try:
        return json.loads(read_text(path))
    except ValueError as e:
        fail("%s ontbreekt of is geen geldige JSON: %s" % (what, e))


def score_target(sheet, lang):
    """(pad van de link, adres in de QR-code, leesbaar adres op papier) van het spel bij een blad; zonder spel = ChiefScore zelf."""
    link = lang_url(sheet.get("path") or "/chiefscore/", lang)
    return link, "%s%s%sref=%s" % (SCORE_ORIGIN, link, "&" if "?" in link else "?", SCORE_REF), "www.chiefke.com" + link.split("?")[0].rstrip("/")


def score_qr(sheet, lang):
    """De vaste QR-code (src/score/qr/): ontbreekt hij of wijst hij naar een ander adres → exit 2."""
    slug = (sheet.get("path") or "/chiefscore/").strip("/")
    rel = "src/score/qr/%s-%s.svg" % (slug, lang)
    m = SCORE_QR_RX.fullmatch(read_text(os.path.join(HERE, *rel.split("/"))))
    link, want, address = score_target(sheet, lang)
    if not m:
        fail("%s ontbreekt of heeft een andere vorm (nodig voor blad %s; maken → CHIEFS_SCORE.md)" % (rel, sheet["id"]))
    if html.unescape(m.group(2)) != want:
        fail("%s wijst naar %s, verwacht %s" % (rel, html.unescape(m.group(2)), want))
    return {"size": int(m.group(1)) - 4, "d": m.group(3), "address": address}


def mount_subs(own):
    """lang_subs van een hubpagina in de mountmap: haar subpagina's met een adres per taal."""
    mounts = score_json(_MAP_PATH[0] if _MAP_PATH else os.path.join(CHANGELOG_BASE, "..", "21_CHIEFKE", "chiefke", "mounts.json"), "mounts.json")
    return next((s.get("lang_subs", ["updates/"]) for s in mounts["sites"] if s.get("dir") == own), [])


def load_score():
    """→ (sheets.json, teksten), gecontroleerd. Elke fout = exit 2 met het blad en het veld."""
    data, texts = score_json(SCORE_DATA, "score/sheets.json"), score_json(os.path.join(SCORE_SRC, "i18n.json"), "src/score/i18n.json")
    langs, sheets = page_langs("score"), data.get("sheets")
    if not isinstance(sheets, list) or not sheets or sorted(texts) != sorted(langs):
        fail("score: sheets.json heeft een lijst \"sheets\" nodig en i18n.json exact de talen %s" % "/".join(langs))
    ids = [s.get("id") for s in sheets]
    subs = mount_subs("score")
    if sorted(subs) != sorted(["updates/"] + ["%s/" % i for i in ids]):
        fail("score: lang_subs in mounts.json (%s) is niet gelijk aan updates/ + de bladen in sheets.json (%s)" % (", ".join(subs), ", ".join(ids)))
    for sheet in sheets:
        sid = sheet["id"]

        def bad(msg, sid=sid):
            fail("score/sheets.json (%s): %s" % (sid, msg))
        if not re.fullmatch(r"[a-z]+", sid or "") or sid in ("updates", "nl") or ids.count(sid) > 1:
            bad("id: enkel a-z, uniek, niet updates of nl")
        if sheet.get("kind") not in SCORE_KINDS or sheet.get("group") not in data["groups"] or sheet.get("win") not in ("high", "low", "choose"):
            bad("kind (%s), group (%s) of win (high/low/choose) klopt niet" % ("/".join(SCORE_KINDS), "/".join(data["groups"])))
        p = sheet.get("players")
        if not (isinstance(p, list) and len(p) == 3 and all(type(n) is int for n in p) and 1 <= p[0] <= p[2] <= p[1] <= 6):
            bad("players = [min, max, standaard], 1 tot 6")
        if not re.fullmatch(r"[MmLlHhVvAaCcSsQqZz0-9 .-]+", sheet.get("icon") or ""):
            bad("icon = een SVG-pad (24 x 24)")
        need = ["%s_%s" % (sid, k) for k in SCORE_TEXTS] + (["%s_link" % sid] if sheet.get("path") else [])
        rows = []
        if sheet["kind"] == "fixed":
            rule = data["rules"].get(sheet.get("rules"))
            if not rule or not sheet.get("rows"):
                bad("een vast blad heeft rules en rows nodig")
            rows = sheet["rows"]
            for row in rows:
                need += ["r_" + row["id"], "s_" + row["id"]]
                for q in row["parts"]:
                    if q["rule"] not in rule["values"]:
                        bad("rij %s: regel %s staat niet in rules" % (row["id"], q["rule"]))
                    need.append(("u_" if q["n"] > 1 else "w_") + q["rule"])
        elif sheet["kind"] == "rounds":
            need += [sheet.get("row", "round"), "p_" + sheet.get("row", "round")]
        else:
            for name, v in sheet["variants"].items():
                need += ["o_" + name] + ["r_" + row["id"] for row in v["rows"]]
        for k in need:
            for l in langs:
                if not text_ok(texts[l].get(k)):
                    fail("src/score/i18n.json: %s.%s ontbreekt of is leeg (blad %s)" % (l, k, sid))
    return data, texts


def score_text(texts, key, **v):
    return I18N_VAR_RX.sub(lambda m: str(v[m.group(1)]) if m.group(1) in v else m.group(0), texts[key])


def score_static(data, sheet, tx):
    """Het lege blad als gewone tabel met de puntentelling: staat in elke bladpagina, ook zonder JavaScript."""
    e = lambda s: html.escape(s, quote=False)
    pts = lambda n: "+%d" % n if n > 0 else str(n).replace("-", "\u2212")

    def dyn(tag, key, row=None, **v):
        return "<%s data-t=\"%s\"%s data-v=\"%s\">%s</%s>" % (tag, key, "" if row is None else ' data-row="%d"' % row, html.escape(json.dumps(v, ensure_ascii=False)),
                                                        e(score_text(tx, key, **v)), tag)

    def fix(tag, key, attr=""):
        return "<%s%s data-i18n=\"%s\">%s</%s>" % (tag, attr, key, e(tx[key]), tag)
    n, empty = sheet["players"][2], "<td></td>"
    head, body = {"fixed": "p_game", "rounds": "p_" + sheet.get("row", "round"), "boxes": "upper"}[sheet["kind"]], []

    def row(cells, cls=""):
        body.append("<tr%s><th scope=\"row\">%s</th>%s</tr>" % (' class="%s"' % cls if cls else "", cells, empty * n))
    if sheet["kind"] == "fixed":
        val = data["rules"][sheet["rules"]]["values"]
        for r, x in enumerate(sheet["rows"]):
            q = x["parts"]
            row(fix("b", "r_" + x["id"]) + dyn("small", "s_" + x["id"], r, v=pts(val[q[0]["rule"]]), w=pts(val[q[1]["rule"]]) if len(q) > 1 else ""))
    elif sheet["kind"] == "rounds":
        for r in range(1, 11):
            row(dyn("b", sheet.get("row", "round"), n=r))
        if sheet.get("end"):
            row(fix("b", "end") + fix("small", "end_sub"))
    else:
        v = next(iter(sheet["variants"].values()))
        up = [x for x in v["rows"] if x.get("upper")]
        for x in v["rows"]:
            row(fix("b", "r_" + x["id"]) + ("<small>%d</small>" % x["fixed"] if x.get("fixed") else fix("small", "sum_" + x["of"]) if x.get("sum") else ""))
            if up and x is up[-1]:
                row(fix("b", "bonus") + dyn("small", "bonus_paper", v=v["bonus"][1], n=v["bonus"][0]))
        if v.get("extra"):
            row(fix("b", "extra") + dyn("small", "extra_sub", v=v["extra"][1]))
    row(fix("b", "p_final"), "tot")
    rules = "\n".join("    " + fix("li", "%s_rule%d" % (sheet["id"], i)) for i in range(1, 10) if "%s_rule%d" % (sheet["id"], i) in tx)
    return ("  <section class=\"sec\">\n    <h2 data-i18n=\"sheet_h\"></h2>\n    <ul class=\"rules\">\n%s\n    </ul>\n    <table class=\"stat\" id=\"static\"><thead><tr>%s%s</tr></thead><tbody>\n%s\n"
            "    </tbody></table>\n  </section>" % (rules, fix("th", head, ' scope="col"'), "".join(
                "<th scope=\"col\">%s</th>" % dyn("span", "player", n=i) for i in range(1, n + 1)), "\n".join(body)))


def score_main(data, sheet, tx):
    """Inhoud van <main>: de startpagina (sheet = None) of een bladpagina."""
    if sheet is None:
        out = ['<h1 data-i18n="h1"></h1>']
        for g in data["groups"]:
            out += ['<section class="grp" aria-labelledby="g-%s"><h2 id="g-%s" data-i18n="g_%s"></h2><ul class="tiles">' % (g, g, g)]
            for s in data["sheets"]:
                if s["group"] == g:
                    out.append('  <li><a class="tl" href="/score/%s/" data-lang-href="%s/" data-sheet="%s" data-kind="%s"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
                               'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="%s"/></svg><span><span class="tl-n" data-i18n="%s_name"></span>'
                               '<span class="tl-s" data-i18n="%s_tile"></span></span></a></li>' % (s["id"], s["id"], s["id"], s["kind"], s["icon"], s["id"], s["id"]))
            out.append("</ul></section>")
        return "\n".join(out + ['<p class="note sec" data-i18n="start_note"></p>'])
    sid = sheet["id"]
    play = ('  <p class="nojs-any"><a class="play" id="play-link" href="%s" data-lang-product data-i18n="%s_link"></a></p>\n' % (sheet["path"], sid)) if sheet.get("path") else ""
    return """<p class="err" id="save-err" role="alert" data-i18n="save_err" hidden></p>
<div id="v-names">
  <h1 data-i18n="%(id)s_name"></h1>
  <p class="lead" data-i18n="%(id)s_about"></p>
  <noscript><p class="note" data-i18n="noscript"></p></noscript>
  <div class="nojs-hide">
    <div id="opts"></div>
    <div class="np-row" id="np-row" hidden><h2 data-i18n="how_many"></h2><div class="np" id="np"></div></div>
    <p class="note is-warn" id="np-msg" role="status" hidden></p>
    <h2 class="sec" data-i18n="who"></h2>
    <div id="names"></div>
    <div class="cta">
      <button type="button" class="go" id="go-fill" data-i18n="to_fill"></button>
      <p class="new-row" id="new-row" hidden><button type="button" class="txt" id="go-new" data-i18n="new_sheet"></button></p>
      <button type="button" class="go2" id="go-print" data-i18n="to_print"></button>
    </div>
    <p class="note" data-i18n="stays"></p>
  </div>
%(play)s%(static)s
</div>
<div id="v-fill" class="fill" hidden>
  <div class="main">
    <div class="f-top"><div><h2 id="fill-h"></h2><p class="st" id="st" role="status"></p></div><button type="button" class="pill" id="fill-names" data-i18n="players_btn"></button></div>
    <div class="tabs" id="tabs" hidden></div>
    <div class="scroll" id="scroll"><table class="tbl" id="tbl"><thead id="thead"></thead><tbody id="tbody"></tbody></table></div>
  </div>
  <div class="bar" id="bar"><button type="button" class="go2" id="bar-print" data-i18n="print_btn"></button><button type="button" class="go2" id="bar-clear" data-i18n="clear"></button></div>
  <section class="panel" id="panel" aria-labelledby="ed-h" hidden>
    <div class="ed-t"><div><h2 id="ed-h"></h2><p class="ed-s" id="ed-s" role="status"></p></div><button type="button" class="pill pill--go" id="ed-done" data-i18n="done"></button></div>
    <div class="ed-b" id="ed-b"></div>
  </section>
</div>
<div id="v-print" hidden>
  <div class="p-top no-print"><h2 id="print-h"></h2><button type="button" class="pill" id="print-names" data-i18n="players_btn"></button></div>
  <div class="modes no-print" id="modes"></div>
  <div class="paper" id="paper" role="group" aria-label="" data-i18n-aria="p_preview"></div>
  <button type="button" class="go no-print" id="print-go" data-i18n="print_go"></button>
  <p class="note no-print" id="print-msg" role="status"></p>
</div>""" % {"id": sid, "play": play, "static": score_static(data, sheet, tx)}


def score_page(cfg, log, data, texts, sheet, lang):
    """→ (bron van de pagina, de teksten van enkel deze pagina)."""
    langs, sid = page_langs("score"), sheet["id"] if sheet else None
    ids = tuple(s["id"] + "_" for s in data["sheets"])
    mine = {}
    for l in langs:
        t = {k: v for k, v in texts[l].items() if not k.startswith(ids) or (k.startswith(sid + "_") if sid else k.endswith(("_name", "_tile")))}
        if sid:
            t["meta_title"], t["meta_desc"] = t.pop(sid + "_title"), t.pop(sid + "_desc")
        mine[l] = t
    tag = ""
    if sheet:
        info = {k: v for k, v in sheet.items() if k not in ("icon", "group", "app", "path", "rules")}
        if sheet.get("rules"):
            info["rules"] = data["rules"][sheet["rules"]]
        info["link"] = {l: score_target(sheet, l)[0] for l in langs}
        info["qr"] = {l: score_qr(sheet, l) for l in langs}
        tag = '<script type="application/json" id="sheet">%s</script>' % json.dumps(info, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    home = ('<a id="btn-home" class="chief-gamebar__btn chief-gamebar__btn--home" href="%s" aria-label="" title="" data-i18n-aria="%s" data-i18n-title="%s">⌂</a>'
            % (('/score/" data-lang-href="', "home_sheets", "home_sheets") if sheet else ("https://chiefke.com/", "home", "home")))
    fill = {"CSS": strip_css(read_inline("SCORECSS")).strip("\n"), "JS": strip_js(read_inline("SCOREJS")).strip("\n"), "HOME": home, "SHEET": tag,
            "BODY": "is-sheet" if sheet else "is-start", "FLAG": ',"has-sheet"' if sheet else "", "MAIN": score_main(data, sheet, texts[lang]),
            "HOWTO": "\n".join('      <li data-i18n="howto_%d"></li>' % i for i in range(1, 20) if "howto_%d" % i in texts[lang]),
            "I18N": json.dumps(mine, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    src = re.sub(r"\{\{([A-Z0-9]+)\}\}", lambda m: fill[m.group(1)], read_text(os.path.join(SCORE_SRC, "page.tmpl")))
    return replace_block(src, "UPDLINK", lambda n, i: render_updlink(cfg, log, n, i), "\n")


def build_score_pages(cfg, log):
    """→ [(pad, oud of None, nieuw)] van de startpagina en elk blad, per taal; het footerblok van een bestaande pagina blijft (chief-brand-sync)."""
    data, texts = load_score()
    langs, out = page_langs("score"), []
    for sheet in [None] + data["sheets"]:
        for lang in langs:
            sub = sheet["id"] + "/" if sheet else ""
            path = os.path.join(HERE, "score", *([] if lang == langs[0] else [lang]) + ([sheet["id"]] if sheet else []) + ["index.html"])
            src, title = score_page(cfg, log, data, texts, sheet, lang), "%s: %s" % (cfg[1], texts[lang][sheet["id"] + "_name"]) if sheet else None
            text = localize(cfg, src, page_texts("src/score (%s)" % (sub or "start"), src, langs), langs, lang, sub, title)
            old = read_text(path)
            foot = FOOTER_RE.search(old)
            if foot:
                text = FOOTER_RE.sub(lambda _m: foot.group(0), text, count=1)
            out.append((path, old or None, text))
    return out


# ---------------------------------------------------------------------- ChiefStats (2026-12-30): Europese landenranking
# stats/football/index.html + stats/nl/football/index.html zijn volledig gegenereerd uit src/stats/{page.tmpl,stats.css,stats.js,i18n.json,countries.json} en
# src/stats/data.json (de stand, geschreven door 00_SCRIPTS/engines/chief_stats_engine.py --bake). De tabellen staan in de HTML; stats.js tekent
# daarna dezelfde rijen opnieuw met de live stand. In de teksten vult build.py [season] en [later] in → 06_NOTES/SCRIPTS/CHIEFS_STATS_COMMAND.md.
STATS_SRC = os.path.join(HERE, "src", "stats")
STATS_ROW = {"c", "s", "t", "nt", "p", "n", "pos", "np", "sp", "e", "d", "ne", "a", "tr"}
STATS_DAYS = {"en": ("Monday Tuesday Wednesday Thursday Friday Saturday Sunday", "January February March April May June July August September October November December"),
              "nl": ("maandag dinsdag woensdag donderdag vrijdag zaterdag zondag", "januari februari maart april mei juni juli augustus september oktober november december")}


def stats_num(v, lang, trim=False):
    """67675 → 67.675 (fmt in stats.js)."""
    a, b = divmod(abs(v), 1000)
    b = "%03d" % b
    if trim:
        b = b.rstrip("0")
    return ("−" if v < 0 else "") + str(a) + ((("," if lang == "nl" else ".") + b) if b else "")


def stats_load(langs):
    data, texts, names = (score_json(os.path.join(STATS_SRC, f), "src/stats/" + f) for f in ("data.json", "i18n.json", "countries.json"))
    rows = data.get("rows") or []
    if len(rows) != 55 or any(set(r) != STATS_ROW or r["c"] not in names for r in rows) or len(data.get("labels") or ()) != 5:
        fail("src/stats/data.json is geen stand van 55 landen (opnieuw maken: chief-stats.command --bake)")
    if any(not str((n or {}).get(l) or "").strip() for n in names.values() for l in langs):
        fail("src/stats/countries.json: een land zonder naam in %s" % "/".join(langs))
    later = "%d/%02d" % (data["year"] + 1, (data["year"] + 2) % 100)
    texts = {l: {k: v.replace("[season]", data["season"]).replace("[later]", later) for k, v in t.items()} for l, t in texts.items()}
    return data, texts, names


def stats_date(ts, lang, week):
    d = datetime.datetime.fromtimestamp(ts, zoneinfo.ZoneInfo("Europe/Brussels"))
    days, months = (x.split() for x in STATS_DAYS[lang])
    return ("%s " % days[d.weekday()] if week else "") + "%d %s" % (d.day, months[d.month - 1]) + ("" if week else " %d" % d.year)


def stats_tables(data, tx, names, lang):
    """De tabellen, matchen en uitleg in de server-HTML: zelfde rijen en tekst als stats.js."""
    a, num = html.escape, lambda v, trim=False: stats_num(v, lang, trim)
    say = lambda k, **v: a(I18N_VAR_RX.sub(lambda m: str(v[m.group(1)]), tx[k]), quote=False)       # noqa: E731
    name = lambda c: a(names[c][lang], quote=False)                                                 # noqa: E731

    def head(cols):
        return "      <thead><tr>%s</tr></thead>" % "".join('<th scope="col" class="%s"><span>%s</span></th>' % (c, a(t, quote=False)) for c, t in cols)

    def table(cols, rows):
        return head(cols) + "\n      <tbody>\n" + "\n".join("        <tr>%s</tr>" % r for r in rows) + "\n      </tbody>"

    def trend(n):
        return '<span class="tr%s">%s</span>' % (" tr-u" if n > 0 else " tr-d" if n < 0 else "", "▲%d" % n if n > 0 else "▼%d" % -n if n < 0 else "")

    def places(r):
        """De cel Plaatsen (placesCell in stats.js): "1+1* · 2* · 1*", voluit voor een screenreader; zonder clubs = geschorst."""
        if not r["n"]:
            return say("pl_banned")
        split = [(d, e - d) for e, d in zip(r["e"], r["d"])]
        full = ". ".join("%s: %s" % (say(k), ", ".join([say("pl_direct", n=d)] * (d > 0) + [say("pl_via", n=q)] * (q > 0)) or say("pl_none")) for k, (d, q) in zip(("cl", "el", "ecl"), split))
        return '<span role="img" aria-label="%s">%s</span>' % (full, " · ".join("+".join(["%d" % d] * (d > 0) + ["%d*" % q] * (q > 0)) or "0" for d, q in split))
    ranking = table([("p", tx["c_pos"]), ("l", tx["c_country"]), ("b", tx["c_total"])] + [("w", l) for l in data["labels"]] + [("w", tx["c_in"]), ("w", tx["c_places"])], [
        '<td class="p">%d%s</td><th scope="row" class="l">%s</th><td class="b">%s</td>%s<td class="w">%d/%d</td><td class="w e">%s</td>'
        % (r["pos"], trend(r["tr"]), name(r["c"]), num(r["t"]), "".join('<td class="w">%s</td>' % num(v) for v in r["s"]), r["a"], r["n"], places(r))
        for r in sorted(data["rows"], key=lambda r: r["pos"])])
    season = table([("p", tx["c_pos"]), ("l", tx["c_country"]), ("b", tx["c_season"])], [
        '<td class="p">%d</td><th scope="row" class="l">%s%s</th><td class="b">%s%s</td>'
        % (r["sp"], name(r["c"]), '<span class="tag">%s</span>' % say("extra") if r["sp"] <= 2 else "", num(r["s"][4]),
           "<small>%s ÷ %d</small>" % (num(r["p"], True), r["n"]) if r["n"] else "") for r in sorted(data["rows"], key=lambda r: r["sp"])])
    clubs = table([("l", tx["c_club"]), ("l", tx["c_country"]), ("b", tx["c_points"])], [
        '<th scope="row" class="l">%s%s</th><td class="l">%s</td><td class="b">%s</td>'
        % (a(c[0], quote=False), "" if c[3] else "<small>%s</small>" % say("club_out"), name(c[1]), num(c[2])) for c in data["clubs"]])
    games = "\n".join('      <li><div class="g-t"><b>%s %s %s</b><small>%s</small></div></li>'
                      % (a(g["h"], quote=False), "%d-%d" % tuple(g["r"]) if g.get("r") else "–", a(g["a"], quote=False), say(g["k"])) for g in data["games"])
    r = next(x for x in data["rows"] if x["c"] == ("BEL" if lang == "nl" else "ENG"))
    v = {"country": names[r["c"]][lang], "points": num(r["p"], True), "clubs": r["n"], "season": num(r["s"][4]), "total": num(r["t"]), "win": num(2000 // r["n"])}
    v.update(zip(("sa", "sb", "sc", "sd", "se"), map(num, r["s"])))
    part = lambda k: '<span data-how="%s">%s</span>' % (k, say(k, **v))                             # noqa: E731
    how = ["      <p><strong>%s</strong> %s</p>" % (say("how_a_t"), part("how_a")), "      <h3>%s</h3>" % part("how_b_t"), "      <ol>"]
    how += ["        <li>%s</li>" % part("how_b" + k) for k in "abcd"] + ["      </ol>"]
    how += ["      <p><strong>%s</strong> %s</p>" % (part("how_%s_t" % k), part("how_" + k)) for k in "cdef"]
    how[0] = "      <p><strong>%s</strong> %s</p>" % (part("how_a_t"), part("how_a"))
    day = say("tonight_next", day=stats_date(data["games"][0]["t"], lang, True)) if data["games"] else say("tonight_none")
    return {"RANKING": ranking, "SEASON": season, "CLUBS": clubs, "GAMES": games, "HOW": "\n".join(how), "DAYHEAD": day,
            "STAND": say("stand", when=stats_date(data["updated"], lang, False))}


# [2026-12-31] ChiefStats heeft een adres per onderwerp: de startpagina (/stats/) en src/stats/start/topics.json = een kaart en een subpagina per
# onderwerp. Voetbal: src/stats/*, darts: src/stats/darts/*. Een onderwerp erbij = een regel in topics.json + lang_subs in mounts.json (de controle
# hieronder vergelijkt ze) + een regel in STATS_PAGES.
STATS_JS = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")    # noqa: E731
DARTS_ROUNDS = ("", "ra", "rb", "rc", "rd", "re", "rf", "rg", "rh")
DARTS_TOP, DARTS_LINES = 100, (4, 16, 32, 64)
DARTS_CUTS = ("wm", "uk", "eo", "mp", "gp", "wc", "et")                 # de toernooien met een peildatum (cutoffs in chief_stats_data/darts.json)
DARTS_ROW = {"n", "cc", "p", "q", "t"}
DARTS_WC = {"b", "w", "o", "st", "in", "c"}                             # enkel tijdens het toernooi


def darts_load(langs):
    data, texts, names = (score_json(os.path.join(STATS_SRC, "darts", f), "src/stats/darts/" + f) for f in ("data.json", "i18n.json", "countries.json"))
    rows, want = data.get("rows") or [], DARTS_ROW | (DARTS_WC if data.get("wc") else set())
    if data.get("v") != 1 or len(rows) < DARTS_TOP or any(set(r) != want for r in rows) or len(data.get("prizes") or ()) != 8:
        fail("src/stats/darts/data.json is geen dartsstand (opnieuw maken: chief-stats.command --bake --sport darts)")
    if any(g.get("c") not in ("at", "about", "from", "tbc") for g in data["games"]):
        fail("src/stats/darts/data.json: een match zonder soort uur (opnieuw maken: chief-stats.command --bake --sport darts)")
    if [r["n"] for r in rows[DARTS_TOP:] if r["cc"] != "be" and not r.get("in")]:
        fail("src/stats/darts/data.json: buiten de top %d enkel wie nog meespeelt en de Belgen" % DARTS_TOP)
    if "pl" not in data or (data.get("note") and set(data["note"]) != set(langs) | {"until"}):
        fail("src/stats/darts/data.json: zonder pl of met een noot die niet klopt (opnieuw maken: chief-stats.command --bake --sport darts)")
    if sorted(c[0] for c in data.get("cuts") or ()) != sorted(DARTS_CUTS) or any(c[1] and not re.fullmatch(r"\d{4}-\d\d-\d\d", c[1]) for c in data["cuts"]):
        fail("src/stats/darts/data.json: zonder de peildatum van elk toernooi (opnieuw maken: chief-stats.command --bake --sport darts)")
    if any(not str((n or {}).get(l) or "").strip() for n in names.values() for l in langs):
        fail("src/stats/darts/countries.json: een land zonder naam in %s" % "/".join(langs))
    return data, texts, names


def darts_money(v, lang):
    """2547500 → £2.547.500 (money in darts.js)."""
    return "£" + format(v, ",").replace(",", "." if lang == "nl" else ",")


def darts_ord(n, lang):
    if lang == "nl":
        return "%de" % n
    return "%d%s" % (n, "th" if 10 < n % 100 < 14 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def darts_flag(cc, names, lang):
    """De vlag als emoji met de landnaam (flag in darts.js); een land zonder emoji of naam krijgt zijn code."""
    if not cc:
        return ""
    name = html.escape((names.get(cc) or {}).get(lang) or cc.upper())
    if cc in ("gb-eng", "gb-sct", "gb-wls"):
        text = "\U0001F3F4" + "".join(chr(0xE0000 + ord(c)) for c in "gb" + cc[3:] + "\x7f")
    elif len(cc) == 2:
        text = "".join(chr(0x1F1E6 + ord(c) - 65) for c in cc.upper())
    else:
        return '<span class="fl fl-t" role="img" aria-label="%s">%s</span>' % (name, html.escape(cc[-3:].upper()))
    return '<span class="fl" role="img" aria-label="%s">%s</span>' % (name, text)


def darts_cut(data, tx, lang):
    """(line, cut) zoals lineText en cutText in darts.js: line(n) = de lijn na plaats n, cut(c, full) = de peildatum in de uitleg.
    "Vandaag" is hier de dag van de stand: zo geeft dezelfde bron altijd dezelfde HTML. In de browser telt de echte datum."""
    today, by = datetime.datetime.fromtimestamp(data["updated"], zoneinfo.ZoneInfo("Europe/Brussels")).strftime("%Y-%m-%d"), dict(data["cuts"])
    say = lambda k, **v: I18N_VAR_RX.sub(lambda m: str(v[m.group(1)]), tx[k])                      # noqa: E731
    past = lambda iso: bool(iso) and today > iso                                                    # noqa: E731
    day = lambda iso: "%d %s" % (int(iso[8:]), STATS_DAYS[lang][1].split()[int(iso[5:7]) - 1])      # noqa: E731

    def line(n):
        if n == 16:
            left = [i for i in ("mp", "gp") if not past(by[i])]
            return say("line_a", events=(" %s " % tx["and"]).join(tx["g_" + i] + (" (%s)" % day(by[i]) if left else "") for i in left or ("mp", "gp")))
        if n == 32:
            return tx["line_b0"] if past(by["wc"]) else say("line_b", date=day(by["wc"]))
        return tx["line_p" if n == 4 else "line_c"]

    def cut(c, full):
        text = day(c[1]) if c[1] else tx["g_each"]
        return (say("cut_on", date=text) if full else text) + (" " + tx["cut_past"] if past(c[1]) else "")
    return line, cut


def darts_places(data, cut):
    """"Wat levert je plaats op?" onder de uitleg: een tabel, en voor een smal scherm (darts.css) dezelfde teksten per groep. Teksten: g_* in i18n.json;
    de peildatums (data-cut) tekent darts.js opnieuw na een taalwissel."""
    rows, groups = data["cuts"], (("a", "1–16"), ("b", "17–32"), ("c", "33–64"))
    say = lambda c, full: html.escape(cut(c, full), quote=False)                                    # noqa: E731
    table = ['    <table class="t t-places" aria-labelledby="places-h">',
             '      <thead><tr><th scope="col" data-i18n="g_c"></th><th scope="col" data-i18n="g_cut"></th>%s</tr></thead>' % "".join('<th scope="col">%s</th>' % t for _g, t in groups), "      <tbody>"]
    table += ['        <tr><th scope="row" data-i18n="g_%s"></th><td data-cut="%s">%s</td>%s</tr>' % (c[0], c[0], say(c, False), "".join('<td data-i18n="g_%s_%s"></td>' % (c[0], g) for g, _t in groups))
              for c in rows]
    small = ['      <section><h4>%s</h4><ul class="places">%s</ul></section>' % (t, "".join(
        '<li><b><span data-i18n="g_%s"></span> <small data-cut="%s">%s</small></b><span data-i18n="g_%s_%s"></span></li>' % (c[0], c[0], say(c, True), c[0], g) for c in rows))
             for g, t in groups]
    return "\n".join(['    <p data-i18n="g_snap"></p>'] + table + ["      </tbody>", "    </table>", '    <div class="places-s">'] + small + ["    </div>"] + ['    <p class="note" data-i18n="g_n%d"></p>' % n for n in (1, 2, 3)])


def darts_tables(data, tx, names, lang):
    """De ranking, matchen, uitleg en prijzentabel in de server-HTML: zelfde rijen en tekst als darts.js."""
    a, wc = html.escape, data["wc"]
    say = lambda k, **v: a(I18N_VAR_RX.sub(lambda m: str(v[m.group(1)]), tx[k]), quote=False)       # noqa: E731
    gbp, cap = lambda v: darts_money(v, lang), lambda s: s[0].upper() + s[1:]                       # noqa: E731
    cut_line, cut = darts_cut(data, tx, lang)

    def head(cols):
        return "      <thead><tr>%s</tr></thead>" % "".join('<th scope="col" class="%s"><span>%s</span></th>' % (c, say(k)) for k, c in cols)

    def trend(n):
        return '<span class="tr%s" role="img" aria-label="%s">%s</span>' % (
            " tr-u" if n > 0 else " tr-d" if n < 0 else "", say("up_n" if n > 0 else "down_n", n=abs(n)) if n else say("same"),
            "▲%d" % n if n > 0 else "▼%d" % -n if n < 0 else "")

    def status(r):
        return say("s_none") if not r["st"] else say("s_in") if r["in"] else say("s_champion") if r["st"] == 8 else say("s_out", round=tx[DARTS_ROUNDS[r["st"]]])
    cols = [("c_pos", "p"), ("c_player", "l"), ("c_total", "b")] + ([("c_before", "w"), ("c_wc", "w"), ("c_status", "w")] if wc else [])
    body, by = [], {r["n"]: r for r in data["rows"]}
    for i, r in enumerate(data["rows"], 1):
        if i == DARTS_TOP + 1:
            body.append('        <tr class="rest"><td colspan="%d">%s</td></tr>' % (len(cols), say("rest")))
        body.append('        <tr><td class="p">%d%s%s</td><th scope="row" class="l"><span class="who">%s<span>%s</span></span></th><td class="b">%s</td>%s</tr>' % (
            r["p"], "=" if r["q"] else "", trend(r["o"] - r["p"]) if wc else "", darts_flag(r["cc"], names, lang), a(r["n"], quote=False), gbp(r["t"]),
            '<td class="w">%s</td><td class="w">%s</td><td class="w s">%s</td>' % (gbp(r["b"]), gbp(r["w"]) if r["w"] else "–", status(r)) if wc else ""))
        if i in DARTS_LINES:
            note = "<small>%s</small>" % a(data["note"][lang], quote=False) if i == 4 and data.get("note") else ""      # de engine laat ze weg na haar einddatum
            body.append('        <tr class="cut"><td colspan="%d"><div>%s</div>%s</td></tr>' % (len(cols), a(cut_line(i), quote=False), note))

    def stakes(name, k, final):
        me, out = by[name], []
        for i, (amount, place) in enumerate(k):
            if i == 1 and final:
                continue
            line = next((n for n in sorted(DARTS_LINES) if place <= n < me["p"]), 0)
            out.append("<div><dt>%s</dt><dd>%s → %s%s%s</dd></div>" % (say(("k_lose", "k_win", "k_champion")[i]), gbp(amount), darts_ord(place, lang),
                       trend(me["p"] - place) if place < me["p"] else "", "<small>%s</small>" % (say("k_pl") if line == 4 and data["pl"] else say("k_top", n=line)) if line else ""))
        return "<div><h3>%s</h3><p>%s</p><dl>%s</dl></div>" % (a(name, quote=False), say("k_now", pos=darts_ord(me["p"], lang), total=gbp(me["t"])), "".join(out))

    def clock(g):
        if g["s"] in "fx":
            return say("ended" if g["s"] == "f" else "off")
        t = datetime.datetime.fromtimestamp(g["t"], zoneinfo.ZoneInfo("Europe/Brussels" if lang == "nl" else "Europe/London"))
        return say(g["c"], time=t.strftime("%H.%M") if lang == "nl" else "%d%s%s" % (t.hour % 12 or 12, t.strftime(".%M") if t.minute else "", "am" if t.hour < 12 else "pm"))
    games = "\n".join('      <li><div class="g-t"><b>%s %s %s</b><small>%s%s</small>%s</div>%s</li>' % (
        a(g["h"], quote=False), "%d-%d" % tuple(g["sc"]) if g.get("sc") else "–", a(g["a"], quote=False), cap(say(DARTS_ROUNDS[g["r"]])), "" if g["s"] == "l" else " · " + clock(g),
        '<span class="live">%s</span>' % say("live") if g["s"] == "l" else "",
        '<div class="g-w">%s%s</div>' % (stakes(g["h"], g["k"][0], g["r"] == 7), stakes(g["a"], g["k"][1], g["r"] == 7)) if g.get("k") else "") for g in data["games"])
    how = "\n".join('    <p><strong data-i18n="how_%s_t"></strong> <span data-i18n="how_%s"></span></p>' % (k, k) for k in "abcde")
    prizes = head([("c_out", "l"), ("c_prize", "b")]) + "\n      <tbody>\n" + "\n".join(
        '        <tr><th scope="row" class="l">%s</th><td class="b">%s</td></tr>' % (say("p_win") if i == 7 else cap(say(DARTS_ROUNDS[i + 1])), gbp(v))
        for i, v in enumerate(data["prizes"])) + "\n      </tbody>"
    return {"RANKING": head(cols) + "\n      <tbody>\n" + "\n".join(body) + "\n      </tbody>", "GAMES": games, "HOW": how, "PLACES": darts_places(data, cut), "PRIZES": prizes,
            "PRIZEHEAD": say("prize_h", label=data["label"]), "DAYHEAD": cap(stats_date(data["games"][0]["t"], lang, True)) if data["games"] else say("t_stake"),
            "STAND": say("stand", when=stats_date(data["updated"], lang, False)), "HOWTO": stats_howto(tx)}


def stats_howto(tx):
    return "\n".join('      <li data-i18n="howto_%d"></li>' % i for i in range(1, 20) if "howto_%d" % i in tx)


def stats_football(langs, topics):
    data, texts, names = stats_load(langs)
    return texts, {"DATA": STATS_JS(data), "NAMES": STATS_JS(names), "LASTMOD": data["last"] or "%d-07-01" % (data["year"] - 1)}, lambda l: stats_tables(data, texts[l], names, l)


def stats_darts(langs, topics):
    data, texts, names = darts_load(langs)
    return texts, {"DATA": STATS_JS(data), "NAMES": STATS_JS(names), "LASTMOD": data["last"]}, lambda l: darts_tables(data, texts[l], names, l)


def stats_start(langs, topics):
    texts = score_json(os.path.join(STATS_SRC, "start", "i18n.json"), "src/stats/start/i18n.json")
    for t in topics:
        for l in langs:
            texts[l]["topic_%s_t" % t["id"]], texts[l]["topic_%s_p" % t["id"]] = t[l]
    cards = "\n".join('    <li><a class="topic" href="/stats/%(id)s/" data-lang-href="%(id)s/">%(svg)s<h2 data-i18n="topic_%(id)s_t"></h2><p data-i18n="topic_%(id)s_p"></p></a></li>'
                      % {"id": t["id"], "svg": thumb_svg(t["thumb"], "topic-img")} for t in topics)
    fill = {"TOPICS": cards, "SPRITE": render_sprite(sorted(t["thumb"] for t in topics), "\n", "", load_thumbs())}
    return texts, fill, lambda l: {"HOWTO": stats_howto(texts[l])}


# subpagina: (map van page.tmpl in src/stats/, og-beeld, korte naam in og en JSON-LD, CSS, JS, vulling)
STATS_PAGES = {"": ("start", "stats", "ChiefStats", ("STATSCSS", "STARTCSS"), ("SHEETJS",), stats_start),
               "football": ("", "stats-football", "ChiefStats", ("STATSCSS",), ("SHEETJS", "STATSJS"), stats_football),
               "darts": ("darts", "stats-darts", "ChiefStats darts", ("STATSCSS", "DARTSCSS"), ("SHEETJS", "DARTSJS"), stats_darts)}


def stats_topics(langs):
    """topics.json, gecontroleerd: elk onderwerp heeft een pagina, een tekening en een adres in mounts.json."""
    topics = score_json(os.path.join(STATS_SRC, "start", "topics.json"), "src/stats/start/topics.json")
    ids = [t.get("id") for t in topics]
    if sorted(ids) != sorted(k for k in STATS_PAGES if k) or any(set(t) != {"id", "thumb"} | set(langs) or any(len(t[l]) != 2 for l in langs) for t in topics):
        fail("src/stats/start/topics.json: per onderwerp id, thumb en [naam, zin] in %s; de id's zijn die van STATS_PAGES in build.py" % "/".join(langs))
    if sorted(mount_subs("stats")) != sorted(["updates/"] + ["%s/" % i for i in ids]):
        fail("stats: lang_subs in mounts.json (%s) is niet gelijk aan updates/ + de onderwerpen (%s)" % (", ".join(mount_subs("stats")), ", ".join(ids)))
    return topics


def build_stats_pages(cfg, log):
    """→ [(pad, oud of None, nieuw)] van /stats/ en elk onderwerp, per taal; het footerblok van een bestaande pagina blijft (chief-brand-sync)."""
    langs, out = page_langs("stats"), []
    topics = stats_topics(langs)
    for sub, (folder, og, title, css, scripts, load) in STATS_PAGES.items():
        texts, fixed, per_lang = load(langs, topics)
        fixed = dict(fixed, CSS="\n".join(strip_css(read_inline(k)).strip("\n") for k in css), JS="\n".join(strip_js(read_inline(k)).strip("\n") for k in scripts), I18N=STATS_JS(texts))
        for lang in langs:
            path = os.path.join(HERE, "stats", *([] if lang == langs[0] else [lang]) + ([sub] if sub else []) + ["index.html"])
            fill = dict(fixed, **per_lang(lang))
            src = re.sub(r"\{\{([A-Z0-9]+)\}\}", lambda m, fill=fill: fill[m.group(1)], read_text(os.path.join(STATS_SRC, folder, "page.tmpl")))
            src = replace_block(src, "UPDLINK", lambda n, i: render_updlink(cfg, log, n, i), "\n")
            text = localize(cfg, src, page_texts("src/stats/%s" % folder, src, langs), langs, lang, sub + "/" if sub else "", title, og)
            foot = FOOTER_RE.search(read_text(path))
            if foot:
                text = FOOTER_RE.sub(lambda _m, foot=foot: foot.group(0), text, count=1)
            out.append((path, read_text(path) or None, text))
    return out


def build_own_page(cfg, data):
    """dice/bingo/today/pick index.html: UPDLINK (+ TODAYCORE en THUMBS voor today). → [(pad, oud, nieuw)]; [2026-12-16] een
    pagina met een NL-adres (page_langs) levert ook <own>/nl/index.html (oud = None zolang die niet bestaat)."""
    if cfg[4] == "score":
        return build_score_pages(cfg, data)
    if cfg[4] == "stats":
        return build_stats_pages(cfg, data)
    page = os.path.join(HERE, cfg[4], "index.html")
    with open(page, encoding="utf-8", newline="") as f:
        psrc = f.read()
    pnl = "\r\n" if "\r\n" in psrc else "\n"
    new = replace_block(psrc, "UPDLINK", lambda n, i, c=cfg, d=data: render_updlink(c, d, n, i), pnl)
    if page == TODAY_PAGE:
        new = replace_block(new, "TODAYCORE", render_core, pnl)
        new = replace_block(new, "PAGECSS", render_inline("PAGECSS"), pnl)     # [2026-12-10] src/today-page.css
        new = replace_block(new, "HOFJS", render_inline("HOFJS"), pnl)         # [2026-12-21, ronde 4c] src/today-hof.js
        new = replace_block(new, "PAGEJS", render_inline("PAGEJS"), pnl)       # [2026-12-10] src/today-page.js
        new = replace_block(new, "DAILYLINKS", render_daily_links, pnl)        # [ronde 4c] lijst zonder JavaScript
        new = replace_block(new, "THUMBS", render_today_thumbs, pnl)   # [2026-12-07] beeld per item
    rel, langs = os.path.relpath(page, HERE), page_langs(cfg[4])
    if len(langs) == 1:
        if I18N_RX.search(new):
            fail("%s heeft een i18n-blok, maar mounts.json geeft de pagina geen langs" % rel)
        return [(page, psrc, new)]
    texts = page_texts(rel, new, langs)
    out = [(page, psrc, localize(cfg, new, texts, langs, langs[0]))]
    for lang in langs[1:]:
        path = os.path.join(HERE, cfg[4], lang, "index.html")
        old = read_text(path)
        text = localize(cfg, new, texts, langs, lang)
        foot = FOOTER_RE.search(old)                                   # footer = brand-sync, per pagina (zoals nl/index.html)
        if foot:
            text = FOOTER_RE.sub(lambda _m: foot.group(0), text, count=1)
        out.append((path, old or None, text))
    return out


def main_target(a):
    load_dailies(os.path.join(os.path.dirname(os.path.abspath(a["urlmap"])), "dailies.json"))
    groups = load_apps()
    if sync_core(read_core(), load_dailies()) != read_core():
        fail("src/today-core.js wijkt af van dailies.json — run /usr/bin/python3 build.py en commit")
    origin, pairs, dirs = load_urlmap(a["urlmap"])
    _LANG_PATHS.clear()
    _LANG_PATHS.update(load_lang_paths(a["urlmap"]))
    _MAP_PATH[:] = [a["urlmap"]]
    rewrite = url_rewriter(pairs, dirs)
    groups = [(sec, [dict(app, url=rewrite(app["url"])) for app in grp]) for sec, grp in groups]
    logs = load_changelogs()
    with open(INDEX, encoding="utf-8", newline="") as f:
        src = f.read()
    generated = {INDEX: build_index(src, groups, logs, origin), MANIFEST: render_manifest(),
                 INDEX_NL: build_index_nl(src, groups, logs, origin, read_text(INDEX_NL))}     # [2026-12-05] NL-hub /nl/
    for cfg, data in logs:
        if cfg[4] is None:
            continue
        for path, _old, new in build_own_page(cfg, data) + build_updates_pages(cfg, data):
            generated[path] = new
    for path, _old, new in legal_pages() + tools_pages(groups):   # [2026-12-05] /privacy/, /terms/, [2026-12-28] /tools/ (+ /nl/)
        generated[path] = new
    generated = {p: with_first_paint(p, text) for p, text in generated.items()}
    return build_target(generated, a["out"], a["urlmap"], a["check"], groups)


def main():
    a = parse_args(sys.argv[1:])
    if a["target"] is not None:
        return main_target(a)
    check = a["check"]
    core = read_core()                                              # [ronde 4c] tabellen uit dailies.json, vóór al de rest
    core_new = sync_core(core, load_dailies())
    if core_new != core and not check:
        write_atomic(TODAY_CORE, core_new + "\n")
        print("rebuilt src/today-core.js (dailies.json)")
    daily_thumbs(check)                                             # [2026-12-07] kopie uit chiefletters (--check: vergelijken)
    groups = load_apps()
    apps = flat(groups)
    logs = load_changelogs()
    with open(INDEX, encoding="utf-8", newline="") as f:
        src = f.read()
    out = build_index(src, groups, logs)
    plain = unprefixed(apps)
    if plain:
        print("NOTE: no '%s' prefix, title rendered plain: %s" % (NAME_PREFIX, ", ".join(plain)))
    # (pad, oud, nieuw) voor elk gegenereerd bestand; index.html eerst
    todo = [(INDEX, src, out), (MANIFEST, read_text(MANIFEST), render_manifest())]
    old_nl = read_text(INDEX_NL)                                    # [2026-12-05] NL-hub /nl/ uit dezelfde template
    todo.append((INDEX_NL, old_nl or None, build_index_nl(src, groups, logs, None, old_nl)))
    for cfg, data in logs:
        if cfg[4] is None:
            continue
        todo += build_own_page(cfg, data) + build_updates_pages(cfg, data)
    todo += legal_pages() + tools_pages(groups)                    # [2026-12-05] /privacy/, /terms/, [2026-12-28] /tools/ (+ /nl/)
    # [og-cachebust] ?v= op de og-beelden van elk gegenereerd bestand en van elke andere hub-pagina met og:image (qotd/)
    stamp = hub_og_stamp()
    todo = [(p, old, stamp(with_first_paint(p, new)) if p.endswith(".html") else new) for p, old, new in todo]
    done = {p for p, _old, _new in todo}
    for p in og_pages():
        if p not in done:
            text = read_text(p)
            new = text
            if "<!-- REFSTRIP:START -->" in text:                   # [2026-12-18] handgemaakte pagina's (qotd/): ?ref= weg
                new = replace_block(new, "REFSTRIP", render_refstrip, "\r\n" if "\r\n" in text else "\n")
            todo.append((p, text, stamp(with_first_paint(p, new))))
    stale = [p for p, old, new in todo if old != new] + ([TODAY_CORE] if check and core_new != core else [])
    if not stale:
        print("index.html up-to-date (%d apps, %d sections, %d changelogs)" % (len(apps), len(groups), len(logs)))
        return 0
    if check:
        for p in stale:
            print("stale: %s — run /usr/bin/python3 build.py" % os.path.relpath(p, HERE), file=sys.stderr)
        return 1
    for p, old, new in todo:
        if old != new:
            write_atomic(p, new)
            print("rebuilt %s" % os.path.relpath(p, HERE))
    print("build ok (%d apps, %d sections, %d changelogs)" % (len(apps), len(groups), len(logs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
