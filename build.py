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
# Genereert de app-kaarten (per sectie: <section> + <h2> + grid) en de JSON-LD in index.html uit apps.json,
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
# [2026-11-30, hub v2 fase 1] Voordeur boven de spelsecties: kop (HEADER: wordmark + ankers Today/All games), FRONT
# (hero met Play now + Today's puzzles, Today-blok, Continue-rij), ALSO (compacte rij "Also by Chief"), HUBDATA (inline
# JSON voor de hub-JS: play_now-lijst, Continue-whitelist, UI-teksten) en TODAYCORE (src/today-core.js byte-identiek in
# index.html én today/index.html = de enige bron van de dailies). Alle hubteksten in HUB_TEXT (één dict, voorbereiding
# NL-hub /nl/). apps.json-uitbreidingen (optioneel): sections[].compact (true → niet als kaartgrid maar als pill in ALSO;
# blijft in JSON-LD), apps[].play_now ("/chief…"-pad dat een gast meteen in een spel zet, enige toegelaten query = ?start=1
# [2026-11-30]; ongeldig → exit 2, geen enkele → exit 2), apps[].continue_key + continue_pattern (localStorage-key van een lopend spel op dezelfde origin + regex op de
# waarde; de waarde wordt nooit getoond). Latest updates: LATEST_N = 6 (2026-12-15), onder de spelsecties.
# [2026-12-01 og-cachebust] Elke og:image, og:image:secure_url, twitter:image en JSON-LD "image" in elke HTML van de hub
# krijgt ?v=<eerste 10 hex van de sha256 van het beeld> (zelfde schema als chief_assets.file_version / asset_url() van de
# Flask-sites): crawlers (Facebook, X, LinkedIn, Slack) cachen een beeld per URL, een vervangen beeld onder dezelfde
# naam bleef oud. Pad en bestandsnaam blijven; enkel de query. Canonical, og:url en deellinks krijgen nooit ?v=.
# Pages-modus: index.html, dice/bingo/today/qotd en de updates-pagina's (elk HTML-bestand met og:image) → --check
# bewaakt de hash (beeld gewijzigd = stale). Doelmodus: target_files stempelt elk HTML-bestand vóór de URL-herschrijving.
# og_versioner() is ook de stempel van de fees-uitvoer in 21_CHIEFKE/chiefke/sitebuild.py (geen tweede implementatie).
# Beeld ontbreekt of host onbekend → exit 2.
# [2026-12-05, hub Today-groepen + beeld] Today-blok = 4 groepkaarten (GROUPS + group per bron in src/today-core.js; build.py
# leest beide tabellen en faalt bij een bron zonder/met onbekende group, een lege groep, een item zonder omschrijving of een te
# lange tekst: parse_core). Thumbs = src/thumbs/<sleutel>.svg (handgemaakt, ChiefTiles/ChiefCards-stijl, kleuren enkel
# var(--chief-*), geen hex/<text>/href/id/externe URL, ≤ THUMB_MAX per stuk): build.py zet de gebruikte thumbs als
# <symbol id="th-<sleutel>"> in één verborgen sprite tussen <!-- THUMBS:START -->/<!-- THUMBS:END --> (≤ THUMBS_TOTAL_MAX);
# elk beeld = <svg …><use href="#th-<sleutel>"/></svg> (aria-hidden). Gebruikers: de groepkaarten (hub-JS), het hero-mozaïek
# (HERO_MOSAIC) en de spelkaarten met apps[].thumb (onbekende sleutel → exit 2). Spelkaarten tonen voortaan
# enkel de eerste bullet (points blijven volledig in apps.json voor chief-social/JSON-LD). --check bewaakt sprite + kaarten.
# [2026-12-05, hub thumbs rest] thumb is verplicht voor elke kaart in een niet-compacte sectie (de spelkaarten): ontbreekt
# hij, of verwijst hij naar een onbestaand src/thumbs/<sleutel>.svg → exit 2 (ook met --check), zodat een nieuw spel hem
# nooit vergeet. Een spelkaart zonder beeld bestaat niet meer; compacte secties (pill-rij "Also by Chief") tonen geen thumb.
# [2026-12-05, eigen beeld Daily + Yatzy] elke spelkaart heeft een eigen thumb: twee spelkaarten met dezelfde thumb →
# exit 2 (ook --check; thumb_duplicates). Today-groepen en het hero-mozaïek mogen beelden hergebruiken.
# Sprite-budget THUMBS_TOTAL_MAX 40 → 50 KB.
# [2026-12-05, privacy] Centrale privacyverklaring + gebruiksvoorwaarden: privacy/, terms/, nl/privacy/, nl/terms/
# (index.html) uit src/legal/<doc>.<en|nl>.html (LEGAL_* hieronder; canonical + hreflang en/nl/x-default absoluut op
# https://www.chiefke.com, footerblok van chief-brand-sync blijft staan). --check bewaakt ze mee; ontbrekend fragment → exit 2.
# [2026-12-05, NL-hub /nl/ (P11 fase 1, vervroegd)] build.py schrijft naast index.html (EN, x-default) ook nl/index.html
# (NL) uit DEZELFDE bron (index.html = template: elk gegenereerd blok in de taal van de pagina, relatieve paden ../, footer
# van chief-brand-sync blijft). Eén NL-bron: kaart- en sectieteksten in apps.json (short_nl, tag_nl, desc_nl, points_nl per
# app, title_nl per sectie; verplicht, ontbreekt er één → exit 2, ook met --check: nooit een stille EN-fallback op /nl/);
# alle UI-teksten van de voordeur in HUB_TEXT_NL (zelfde sleutels als HUB_TEXT, anders exit 2); Today-groepen/-items uit
# src/today-core.js ([EN, NL]); Latest updates = de nl-zin uit de changelogs. chief-social leest de NL-sectiekoppen uit
# apps.json (title_nl), niet meer uit een eigen config. Nieuwe blokken: LANGBOOT (taalscript vóór de eerste render: EN-pagina
# met geldige ?lang=nl → /nl/ (vangnet; de dispatcher geeft al een 301), ?lang=en → chiefke.lang=en, geen ?lang= en
# chiefke.lang "nl" → location.replace("/nl/"…); NL-pagina schrijft chiefke.lang=nl; EN|NL-toggle wisselt van URL met hash
# en schrijft chiefke.lang, nooit Accept-Language), HEAD (title, canonical naar zichzelf, hreflang en/nl/x-default,
# og:url/og:title/twitter:title, og:locale) en WHY. Spelkaarten, Play now, Continue, Latest en Open Today op /nl/ krijgen
# lang=nl (tot fase 2: NL-landings per spel); JSON-LD op /nl/ = NL-omschrijvingen + inLanguage "nl". Manifest blijft één
# (scope /, start_url /: de redirect regelt de taal). ⌂ en wordmark op /nl/privacy/ en /nl/terms/ → /nl/.
# [2026-12-07, beeld per Today-rij] elk item in SOURCES (src/today-core.js) heeft verplicht een thumb-sleutel (6e veld):
# src/thumbs/<sleutel>.svg (hergebruik van een spelkaart-thumb) of src/thumbs/today/<sleutel>.svg (enkel voor rijen). Zonder
# sleutel of zonder bestand → exit 2 (ook --check). src/thumbs/today/daily-<kind>.svg = byte-identieke kopie van
# 20_CHIEFLETTERS/chiefletters/web/static/daily/thumbs/<kind>.svg (enige bron, nooit met de hand): een gewone build kopieert
# ze als de bron lokaal bestaat, --check vergelijkt ze dan (verschil → exit 2); --target leest enkel de kopieën (op PA
# mag een nieuwere chiefletters de hub-build niet breken). today/index.html heeft een eigen sprite (THUMBS-markers,
# enkel de item-thumbs). Sprite-budget THUMBS_TOTAL_MAX 50 → 72 KB.
# [2026-12-09, ChiefPick] pick/ = statische hub-site zoals dice/today (eigen pagina in CHANGELOGS, tweetalig via BILINGUAL).
# apps.json kent een optioneel knoplabel per kaart: cta + cta_nl (samen, ≤ CTA_MAX tekens; één zonder de ander → exit 2,
# ook --check); met cta toont de volle kaart dat label onderaan (zonder cta: niets; de host-regel is weg sinds 2026-12-20).
# [2026-12-10, geen dev-commentaar] De inline CSS/JS van de gegenereerde pagina's komt uit src/ en wordt in de UITVOER
# ontdaan van commentaar (strip_js/strip_css; bronbestanden blijven ongemoeid): TODAYCORE (src/today-core.js), HUBCSS +
# HUBJS (src/hub.css, src/hub.js → index.html + nl/index.html), PAGECSS + PAGEJS (src/today-page.css/.js → today/).
# Gestript: /* … */ buiten strings/regex/template literals (/*! … */ blijft) en // enkel als volledige regel (nooit // midden
# in een regel). De today-core-check vergelijkt met de gestripte bron (zelfde functie). Guard: tests/test_hub_no_dev_comments.py.
# [2026-12-15, volglinks] FOLLOW-blok tussen Latest updates en Also by Chief: drie kaartjes naar de Chiefke-kanalen (Facebook,
# YouTube, TikTok; URL's in FOLLOW, teksten in HUB_TEXT/HUB_TEXT_NL follow_*). Enkel gewone <a href>, geen embeds, widgets,
# logo's of parameters in de URL ("No tracking" moet waar blijven). ALSO_EXTERNAL = externe pills achteraan in "Also by Chief"
# (nu enkel THE INVISIBLE SYSTEM): bewust NIET in apps.json (dat voedt chief-social, hub-post en JSON-LD). Ontbrekend
# (NL-)veld, geen https:// of een query in een van beide tabellen → exit 2, ook met --check (check_links).
# [2026-12-16, NL-adres van een statische pagina] Een sites-regel met "langs": ["en", "nl"] in mounts.json (dice, bingo, pick, today) →
# build.py maakt naast <map>/index.html (EN, de bron, met de hand bewerkt) ook <map>/nl/index.html en <map>/nl/updates/index.html
# (volledig gegenereerd, nooit met de hand). Eén tekstbron per pagina: <script type="application/json" id="i18n">{"en": {…},
# "nl": {…}}</script>; de browser (src/page-lang.js, inline in het PAGELANG-blok) en build.py lezen hetzelfde blok. build.py vult
# data-i18n (tekst), data-i18n-aria|title|ph|hint|empty (attributen) en data-lang-href (adres) in de taal van de pagina in, zodat
# de HTML ook zonder JS klopt, en schrijft het HEADMETA-blok (title, description, canonical, hreflang, og, twitter). Andere
# sleutels of {plaatshouders} in één taal, een lege tekst, een onbekende sleutel in de markup of in T("…"), geen meta_title of
# meta_desc, of langs zonder i18n-blok (en omgekeerd) → exit 2 met de sleutel. Nieuwe pagina (Pick, Today) → stappen in
# 06_NOTES/SCRIPTS/CHIEFS_CHIEFHUB_COMMAND.md.
# [2026-12-20, hub v2 fase 2] Elke spelsectie = rail met compacte kaarten (beeld, naam, tag, short); "All N" klapt ter plaatse
# open naar de volle kaarten (desc + één bullet + cta). Eén kaart in de HTML, hub.css kiest de vorm; zonder JS = volle kaarten.
# Geen host-regel meer. apps[].tags (verplicht per spelkaart, vaste set TAGS) = filterchips: daily afgeleid uit SOURCES,
# together = exact guest_online (chief_social_extra.json, als die lokaal bestaat); apps[].in_rails false = enkel JSON-LD
# (ChiefToday). Keuze in localStorage chiefke.hubfilter. Elke overtreding → exit 2 (set_tags, check_texts). Sprite: herhaalde
# style-attributen → gedeelde klassen (share_styles).
# [2026-12-20, P45] short/short_nl van een spelkaart zegt wat het spel eigen maakt en begint nooit met het woord van de eigen tag
# (check_short → exit 2). Latest updates: zelfde datum + zelfde tekst in de taal van de pagina = één kaartje met alle spelnamen,
# pas daarna LATEST_N (latest_entries). "All N" start hidden: hub.js toont hem enkel als de rail overloopt. Volgblok: ≤ 520 px pills.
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
META_DESC = {"en": META_DESCRIPTION, "nl": META_DESCRIPTION_NL}
META_MAX = 155
NAME_PREFIX = "Chief"  # kaarttitel: NAME_PREFIX + <span class="name-accent">rest</span>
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
    ("code", "ChiefCode", "../22_CHIEFPUZZLE/chiefpuzzle/web/changelog/code.json", "https://www.chiefke.com/chiefcode/updates/", None),
    ("dice", "ChiefDice", "changelog/dice.json", "https://www.chiefke.com/chiefdice/updates/", "dice"),
    ("bingo", "ChiefBingo", "changelog/bingo.json", "https://www.chiefke.com/chiefbingo/updates/", "bingo"),
    ("today", "ChiefToday", "changelog/today.json", "https://www.chiefke.com/chieftoday/updates/", "today"),
    ("pick", "ChiefPick", "changelog/pick.json", "https://www.chiefke.com/chiefpick/updates/", "pick"),    # [2026-12-09] tool, EN|NL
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
                  "HOFJS": ("script", os.path.join(HERE, "src", "today-hof.js"))}
