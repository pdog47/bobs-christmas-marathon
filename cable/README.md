# Holiday Cable

Fake 24/7 holiday cable channels for Stremio, built from the Holiday Marathons data. Install: https://pdog47.github.io/bobs-christmas-marathon/cable/manifest.json

One row, Holiday Cable: On Now. Each tile is a channel and shows what's on now and what's next (Central time). Movie channels open the movie that's on. Show channels list the rest of the day in order. `guide.json` has today's full grid. Rebuild with `python3 build_cable.py` (`--at 2026-12-24T21:10` to preview a time). CI rebuilds every 15 minutes.

Channel guide idea from [papaserf/now-showing](https://github.com/papaserf/now-showing) (MIT).
