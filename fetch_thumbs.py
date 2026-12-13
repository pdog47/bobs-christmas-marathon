"""Pick a working thumbnail for every holiday episode. Order: metahub episode still,
TVmaze episode still, TVmaze show image, metahub show background. Run locally when episodes change."""
import json, time, urllib.request, urllib.error, concurrent.futures as cf
EP = json.load(open("holidays-src/episodes.json", encoding="utf-8"))
OUT = "holidays-src/thumbs.json"
try: cache = json.load(open(OUT, encoding="utf-8"))
except FileNotFoundError: cache = {}
UA = {"User-Agent": "holiday-addon"}
def ok(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA, method="GET"), timeout=20)
        return r.status == 200 and r.headers.get("Content-Type", "").startswith("image")
    except Exception: return False
def tvmaze(path):
    for _ in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("https://api.tvmaze.com" + path, headers=UA), timeout=20))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(5); continue
            return None
        except Exception: return None
eps = {e["id"] for h in EP["episodes"].values() for L in h.values() for e in L}
todo = sorted(e for e in eps if e not in cache)
meta_ok = {}
with cf.ThreadPoolExecutor(16) as ex:
    for i, good in zip(todo, ex.map(lambda i: ok("https://episodes.metahub.space/%s/%s/%s/w780.jpg" % tuple(i.split(":"))), todo)):
        if good: cache[i] = "https://episodes.metahub.space/%s/%s/%s/w780.jpg" % tuple(i.split(":"))
missing = [i for i in todo if i not in cache]
shows = {}
stats = {"metahub": len(todo) - len(missing), "tvmaze_ep": 0, "tvmaze_show": 0, "background": 0}
for i in missing:
    tt, s, e = i.split(":")
    if tt not in shows:
        shows[tt] = tvmaze(f"/lookup/shows?imdb={tt}"); time.sleep(0.5)
    sh = shows[tt]; url = None
    if sh and int(s) > 0:
        ep = tvmaze(f"/shows/{sh['id']}/episodebynumber?season={s}&number={e}"); time.sleep(0.5)
        if ep and ep.get("image"): url = ep["image"].get("original") or ep["image"].get("medium"); stats["tvmaze_ep"] += 1
    if not url and sh and sh.get("image"): url = sh["image"].get("original"); stats["tvmaze_show"] += 1
    if not url: url = f"https://images.metahub.space/background/medium/{tt}/img"; stats["background"] += 1
    cache[i] = url
json.dump(cache, open(OUT, "w", encoding="utf-8"), indent=1, sort_keys=True)
print(len(cache), "thumbs;", stats)