HUB_TODAY_TIMEOUT_MS = 2500     # Today-blok op de hub: harde bovengrens per bron (ChiefToday zelf: 8 s)
CONTINUE_MAX = 3
CTA_MAX = 24     # [2026-12-09, ChiefPick] apps[].cta/cta_nl: eigen knoplabel op de volle kaart (zonder = geen regel)
# [2026-12-20, hub v2 fase 2] vaste set tags = de filterchips, in chipvolgorde. daily = afgeleid uit today-core SOURCES (nooit in
# apps.json); together = exact guest_online (check_together). Chiplabel = HUB_TEXT["filter_<tag>"], filterregel = src/hub.css.
TAGS = ("daily", "quick", "bots", "together")
TAGS_DERIVED = ("daily",)
TODAY_PATH = "/chieftoday/"      # ChiefToday = alle dailies samen: krijgt daily mee zodra in_rails weg is
GUEST_ONLINE_REL = "../00_SCRIPTS/engines/chief_social_extra.json"     # bron van guest_online, relatief aan CHANGELOG_BASE
FILTER_KEY = "chiefke.hubfilter"
# [2026-11-30, play now random] enige toegelaten query = "?start=1" (directe start op de spellanding), aan het einde
PLAY_NOW_RE = re.compile(r"^/chief[a-z0-9-]+/[A-Za-z0-9/_.=&-]*(\?start=1)?$")
CONTINUE_KEY_RE = re.compile(r"^chief[a-z0-9]+\.[a-z0-9_]+$")
CONTINUE_KEY_DENY = re.compile(r"family|code|token|profile|nick|room|dev|session|auth", re.I)
CONTINUE_PATTERN_RE = re.compile(r"^\^\[[A-Za-z0-9-]+\]\{\d{1,2},\d{1,2}\}\$$")   # bv. ^[a-z0-9]{6,32}$ (JS + Python)
# Alle zichtbare hubteksten van de voordeur op één plek (EN; NL-hub /nl/ = later een tweede dict met dezelfde sleutels).
# Hero = marketingtekst: enkel wat een gast kan, geen familie-functies, geen merknamen (marketing-guard + --check chiefhub).
HUB_TEXT = {
    "nav_label": "Hub",
    "nav_today": "Today",
    "nav_games": "All games",
    "hero_line1": "Free browser games.",
    "hero_line2": "No account needed. No tracking.",
    "hero_lead": "Logic puzzles, card games, word games and dice. Tap and play on phone, tablet or desktop.",
    "hero_play": "Play now",
    "hero_today": "Today's puzzles",
    "today_title": "Today's puzzles",
    "today_open": "Open Today →",
    "today_play": "Play",
    "today_gave_up": "Gave up",              # [2026-12-25] zelfde woorden als op ChiefToday
    "today_failed": "Failed",
    "today_done": "Done",
    "today_soon": "Soon",
    "today_pts": "{n} pts",
    "today_sum": "{n} of {m} done",          # [2026-12-05] voortgang per groepkaart (niet meer in de kop)
    "today_all_done": "Done ✓",              # [2026-12-05] groepkaart: alles van de groep af
    "today_row_done": "✓ {x}",               # [2026-12-05] opengeklapte rij: afgewerkt (+ score of "Done")
    "today_streak": "{n}-day streak",        # kop van het blok, enkel bij > 0
    "today_streak1": "{n}-day streak",       # [2026-12-05] enkelvoud (NL: "1 dag op rij")
    "continue_title": "Continue",
    "continue_label": "Game in progress",
    "filter_label": "Filter games",          # [2026-12-20, fase 2] chips boven de rails: filter_all + filter_<tag> per TAGS
    "filter_all": "All",
    "filter_daily": "Daily",
    "filter_quick": "Quick",
    "filter_bots": "vs bots",
    "filter_together": "Play together",
    "rail_all": "All {n}",
    "rail_prev": "Scroll back",
    "rail_next": "Scroll forward",
    "also_title": "Also by Chief",
    "latest_title": "Latest updates",        # [2026-12-05, NL-hub] was vast in render_latest
    "follow_title": "Follow Chiefke",        # [2026-12-15] blok FOLLOW
    "follow_facebook": "Daily puzzles to solve and news about the games. In Dutch.",
    "follow_youtube": "A how-to video for almost every game, plus short puzzle videos.",
    "follow_tiktok": "The daily puzzles in short videos and pictures.",
    "follow_facebook_short": "Daily puzzles, in Dutch",      # [2026-12-20, P45] pill op een smal scherm (≤ 520 px), ±4 woorden
    "follow_youtube_short": "How-to and puzzle videos",
    "follow_tiktok_short": "Daily puzzle videos",
    "lang_label": "Language",
    "me_label": "Profile",
    "why_title": "Why these exist",          # [2026-12-05, NL-hub] was statische tekst in index.html
    "why_p1": "Everyone I know — me included — was going mad from the ads. Pop-ups, banners, \"watch this video to continue\", "
              "\"create an account first\". Just to roll some dice or play a game of cards.",
    "why_p2": "So I built my own. Some started as games for my daughter, some as tools I needed myself. I put them online because "
              "sooner or later everybody runs into ad rage, so you might as well use them too.",
    "why_p3": "No ads. No required account. No trackers. Only the data needed to make things work — there's nothing here worth harvesting "
              "anyway. Free, and they stay free. That's the whole business model.",
}
# [2026-12-05, NL-hub /nl/] NL-tegenhangers = de enige NL-bron voor de UI-teksten van de voordeur; zelfde sleutels als HUB_TEXT
# (anders exit 2). Kaart- en sectieteksten: apps.json (*_nl, title_nl). Marketing-guard + familiecode-regel gelden ook hier.
HUB_TEXT_NL = {
    "nav_label": "Hub",
    "nav_today": "Vandaag",
    "nav_games": "Alle spellen",
    "hero_line1": "Gratis browserspellen.",
    "hero_line2": "Geen account nodig. Geen tracking.",
    "hero_lead": "Logicapuzzels, kaartspellen, woordspellen en dobbelstenen. Tik en speel op je gsm, tablet of computer.",
    "hero_play": "Speel nu",
    "hero_today": "Puzzels van vandaag",
    "today_title": "Puzzels van vandaag",
    "today_open": "Open Vandaag →",
    "today_play": "Speel",
    "today_gave_up": "Opgegeven",
    "today_failed": "Mislukt",
    "today_done": "Klaar",
    "today_soon": "Binnenkort",
    "today_pts": "{n} ptn",
    "today_sum": "{n} van {m} klaar",
    "today_all_done": "Klaar ✓",
    "today_row_done": "✓ {x}",
    "today_streak": "{n} dagen op rij",
    "today_streak1": "{n} dag op rij",
    "continue_title": "Verder spelen",
    "continue_label": "Spel bezig",
    "filter_label": "Spellen filteren",
    "filter_all": "Alles",
    "filter_daily": "Dagelijks",
    "filter_quick": "Snel",
    "filter_bots": "Tegen bots",
    "filter_together": "Samen spelen",
    "rail_all": "Alle {n}",
    "rail_prev": "Terug schuiven",
    "rail_next": "Verder schuiven",
    "also_title": "Ook van Chief",
    "latest_title": "Laatste updates",
    "follow_title": "Volg Chiefke",
    "follow_facebook": "Elke dag puzzels om mee te doen en nieuws over de spellen.",
    "follow_youtube": "Een uitlegvideo voor bijna elk spel, plus korte puzzelvideo's.",
    "follow_tiktok": "De dagpuzzels in korte video's en beelden.",
    "follow_facebook_short": "Elke dag puzzels",
    "follow_youtube_short": "Uitleg- en puzzelvideo's",
    "follow_tiktok_short": "Dagpuzzels in video's",
    "lang_label": "Taal",
    "me_label": "Profiel",
    "why_title": "Waarom deze spellen bestaan",
    "why_p1": "Iedereen die ik ken, ikzelf incluis, werd gek van de advertenties. Pop-ups, banners, \"bekijk deze video om verder "
              "te gaan\", \"maak eerst een account aan\". Gewoon om wat dobbelstenen te gooien of een spelletje kaart te spelen.",
    "why_p2": "Dus maakte ik ze zelf. Sommige begonnen als spelletjes voor mijn dochter, andere als tools die ik zelf nodig had. "
              "Ik zette ze online, want vroeg of laat krijgt iedereen er genoeg van, dus gebruik ze gerust ook.",
    "why_p3": "Geen advertenties. Geen verplicht account. Geen trackers. Enkel de gegevens die nodig zijn om alles te laten werken — "
              "er valt hier toch niets te rapen. Gratis, en dat blijft zo. Dat is het hele verdienmodel.",
}
HUB_TEXTS = {"en": HUB_TEXT, "nl": HUB_TEXT_NL}
# [2026-12-15] Chiefke-kanalen in het blok FOLLOW: (naam, URL, HUB_TEXT-sleutel). Zelfde URL's als de volgrij in de footer (brand-sync).
FOLLOW = (
    ("Facebook", "https://www.facebook.com/playchiefgames", "follow_facebook"),
    ("YouTube", "https://www.youtube.com/@playchiefgames", "follow_youtube"),
    ("TikTok", "https://www.tiktok.com/@playchiefgames", "follow_tiktok"),
)
# [2026-12-15] externe pills achteraan in de rij "Also by Chief", nooit in apps.json; alle velden verplicht (geen EN-fallback)
ALSO_EXTERNAL = (
    {"name": "The Invisible System", "url": "https://www.youtube.com/@invisiblesystemai",
     "short": "AI explained, weekly (in Dutch)", "short_nl": "AI-duiding, elke maandag nieuw"},
)
PLAIN_HTTPS_RE = re.compile(r"^https://[a-z0-9.-]+/[^?#\s]*$")     # gewone link: https, geen query of anker
# [2026-12-05] hero-mozaïek = zes mini-beelden uit de thumbs-set (was tekstglyphs 01 ★ 6 A ♠ ⚄); decoratief, enkel ≥ 800 px
HERO_MOSAIC = ("bits", "stars", "code", "words", "solitaire", "dice")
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
PLAY_SVG = ('<svg class="btn-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">'
            '<path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.4-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z" fill="currentColor"/></svg>')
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
        if app["section"] not in compact_ids and not app.get("thumb"):
            fail("apps.json apps[%d] (%s): game card in section %r needs a thumb (src/thumbs/<key>.svg; known: %s)"
                 % (i, app["name"], app["section"], ", ".join(sorted(thumbs))))
        if "thumb" in app and app["thumb"] not in thumbs:
            fail("apps.json apps[%d] (%s) thumb %r: no src/thumbs/<key>.svg (known: %s)" % (i, app["name"], app["thumb"], ", ".join(sorted(thumbs))))
    dup = thumb_duplicates(apps, compact_ids)
    if dup:
        fail("apps.json: game cards share a thumb (each game card needs its own src/thumbs/<key>.svg): %s"
             % "; ".join("%s → %s" % (k, ", ".join(v)) for k, v in sorted(dup.items())))
    set_tags(apps, compact_ids)
    for i, app in enumerate(apps):
        if app["section"] not in compact_ids:
            check_short(i, app)
    if not any(a.get("play_now") for a in apps):
        fail("apps.json: no app with play_now (Play now needs at least one direct-start path)")
    groups = [(sec, [a for a in apps if a["section"] == sec["id"]]) for sec in sections]
    return [(sec, grp) for sec, grp in groups if grp]


