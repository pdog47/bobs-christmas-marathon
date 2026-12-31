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
try:
    THUMBS = json.loads((ROOT / "holidays-src" / "thumbs.json").read_text(encoding="utf-8"))
except FileNotFoundError:
    THUMBS = {}
SOURCE = ROOT / "holidays-src"
OUTPUT = ROOT / "holidays"
BASE = "https://images.metahub.space"
VIDEO_ID = re.compile(r"tt\d+:\d+:\d+\Z")

# Calendar order is also the genre option and all-movies ordering.
HOLIDAYS = [
    ("newyear", "New Years", "fixed", (12, 31), 5, 1),
    ("groundhog", "Groundhog Day", "fixed", (2, 2), 3, 0),
    ("superbowl", "Super Bowl Sunday", "nth", (2, 6, 2), 3, 0),
    ("valentines", "Valentines Day", "fixed", (2, 14), 10, 0),
    ("leapday", "Leap Day", "leapday", None, 2, 0),
    ("presidentsday", "Presidents Day", "nth", (2, 0, 3), 3, 0),
    ("piday", "Pi Day", "fixed", (3, 14), 1, 0),
    ("mardigras", "Mardi Gras", "easter_offset", -47, 5, 0),
    ("springbreak", "Spring Break", "fixed", (3, 15), 6, 6),
    ("stpatricks", "St Patricks Day", "fixed", (3, 17), 7, 0),
    ("aprilfools", "April Fools", "fixed", (4, 1), 3, 0),
    ("easter", "Easter", "easter", None, 10, 0),
    ("420", "420", "fixed", (4, 20), 1, 0),
    ("earthday", "Earth Day", "fixed", (4, 22), 1, 0),
    ("arborday", "Arbor Day", "last_weekday", (4, 4), 2, 0),
    ("mayday", "Walpurgis and May Day", "fixed", (5, 1), 2, 0),
    ("cinco", "Cinco de Mayo", "fixed", (5, 5), 2, 0),
    ("prom", "Prom Night", "fixed", (5, 9), 2, 1),
    ("mothersday", "Mothers Day", "nth", (5, 6, 2), 5, 0),
    ("memorialday", "Memorial Day", "last_weekday", (5, 0), 5, 0),
    ("graduation", "Graduation", "fixed", (6, 1), 2, 3),
    ("fathersday", "Fathers Day", "nth", (6, 6, 3), 5, 0),
    ("wedding", "Wedding Day", "fixed", (6, 13), 3, 2),
    ("juneteenth", "Juneteenth", "fixed", (6, 19), 2, 0),
    ("midsummer", "Midsummer", "fixed", (6, 21), 1, 2),
    ("summercamp", "Summer Camp", "fixed", (6, 24), 1, 6),
    ("july4", "Fourth of July", "fixed", (7, 4), 10, 0),
    ("backtoschool", "Back to School", "fixed", (8, 15), 7, 7),
    ("laborday", "Labor Day", "nth", (9, 0, 1), 5, 0),
    ("friday13", "Friday the 13th", "friday13", None, 6, 0),
    ("halloween", "Halloween", "fixed", (10, 31), 31, 0),
    ("muertos", "Dia de los Muertos", "fixed", (11, 2), 1, 0),
    ("bonfirenight", "Bonfire Night", "fixed", (11, 5), 1, 0),
    ("veteransday", "Veterans Day", "fixed", (11, 11), 2, 0),
    ("electionday", "Election Day", "election", None, 2, 0),
    ("thanksgiving", "Thanksgiving", "nth", (11, 3, 4), 14, 0),
    ("blackfriday", "Black Friday", "thanksgiving_offset", 1, 0, 0),
    ("hanukkah", "Hanukkah", "hebrew", None, 3, 7),
    ("christmas", "Christmas", "fixed", (12, 25), 40, 1),
    ("birthday", "Birthdays", "browse", None, 0, 0),
]
HOLIDAY = {row[0]: row for row in HOLIDAYS}

