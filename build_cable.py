#!/usr/bin/env python3
"""Build the Holiday Cable static Stremio addon: fake 24/7 channels with an On Now row.

Reads the same data as build_holidays.py (holidays-src/) and the current holiday from
holidays/status.json. Every broadcast day (6 AM to 6 AM Central) gets a fixed, seeded
schedule per channel, so a rebuild at any time gives the same grid. The On Now row only
changes when a slot changes; CI rebuilds every 15 minutes.

Idea credit: papaserf/now-showing (MIT), whose retro TV Guide inspired the channel layout.
"""

import argparse
import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("America/Chicago")
except Exception:  # no tz database (bare Windows Python): CST, off by an hour in summer
    TZ = timezone(timedelta(hours=-6))

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "holidays-src"
OUTPUT = ROOT / "cable"
BASE = "https://images.metahub.space"
DAY_START_HOUR = 6
LOOKAHEAD_MIN = 5  # CI runs late; flip to the next slot a few minutes early
LINEUP_HOURS = 24  # how far ahead a channel's episode list goes
TZ_LABEL = "CT"

# show: (channel, slot minutes). Slot is the grid block the episode fills, like real TV.
SHOW_SLOTS = {}
def _add(channel, minutes, names):
    for name in names:
        SHOW_SLOTS[name] = (channel, minutes)

_add("toon", 15, ["Aqua Teen Hunger Force", "Metalocalypse", "Mike Tyson Mysteries", "Moral Orel",
                  "Robot Chicken", "Sealab 2021", "Smiling Friends", "Squidbillies", "Superjail!",
                  "Stroker & Hoop"])
_add("toon", 30, ["American Dad!", "Be Cool, Scooby-Doo!", "Beavis and Butt-Head", "Big Mouth",
                  "Bless the Harts", "BoJack Horseman", "Bob's Burgers", "Clone High", "Daria",
                  "Dr. Katz, Professional Therapist", "Duncanville", "F Is for Family", "Family Guy",
                  "Futurama", "Harley Quinn", "Home Movies", "HouseBroken", "Inside Job",
                  "King of the Hill", "Paradise PD", "Rick and Morty", "Solar Opposites", "South Park",
                  "The Boondocks", "The Cleveland Show", "The Great North", "The Scooby-Doo Show",
                  "The Simpsons", "Tuca & Bertie", "Universal Basic Guys", "Velma",
                  "What's New, Scooby-Doo?"])
_add("laff", 30, ["30 Rock", "3rd Rock from the Sun", "ALF", "Brooklyn Nine-Nine", "Cheers", "Community",
                  "Family Ties", "Frasier", "Friends", "Great News", "Just Shoot Me!", "M*A*S*H",
                  "Mad About You", "My Name Is Earl", "NewsRadio", "Night Court", "Parks and Recreation",
                  "Perfect Harmony", "Scrubs", "Seinfeld", "St. Denis Medical", "Superstore",
                  "The Cosby Show", "The Fresh Prince of Bel-Air", "The Golden Girls",
                  "The Michael J. Fox Show", "The Office", "Unbreakable Kimmy Schmidt", "Undateable",
                  "Up All Night", "Veronica's Closet", "Whitney", "Will & Grace", "Wings"])
_add("cops", 60, ["9-1-1", "Ally McBeal", "Blue Bloods", "Bones", "Boston Legal", "Bull",
                  "CSI: Crime Scene Investigation", "CSI: Miami", "CSI: NY", "Cagney & Lacey",
                  "Chicago Fire", "Chicago Hope", "Chicago Med", "Cold Case", "Criminal Minds", "Dexter",
                  "ER", "FBI: Most Wanted", "Grey's Anatomy", "Hawaii Five-0", "Hill Street Blues",
                  "Homicide: Life on the Street", "House", "JAG", "Jake and the Fatman", "Knight Rider",
                  "Kojak", "Law & Order", "Law & Order: Criminal Intent", "Law & Order: Organized Crime",
                  "Law & Order: Special Victims Unit", "Lie to Me", "Magnum P.I. (2018)", "Major Crimes",
                  "NCIS", "NCIS: New Orleans", "NYPD Blue", "Starsky & Hutch", "The A-Team", "The Closer",
                  "The Equalizer", "The Good Wife", "The Rookie", "Walker, Texas Ranger",
                  "Without a Trace"])