def app_path(app):
    """https://www.chiefke.com/chiefbits/ → /chiefbits/"""
    return re.sub(r"^https://[^/]+", "", app["url"])


def set_tags(apps, compact_ids):
    """[2026-12-20, fase 2] Valideert tags + in_rails en zet app["all_tags"] = tags uit apps.json + de afgeleide, in TAGS-volgorde.
    Spelkaart: tags verplicht (mag []), in_rails optioneel (false = niet in de rails, wel in JSON-LD). Fout → exit 2."""
    daily = daily_paths()
    for i, app in enumerate(apps):
        where = "apps.json apps[%d] (%s)" % (i, app["name"])
        if app["section"] in compact_ids:
            for k in ("tags", "in_rails"):
                if k in app:
                    fail("%s %s: only for game cards, not in a compact section" % (where, k))
            continue
        if "in_rails" in app and not isinstance(app["in_rails"], bool):
            fail("%s in_rails must be true/false" % where)
        tags = app.get("tags")
        if not isinstance(tags, list):
            fail("%s needs tags: a list from %s (may be empty)" % (where, "/".join(t for t in TAGS if t not in TAGS_DERIVED)))
        for t in tags:
            if t in TAGS_DERIVED:
                fail("%s tag %r is derived from src/today-core.js SOURCES, never in apps.json" % (where, t))
            if t not in TAGS:
                fail("%s unknown tag %r (known: %s)" % (where, t, ", ".join(TAGS)))
        if len(set(tags)) != len(tags):
            fail("%s duplicate tag" % where)
        app["all_tags"] = [t for t in TAGS if t in tags or (t == "daily" and app_path(app) in daily | {TODAY_PATH})]
    rails = [a for a in apps if a["section"] not in compact_ids and in_rails(a)]
    lost = sorted(daily - {app_path(a) for a in rails})
    if lost:
        fail("tag daily: no game card in the rails for today-core SOURCES path(s) %s" % ", ".join(lost))
    for t in TAGS:
        if not any(t in a["all_tags"] for a in rails):
            fail("tag %r: no game card in the rails has it (empty filter chip)" % t)
    check_together(apps)


