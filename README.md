# Chief's Tools — chiefke.com

Static hub for Chief's web apps. One page per language (`index.html`, `nl/index.html`) with four screens: home, `#friends`, `#solo` and `#help`. Inline CSS and a small inline script, no trackers, no external requests.

All text and every link are plain HTML, so crawlers and AI fetchers (which don't run JS) read the real descriptions. Without JavaScript the screens simply follow each other. Every tile links to the landing page of its game; the addresses that start a game at once (`?start=…`) only live in `data-go` and are put in place by the script.

## Add or change an app
1. Edit `apps.json`. `sections` = ordered list of `{id, title, title_nl}`; a section with `"compact": true` goes to "Also by Chief" instead of the tiles (still in the JSON-LD). Fields per app:
   - always: `name`, `section`, `url`, `category`, `short`, `tag`, `desc`, `points` (1-3), and `plain` = the everyday name;
   - on a tile: `line` = what you do (max 17 characters), `group` = `together`, `solo` or `table`, `thumb` = a drawing in `src/thumbs/`;
   - `solo` = `cards`, `puzzles` or `tiles` (groups together and solo); `players` = `[min, max]` and `play_online` (group together only);
   - optional: `play_now` (a path that lets a guest play at once), `continue_key` + `continue_pattern`, `"tile": false`.
   Every text also needs its `_nl` version. There is no English fallback.
2. Add the name to `TILE_ORDER` (and `SOLO_ORDER`) in `build.py`: the only place for the order of the tiles.
3. Run `/usr/bin/python3 build.py`. It writes every block between the `<!-- NAME:START -->` and `<!-- NAME:END -->` markers.

`/usr/bin/python3 build.py --check` exits 1 if a generated file is stale and 2 if `apps.json`, a marker or `src/today-core.js` is invalid. All visible hub texts live in `HUB_TEXT` and `HUB_TEXT_NL` in `build.py`; the CSS and scripts live in `src/`.

## A new daily
One line in `21_CHIEFKE/chiefke/dailies.json` + the today-status endpoint in that app, then `build.py`.

## Deploy
Built and served by the chiefke app on www.chiefke.com (`build.py --target chiefke`, deployed with `chief-deploy.command hub`). GitHub Pages is off (retired 2026-12-10); there is no `CNAME`.
