# holiday marathons: project notes

Static Stremio addons on GitHub Pages (public repo `pdog47/bobs-christmas-marathon`). Read this before changing anything.

## addons in this repo
| addon | path | builder | status |
|---|---|---|---|
| Bob's Burgers Christmas Marathon | `/manifest.json` | `build.py` | frozen, original single-show addon |
| Christmas Marathons | `/christmas/manifest.json` | `build_christmas.py` (data `christmas-src/`) | frozen, superseded by holidays |
| Holiday Marathons | `/holidays/manifest.json` | `build_holidays.py` (data `holidays-src/`) | active |

Install URL: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

## holiday marathons
- Rows: Holiday Now: Episodes / Horror / Movies, Coming Up: Horror, Holiday Horror: All, Holiday Movies: All, Holiday Episodes: All (genre dropdowns).
- Rotation: `.github/workflows/holidays.yml` runs `build_holidays.py` daily (10:17 UTC) and commits only when output changes. Catalog names in the manifest never change (Stremio caches the manifest); only contents rotate.
- Holiday table and date rules live in `build_holidays.py` (`HOLIDAY`). Hanukkah uses a Hebrew calendar calc (`--selftest`). Test any date with `--date YYYY-MM-DD`, then rebuild with no flag before committing.
- Rows without a `skip` extra send the full list (no 100 cap). Rows with `skip` are paged by 100.

## data files (`holidays-src/`)
- `episodes.json`: `shows_imdb` {show: tt} and `episodes` {holidayKey: {show: [{id "tt:S:E", s, e, title, released, how}]}}.
- `movies.json`: [{id, type, name, year, holidays[], group horror|movie|classic|truecrime, src}].
- `movie-meta.json`: Cinemeta description/rating/genres per movie (refresh: `python fetch_movie_meta.py`).
- `thumbs.json`: working thumbnail per episode (metahub, else TVmaze; refresh: `python fetch_thumbs.py`).
After editing episodes or movies: run the two fetch scripts, then `python build_holidays.py`, then commit and push.

## rules
- Every ID must be checked against Cinemeta (`https://v3-cinemeta.strem.io/meta/<type>/<tt>.json`); never guess IMDb IDs. Match episodes by title first; Wikipedia and Cinemeta season numbers often differ.
- Episodes come from Wikipedia holiday episode lists (Christmas, Halloween, Thanksgiving, Valentine's, St. Patrick's, Easter, Independence Day) plus researched additions with a source. Movies come from Wikipedia "List of holiday horror films", holidayhorrordatabase.com, Rotten Tomatoes, TCM and other roundups.
- No accounts, no paid services, no secrets in this repo. It is public.
- Bulk research goes to research agents; builder changes go to Codex; verify live URLs with curl after every push (Pages takes 1 to 3 minutes).

## known gaps
- ~120 researched films with no verified ID were left out.
- Small holidays have movies only (no episode lists exist).
- Season 0 specials (some Family Guy Hulu specials, Columbo "Death Hits the Jackpot") may not get streams.
- Nothing has been verified inside the Stremio app by Claude; the user checks there.
