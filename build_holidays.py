#!/usr/bin/env python3
"""Build the rotating Holiday Marathons static Stremio addon."""

import argparse
import json
import re
import shutil
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python 3.9+ is used in CI
    ZoneInfo = None

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "holidays-src"
OUTPUT = ROOT / "holidays"
BASE = "https://images.metahub.space"
VIDEO_ID = re.compile(r"tt\d+:\d+:\d+\Z")

# Calendar order is also the genre option and all-movies ordering.
HOLIDAYS = [
    ("newyear", "New Years", "fixed", (12, 31), 5, 1),
    ("groundhog", "Groundhog Day", "fixed", (2, 2), 3, 0),
    ("valentines", "Valentines Day", "fixed", (2, 14), 10, 0),
    ("presidentsday", "Presidents Day", "nth", (2, 0, 3), 3, 0),
    ("mardigras", "Mardi Gras", "easter_offset", -47, 5, 0),
    ("stpatricks", "St Patricks Day", "fixed", (3, 17), 7, 0),
    ("aprilfools", "April Fools", "fixed", (4, 1), 3, 0),
    ("easter", "Easter", "easter", None, 10, 0),
    ("420", "420", "fixed", (4, 20), 1, 0),
    ("earthday", "Earth Day", "fixed", (4, 22), 1, 0),
    ("arborday", "Arbor Day", "last_weekday", (4, 4), 2, 0),
    ("mayday", "Walpurgis and May Day", "fixed", (5, 1), 2, 0),
    ("cinco", "Cinco de Mayo", "fixed", (5, 5), 2, 0),
    ("mothersday", "Mothers Day", "nth", (5, 6, 2), 5, 0),
    ("memorialday", "Memorial Day", "last_weekday", (5, 0), 5, 0),
    ("fathersday", "Fathers Day", "nth", (6, 6, 3), 5, 0),
    ("juneteenth", "Juneteenth", "fixed", (6, 19), 2, 0),
    ("midsummer", "Midsummer", "fixed", (6, 21), 1, 2),
    ("july4", "Fourth of July", "fixed", (7, 4), 10, 0),
    ("laborday", "Labor Day", "nth", (9, 0, 1), 5, 0),
    ("friday13", "Friday the 13th", "friday13", None, 6, 0),
    ("halloween", "Halloween", "fixed", (10, 31), 31, 2),
    ("electionday", "Election Day", "election", None, 2, 0),
    ("thanksgiving", "Thanksgiving", "nth", (11, 3, 4), 14, 0),
    ("hanukkah", "Hanukkah", "fixed", (12, 15), 0, 0),
    ("christmas", "Christmas", "fixed", (12, 25), 40, 1),
]
HOLIDAY = {row[0]: row for row in HOLIDAYS}


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def slugify(value):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-")


def image_url(kind, imdb):
    return f"{BASE}/{kind}/medium/{imdb}/img"


