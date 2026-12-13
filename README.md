# bob's burgers christmas marathon (stremio addon)

a static stremio addon that adds one series, "Bob's Burgers Christmas Marathon", with only the christmas episodes in watch order (guide: @bobsburgerbabies, dec 4 2026). it has no streams of its own: each episode keeps its real id (`tt1561755:season:episode`), so your normal stream addons find it.

manifest url: https://pdog47.github.io/bobs-christmas-marathon/manifest.json

## install
stremio > addons > paste the manifest url in the search box > install.

## update the episode list
1. edit `EPISODES` in `build.py` (season, episode, title), in watch order.
2. `python build.py` (pulls dates, thumbnails and summaries from cinemeta, fails if an id doesn't exist).
3. bump `version` in `build.py` if the manifest changed, then commit and push. github pages updates in about a minute.

## uninstall
stremio > addons > installed > Bob's Burgers Christmas Marathon > uninstall. to take it offline too, delete this repo or turn off pages in its settings.

## notes
- episodes display as season 1, episodes 1 to 16, in marathon order. titles keep the original s/e.
- #16 "On the Fort Day of Christmas" is cinemeta's special `tt1561755:0:11` (hulu short, dec 2026). stream addons may not have it.
- hosted on github pages, which sends `access-control-allow-origin: *` and `application/json` for these files.