def first_word(text):
    m = re.search(r"\w+", text)
    return m.group(0).casefold() if m else ""


def check_short(i, app):
    """[2026-12-20, P45] De tag staat al op de kaart: short/short_nl mag niet met het eerste woord van tag/tag_nl beginnen (exit 2)."""
    for k, t in (("short", "tag"), ("short_nl", "tag_nl")):
        if first_word(app[k]) == first_word(app[t]):
            fail("apps.json apps[%d] (%s) %s %r starts with its own tag word (%s %r): say what makes the game special"
                 % (i, app["name"], k, app[k], t, app[t]))


def in_rails(app):
    return app.get("in_rails", True)


def check_together(apps):
    """together = exact guest_online (chief_social_extra.json, toolbox). Bron niet lokaal (PA, losse clone) → geen vergelijking."""
    path = os.path.normpath(os.path.join(CHANGELOG_BASE, GUEST_ONLINE_REL))
    if not os.path.isfile(path):
        return
    try:
        with open(path, encoding="utf-8") as f:
            guest = set(json.load(f)["guest_online"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        fail("guest_online (%s): %s" % (path, e))
    have = {a["name"].lower() for a in apps if "together" in a.get("tags", [])}
    if have != guest:
        fail("tag together differs from guest_online (missing: %s; extra: %s)"
             % (", ".join(sorted(guest - have)) or "-", ", ".join(sorted(have - guest)) or "-"))


def thumb_duplicates(apps, compact_ids):
    """[2026-12-05] {thumb: [namen]} voor elke thumb die op ≥ 2 spelkaarten (niet-compacte secties) staat. Today-groepen
    en het hero-mozaïek mogen beelden hergebruiken; deze guard geldt enkel voor de spelkaarten in apps.json."""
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
    # [2026-12-09, ChiefPick] optioneel knoplabel op de kaart: cta + cta_nl samen (enkel op de volle kaart)
    if ("cta" in app) != ("cta_nl" in app):
        fail("%s cta and cta_nl go together (NL-hub /nl/: no English fallback)" % where)
    for k in ("cta", "cta_nl"):
        if k in app and (not isinstance(app[k], str) or not app[k].strip() or len(app[k]) > CTA_MAX):
            fail("%s %s: non-empty text, max %d characters" % (where, k, CTA_MAX))
    has_key, has_pat = "continue_key" in app, "continue_pattern" in app
    if has_key != has_pat:
        fail("%s continue_key and continue_pattern go together" % where)
    if has_key:
        k, pat = app["continue_key"], app["continue_pattern"]
        if not isinstance(k, str) or not CONTINUE_KEY_RE.match(k) or CONTINUE_KEY_DENY.search(k.split(".", 1)[1]):
            fail("%s continue_key %r: chief<game>.<name>, never a family/code/token/profile key" % (where, k))
        if not isinstance(pat, str) or not CONTINUE_PATTERN_RE.match(pat):
            fail("%s continue_pattern %r: form ^[chars]{min,max}$" % (where, pat))


def grid_groups(groups):
    """Secties die als rail/kaartgrid gerenderd worden (niet compact), zonder de kaarten met in_rails false; leeg = weg."""
    rows = [(sec, [a for a in grp if in_rails(a)]) for sec, grp in groups if not sec.get("compact")]
    return [(sec, grp) for sec, grp in rows if grp]


def compact_apps(groups):
    """Apps in compacte secties (rij "Also by Chief"), in sectie- en apps.json-volgorde."""
    return [a for sec, grp in groups if sec.get("compact") for a in grp]


def flat(groups):
    return [a for _, grp in groups for a in grp]


_DIR_LANGS = {}      # [2026-12-16] {map: (pad op www, [talen])} van de hubpagina's (sites in mounts.json), samen met _LANG_PATHS
_OWN_LANG = {}       # [2026-12-16, ronde 2b] {productpad: taal} van een spel dat op zijn eigen pad niet Engels is (langs ["nl"]: ChiefKingen)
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
    css = read_inline("HUBCSS")
    for t in ("all",) + TAGS:                                       # [fase 2] elke chip heeft een label en een filterregel
        if "filter_" + t not in HUB_TEXT:
            fail("HUB_TEXT: filter_%s ontbreekt (chip van TAGS)" % t)
        if t != "all" and '[data-filter="%s"] [data-tags]:not([data-tags~="%s"])' % (t, t) not in css:
            fail("src/hub.css: filterregel voor tag %r ontbreekt" % t)
    for lang in HUB_LANGS:
        if HUB_TEXTS[lang]["rail_all"].count("{n}") != 1:
            fail("rail_all (%s): precies één {n} verwacht" % lang)
        if len(META_DESC[lang]) > META_MAX:
            fail("meta description %s is %d chars (max %d)" % (lang, len(META_DESC[lang]), META_MAX))


def check_links():
    """[2026-12-15] FOLLOW + ALSO_EXTERNAL: elk veld ingevuld (EN én NL), URL = gewone https-link zonder query → anders exit 2."""
    for name, url, key in FOLLOW:
        if not PLAIN_HTTPS_RE.match(url):
            fail("FOLLOW %s: url must be a plain https:// link without query: %r" % (name, url))
        for k in (key, key + "_short"):
            if k not in HUB_TEXT:
                fail("FOLLOW %s: unknown HUB_TEXT key %r" % (name, k))
    for i, row in enumerate(ALSO_EXTERNAL):
        missing = [k for k in ("name", "url", "short", "short_nl") if not isinstance(row.get(k), str) or not row[k].strip()]
        if missing:
            fail("ALSO_EXTERNAL[%d] missing: %s (NL-hub /nl/: no English fallback)" % (i, ", ".join(missing)))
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


def render_name(name):
    """Kaarttitel: "Chief" in --chief-text, rest in --chief-accent (zoals het wordmark).
    Enkel voor de zichtbare kaarttitel (h3 sinds 2026-11-20; h2 = sectiekop); JSON-LD, meta en title blijven de platte naam."""
    e = lambda s: html.escape(s, quote=False)
    if name.startswith(NAME_PREFIX) and len(name) > len(NAME_PREFIX):
        return e(NAME_PREFIX) + '<span class="name-accent">%s</span>' % e(name[len(NAME_PREFIX):])
    return e(name)


def unprefixed(apps):
    return [a["name"] for a in apps if not (a["name"].startswith(NAME_PREFIX) and len(a["name"]) > len(NAME_PREFIX))]


def tr(obj, key, lang):
    """Veld in de taal van de pagina: EN = key, NL = key_nl (verplicht, load_apps)."""
    return obj[key] if lang == "en" else obj[key + "_" + lang]


def render_filters(nl, indent, lang="en"):
    """[2026-12-20, fase 2] Chiprij boven de rails (zonder JS verborgen); de actieve chip zet hub.js uit <html data-filter>."""
    chips = "".join('<button type="button" class="filter-chip" data-filter="%s" aria-pressed="%s">%s</button>'
                    % (t, "true" if t == "all" else "false", T("filter_" + t, lang)) for t in ("all",) + TAGS)
    return indent + '<div class="filters" id="filters" role="group" aria-label="%s">%s</div>' % (
        html.escape(HUB_TEXTS[lang]["filter_label"]), chips)


def render_cards(groups, nl, indent, lang="en"):
    """Per sectie een rail. Eén kaart in de HTML met alles erin; hub.css toont er met JS de compacte vorm van (beeld, naam, tag,
    short) en in een opengeklapte rail of zonder JS de volle (desc, bullet, cta)."""
    e = lambda s: html.escape(s, quote=False)  # text nodes
    a = html.escape                             # attributes
    out = [render_filters(nl, indent, lang)]
    for sec, apps in groups:
        sid = a(sec["id"])
        tags = [t for t in TAGS if any(t in app["all_tags"] for app in apps)]
        arrows = "".join('<button type="button" class="rail-btn" data-dir="%s" aria-controls="%s-list" aria-label="%s" hidden>%s</button>'
                         % (d, sid, a(HUB_TEXTS[lang][k]), g) for d, k, g in (("-1", "rail_prev", "‹"), ("1", "rail_next", "›")))
        count = T("rail_all", lang).replace("{n}", '<span class="rail-n">%d</span>' % len(apps))
        out += [
            indent + '<section class="apps-section" id="%s" aria-labelledby="%s-title" data-tags="%s">' % (sid, sid, " ".join(tags)),
            indent + '  <div class="rail-head"><h2 class="section-title" id="%s-title">%s</h2><div class="rail-ctl">%s'
                     '<button type="button" class="rail-all" aria-expanded="false" aria-controls="%s-list" aria-describedby="%s-title" hidden>'
                     '<span>%s</span><span class="rail-arrow" aria-hidden="true">→</span></button></div></div>'
            % (sid, e(tr(sec, "title", lang)), arrows, sid, sid, count),
            indent + '  <ul class="grid" id="%s-list">' % sid,
        ]
        i2 = indent + "    "
        for app in apps:
            pts = "<li>%s</li>" % e(tr(app, "points", lang)[0])     # [2026-12-05] max. één bullet zichtbaar (de eerste)
            short = tr(app, "short", lang)
            out += [
                i2 + '<li class="card-item" data-tags="%s">' % " ".join(app["all_tags"]),
                i2 + '  <a class="card" href="%s" rel="noopener">' % a(lang_url(app["url"], lang)),
                i2 + "    " + thumb_svg(app["thumb"], "card-thumb"),   # verplicht (load_apps), geen terugval meer
                i2 + '    <div class="card-top"><h3>%s</h3><span class="tag">%s</span></div>' % (render_name(app["name"]), e(tr(app, "tag", lang))),
                i2 + '    <p class="card-short">%s</p>' % e(short[:1].upper() + short[1:]),
                i2 + '    <p class="card-desc">%s</p>' % e(tr(app, "desc", lang)),
                i2 + '    <ul class="points">%s</ul>' % pts,
            ]
            if app.get("cta"):
                out.append(i2 + '    <span class="card-cta">%s</span>' % e(tr(app, "cta", lang)))
            out += [i2 + "  </a>", i2 + "</li>"]
        out += [indent + "  </ul>", indent + "</section>"]
    return nl.join(out)


# [2026-12-01] Officiële profielen van chiefke.com voor zoekmachines: enkel als sameAs in een Organization-blok (JSON-LD,
# tweede script na de ItemList); de zichtbare links staan apart in FOLLOW en in de footer (brand-sync). Een link is geen extern request.
ORG_NAME = "Chiefke"
SAME_AS = ["https://x.com/ChiefXBelgium", "https://www.facebook.com/playchiefgames"]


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
                "item": {
                    "@type": "SoftwareApplication",
                    "name": app["name"],
                    "url": app["url"],
                    "description": tr(app, "desc", lang),
                    "applicationCategory": app["category"],
                    "operatingSystem": "Web",
                    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
                },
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


def render_latest(logs, nl, indent, lang="en"):
    e = lambda s: html.escape(s, quote=False)
    a = html.escape
    out = [indent + '<section class="latest" id="latest" aria-labelledby="latest-title">',
           indent + '  <h2 class="section-title" id="latest-title">%s</h2>' % T("latest_title", lang),
           indent + '  <ol class="latest-list">']
    for cfgs, ent in latest_entries(logs, lang):
        names = " · ".join(render_name(cfg[1]) for cfg in cfgs)
        out += [indent + '    <li><a class="latest-item" href="%s"><span class="latest-meta"><span class="latest-game">%s</span>'
                         '<span class="latest-kind">%s</span><time datetime="%s">%s</time></span><span class="latest-text">%s</span></a></li>'
                % (a(lang_url(cfgs[0][3], lang)), names, e(chief_updates.KIND_LABEL[ent["kind"]][lang]), a(ent["date"]),
                   e(chief_updates.fmt_date(ent["date"], lang)), e(ent[lang].strip()))]
    out += [indent + "  </ol>", indent + "</section>"]
    return nl.join(out)


# ---------------------------------------------------------------------- hub v2 fase 1: voordeur (2026-11-30)
def T(key, lang="en"):
    return html.escape(HUB_TEXTS[lang][key], quote=False)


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
    return [indent + '<a class="hub-note" id="hub-note" hidden data-until="%s" href="%s">%s</a>'
            % (d["until"], html.escape(lang_url(d["path"], lang)), html.escape(d[lang], quote=False))]


def render_header(nl, indent, lang="en"):
    """Kop: wordmark + ankers naar het Today-blok en de spelsecties + EN|NL (geen knoppen die niets doen)."""
    return nl.join([
        indent + '<header class="top">',
        indent + '  <div class="wrap top-in">',
        indent + '    <a class="wordmark" href="%s">chief<span>ke</span></a>' % HUB_PATH[lang],
    ] + render_notice(indent + "    ", lang) + [
        indent + '    <div class="top-right">',
        indent + '      <nav class="top-nav" aria-label="%s"><a href="#today">%s</a><a href="#games">%s</a></nav>'
        % (html.escape(HUB_TEXTS[lang]["nav_label"]), T("nav_today", lang), T("nav_games", lang)),
        # [profielen ronde 3] 👤 naar het gedeelde profielscherm: verborgen; hub.js toont hem enkel als /chiefke/api/status
        # stand "on" meldt (href = de pagina uit dat antwoord + ?return=). Zonder JS, lokaal of in family/off: nooit zichtbaar.
        indent + '      <a class="hub-me" id="hub-me" hidden aria-label="%s" title="%s">👤</a>'
        % (html.escape(HUB_TEXTS[lang]["me_label"]), html.escape(HUB_TEXTS[lang]["me_label"])),
        indent + "      " + render_lang_toggle(lang),
        indent + "    </div>",
        indent + "  </div>",
        indent + "</header>",
    ])


# Taalscript in <head>, vóór CSS en eerste render. Geen Accept-Language: zonder ?lang= en zonder opgeslagen keuze = EN.
LANG_CLICK_JS = ('document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest('
                 '".hub-lang a[data-lang]"):null;if(!a)return;s(a.getAttribute("data-lang"));if(location.hash){'
                 'e.preventDefault();location.href=a.getAttribute("href")+location.hash}});')
LANGBOOT_JS = {
    "en": ('(function(){var K="chiefke.lang";function s(v){try{localStorage.setItem(K,v)}catch(e){}}' + LANG_CLICK_JS +
           'var q=null;try{var m=/[?&]lang=([^&#]*)/.exec(location.search);q=m?decodeURIComponent(m[1]):null}catch(e){}'
           'if(q==="nl"){var r=location.search.replace(/([?&])lang=[^&#]*&?/,"$1").replace(/[?&]$/,"");'
           'location.replace("/nl/"+r+location.hash);return}'
           'if(q==="en"){s("en");return}'
           'var v=null;try{v=localStorage.getItem(K)}catch(e){}'
           'if(v==="nl")location.replace("/nl/"+location.search+location.hash)})();'),
    "nl": ('(function(){var K="chiefke.lang";function s(v){try{localStorage.setItem(K,v)}catch(e){}}' + LANG_CLICK_JS +
           's("nl")})();'),
}


REF_STRIP_SRC = os.path.join(HERE, "src", "ref-strip.js")


def ref_strip_js():
    """[2026-12-18, herkomst] src/ref-strip.js zonder commentaar, op één regel: haalt ?ref= na het laden uit de adresbalk.
    Vooraan in LANGBOOT (vóór de taalomleiding: /nl/ krijgt dan geen ref mee) en PAGELANG, en in REFSTRIP (qotd/)."""
    body = strip_js(read_text(REF_STRIP_SRC))
    one = " ".join(ln.strip() for ln in body.splitlines() if ln.strip())
    if not one or "</script" in one.lower() or "<!--" in one or "ref" not in one:
        fail("REFSTRIP: src/ref-strip.js ontbreekt, is leeg of bevat </script of <!--")
    return one


def rail_boot_js(section_ids):
    """[2026-12-20, fase 2] Vóór de eerste render op <html>: class js (rails i.p.v. het raster) + data-filter (bewaarde chip), zodat
    er niets verschuift. Een #anker naar een spelsectie (redirect van /chiefshuffle/ enz.) toont altijd alles."""
    return ('(function(){var d=document.documentElement,v=null;d.classList.add("js");'
            'try{v=localStorage.getItem("%s")}catch(e){}'
            'if(!/^(?:%s)$/.test(v)||/^#(?:%s)$/.test(location.hash))v="all";d.setAttribute("data-filter",v)})();'
            % (FILTER_KEY, "|".join(TAGS), "|".join(section_ids)))


def render_langboot(nl, indent, lang="en", section_ids=()):
    return indent + "<script>%s%s%s</script>" % (ref_strip_js(), LANGBOOT_JS[lang], rail_boot_js(section_ids))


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


def render_why(nl, indent, lang="en"):
    """Blok "Why these exist" (was statische tekst in index.html; EN byte-identiek)."""
    return nl.join([
        indent + '<section class="why" aria-labelledby="why-title">',
        indent + '  <h2 id="why-title">%s</h2>' % T("why_title", lang),
    ] + [indent + "  <p>%s</p>" % T("why_p%d" % i, lang) for i in (1, 2, 3)] + [indent + "</section>"])


def play_now_list(apps):
    """[(naam, pad)] van de apps met play_now, apps.json-volgorde; de eerste = no-JS-href van Play now."""
    return [(a["name"], a["play_now"]) for a in apps if a.get("play_now")]


def render_front(apps, nl, indent, lang="en"):
    """Hero (Play now + Today's puzzles + mozaïek), Today-blok (tegels door de hub-JS) en Continue-rij (verborgen)."""
    first = lang_url(play_now_list(apps)[0][1], lang)
    a = html.escape
    mosaic = "".join("<li>%s</li>" % thumb_svg(k, "mosaic-thumb") for k in HERO_MOSAIC)
    return nl.join([
        indent + '<section class="hero" aria-labelledby="hero-title">',
        indent + '  <div class="hero-text">',
        indent + '    <h1 id="hero-title"><span class="hero-l1">%s</span> <span class="hero-l2">%s</span></h1>'
        % (T("hero_line1", lang), T("hero_line2", lang)),
        indent + '    <p class="hero-lead">%s</p>' % T("hero_lead", lang),
        indent + '    <div class="hero-actions">',
        indent + '      <a class="btn-play" id="play-now" href="%s">%s<span>%s</span></a>' % (a(first), PLAY_SVG, T("hero_play", lang)),
        indent + '      <a class="btn-ghost" href="#today">%s</a>' % T("hero_today", lang),
        indent + "    </div>",
        indent + "  </div>",
        indent + '  <ul class="hero-mosaic" aria-hidden="true">%s</ul>' % mosaic,
        indent + "</section>",
        indent + '<section class="block today" id="today" aria-labelledby="today-title">',
        indent + '  <div class="block-head"><h2 class="section-title" id="today-title">%s</h2>'
                 '<p class="today-streak" id="today-streak" aria-live="polite"></p></div>' % T("today_title", lang),
        indent + '  <ul class="today-groups" id="today-groups"></ul>',
        indent + '  <p class="block-more"><a class="more-link" href="%s">%s</a></p>'
        % (a(lang_url("https://www.chiefke.com/chieftoday/", lang)), T("today_open", lang)),
        indent + "</section>",
        indent + '<section class="block continue" id="continue" aria-labelledby="continue-title" hidden>',
        indent + '  <h2 class="section-title" id="continue-title">%s</h2>' % T("continue_title", lang),
        indent + '  <ul class="pill-row" id="continue-list"></ul>',
        indent + "</section>",
    ])


def render_follow(nl, indent, lang="en"):
    """[2026-12-15] Blok "Follow Chiefke": één kaartje per kanaal, de hele kaart is de link (extern, gewoon <a href>).
    [2026-12-20, P45] Smal scherm: hub.css maakt er een pill van met de korte tekst (<sleutel>_short) i.p.v. de zin."""
    out = [indent + '<section class="block follow" id="follow" aria-labelledby="follow-title">',
           indent + '  <h2 class="section-title" id="follow-title">%s</h2>' % T("follow_title", lang),
           indent + '  <ul class="follow-list">']
    for name, url, key in FOLLOW:
        out.append(indent + '    <li><a class="follow-item" href="%s" target="_blank" rel="noopener"><span class="follow-name">%s</span>'
                            '<span class="follow-text">%s</span><span class="follow-short"><span aria-hidden="true"> · </span>%s</span></a></li>'
                   % (html.escape(url), html.escape(name, quote=False), T(key, lang), T(key + "_short", lang)))
    out += [indent + "  </ul>", indent + "</section>"]
    return nl.join(out)


def render_also(apps, nl, indent, lang="en"):
    """Compacte rij "Also by Chief": pill-link per app (naam + short), geen kaart; leeg = niets. Achteraan de externe
    pills uit ALSO_EXTERNAL (2026-12-15)."""
    if not apps and not ALSO_EXTERNAL:
        return indent + "<!-- geen compacte secties -->"
    e = lambda s: html.escape(s, quote=False)
    out = [indent + '<section class="block also" id="also" aria-labelledby="also-title">',
           indent + '  <h2 class="section-title" id="also-title">%s</h2>' % T("also_title", lang),
           indent + '  <ul class="pill-row">']
    for app in apps:
        # [2026-12-17, ronde 3c] een tool met een adres in die taal (langs in mounts.json) → rechtstreeks; Count en QOTD blijven Engels
        path = app["url"].replace("https://www.chiefke.com", "", 1)
        url = lang_url(app["url"], lang) if lang != "en" and path in lang_paths(lang) else app["url"]
        out.append(indent + '    <li><a class="pill-link" href="%s">%s<span class="pill-sep" aria-hidden="true"> · </span>'
                            '<span class="pill-short">%s</span></a></li>' % (html.escape(url), render_name(app["name"]),
                                                                              e(tr(app, "short", lang))))
    for row in ALSO_EXTERNAL:
        out.append(indent + '    <li><a class="pill-link" href="%s" target="_blank" rel="noopener">%s<span class="pill-sep" aria-hidden="true"> · </span>'
                            '<span class="pill-short">%s</span></a></li>' % (html.escape(row["url"]), e(row["name"]), e(tr(row, "short", lang))))
    out += [indent + "  </ul>", indent + "</section>"]
    return nl.join(out)


def site_url(url, origin):
    """Doelmodus: link binnen de site pad-relatief (zoals link_relativizer voor href doet); Pages: ongewijzigd."""
    if origin and (url == origin or url.startswith(origin + "/")):
        return url[len(origin):] or "/"
    return url


def hub_data(apps, origin=None, lang="en"):
    """Inline JSON voor de hub-JS: play_now, Continue-whitelist (key + regex, nooit een waarde), teksten, time-out.
    [2026-12-05, NL-hub] /nl/: URL's via lang_url (NL-adres of lang=nl), teksten uit HUB_TEXT_NL; de taal van de pagina = <html lang>."""
    out = {
        "play_now": [{"name": n, "url": lang_url(p, lang)} for n, p in play_now_list(apps)],
        "continue": [{"name": a["name"], "url": lang_url(site_url(a["url"], origin), lang), "key": a["continue_key"],
                      "pattern": a["continue_pattern"]}
                     for a in apps if a.get("continue_key")],
        "continue_max": CONTINUE_MAX,
        "timeout": HUB_TODAY_TIMEOUT_MS,
        "t": {k: v for k, v in HUB_TEXTS[lang].items() if k.startswith(("today_", "continue_"))},
    }
    status = dispatcher_status_path()         # [profielen ronde 3] 👤 enkel in stand "on" (hub.js profileButton)
    if status:
        out["status"] = status
    return out


def dispatcher_status_path():
    """[profielen ronde 3] Statuspad van de dispatcher (dispatcher_prefix uit de mountmap, enige bron) voor de 👤 in de kop.
    Geen mountmap naast de hub (een kopie van build.py in een testsandbox) = geen pad: de 👤 blijft dan altijd verborgen;
    test_chiefhub_profile_button.py eist het pad in de echte index.html. Mountmap zonder geldige prefix = exit 2."""
    base = os.environ.get("CHIEF_HUB_CHANGELOG_BASE")   # tests op een kopie: de echte hub → de echte mountmap (read-only)
    path = os.path.join(base, "..", "21_CHIEFKE", "chiefke", "mounts.json") if base else DEFAULT_URLMAP
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            prefix = json.load(f)["dispatcher_prefix"]
    except (OSError, ValueError, KeyError) as exc:
        fail("mountmap %s: dispatcher_prefix ontbreekt (%s)" % (path, exc))
    if not (isinstance(prefix, str) and prefix.startswith("/") and not prefix.startswith("//") and not prefix.endswith("/")):
        fail("mountmap: ongeldige dispatcher_prefix %r" % (prefix,))
    return prefix + "/api/status"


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
    """src/thumbs/*.svg: spelkaarten, Today-groepen, mozaïek (en Today-rijen die een spelkaart-thumb hergebruiken)."""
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


def used_thumbs(apps, groups, sources):
    """Gebruikte sleutels op de hub in vaste volgorde (sorted): groepen, Today-rijen, mozaïek, kaarten."""
    return sorted({g["thumb"] for g in groups} | item_thumbs(sources) | set(HERO_MOSAIC)
                  | {a["thumb"] for a in apps if a.get("thumb") and in_rails(a)})


def render_thumbs(apps, nl, indent):
    """Sprite van de hub (EN + NL)."""
    groups, sources = parse_core()
    return render_sprite(used_thumbs(apps, groups, sources), nl, indent)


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


def render_sprite(keys, nl, indent):
    """Eén verborgen sprite met een <symbol> per gebruikte thumb (enkel deze pagina; ≤ THUMBS_TOTAL_MAX)."""
    thumbs = load_row_thumbs()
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
LEGAL_UPDATED = ("2026-12-25", {"en": "Last updated: 25 December 2026", "nl": "Laatst bijgewerkt: 25 december 2026"})   # [groepen: verwijderd blijft verwijderd]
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


def render_legal_page(doc, lang, footer):
    """Volledige statische pagina <doc>/index.html of nl/<doc>/index.html. canonical/hreflang/og absoluut op www."""
    h1, title, desc = LEGAL_META[(doc, lang)]
    if len(desc) > META_MAX:
        fail("legal: description %s/%s > %d tekens" % (doc, lang, META_MAX))
    e = lambda x: html.escape(x, quote=False)
    a = html.escape
    url = LEGAL_ORIGIN + legal_path(doc, lang)
    up = "../" * legal_path(doc, lang).strip("/").count("/") + "../"
    lines = [
        "<!doctype html>",
        '<html lang="%s">' % lang,
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        '<meta name="theme-color" content="#0a0a0a">',
        "<!-- GENERATED by build.py uit src/legal/%s.%s.html (enkel het footerblok komt van chief-brand-sync) -->" % (doc, lang),
        '<link rel="icon" href="%sfavicon.ico" sizes="16x16 32x32 48x48">' % up,
        '<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">' % up,
        '<link rel="icon" type="image/png" sizes="32x32" href="%sfavicon-32.png">' % up,
        '<link rel="apple-touch-icon" href="%sapple-touch-icon.png">' % up,
        "<title>%s</title>" % e(title),
        '<meta name="description" content="%s">' % a(desc),
        '<link rel="canonical" href="%s">' % a(url),
    ] + ['<link rel="alternate" hreflang="%s" href="%s">' % (hl, a(LEGAL_ORIGIN + legal_path(doc, l)))
         for hl, l in (("en", "en"), ("nl", "nl"), ("x-default", "en"))] + [
        '<meta property="og:type" content="website">',
        '<meta property="og:url" content="%s">' % a(url),
        '<meta property="og:title" content="%s">' % a(h1),
        '<meta property="og:description" content="%s">' % a(desc),
        '<meta property="og:site_name" content="chiefke">',
        '<meta property="og:locale" content="%s">' % LEGAL_LOCALE[lang],
        '<meta property="og:image" content="https://www.chiefke.com/assets/og/chiefke.png">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:site" content="@ChiefXBelgium">',
        '<meta name="twitter:title" content="%s">' % a(h1),
        '<meta name="twitter:description" content="%s">' % a(desc),
        '<meta name="twitter:image" content="https://www.chiefke.com/assets/og/chiefke.png">',
        '<link rel="stylesheet" href="%sassets/brand/chief-tokens.css">' % up,
        '<link rel="stylesheet" href="%sassets/brand/chief-gamebar.css">' % up,
        '<link rel="stylesheet" href="%sassets/brand/chief-footer.css">' % up,
        '<link rel="stylesheet" href="%sassets/legal/legal.css">' % up,
        "</head>",
        "<body>",
        '<header class="chief-gamebar">',
        '  <a class="chief-wordmark" href="%s">chief<span>ke</span></a>' % HUB_PATH[lang],     # [NL-hub] /nl/ op NL
        '  <div class="chief-gamebar__actions">',
        '    <nav class="chief-lang" aria-label="%s">%s</nav>' % ("Language" if lang == "en" else "Taal", "".join(
            '<a href="%s" hreflang="%s" lang="%s" data-lang="%s"%s>%s</a>'
            % (legal_path(doc, l), l, l, l, ' aria-current="page"' if l == lang else "", l.upper()) for l in LEGAL_LANGS)),
        '    <a id="btn-home" class="chief-gamebar__btn chief-gamebar__btn--home" href="%s" aria-label="%s" title="%s">⌂</a>'
        % (HUB_PATH[lang], LEGAL_HOME[lang], LEGAL_HOME[lang]),
        "  </div>",
        "</header>",
        "",
        '<main class="legal">',
        "<h1>%s</h1>" % e(h1),
        '<p class="legal-updated"><time datetime="%s">%s</time></p>' % (LEGAL_UPDATED[0], e(LEGAL_UPDATED[1][lang])),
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


def build_legal_page(doc, lang):
    """→ (pad, oude inhoud of None, nieuwe inhoud); het bestaande footerblok blijft (chief-brand-sync)."""
    path = legal_file(doc, lang)
    old, footer = None, EMPTY_FOOTER
    if os.path.isfile(path):
        with open(path, encoding="utf-8", newline="") as f:
            old = f.read()
        m = FOOTER_RE.search(old)
        if m:
            footer = m.group(0)
    return path, old, render_legal_page(doc, lang, footer)


def legal_pages():
    return [build_legal_page(d, l) for d in LEGAL_DOCS for l in LEGAL_LANGS]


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
    (kaarten enkel voor niet-compacte secties; JSON-LD = alle apps)."""
    apps = flat(groups)
    nl = "\r\n" if "\r\n" in src else "\n"
    check_texts()                                                    # [2026-12-05] NL-teksten compleet, anders exit 2
    check_links()                                                    # [2026-12-15] FOLLOW + ALSO_EXTERNAL geldig, anders exit 2
    parse_core()                                                     # [2026-12-05] groepen geldig, anders exit 2
    out = replace_block(src, "LANGBOOT", lambda n, i: render_langboot(n, i, lang, [sec["id"] for sec, _g in grid_groups(groups)]), nl)
    out = replace_block(out, "HEAD", lambda n, i: render_head(n, i, lang), nl)
    out = replace_block(out, "THUMBS", lambda n, i: render_thumbs(apps, n, i), nl)
    out = replace_block(out, "HEADER", lambda n, i: render_header(n, i, lang), nl)
    out = replace_block(out, "FRONT", lambda n, i: render_front(apps, n, i, lang), nl)
    out = replace_block(out, "APPS", lambda n, i: render_cards(grid_groups(groups), n, i, lang), nl)
    out = replace_block(out, "FOLLOW", lambda n, i: render_follow(n, i, lang), nl)
    out = replace_block(out, "ALSO", lambda n, i: render_also(compact_apps(groups), n, i, lang), nl)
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


def render_headmeta(cfg, texts, langs, lang, nl, indent):
    """title, description, canonical naar zichzelf, hreflang + x-default, og/twitter en og:locale in de taal van de pagina."""
    gid, name, rel, upd_url, own = cfg
    a = html.escape
    base = upd_url[:-len("updates/")]
    url, desc = a(lang_url(base, lang)), a(texts[lang]["meta_desc"])
    img = "https://www.chiefke.com/assets/og/%s.png" % (own if lang == langs[0] else "%s-%s" % (own, lang))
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


def localize(cfg, src, texts, langs, lang):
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
    out = replace_block(src, "HEADMETA", lambda n, i: render_headmeta(cfg, texts, langs, lang, n, i), nl)
    out = replace_block(out, "PAGELANG", render_pagelang, nl)
    out, n = PAGE_HTML_RX.subn(lambda m: html_tag(own, lang, ""), out, count=1)
    parts, pos = [], 0
    for m in SCRIPT_BLOCK_RX.finditer(out):
        parts += [markup(out[pos:m.start()]), m.group(0)]
        pos = m.end()
    out = "".join(parts) + markup(out[pos:])
    if lang != langs[0]:
        out = re.sub(r"\A(<!doctype html>)(\r?\n)", lambda m: m.group(0) + "<!-- GENERATED by build.py from %s/index.html — never "
                     "edit by hand (footer: chief-brand-sync) -->" % own + m.group(2), out, count=1, flags=re.I)
    return out


def build_own_page(cfg, data):
    """dice/bingo/today/pick index.html: UPDLINK (+ TODAYCORE en THUMBS voor today). → [(pad, oud, nieuw)]; [2026-12-16] een
    pagina met een NL-adres (page_langs) levert ook <own>/nl/index.html (oud = None zolang die niet bestaat)."""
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
    for path, _old, new in legal_pages():                         # [2026-12-05] /privacy/, /terms/ (+ /nl/)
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
    todo += legal_pages()                                          # [2026-12-05] /privacy/, /terms/ (+ /nl/)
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
