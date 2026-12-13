#!/usr/bin/env python3
"""Fill holidays-src/runtimes.json with real runtimes (minutes) so Holiday Cable slots fit.

Movies: Cinemeta `runtime`. Episodes: TVmaze episode runtime, looked up by the show's IMDb id.
Safe to rerun; keeps what it already has. Anything missing falls back to the default slot.
"""

import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "holidays-src"
TARGET = SOURCE / "runtimes.json"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "holiday-cable-builder"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(5)
                continue
            raise
        except Exception:
            time.sleep(2)
    return None


def minutes(text):
    if not text:
        return None
    text = str(text)
    h = re.search(r"(\d+)\s*h", text)
    m = re.search(r"(\d+)\s*m", text)
    if h or m:
        return (int(h.group(1)) * 60 if h else 0) + (int(m.group(1)) if m else 0)
    n = re.search(r"\d+", text)
    return int(n.group()) if n else None


def main():
    runtimes = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else {}
    movies = json.loads((SOURCE / "movies.json").read_text(encoding="utf-8"))
    for m in movies:
        if m["type"] != "movie" or m["id"] in runtimes:
            continue
        data = get(f"https://v3-cinemeta.strem.io/meta/movie/{m['id']}.json")
        value = minutes(((data or {}).get("meta") or {}).get("runtime"))
        if value:
            runtimes[m["id"]] = value
        time.sleep(0.1)
    print("movies done", sum(1 for k in runtimes if ":" not in k))

    src = json.loads((SOURCE / "episodes.json").read_text(encoding="utf-8"))
    wanted = {}
    for byshow in src["episodes"].values():
        for show, eps in byshow.items():
            for ep in eps:
                if ep["id"] not in runtimes:
                    wanted.setdefault(src["shows_imdb"][show], []).append(ep)
    for show_tt, eps in wanted.items():
        show = get(f"https://api.tvmaze.com/lookup/shows?imdb={show_tt}")
        if not show:
            continue
        listing = get(f"https://api.tvmaze.com/shows/{show['id']}/episodes?specials=1") or []
        by_number = {(e.get("season"), e.get("number")): e for e in listing}
        by_title = {(e.get("name") or "").casefold(): e for e in listing}
        default = show.get("averageRuntime") or show.get("runtime")
        for ep in eps:
            hit = by_title.get(ep["title"].casefold()) or by_number.get((int(ep["s"]), int(ep["e"])))
            value = (hit or {}).get("runtime") or default
            if value:
                runtimes[ep["id"]] = int(value)
        time.sleep(0.6)  # TVmaze allows ~20 calls per 10 s
    print("episodes done", sum(1 for k in runtimes if ":" in k))
    TARGET.write_text(json.dumps(dict(sorted(runtimes.items())), indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
