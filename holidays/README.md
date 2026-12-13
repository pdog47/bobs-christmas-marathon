# Holiday Marathons

A rotating Stremio addon with holiday episodes, horror, and regular holiday movies across 39 holidays. Install: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

Rows include Holiday Now: Episodes, Holiday Now: Horror, Holiday Now: Movies, Coming Up: Horror, Holiday Horror: All, Holiday Movies: All, and Holiday Episodes: All. Holidays with content can have horror movies, regular holiday movies, or episodes. The now holiday is selected from each holiday's lead and grace window; active dates prefer the nearest occurrence, with content count as a tie-breaker. When no holiday is active, the next upcoming holiday with content is shown. Birthdays is browse-only. Spring Break, Prom Night, Graduation, Wedding Day, Summer Camp, and Back to School use an approximate season, not a fixed date. Hanukkah dates use the Hebrew calendar.

## Sources

- Wikipedia: List of holiday horror films; holiday television episode lists for Halloween, Thanksgiving, Valentine's Day, St. Patrick's Day, Easter, Independence Day, and Christmas.
- Cinemeta IDs and Metahub images.
- Rotten Tomatoes Christmas horror ranking.
- TCM Christmas marathon.

Rebuild with `python3 build_holidays.py`; use `--date YYYY-MM-DD` to preview a date. GitHub Actions rebuilds daily.