# Holiday Movies Now: one row, two dropdowns. Cinemeta genre names on the right.
MOVIE_GENRES = {
    "Horror": {"Horror"}, "Comedy": {"Comedy"}, "Romance": {"Romance"}, "Drama": {"Drama"},
    "Thriller": {"Thriller"}, "Mystery": {"Mystery"}, "Crime": {"Crime", "Film-Noir"},
    "Action": {"Action"}, "Adventure": {"Adventure"}, "Sci-Fi": {"Sci-Fi", "Science Fiction"},
    "Fantasy": {"Fantasy"}, "Family": {"Family"}, "Animation": {"Animation"},
    "Musical": {"Musical", "Music"}, "Western": {"Western"}, "War": {"War"},
    "Documentary": {"Documentary"}, "True Crime": set(),
}
ALL_HOLIDAYS = "All Holidays"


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


def hebrew_leap(year):
    return (7 * year + 1) % 19 < 7


def hebrew_elapsed_days(year):
    months = (235 * year - 234) // 19
    parts = 12084 + 13753 * months
    extra_days, part = divmod(parts, 25920)
    day = 29 * months + extra_days
    weekday = (1 + day) % 7
    if part >= 19440 or (weekday == 2 and part >= 9924 and not hebrew_leap(year)) or (weekday == 1 and part >= 16789 and hebrew_leap(year - 1)):
        day += 1
    # Postponement rules (dehiyyot).
    if (1 + day) % 7 in (0, 3, 5):
        day += 1
    return day


def hebrew_year_start(year):
    # Rata Die: Gregorian 0001-01-01 is day 1; Hebrew epoch offset is -1373427.
    return hebrew_elapsed_days(year) - 1373427


def hebrew_to_gregorian(year, month, day):
    # Hebrew months are numbered from Nisan. Sum months from Tishri (7).
    # Month 7 (Tishri) through 13, then Nisan through Kislev (months 1..9).
    sequence = list(range(7, 14)) + list(range(1, 10))
    total = hebrew_year_start(year) + day - 1
    for m in sequence:
        if m == month:
            break
        if m in (1, 3, 5, 7, 9, 11):
            total += 30
        elif m == 12 and hebrew_leap(year):
            total += 30
        elif m == 13 or m in (2, 4, 6, 8, 10):
            total += 29
        else:
            total += 29 if hebrew_elapsed_days(year + 1) - hebrew_elapsed_days(year) in (353, 383) else 30
    return date.fromordinal(total)


def hanukkah_first_day(gregorian_year):
    # Find 25 Kislev (month 9) whose Gregorian date falls in the requested year.
    for hy in range(gregorian_year + 3760, gregorian_year + 3763):
        result = hebrew_to_gregorian(hy, 9, 25)
        if result.year == gregorian_year:
            return result
    raise ValueError(f"No Hanukkah date for {gregorian_year}")


