# holiday marathons: project notes

Static Stremio addons on GitHub Pages (public repo `pdog47/bobs-christmas-marathon`). Read this before changing anything.

## addons in this repo
| addon | path | builder | status |
|---|---|---|---|
| Bob's Burgers Christmas Marathon | `/manifest.json` | `build.py` | frozen, original single-show addon |
| Christmas Marathons | `/christmas/manifest.json` | `build_christmas.py` (data `christmas-src/`) | frozen, superseded by holidays |
| Holiday Marathons | `/holidays/manifest.json` | `build_holidays.py` (data `holidays-src/`) | active |
| Holiday Cable | `/cable/manifest.json` | `build_cable.py` (same data, plus `holidays/status.json`) | new, not yet checked in Stremio |

Install URL: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

## holiday marathons
- Rows: Holiday Now: Episodes, Holiday Movies Now, Holiday Episodes: All.
- Holiday Movies Now (`hol-now-movies`) is the one home for movies, horror included, sorted by IMDb rating. No holiday picked = the current holiday. Two dropdowns, `genre` and `holiday`, each combination a static file in both orders (Stremio puts the last-touched dropdown first in the URL). Genre list: `MOVIE_GENRES`.
- The old split rows (hol-now-horror, hol-next-horror, hol-all-movies, hol-all-nonhorror) left the manifest in 1.2.0 but their files still build, for installs that have the old manifest. New rows need a remove and reinstall in Stremio.
- Rotation: `.github/workflows/holidays.yml` runs `build_holidays.py` daily (10:17 UTC) and commits only when output changes. Catalog names in the manifest never change (Stremio caches the manifest); only contents rotate.
- Holiday table and date rules live in `build_holidays.py` (`HOLIDAY`). Hanukkah uses a Hebrew calendar calc (`--selftest`). Test any date with `--date YYYY-MM-DD`, then rebuild with no flag before committing.
- New Year's movies: Wikipedia "List of films set around New Year", matched to Cinemeta by title and year (2026-12-31). Second pass the same day: every US/UK/Australia/New Zealand film whose Wikipedia plot (Nov 2023 dump) has a New Year's scene, plus TMDB titles tagged or described as New Year's (Dec 2024 dump), read by hand. Films after 2024 are the thin spot. Missing Cinemeta genres are filled from TMDB.
- Rows without a `skip` extra send the full list (no 100 cap). Rows with `skip` are paged by 100.

## holiday cable
- Fake 24/7 channels: 01 BOBS, 02 TOON, 03 LAFF, 04 COPS, 05 MYST, 06 ZONE, 07 SLAY (holiday horror), 08 FLIX (holiday movies). One row, Holiday Cable: On Now.
- Follows the current holiday from `holidays/status.json`. A channel with nothing for that holiday borrows from the next holiday, then Christmas, then Halloween.
- Each broadcast day (6 AM to 6 AM Central) has a seeded schedule, so any rebuild gives the same grid. Show channel and slot length live in `SHOW_SLOTS`; a new show with no entry lands on COPS with a warning.
- Movie channel tiles are the real movie (plays directly). Show channel tiles are `hol-cable-*` series whose videos start with what's on now.
- `.github/workflows/cable.yml` stays running and rebuilds at :10 :25 :40 :55 (5 min lookahead) through `.github/scripts/cable_loop.sh`, commits only when the lineup changes, then starts its own replacement after about 5.5 hours. GitHub cron alone skipped most 15 min runs. Disable the workflow in the Actions tab to stop it. Main gets bot commits often, so pull right before pushing. `cable/guide.json` has the full day grid.
- Slot lengths are defaults (15/30/60/120) until `python fetch_runtimes.py` fills `holidays-src/runtimes.json` (Cinemeta for movies, TVmaze for episodes).
- Preview any time: `python build_cable.py --at 2026-12-24T21:10`, then rebuild with no flag before committing.
- Channel guide idea from papaserf/now-showing (MIT). No code copied.

## data files (`holidays-src/`)
- `episodes.json`: `shows_imdb` {show: tt} and `episodes` {holidayKey: {show: [{id "tt:S:E", s, e, title, released, how}]}}.
- `movies.json`: [{id, type, name, year, holidays[], group horror|movie|classic|truecrime, src}].
- `movie-meta.json`: Cinemeta description/rating/genres per movie (refresh: `python fetch_movie_meta.py`).
- `votes.json`: TMDB vote count per movie, only used to keep barely-voted films from topping Holiday Movies Now. New films without a count sort lower.
- `runtimes.json` (optional): minutes per movie id / episode id, used by Holiday Cable.
- `thumbs.json`: working thumbnail per episode (metahub, else TVmaze; refresh: `python fetch_thumbs.py`).
After editing episodes or movies: run the two fetch scripts, then `python build_holidays.py`, then commit and push.

## rules
- Every ID must be checked against Cinemeta (`https://v3-cinemeta.strem.io/meta/<type>/<tt>.json`); never guess IMDb IDs. Match episodes by title first; Wikipedia and Cinemeta season numbers often differ.
- Episodes come from Wikipedia holiday episode lists (Christmas, Halloween, Thanksgiving, Valentine's, St. Patrick's, Easter, Independence Day) plus researched additions with a source. Movies come from Wikipedia "List of holiday horror films", holidayhorrordatabase.com, Rotten Tomatoes, TCM and other roundups.
- New Year's episodes (111 from 100 shows, added 2026-12-29) come from a search of Wikipedia episode summaries for "New Year" plus its "New Year television episodes" category, each checked against Cinemeta.
- No accounts, no paid services, no secrets in this repo. It is public.
- Bulk research goes to research agents; builder changes go to Codex; verify live URLs with curl after every push (Pages takes 1 to 3 minutes).

## known gaps
- ~120 researched films with no verified ID were left out.
- Small holidays have movies only (no episode lists exist).
- Season 0 specials (some Family Guy Hulu specials, Columbo "Death Hits the Jackpot") may not get streams.
- Nothing has been verified inside the Stremio app by Claude; the user checks there.
