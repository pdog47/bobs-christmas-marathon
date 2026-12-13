"""build the static stremio addon json. edit EPISODES, run `python build.py`, commit, push."""
import json, os, urllib.request

SERIES = "tt1561755"  # bob's burgers on imdb / cinemeta
MARATHON_ID = "bobs-christmas-2026"
# (season, episode, title) in marathon order. real ids stay tt1561755:season:episode
EPISODES = [
    (3, 9, "Bob Rest Ye Merry Gentle-Mannequins"),
    (4, 8, "Christmas in the Car"),
    (5, 6, "Father of the Bob"),
    (6, 5, "Nice-Capades"),
    (7, 7, "The Last Gingerbread House on the Left"),
    (8, 6, "The Bleakening Part 1"),
    (8, 7, "The Bleakening Part 2"),
    (9, 10, "Better Off Sled"),
    (10, 10, "Have Yourself a Maily Linda Christmas"),
    (11, 10, "Yachty or Nice"),
    (12, 10, "Gene's Christmas Break"),
    (13, 10, "The Plight Before Christmas"),
    (14, 10, "The Nightmare 2 Days Before Christmas"),
    (15, 9, "Dog Christmas Day After Afternoon"),
    (16, 9, "It's a Stunterful Life"),
    (0, 11, "On the Fort Day of Christmas"),  # hulu short, cinemeta special s0e11
]

def cinemeta():
    with urllib.request.urlopen(f"https://v3-cinemeta.strem.io/meta/series/{SERIES}.json") as r:
        return json.loads(r.read().decode("utf-8"))["meta"]

def write(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)

meta = cinemeta()
by_id = {v["id"]: v for v in meta["videos"]}
poster = f"https://images.metahub.space/poster/medium/{SERIES}/img"
background = f"https://images.metahub.space/background/medium/{SERIES}/img"
logo = f"https://images.metahub.space/logo/medium/{SERIES}/img"

videos = []
for n, (s, e, title) in enumerate(EPISODES, 1):
    vid = f"{SERIES}:{s}:{e}"
    src = by_id.get(vid)
    if not src:
        raise SystemExit(f"{vid} not found in cinemeta, fix EPISODES")
    label = f"S{s}E{e}" if s else "S16 special"
    v = {"id": vid, "title": f"{label} · {title}", "season": 1, "episode": n}
    for k in ("released", "thumbnail", "overview"):
        if src.get(k):
            v[k] = src[k]
    videos.append(v)

desc = f"{len(videos)} Bob's Burgers christmas episodes in watch order (guide: @bobsburgerbabies, dec 2026). streams come from your other addons."
preview = {"id": MARATHON_ID, "type": "series", "name": "Bob's Burgers Christmas Marathon",
           "poster": poster, "background": background, "logo": logo, "description": desc,
           "genres": ["Animation", "Comedy", "Christmas"]}

write("manifest.json", {
    "id": "community.bobsburgers.christmas-marathon", "version": "1.0.0",
    "name": "Bob's Burgers Christmas Marathon",
    "description": "the bob's burgers christmas episodes, in order, as one series.",
    "resources": ["catalog", "meta"], "types": ["series"], "idPrefixes": ["bobs-christmas-"],
    "catalogs": [{"type": "series", "id": "bobs-christmas-marathon", "name": "Bob's Burgers Christmas Marathon"}],
    "logo": poster, "behaviorHints": {"configurable": False},
})
write("catalog/series/bobs-christmas-marathon.json", {"metas": [preview]})
write(f"meta/series/{MARATHON_ID}.json", {"meta": {**preview, "imdbRating": meta.get("imdbRating"), "videos": videos}})
print(f"built {len(videos)} episodes")
