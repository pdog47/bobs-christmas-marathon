#!/usr/bin/env python3
"""Build the static Christmas Marathons Stremio addon from local JSON data."""

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "christmas-src"
OUTPUT = ROOT / "christmas"
BASE = "https://images.metahub.space"
EPISODE_ID = re.compile(r"tt\d+:\d+:\d+\Z")


CATALOGS = [
    {"type": "series", "id": "xmas-shows", "name": "Christmas Episodes"},
    {"type": "series", "id": "xmas-mix", "name": "Holiday Mix"},
    {"type": "movie", "id": "xmas-classic", "name": "Classic Christmas Movies"},
    {"type": "movie", "id": "xmas-horror", "name": "Christmas Horror"},
    {"type": "movie", "id": "xmas-truecrime-movies", "name": "Christmas True Crime"},
    {"type": "series", "id": "xmas-truecrime-series", "name": "Christmas True Crime"},
]


try:
    MOVIE_META = json.loads((Path(__file__).resolve().parent / "holidays-src" / "movie-meta.json").read_text(encoding="utf-8"))
except FileNotFoundError:
    MOVIE_META = {}


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def alpha_key(name):
    return name[4:] if name.lower().startswith("the ") else name


def slugify(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")


def image_url(kind, imdb):
    return f"{BASE}/{kind}/medium/{imdb}/img"


def episode_video(episode, show_name=None, mixed=False, number=1):
    season = episode["s"]
    label = f"S{season}E{episode['e']} · {episode['title']}" if season else f"Special · {episode['title']}"
    if mixed:
        label = f"{show_name} · {label}"
    video = {
        "id": episode["id"],
        "title": label,
        "season": 1,
        "episode": number,
        "thumbnail": f"https://episodes.metahub.space/{episode['id'].split(':')[0]}/{season}/{episode['e']}/w780.jpg",
    }
    if episode.get("released"):
        video["released"] = episode["released"] + "T00:00:00.000Z"
    return video


def main():
    shows = read_json(SOURCE / "shows.json")
    movies = read_json(SOURCE / "movies.json")
    ordered_shows = sorted(shows.items(), key=lambda item: (alpha_key(item[0]).casefold(), item[0].casefold()))
    errors = []
    for name, show in ordered_shows:
        for episode in show.get("episodes", []):
            if not EPISODE_ID.fullmatch(episode.get("id", "")):
                errors.append(f"invalid episode id for {name}: {episode.get('id')!r}")

    manifest = {
        "id": "community.preston.christmas-marathons",
        "version": "1.0.0",
        "name": "Christmas Marathons",
        "description": "christmas episode and movie marathons",
        "resources": ["catalog", "meta"],
        "types": ["series", "movie"],
        "idPrefixes": ["xmas-"],
        "behaviorHints": {"configurable": False},
        "catalogs": CATALOGS,
    }
    write_json(OUTPUT / "manifest.json", manifest)

    show_metas = []
    all_episodes = []
    slug_owner = {}
    for name, show in ordered_shows:
        slug = slugify(name)
        if slug in slug_owner:
            errors.append(f"show slug collision: {name!r} and {slug_owner[slug]!r} both use {slug!r}")
        slug_owner[slug] = name
        imdb = show["imdb"]
        episodes = show.get("episodes", [])
        preview = {
            "id": f"xmas-{slug}",
            "type": "series",
            "name": f"{name} · Christmas",
            "poster": image_url("poster", imdb),
            "background": image_url("background", imdb),
            "logo": image_url("logo", imdb),
            "description": f"{len(episodes)} christmas episodes, in air order.",
        }
        show_metas.append(preview)
        videos = [episode_video(ep, number=index) for index, ep in enumerate(episodes, 1)]
        write_json(OUTPUT / "meta" / "series" / f"{preview['id']}.json", {"meta": {**preview, "videos": videos}})
        all_episodes.extend((ep, name) for ep in episodes)

    first_imdb = ordered_shows[0][1]["imdb"] if ordered_shows else ""
    mixed_preview = {
        "id": "xmas-holiday-mix",
        "type": "series",
        "name": "Holiday Mix",
        "poster": image_url("poster", first_imdb),
        "background": image_url("background", first_imdb),
        "description": f"{len(all_episodes)} christmas episodes from {len(ordered_shows)} shows, in air-date order.",
    }
    mix_order = sorted(all_episodes, key=lambda pair: (pair[0].get("released") or "9999-99-99", pair[1].casefold()))
    mix_videos = [episode_video(ep, name, mixed=True, number=index) for index, (ep, name) in enumerate(mix_order, 1)]
    write_json(OUTPUT / "meta" / "series" / "xmas-holiday-mix.json", {"meta": {**mixed_preview, "videos": mix_videos}})

    movie_catalogs = {
        "classic": "xmas-classic",
        "horror": "xmas-horror",
        "truecrime_movie": "xmas-truecrime-movies",
        "truecrime_series": "xmas-truecrime-series",
    }
    catalog_items = {catalog["id"]: [] for catalog in CATALOGS}
    seen = {catalog_id: set() for catalog_id in catalog_items}
    for item in movies:
        key = item["group"] + ("_series" if item["type"] == "series" else "_movie" if item["group"] == "truecrime" else "")
        catalog_id = movie_catalogs.get(key)
        if catalog_id is None:
            errors.append(f"unsupported movie group/type: {item.get('group')}/{item.get('type')}")
            continue
        if item["id"] in seen[catalog_id]:
            continue
        seen[catalog_id].add(item["id"])
        catalog_items[catalog_id].append({
            "id": item["id"],
            "type": item["type"],
            "name": item["name"],
            "poster": image_url("poster", item["id"]),
            "releaseInfo": str(item["year"]),
            **{k: v for k, v in MOVIE_META.get(item["id"], {}).items() if k != "releaseInfo"},
        })

    catalog_items["xmas-shows"] = show_metas
    catalog_items["xmas-mix"] = [mixed_preview]
    counts = {}
    for catalog in CATALOGS:
        entries = catalog_items[catalog["id"]]
        if not entries:
            errors.append(f"empty catalog: {catalog['id']}")
        write_json(OUTPUT / "catalog" / catalog["type"] / f"{catalog['id']}.json", {"metas": entries})
        counts[catalog["id"]] = len(entries)

    readme = """# Christmas Marathons

Christmas episode and movie catalogs for Stremio, including show-specific episode lists and a combined holiday mix.

Manifest: https://pdog47.github.io/bobs-christmas-marathon/christmas/manifest.json

## Add a show or movie

Edit `christmas-src/shows.json` or `christmas-src/movies.json`, run `python build_christmas.py`, then commit and push the changes.

## Uninstall

Open Stremio's Addons page, find Christmas Marathons in your installed addons, and select uninstall or remove.

## Sources

- Episode lists: Wikipedia's "List of United States Christmas television episodes", matched to Cinemeta IDs.
- Classics: TCM's 2025 Classic Christmas Marathon page and ListChallenges' "30 classic christmas movies according to tcm".
- Horror: Rotten Tomatoes' Christmas horror ranking.
"""
    (OUTPUT / "README.md").write_text(readme, encoding="utf-8", newline="\n")

    print("Catalog counts:")
    for catalog in CATALOGS:
        print(f"  {catalog['id']}: {counts[catalog['id']]}")
    print(f"Total videos: {sum(len(show.get('episodes', [])) for show in shows.values()) + len(mix_videos)}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