_add("myst", 60, ["A Nero Wolfe Mystery", "Castle", "Death in Paradise", "Diagnosis Murder", "Doc Martin",
                  "Father Brown", "Father Dowling Mysteries", "Grantchester", "Hart to Hart", "Magnum, P.I.",
                  "Matlock", "Miss Fisher's Murder Mysteries", "Monk", "Moonlighting", "Murder, She Wrote",
                  "Murdoch Mysteries", "Nancy Drew", "Perry Mason", "Poker Face", "Psych",
                  "Remington Steele", "Simon & Simon", "Spenser: For Hire", "The Mentalist",
                  "Veronica Mars"])
_add("myst", 120, ["A Touch of Frost", "Agatha Christie's Poirot", "Columbo", "Endeavour", "Foyle's War",
                   "Inspector Lewis", "Jonathan Creek", "McMillan & Wife", "Midsomer Murders", "Sherlock"])
_add("zone", 30, ["Amazing Stories", "Are You Afraid of the Dark?", "Tales from the Crypt",
                  "Tales from the Darkside", "The Twilight Zone"])
_add("zone", 60, ["American Horror Story", "Angel", "Buffy the Vampire Slayer", "Charmed", "Forever",
                  "Ghost Whisperer", "Grimm", "Medium", "Night Gallery", "Quantum Leap", "Stranger Things",
                  "Supernatural", "The Outer Limits", "The X-Files", "Touched by an Angel", "Warehouse 13"])

# New Year's shows
_add("toon", 30, ["Dilbert", "Regular Show", "The PJs", "The Spectacular Spider-Man", "Young Justice"])
_add("laff", 30, ["'Til Death", "Absolutely Fabulous", "Alice", "All in the Family", "Atlanta",
                  "Barney Miller", "Baskets", "Boy Meets World", "Chico and the Man", "Designing Women",
                  "Eve", "Everybody Hates Chris", "Full House", "Fuller House", "Girl Meets World",
                  "Good Times", "How I Met Your Mother", "Joe Pera Talks with You", "Kate & Allie",
                  "Laverne & Shirley", "Liv and Maddie", "Louie", "Modern Family", "Mr. Bean",
                  "Mr. Belvedere", "Murphy Brown", "One Day at a Time", "One on One", "Peep Show", "Rhoda",
                  "Speechless", "Spin City", "Starstruck", "That '70s Show", "That Girl",
                  "The Four Seasons", "The Goldbergs", "The League", "The Lucy Show", "The Middle",
                  "The Odd Couple", "The Steve Harvey Show", "The Wonder Years", "Two Guys and a Girl"])
_add("laff", 60, ["Ted Lasso"])
_add("cops", 60, ["90210", "Boardwalk Empire", "Euphoria", "Gossip Girl", "Lilyhammer", "Mad Men",
                  "My So-Called Life", "Oz", "Quantico", "The Morning Show", "The O.C.", "Thirtysomething"])
_add("myst", 60, ["Ellery Queen", "Ms Fisher's Modern Murder Mysteries", "Pushing Daisies",
                  "The Man from U.N.C.L.E."])
_add("myst", 120, ["The Young Montalbano"])
_add("zone", 60, ["Fear Itself", "Roswell", "Star Trek: Voyager", "The Last of Us"])
_add("zone", 90, ["Into the Dark"])

# number, call sign, id, label, kind
CHANNELS = [
    (1, "BOBS", "bobs", "Bob's Burgers, all day", "episodes"),
    (2, "TOON", "toon", "Cartoons", "episodes"),
    (3, "LAFF", "laff", "Sitcoms", "episodes"),
    (4, "COPS", "cops", "Cops, docs and lawyers", "episodes"),
    (5, "MYST", "myst", "Mysteries", "episodes"),
    (6, "ZONE", "zone", "Spooky and sci-fi", "episodes"),
    (7, "SLAY", "slay", "Holiday horror movies", "movies"),
    (8, "FLIX", "flix", "Holiday movies", "movies"),
]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


WRITTEN = set()


def write_json(path, value):
    WRITTEN.add(Path(path).resolve())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def image_url(kind, imdb):
    return f"{BASE}/{kind}/medium/{imdb}/img"


def clock(dt):
    return dt.astimezone(TZ).strftime("%I:%M %p").lstrip("0")