def easter_sunday(year):
    # Anonymous Gregorian computus.
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def nth_weekday(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def occurrence(key, year):
    _, _, rule, value, _, _ = HOLIDAY[key]
    if rule == "fixed":
        return date(year, *value)
    if rule == "nth":
        return nth_weekday(year, *value)
    if rule == "last_weekday":
        month, weekday = value
        last = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        return last - timedelta(days=(last.weekday() - weekday) % 7)
    if rule == "easter":
        return easter_sunday(year)
    if rule == "easter_offset":
        return easter_sunday(year) + timedelta(days=value)
    if rule == "election":
        first_monday = nth_weekday(year, 11, 0, 1)
        return first_monday + timedelta(days=1)
    if rule == "friday13":
        return [date(year, month, 13) for month in range(1, 13) if date(year, month, 13).weekday() == 4]
    raise ValueError(rule)


def occurrences_for(key, year):
    values = []
    for y in (year - 1, year, year + 1):
        result = occurrence(key, y)
        values.extend(result if isinstance(result, list) else [result])
    return sorted(set(values))


def active_occurrence(key, day):
    _, _, _, _, lead, grace = HOLIDAY[key]
    active = []
    for date_value in occurrences_for(key, day.year):
        if date_value - timedelta(days=lead) <= day <= date_value + timedelta(days=grace):
            active.append(date_value)
    return min(active, key=lambda d: (max(day - timedelta(days=grace), d), d)) if active else None


def local_today():
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("America/Chicago")).date()
        except Exception:
            pass
    return datetime.now(timezone.utc).date()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="build as of YYYY-MM-DD")
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else local_today()
    episodes_source = read_json(SOURCE / "episodes.json")
    movies_source = read_json(SOURCE / "movies.json")
    episodes = episodes_source["episodes"]
    shows_imdb = episodes_source["shows_imdb"]
    movies_by_holiday = defaultdict(list)
    horror_by_holiday = defaultdict(list)
    for movie in movies_source:
        for key in movie.get("holidays", []):
            movies_by_holiday[key].append(movie)
            if movie.get("group") == "horror" and movie.get("type") == "movie":
                horror_by_holiday[key].append(movie)
    episode_counts = {key: sum(len(v) for v in episodes.get(key, {}).values()) for key in HOLIDAY}
    eligible = [key for key, *_ in HOLIDAYS if horror_by_holiday[key] or episode_counts[key]]
    active = []
    for key in eligible:
        occ = active_occurrence(key, day)
        if occ:
            _, name, _, _, _, grace = HOLIDAY[key]
            active.append((max(day - timedelta(days=grace), occ), -len(horror_by_holiday[key]) - episode_counts[key], key, occ))
    if active:
        _, _, now_key, _ = min(active)
        label = "Now"
    else:
        now_key = min((key for key in eligible if min(occurrences_for(key, day.year)) >= day or any(o >= day for o in occurrences_for(key, day.year))),
                      key=lambda key: min(o for o in occurrences_for(key, day.year) if o >= day))
        label = "Up next"
    now_occ = next(o for o in occurrences_for(now_key, day.year) if o >= day - timedelta(days=HOLIDAY[now_key][5]))
    upcoming = []
    for key in eligible:
        for occ in occurrences_for(key, day.year):
            if occ > now_occ:
                upcoming.append((occ, key))
    next_key = min(upcoming)[1]

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir(parents=True)
    catalogs = [
        {"type": "series", "id": "hol-now-episodes", "name": "Holiday Now: Episodes"},
        {"type": "movie", "id": "hol-now-horror", "name": "Holiday Now: Horror"},
        {"type": "movie", "id": "hol-next-horror", "name": "Coming Up: Horror"},
        {"type": "movie", "id": "hol-all-movies", "name": "Holiday Horror: All", "extra": [{"name": "genre", "options": [HOLIDAY[k][1] for k in HOLIDAY if movies_by_holiday[k]] + ["Christmas Classics", "Christmas True Crime"], "isRequired": False}, {"name": "skip"}]},
        {"type": "series", "id": "hol-all-episodes", "name": "Holiday Episodes: All", "extra": [{"name": "genre", "options": [HOLIDAY[k][1] for k in HOLIDAY if episode_counts[k]], "isRequired": False}]},
    ]
    manifest = {"id": "community.preston.holiday-marathons", "version": "1.0.0", "name": "Holiday Marathons", "description": "Rotating holiday rows with horror for every holiday.", "resources": ["catalog", {"name": "meta", "types": ["series"], "idPrefixes": ["hol-"]}], "types": ["movie", "series"], "idPrefixes": ["hol-"], "behaviorHints": {"configurable": False}, "catalogs": catalogs}
    write_json(OUTPUT / "manifest.json", manifest)
    show_records = {}
    for key in HOLIDAY:
        byshow = episodes.get(key, {})
        for show_name, show_eps in byshow.items():
            ordered = sorted(show_eps, key=lambda ep: (int(ep["s"]), int(ep["e"])))
            show_id = shows_imdb[show_name]
            sid = f"hol-{key}-{slugify(show_name)}"
            meta = {"id": sid, "type": "series", "name": f"{show_name} · {HOLIDAY[key][1]}", "poster": image_url("poster", show_id), "background": image_url("background", show_id), "description": f"{len(ordered)} {HOLIDAY[key][1]} episodes from {show_name}.", "genres": [HOLIDAY[key][1]], "videos": []}
            for n, ep in enumerate(ordered, 1):
                match = VIDEO_ID.fullmatch(ep["id"])
                if not match:
                    raise ValueError(f"Invalid episode id: {ep['id']}")
                _, season, episode_no = ep["id"].split(":")
                video = {"id": ep["id"], "title": f"S{ep['s']}E{ep['e']} · {ep['title']}", "season": 1, "episode": n, "thumbnail": f"https://episodes.metahub.space/{show_id}/{season}/{episode_no}/w780.jpg"}
                if ep.get("released"):
                    video["released"] = ep["released"] + "T00:00:00.000Z"
                meta["videos"].append(video)
            write_json(OUTPUT / "meta/series" / f"{sid}.json", {"meta": meta})
            show_records[(key, show_name)] = meta
        all_eps = [(ep, nm) for nm, eps in byshow.items() for ep in eps]
        def mix_key(pair):
            ep, nm = pair
            dateval = ep.get("released")
            premiere = min((x.get("released") or "9999") for x in byshow[nm])
            try:
                if not dateval or date.fromisoformat(dateval) < date.fromisoformat(premiere):
                    dateval = None
            except ValueError:
                dateval = None
            return (dateval or premiere, nm.casefold(), int(ep["s"]), int(ep["e"]))
        all_eps.sort(key=mix_key)
        mix_id = f"hol-{key}-mix"
        top_show = max(byshow, key=lambda nm: (len(byshow[nm]), nm.casefold())) if byshow else None
        poster_tt = shows_imdb[top_show] if top_show else ""
        mix = {"id": mix_id, "type": "series", "name": f"{HOLIDAY[key][1]} Episodes: All Shows", "poster": image_url("poster", poster_tt), "background": image_url("background", poster_tt), "description": f"{len(all_eps)} {HOLIDAY[key][1]} episodes from {len(byshow)} shows.", "genres": [HOLIDAY[key][1]], "videos": []}
        for n, (ep, nm) in enumerate(all_eps, 1):
            _, season, episode_no = ep["id"].split(":")
            video = {"id": ep["id"], "title": f"{nm} · S{ep['s']}E{ep['e']} · {ep['title']}", "season": 1, "episode": n, "thumbnail": f"https://episodes.metahub.space/{shows_imdb[nm]}/{season}/{episode_no}/w780.jpg"}
            if ep.get("released"):
                video["released"] = ep["released"] + "T00:00:00.000Z"
            mix["videos"].append(video)
        write_json(OUTPUT / "meta/series" / f"{mix_id}.json", {"meta": mix})

    def series_previews(key, empty_note=False):
        rows = []
        byshow = episodes.get(key, {})
        if byshow:
            ids = [(f"hol-{key}-mix", f"{HOLIDAY[key][1]} Episodes: All Shows", None)]
            ids += [(f"hol-{key}-{slugify(nm)}", f"{nm} · {HOLIDAY[key][1]}", nm) for nm in sorted(byshow, key=str.casefold)]
            for sid, name, show_name in ids:
                meta = json.loads((OUTPUT / "meta/series" / f"{sid}.json").read_text(encoding="utf-8"))["meta"]
                desc = meta["description"]
                if empty_note:
                    desc = f"No {HOLIDAY[now_key][1]} episodes yet, here is {HOLIDAY[key][1]}. {desc}"
                rows.append({"id": sid, "type": "series", "name": name, "poster": meta["poster"], "posterShape": "poster", "description": desc, "genres": [HOLIDAY[key][1]]})
        return rows

    if episode_counts[now_key]:
        now_episode_key = now_key
    else:
        episode_holidays = [k for k in eligible if episode_counts[k]]
        now_episode_key = min(
            episode_holidays,
            key=lambda k: min(o for o in occurrences_for(k, day.year) if o >= day),
            default=None,
        )
    now_eps = series_previews(now_episode_key, now_episode_key != now_key) if now_episode_key else []
    now_horror = sorted(horror_by_holiday[now_key], key=lambda m: (-int(m["year"]), m["id"]))
    next_horror = sorted(horror_by_holiday[next_key], key=lambda m: (-int(m["year"]), m["id"]))
    all_horror = []
    seen = set()
    for key in HOLIDAY:
        for m in horror_by_holiday[key]:
            if m["id"] not in seen:
                all_horror.append(m); seen.add(m["id"])
    def movie_preview(movie):
        return {"id": movie["id"], "type": movie["type"], "name": movie["name"], "poster": image_url("poster", movie["id"]), "releaseInfo": str(movie["year"])}
    all_episode_previews = []
    for key in HOLIDAY:
        if episode_counts[key]:
            all_episode_previews.extend(series_previews(key)[:1])
    output_catalogs = {
        "hol-now-episodes": now_eps,
        "hol-now-horror": [movie_preview(m) for m in now_horror],
        "hol-next-horror": [movie_preview(m) for m in next_horror],
        "hol-all-movies": [movie_preview(m) for m in all_horror],
        "hol-all-episodes": all_episode_previews,
    }
    for catalog in catalogs:
        entries = output_catalogs[catalog["id"]]
        for offset in range(0, len(entries), 100):
            target = OUTPUT / "catalog" / catalog["type"] / catalog["id"] / f"skip={offset}.json" if offset else OUTPUT / "catalog" / catalog["type"] / f"{catalog['id']}.json"
            write_json(target, {"metas": entries[offset:offset + 100]})
    for key in HOLIDAY:
        if movies_by_holiday[key]:
            items = []
            seen_genre = set()
            for m in movies_by_holiday[key]:
                if m["group"] == "horror" and m["id"] not in seen_genre:
                    items.append(movie_preview(m)); seen_genre.add(m["id"])
            write_json(OUTPUT / "catalog/movie/hol-all-movies" / f"genre={HOLIDAY[key][1]}.json", {"metas": items})
    for group, name in (("classic", "Christmas Classics"), ("truecrime", "Christmas True Crime")):
        items = [movie_preview(m) for m in movies_source if m["group"] == group and "christmas" in m.get("holidays", [])]
        write_json(OUTPUT / "catalog/movie/hol-all-movies" / f"genre={name}.json", items and {"metas": items} or {"metas": []})
    for key in HOLIDAY:
        if episode_counts[key]:
            write_json(OUTPUT / "catalog/series/hol-all-episodes" / f"genre={HOLIDAY[key][1]}.json", {"metas": series_previews(key)})
    status = {"date": day.isoformat(), "now": {"key": now_key, "name": HOLIDAY[now_key][1], "label": label}, "next": {"key": next_key, "name": HOLIDAY[next_key][1]}}
    write_json(OUTPUT / "status.json", status)
    readme = """# Holiday Marathons

A rotating Stremio addon with holiday episode marathons and holiday horror movie rows. Install: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

Rows include Holiday Now: Episodes, Holiday Now: Horror, Coming Up: Horror, Holiday Horror: All, and Holiday Episodes: All. The now holiday is selected from each holiday's lead and grace window; active dates prefer the nearest occurrence, with content count as a tie-breaker. When no holiday is active, the next upcoming holiday with content is shown. Hanukkah is approximate (December 15); actual dates vary.

## Sources

- Wikipedia: List of holiday horror films; holiday television episode lists for Halloween, Thanksgiving, Valentine's Day, St. Patrick's Day, Easter, Independence Day, and Christmas.
- Cinemeta IDs and Metahub images.
- Rotten Tomatoes Christmas horror ranking.
- TCM Christmas marathon.

Rebuild with `python3 build_holidays.py`; use `--date YYYY-MM-DD` to preview a date. GitHub Actions rebuilds daily.
"""
    (OUTPUT / "README.md").write_text(readme, encoding="utf-8", newline="\n")
    print(f"{day.isoformat()}: NOW {now_key} ({label}), NEXT {next_key}")
    for catalog in catalogs:
        print(f"{catalog['id']}: {len(output_catalogs[catalog['id']])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
