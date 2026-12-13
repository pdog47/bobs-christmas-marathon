# Holiday Marathons

A rotating Stremio addon with holiday episode marathons and holiday horror movie rows. Install: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

Rows include Holiday Now: Episodes, Holiday Now: Horror, Coming Up: Horror, Holiday Horror: All, and Holiday Episodes: All. The now holiday is selected from each holiday's lead and grace window; active dates prefer the nearest occurrence, with content count as a tie-breaker. When no holiday is active, the next upcoming holiday with content is shown. Hanukkah is approximate (December 15); actual dates vary.

## Sources

- Wikipedia: List of holiday horror films; holiday television episode lists for Halloween, Thanksgiving, Valentine's Day, St. Patrick's Day, Easter, Independence Day, and Christmas.
- Cinemeta IDs and Metahub images.
- Rotten Tomatoes Christmas horror ranking.
- TCM Christmas marathon.

Rebuild with `python3 build_holidays.py`; use `--date YYYY-MM-DD` to preview a date. GitHub Actions rebuilds daily.