def round_up(minutes, step=30):
    return max(step, -(-minutes // step) * step)


def load_pools(holiday_key, next_key):
    episodes_source = read_json(SOURCE / "episodes.json")
    shows_imdb = episodes_source["shows_imdb"]
    movies = read_json(SOURCE / "movies.json")
    try:
        thumbs = read_json(SOURCE / "thumbs.json")
    except FileNotFoundError:
        thumbs = {}
    try:
        runtimes = read_json(SOURCE / "runtimes.json")
    except FileNotFoundError:
        runtimes = {}

    def episode_items(key):
        out = {}
        for show, eps in episodes_source["episodes"].get(key, {}).items():
            channel, slot = SHOW_SLOTS.get(show, ("cops", 60))
            if show not in SHOW_SLOTS:
                print(f"warning: {show} has no channel, putting it on COPS")
            show_tt = shows_imdb[show]
            for ep in eps:
                _, season, number = ep["id"].split(":")
                real = runtimes.get(ep["id"])
                item = {
                    "kind": "episode", "id": ep["id"], "show": show, "show_tt": show_tt,
                    "title": ep["title"], "label": f"{show} · {ep['title']}",
                    "minutes": round_up(real, 15 if real and real <= 15 else 30) if real else slot,
                    "thumbnail": thumbs.get(ep["id"]) or f"https://episodes.metahub.space/{show_tt}/{season}/{number}/w780.jpg",
                    "released": ep.get("released"),
                }
                # Bob's gets its own channel, so keep it off TOON
                out.setdefault("bobs" if show == "Bob's Burgers" else channel, []).append(item)
        return out

    def movie_items(key):
        slay, flix = [], []
        for m in movies:
            if key not in m.get("holidays", []) or m.get("type") != "movie":
                continue
            real = runtimes.get(m["id"])
            item = {"kind": "movie", "id": m["id"], "title": m["name"], "year": m["year"],
                    "label": f"{m['name']} ({m['year']})", "minutes": round_up(real) if real else 120}
            if m["group"] == "horror":
                slay.append(item)
            elif m["group"] in ("movie", "classic", "truecrime"):
                flix.append(item)
        return {"slay": slay, "flix": flix}

    pools, sources = {}, {}
    # each channel follows the current holiday; an empty channel borrows from the next one,
    # then from Christmas or Halloween (the two big lists) so the dial never goes dead
    for key in [holiday_key, next_key, "christmas", "halloween"]:
        if not key:
            continue
        found = episode_items(key)
        found.update(movie_items(key))
        for channel, items in found.items():
            if items and channel not in pools:
                pools[channel] = items
                sources[channel] = key
    return pools, sources


def day_schedule(channel_id, pool, day):
    """Fill one broadcast day for a channel. Same inputs, same grid."""
    rng = random.Random(f"{day.isoformat()}|{channel_id}")
    start = datetime(day.year, day.month, day.day, DAY_START_HOUR, tzinfo=TZ)
    end = start + timedelta(days=1)
    slots, deck, last_show, t = [], [], None, start
    while t < end:
        if not deck:
            deck = pool[:]
            rng.shuffle(deck)
        pick = deck.pop()
        left = (end - t).total_seconds() / 60
        if pick["minutes"] > left:
            # near sign-off, play something that fits; failing that, it gets cut at 6 AM
            fits = [i for i, x in enumerate(deck) if x["minutes"] <= left]
            if fits:
                deck[fits[0]], pick = pick, deck[fits[0]]
        # avoid the same show twice in a row when the channel has more than one show
        if pick.get("show") and pick.get("show") == last_show and any(x.get("show") != last_show for x in deck):
            swap = next(i for i, x in enumerate(deck) if x.get("show") != last_show)
            deck[swap], pick = pick, deck[swap]
        slot_end = min(end, t + timedelta(minutes=pick["minutes"]))
        slots.append({"start": t, "end": slot_end, "item": pick})
        last_show, t = pick.get("show"), slot_end
    return slots


def broadcast_day(moment):
    local = moment.astimezone(TZ)
    return (local - timedelta(hours=DAY_START_HOUR)).date()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--at", help="build as of this local Central time, e.g. 2026-12-24T21:10")
    args = parser.parse_args()
    if args.at:
        now = datetime.fromisoformat(args.at).replace(tzinfo=TZ)
    else:
        now = datetime.now(timezone.utc) + timedelta(minutes=LOOKAHEAD_MIN)

    status = read_json(ROOT / "holidays" / "status.json")
    holiday_key = status["now"]["key"]
    pools, sources = load_pools(holiday_key, status.get("next", {}).get("key"))

    today = broadcast_day(now)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    old_files = {p.resolve() for p in OUTPUT.rglob("*") if p.is_file()}

    tiles, guide = [], {"generated": now.astimezone(TZ).isoformat(timespec="minutes"),
                        "holiday": status["now"]["name"], "timezone": "America/Chicago", "channels": []}
    for number, call, cid, blurb, kind in CHANNELS:
        pool = pools.get(cid)
        if not pool:
            continue
        slots = day_schedule(cid, pool, today - timedelta(days=1)) + day_schedule(cid, pool, today) \
            + day_schedule(cid, pool, today + timedelta(days=1))
        idx = next(i for i, s in enumerate(slots) if s["start"] <= now < s["end"])
        current, upcoming = slots[idx], slots[idx + 1:idx + 4]
        lineup = [s for s in slots[idx:] if s["start"] < now + timedelta(hours=LINEUP_HOURS)]
        tag = f"{number:02d} {call}"
        holiday_name = status["now"]["name"] if sources[cid] == holiday_key else sources[cid].title()
        item = current["item"]
        desc_lines = [f"ON NOW, till {clock(current['end'])} {TZ_LABEL}: {item['label']}"]
        desc_lines += [f"{clock(s['start'])}: {s['item']['label']}" for s in upcoming]
        desc_lines.append(f"{tag} · {blurb} · {holiday_name}")
        description = "\n".join(desc_lines)

        if kind == "movies":
            # a movie channel tile IS the movie that's on, so clicking it plays it
            tiles.append({"id": item["id"], "type": "movie", "name": f"{tag} · {item['title']}",
                          "poster": image_url("poster", item["id"]), "posterShape": "poster",
                          "background": image_url("background", item["id"]),
                          "releaseInfo": str(item["year"]), "description": description})
        else:
            meta_id = f"hol-cable-{cid}"
            videos = []
            for n, s in enumerate(lineup, 1):
                ep = s["item"]
                prefix = "ON NOW" if n == 1 else clock(s["start"])
                video = {"id": ep["id"], "title": f"{prefix} · {ep['label']}", "season": 1, "episode": n,
                         "thumbnail": ep["thumbnail"]}
                if ep.get("released"):
                    video["released"] = ep["released"] + "T00:00:00.000Z"
                videos.append(video)
            meta = {"id": meta_id, "type": "series", "name": f"{tag} · {blurb}",
                    "poster": image_url("poster", item["show_tt"]),
                    "background": image_url("background", item["show_tt"]),
                    "description": description, "genres": [status["now"]["name"], "Holiday Cable"],
                    "videos": videos}
            write_json(OUTPUT / "meta" / "series" / f"{meta_id}.json", {"meta": meta})
            tiles.append({"id": meta_id, "type": "series", "name": f"{tag} · {item['show']}",
                          "poster": meta["poster"], "posterShape": "poster", "background": meta["background"],
                          "description": description})

        guide["channels"].append({
            "number": number, "call": call, "name": blurb, "holiday": holiday_name,
            "slots": [{"start": s["start"].isoformat(timespec="minutes"), "end": s["end"].isoformat(timespec="minutes"),
                       "id": s["item"]["id"], "title": s["item"]["label"]}
                      for s in slots if broadcast_day(s["start"]) == today],
        })

    manifest = {
        "id": "community.preston.holiday-cable",
        "version": "1.0.0",
        "name": "Holiday Cable",
        "description": "Fake 24/7 holiday cable channels. The On Now row shows what's playing on each channel right now.",
        "resources": ["catalog", {"name": "meta", "types": ["series"], "idPrefixes": ["hol-cable-"]}],
        "types": ["series", "movie"],
        "idPrefixes": ["hol-cable-"],
        "behaviorHints": {"configurable": False},
        "catalogs": [{"type": "series", "id": "hol-cable-now", "name": "Holiday Cable: On Now"}],
    }
    write_json(OUTPUT / "manifest.json", manifest)
    write_json(OUTPUT / "catalog" / "series" / "hol-cable-now.json", {"metas": tiles})
    write_json(OUTPUT / "guide.json", guide)
    WRITTEN.add((OUTPUT / "README.md").resolve())
    (OUTPUT / "README.md").write_text(
        "# Holiday Cable\n\nFake 24/7 holiday cable channels for Stremio, built from the Holiday Marathons data. "
        "Install: https://pdog47.github.io/bobs-christmas-marathon/cable/manifest.json\n\n"
        "One row, Holiday Cable: On Now. Each tile is a channel and shows what's on now and what's next "
        "(Central time). Movie channels open the movie that's on. Show channels list the rest of the day in order. "
        "`guide.json` has today's full grid. Rebuild with `python3 build_cable.py` "
        "(`--at 2026-12-24T21:10` to preview a time). CI rebuilds every 15 minutes.\n\n"
        "Channel guide idea from [papaserf/now-showing](https://github.com/papaserf/now-showing) (MIT).\n",
        encoding="utf-8", newline="\n")
    for stale in old_files - WRITTEN:
        try:
            stale.unlink()
        except OSError:
            print(f"warning: could not remove stale {stale}")
    print(f"{now.astimezone(TZ):%Y-%m-%d %H:%M} {TZ_LABEL}, holiday {holiday_key}")
    for t in tiles:
        print(" ", t["name"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
