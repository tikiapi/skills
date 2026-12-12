"""The empty local place for a remake, different every time.

    python place.py pick --geo us --work work/ [--style florida] [--log places_log.jsonl]
    python place.py make --work work/ --frame work/first.png --layout "..." --restyle "..." [--model seedream-5.5]

pick chooses a regional style, a local sports team and 6–10 traces from references/geo/<geo>.json, skipping what the
last places in the log used (styles from the last 4, teams from the last 3, items from the last 6), and writes
work/place_pick.json. Edit that file if a trace won't fit the frame (no window, no shelf).
make runs two image edits on the first frame: 1) the person removed, the layout kept shape by shape (--layout), the
materials restyled (--restyle); 2) the picked traces added. It writes work/place_1.png, work/place_2.png and
work/place_compare.jpg, and adds the pick to the log. Each edit is one paid image order (cents); check the price
first with the live model list. Needs TIKIAPI_KEY, and Python with Pillow.
"""
import argparse
import json
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tiki  # noqa: E402

GEO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "geo")
DEFAULT_LOG = os.path.expanduser("~/.tikiapi-remake/places_log.jsonl")


def recent(log, n):
    if not os.path.exists(log):
        return []
    rows = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()]
    return rows[-n:]


def article(text):
    return re.sub(r"\ba ([AEIOU])", r"an \1", text)


def pick(geo, work, style=None, log=DEFAULT_LOG, seed=None, room_type="living_room"):
    prof = json.load(open(os.path.join(GEO_DIR, f"{geo}.json"), encoding="utf-8"))
    rnd = random.Random(seed)
    styles = prof.get("styles") or {}
    used_styles = {r.get("style") for r in recent(log, 4)}
    used_teams = {r.get("team") for r in recent(log, 3)}
    used_items = {i for r in recent(log, 6) for i in r.get("items", [])}
    if styles:
        name = style or rnd.choice([s for s in styles if s not in used_styles] or list(styles))
        st = styles[name]
        fresh = lambda xs: [x for x in xs if x not in used_items] or list(xs)  # noqa: E731
        team = rnd.choice([t for t in st.get("teams", []) if t not in used_teams] or st.get("teams", []) or [None])
        items = []
        if team:
            items += rnd.sample([t.format(team=team) for t in prof.get("team_items", [])], k=min(2, len(prof.get("team_items", []))))
        items += rnd.sample(fresh(st.get("wall", [])), k=min(3, len(st.get("wall", []))))
        items += rnd.sample(fresh(st.get("props", [])), k=min(2, len(st.get("props", []))))
        view = rnd.choice(fresh(st.get("views", []))) if st.get("views") else None
        room = st["room"]
    else:  # a profile without styles: the room type's markers plus the indoor ones, a street view
        name, team = None, None
        mk = prof.get("markers", {})
        pool = mk.get(room_type, []) + mk.get("any_indoor", [])
        items = rnd.sample([m for m in pool if m not in used_items] or pool, k=min(6, len(pool)))
        view = rnd.choice(mk["street"]) if mk.get("street") else None
        room = f"a {room_type.replace('_', ' ')} in {prof['name']}"
    quiet = prof.get("quiet_markers", [])[:2]
    flag_ok = not any(r.get("flag") for r in recent(log, 4))
    items = [article(i) for i in items]
    out = {"geo": geo, "country": prof["name"], "style": name, "room": room, "team": team, "items": items,
           "view": view, "quiet": quiet, "flag": False, "flag_allowed": flag_ok, "money": prof.get("money"),
           "text_language": prof.get("text_language"), "speech": prof.get("speech")}
    os.makedirs(work, exist_ok=True)
    json.dump(out, open(os.path.join(work, "place_pick.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def traces_prompt(p):
    parts = list(p["items"]) + list(p["quiet"])
    view = f" A window shows {p['view']}." if p.get("view") else ""
    return (f"Edit this photo. Keep the camera exactly as it is: the same distance, angle and crop, do not zoom out and do "
            f"not show more of the room; every edge of the frame cuts the same objects at the same place. Keep the layout "
            f"and every piece of furniture exactly as they are, and nothing on the seat or the bed where a person would be. Make it {p['room']}, full of {p['country']} details, "
            f"placed on the walls, shelves, sills and edges where a person lying or sitting there would not cover them: "
            + "; ".join(parts) + "." + view +
            " Real unedited phone photo, natural daylight, natural colours, no people, no written words except brand and "
            "team logos.")


def make(work, frame, layout, restyle, model="seedream-5.5", log=DEFAULT_LOG):
    p = json.load(open(os.path.join(work, "place_pick.json"), encoding="utf-8"))
    # The pictures keep their own record: the video order resumes whatever it finds in orders.jsonl.
    rec = os.path.join(work, "place_orders.jsonl")
    one = os.path.join(work, "place_1.png")
    two = os.path.join(work, "place_2.png")
    if not os.path.exists(one):
        # A strict restyle: the picture must lie on the source's frame outline for outline. A place drawn with the seat
        # upright where the source's leans made the video model follow the picture and re-play the motion (sync 0.28);
        # redrawn outline for outline, the same order kept it (0.84).
        prompt = (f"Edit this photo. Remove every person completely: nobody is in the frame. This is a strict restyle: do not "
                  f"move the camera and do not move, resize, straighten or redraw the shape of anything. Every outline stays "
                  f"where it is in the frame: {layout}. Change only materials, colours and what is seen through windows: "
                  f"{restyle}. Real unedited phone photo, the same light and time of day, natural colours, no text, no people.")
        tiki.generate({"model": model, "resolution": "2K", "aspect_ratio": "9:16", "prompt": prompt,
                       "images": [tiki.upload(frame)]}, one, rec)
    if not os.path.exists(two):
        tiki.generate({"model": model, "resolution": "2K", "aspect_ratio": "9:16", "prompt": traces_prompt(p),
                       "images": [tiki.upload(one)]}, two, rec)
    try:
        from PIL import Image
        ims = [Image.open(x).convert("RGB") for x in (frame, one, two)]
        h = 960
        ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
        sheet = Image.new("RGB", (sum(i.width for i in ims) + 20, h), "white")
        x = 0
        for i in ims:
            sheet.paste(i, (x, 0))
            x += i.width + 10
        sheet.save(os.path.join(work, "place_compare.jpg"), quality=88)
    except ImportError:
        pass
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "work": os.path.abspath(work), "geo": p["geo"],
                            "style": p["style"], "team": p["team"], "items": p["items"], "view": p["view"],
                            "flag": p.get("flag", False)}, ensure_ascii=False) + "\n")
    return two


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["pick", "make"])
    ap.add_argument("--work", required=True)
    ap.add_argument("--geo", default="us")
    ap.add_argument("--style")
    ap.add_argument("--room", default="living_room", help="for profiles without styles: living_room, kitchen, bedroom...")
    ap.add_argument("--log", default=DEFAULT_LOG)
    ap.add_argument("--frame")
    ap.add_argument("--layout")
    ap.add_argument("--restyle")
    ap.add_argument("--model", default="seedream-5.5")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    if a.mode == "pick":
        print(json.dumps(pick(a.geo, a.work, a.style, a.log, a.seed, a.room), ensure_ascii=False, indent=1))
    else:
        if not (a.frame and a.layout and a.restyle):
            sys.exit("make needs --frame, --layout and --restyle")
        print(make(a.work, a.frame, a.layout, a.restyle, a.model, a.log))


if __name__ == "__main__":
    main()
