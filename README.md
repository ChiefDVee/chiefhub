# Chief's Tools — chiefke.com

Static hub for Chief's web apps. One `index.html` with inline CSS and a small inline script (Play now, today's puzzles, continue a game on this device), no trackers, no external requests.

The app cards are plain HTML so crawlers and AI fetchers (which don't run JS) read the real descriptions. Without JavaScript the page still works: Play now links to the first direct-start game, and every game card is a normal link.

## Add or change an app
1. Edit `apps.json`: `sections` = ordered list of `{id, title}` (puzzles, words, cards, board, dice, bitcoin, quotes, tools); a section with `"compact": true` is rendered as a pill in the "Also by Chief" row instead of a card grid (still in the JSON-LD). Every app in `apps` needs a `section` (a known id — unknown or missing → build.py exit 2). Order within a section = order in `apps.json`; empty sections are not rendered. App fields: `name`, `section`, `short` = 2–4 word label, `url`, `tag`, `category` = schema.org applicationCategory, `desc`, `points` = 1–3 short bullets (all required). Every game card also needs `tags`, a list picked from `quick`, `bots` and `together` (may be empty): they drive the filter chips; `daily` is derived from `src/today-core.js` and is never written by hand. Optional: `in_rails: false` keeps an app out of the card rails but in the JSON-LD, `play_now` = a `/chief…/` path that starts a game right away (at least one app must have it), `continue_key` + `continue_pattern` = the game's own localStorage key for a running game and a `^[chars]{min,max}$` check on its value (the value is never shown).
2. Run `/usr/bin/python3 build.py` — regenerates the header, the hero + today's puzzles + continue row (`FRONT`), the cards (`APPS`), the "Also by Chief" row (`ALSO`), the JSON-LD, the meta description, "Latest updates", the page data (`HUBDATA`) and the shared daily core (`TODAYCORE`, copied byte-for-byte from `src/today-core.js` into `index.html` and `today/index.html`).

`/usr/bin/python3 build.py --check` exits 1 if a generated file is stale; exit 2 = invalid `apps.json`, a missing marker or a broken `src/today-core.js`. All visible hub texts live in `HUB_TEXT` in `build.py`.

## A new daily
One line in `SOURCES` in `src/today-core.js` + the today-status endpoint in that app + one path in `TODAY_APIS` (dispatch check in the toolbox), then `build.py`.

## Deploy
Built and served by the chiefke app on www.chiefke.com (`build.py --target chiefke`, deployed with `chief-deploy.command hub`). GitHub Pages is off (retired 2026-12-10); there is no `CNAME`.