def nth_weekday(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def occurrence(key, year):
    _, _, rule, value, _, _ = HOLIDAY[key]
    if rule == "fixed":
        return date(year, *value)
    if rule == "leapday":
        return date(year, 2, 29) if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else None
    if rule == "browse":
        return None
    if rule == "hebrew":
        return hanukkah_first_day(year)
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
    if rule == "thanksgiving_offset":
        return occurrence("thanksgiving", year) + timedelta(days=value)
    if rule == "friday13":
        return [date(year, month, 13) for month in range(1, 13) if date(year, month, 13).weekday() == 4]
    raise ValueError(rule)


def occurrences_for(key, year):
    values = []
    for y in (year - 1, year, year + 1):
        result = occurrence(key, y)
        if result is not None:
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
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        assert hebrew_to_gregorian(5786, 9, 25) == date(2025, 12, 15)
        print("Hebrew calendar: 25 Kislev 5786 = 2025-12-15")
        for year in range(2026, 2031):
            print(f"Hanukkah {year}: {hanukkah_first_day(year)}")
        return 0
    day = date.fromisoformat(args.date) if args.date else local_today()
    episodes_source = read_json(SOURCE / "episodes.json")
    movies_source = read_json(SOURCE / "movies.json")
    episodes = episodes_source["episodes"]
    shows_imdb = episodes_source["shows_imdb"]
    movies_by_holiday = defaultdict(list)
    horror_by_holiday = defaultdict(list)
    nonhorror_by_holiday = defaultdict(list)
    for movie in movies_source:
        for key in movie.get("holidays", []):
            movies_by_holiday[key].append(movie)
            if movie.get("group") == "horror" and movie.get("type") == "movie":
                horror_by_holiday[key].append(movie)
            if movie.get("group") in ("movie", "classic"):
                nonhorror_by_holiday[key].append(movie)
    episode_counts = {key: sum(len(v) for v in episodes.get(key, {}).values()) for key in HOLIDAY}
    eligible = [key for key, *_ in HOLIDAYS if HOLIDAY[key][2] != "browse" and (horror_by_holiday[key] or nonhorror_by_holiday[key] or episode_counts[key])]
    active = []
    for key in eligible:
        occ = active_occurrence(key, day)
        if occ:
            _, name, _, _, _, grace = HOLIDAY[key]
            active.append((max(day - timedelta(days=grace), occ), -len(horror_by_holiday[key]) - len(nonhorror_by_holiday[key]) - episode_counts[key], key, occ))
    if active:
        _, _, now_key, _ = min(active)
        label = "Now"
    else:
        now_key = min(eligible,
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
        {"type": "movie", "id": "hol-now-movies", "name": "Holiday Movies Now", "extra": [
            {"name": "genre", "options": list(MOVIE_GENRES), "isRequired": False},
            {"name": "holiday", "options": [ALL_HOLIDAYS] + [HOLIDAY[k][1] for k in HOLIDAY if movies_by_holiday[k]], "isRequired": False},
        ]},
        {"type": "series", "id": "hol-all-episodes", "name": "Holiday Episodes: All", "extra": [{"name": "genre", "options": [HOLIDAY[k][1] for k in HOLIDAY if episode_counts[k]], "isRequired": False}]},
    ]
    # Rows from manifest 1.1.0. Stremio keeps the manifest it installed, so these files
    # keep getting built for anyone who has not reinstalled. They are not in the manifest.
    legacy_catalogs = [
        {"type": "movie", "id": "hol-now-horror"},
        {"type": "movie", "id": "hol-next-horror"},
        {"type": "movie", "id": "hol-all-movies", "extra": [{"name": "skip"}]},
        {"type": "movie", "id": "hol-all-nonhorror", "extra": [{"name": "skip"}]},
    ]
    manifest = {"id": "community.preston.holiday-marathons", "version": "1.2.0", "name": "Holiday Marathons", "description": "Rotating holiday episodes and one row of holiday movies, filtered by genre and holiday.", "resources": ["catalog", {"name": "meta", "types": ["series"], "idPrefixes": ["hol-"]}], "types": ["movie", "series"], "idPrefixes": ["hol-"], "behaviorHints": {"configurable": False}, "catalogs": catalogs}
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
                video = {"id": ep["id"], "title": f"S{ep['s']}E{ep['e']} · {ep['title']}", "season": 1, "episode": n, "thumbnail": THUMBS.get(ep["id"]) or f"https://episodes.metahub.space/{show_id}/{season}/{episode_no}/w780.jpg"}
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
            video = {"id": ep["id"], "title": f"{nm} · S{ep['s']}E{ep['e']} · {ep['title']}", "season": 1, "episode": n, "thumbnail": THUMBS.get(ep["id"]) or f"https://episodes.metahub.space/{shows_imdb[nm]}/{season}/{episode_no}/w780.jpg"}
            if ep.get("released"):
                video["released"] = ep["released"] + "T00:00:00.000Z"
            mix["videos"].append(video)
        write_json(OUTPUT / "meta/series" / f"{mix_id}.json", {"meta": mix})

    def series_previews(key, empty_note=False):
        rows = []
        byshow = episodes.get(key, {})
        if byshow:
            ids = [(f"hol-{key}-mix", f"{HOLIDAY[key][1]} Episodes: All Shows", None)]
            ids += [(f"hol-{key}-{slugify(nm)}", f"{nm} · {HOLIDAY[key][1]}", nm) for nm in sorted(byshow, key=lambda s: (-len(byshow[s]), s.casefold()))]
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
    if not next_horror:
        next_horror = sorted(movies_by_holiday[next_key], key=lambda m: (-int(m["year"]), m["id"]))
    all_horror = []
    seen = set()
    for key in HOLIDAY:
        for m in sorted(horror_by_holiday[key], key=lambda m: (-int(m["year"]), m["id"])):
            if m["id"] not in seen:
                all_horror.append(m); seen.add(m["id"])
    try:
        movie_meta = json.loads((ROOT / "holidays-src" / "movie-meta.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        movie_meta = {}

    def movie_preview(movie):
        preview = {"id": movie["id"], "type": movie["type"], "name": movie["name"], "poster": image_url("poster", movie["id"]), "releaseInfo": str(movie["year"])}
        for key, value in movie_meta.get(movie["id"], {}).items():
            if key != "releaseInfo":
                preview[key] = value
        return preview

    try:
        votes = read_json(SOURCE / "votes.json")
    except FileNotFoundError:
        votes = {}

    def movie_genres(movie):
        found = set(movie_meta.get(movie["id"], {}).get("genres", []))
        names = {name for name, tags in MOVIE_GENRES.items() if tags & found}
        if movie.get("group") == "horror":
            names.add("Horror")
        if movie.get("group") == "truecrime":
            names.add("True Crime")
        return names

    def rating(movie):
        try:
            score = float(movie_meta.get(movie["id"], {}).get("imdbRating"))
        except (TypeError, ValueError):
            return 0.0
        # Pull barely-voted films toward 5.5 so an 8.4 from a handful of people does not lead.
        count = votes.get(movie["id"], 0)
        return (score * count + 5.5 * 60) / (count + 60)

    def best_first(movies):
        unique = {movie["id"]: movie for movie in movies}
        return sorted(unique.values(), key=lambda m: (-rating(m), -int(m["year"]), m["id"]))

    all_episode_previews = []
    for key in HOLIDAY:
        if episode_counts[key]:
            all_episode_previews.extend(series_previews(key)[:1])
    output_catalogs = {
        "hol-now-episodes": now_eps,
        "hol-now-horror": [movie_preview(m) for m in now_horror],
        "hol-now-movies": [movie_preview(m) for m in best_first(movies_by_holiday[now_key])],
        "hol-next-horror": [movie_preview(m) for m in next_horror],
        "hol-all-movies": [movie_preview(m) for m in all_horror],
        "hol-all-episodes": all_episode_previews,
    }
    # Enforce one entry per id in every catalog, preserving calendar/year order.
    for catalog_id, entries in output_catalogs.items():
        unique, seen_ids = [], set()
        for entry in entries:
            if entry["id"] not in seen_ids:
                unique.append(entry); seen_ids.add(entry["id"])
        output_catalogs[catalog_id] = unique
    all_nonhorror = []
    seen_ids = set()
    for key in HOLIDAY:
        for movie in sorted(nonhorror_by_holiday[key], key=lambda m: (-int(m["year"]), m["id"])):
            if movie["id"] not in seen_ids:
                all_nonhorror.append(movie_preview(movie)); seen_ids.add(movie["id"])
    for movie in sorted((m for m in movies_source if m["group"] == "truecrime" and "christmas" in m.get("holidays", [])), key=lambda m: (-int(m["year"]), m["id"])):
        if movie["id"] not in seen_ids:
            all_nonhorror.append(movie_preview(movie)); seen_ids.add(movie["id"])
    output_catalogs["hol-all-nonhorror"] = all_nonhorror
    for catalog in catalogs + legacy_catalogs:
        entries = output_catalogs[catalog["id"]]
        if not any(e.get("name") == "skip" for e in catalog.get("extra", [])):
            # no paging declared: Stremio only asks once, so send the whole list
            write_json(OUTPUT / "catalog" / catalog["type"] / f"{catalog['id']}.json", {"metas": entries})
            continue
        for offset in range(0, len(entries), 100):
            target = OUTPUT / "catalog" / catalog["type"] / catalog["id"] / f"skip={offset}.json" if offset else OUTPUT / "catalog" / catalog["type"] / f"{catalog['id']}.json"
            write_json(target, {"metas": entries[offset:offset + 100]})
    # Static hosting, so every dropdown combination is its own file. Stremio puts the
    # dropdown you touched last first in the URL, so pairs are written in both orders.
    # Empty combinations are written too: a 404 shows as an addon error.
    movie_sets = {None: movies_by_holiday[now_key], ALL_HOLIDAYS: movies_source}
    movie_sets.update({HOLIDAY[k][1]: movies_by_holiday[k] for k in HOLIDAY if movies_by_holiday[k]})
    combo_dir = OUTPUT / "catalog/movie/hol-now-movies"
    for holiday_name, movies in movie_sets.items():
        ranked = best_first(movies)
        for genre in (None, *MOVIE_GENRES):
            if holiday_name is None and genre is None:
                continue  # the plain catalog file, written above
            metas = [movie_preview(m) for m in ranked if genre is None or genre in movie_genres(m)]
            parts = [f"{k}={v}" for k, v in (("genre", genre), ("holiday", holiday_name)) if v]
            for name in {"&".join(parts), "&".join(reversed(parts))}:
                write_json(combo_dir / f"{name}.json", {"metas": metas})
    for key in HOLIDAY:
        if horror_by_holiday[key]:
            items = []
            seen_genre = set()
            for m in sorted(horror_by_holiday[key], key=lambda m: (-int(m["year"]), m["id"])):
                if m["id"] not in seen_genre:
                    items.append(movie_preview(m)); seen_genre.add(m["id"])
            write_json(OUTPUT / "catalog/movie/hol-all-movies" / f"genre={HOLIDAY[key][1]}.json", {"metas": items})
    for key in HOLIDAY:
        if nonhorror_by_holiday[key]:
            items, seen_genre = [], set()
            for m in sorted(nonhorror_by_holiday[key], key=lambda m: (-int(m["year"]), m["id"])):
                if m["id"] not in seen_genre:
                    items.append(movie_preview(m)); seen_genre.add(m["id"])
            write_json(OUTPUT / "catalog/movie/hol-all-nonhorror" / f"genre={HOLIDAY[key][1]}.json", {"metas": items})
    crime = [m for m in movies_source if m["group"] == "truecrime" and "christmas" in m.get("holidays", [])]
    crime.sort(key=lambda m: (-int(m["year"]), m["id"]))
    write_json(OUTPUT / "catalog/movie/hol-all-nonhorror" / "genre=Christmas True Crime.json", {"metas": [movie_preview(m) for m in crime]})
    for key in HOLIDAY:
        if episode_counts[key]:
            write_json(OUTPUT / "catalog/series/hol-all-episodes" / f"genre={HOLIDAY[key][1]}.json", {"metas": series_previews(key)})
    status = {"date": day.isoformat(), "now": {"key": now_key, "name": HOLIDAY[now_key][1], "label": label}, "next": {"key": next_key, "name": HOLIDAY[next_key][1]}}
    write_json(OUTPUT / "status.json", status)
    readme = """# Holiday Marathons

A rotating Stremio addon with holiday episodes, horror, and regular holiday movies across 39 holidays. Install: https://pdog47.github.io/bobs-christmas-marathon/holidays/manifest.json

Rows: Holiday Now: Episodes, Holiday Movies Now, and Holiday Episodes: All. Holiday Movies Now holds every holiday movie, horror included, best rated first. It opens on the current holiday, and Discover has a genre dropdown and a holiday dropdown that work together. Holidays with content can have horror movies, regular holiday movies, or episodes. The now holiday is selected from each holiday's lead and grace window; active dates prefer the nearest occurrence, with content count as a tie-breaker. When no holiday is active, the next upcoming holiday with content is shown. Birthdays is browse-only. Spring Break, Prom Night, Graduation, Wedding Day, Summer Camp, and Back to School use an approximate season, not a fixed date. Hanukkah dates use the Hebrew calendar.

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
