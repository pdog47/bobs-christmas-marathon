"""Cache Cinemeta details (description, rating, genres) for holiday movies. Run locally when movies.json changes."""
import json, urllib.request, concurrent.futures as cf
movies = json.load(open("holidays-src/movies.json", encoding="utf-8"))
out_path = "holidays-src/movie-meta.json"
try: cache = json.load(open(out_path, encoding="utf-8"))
except FileNotFoundError: cache = {}
todo = sorted({(m["id"], m["type"]) for m in movies if m["id"] not in cache})
KEEP = ["description", "imdbRating", "genres", "runtime", "background", "logo", "director", "cast", "releaseInfo"]
def get(item):
    i, t = item
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://v3-cinemeta.strem.io/meta/{t}/{i}.json", headers={"User-Agent": "holiday-addon"}), timeout=30)
        m = json.load(r).get("meta") or {}
        return i, {k: m[k] for k in KEEP if m.get(k)}
    except Exception:
        return i, None
with cf.ThreadPoolExecutor(12) as ex:
    for i, d in ex.map(get, todo):
        if d is not None: cache[i] = d
json.dump(cache, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False, sort_keys=True)
print(len(cache), "cached;", sum(1 for v in cache.values() if v.get("description")), "with description")
