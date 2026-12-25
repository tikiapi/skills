# /// script
# requires-python = ">=3.9"
# dependencies = ["numpy", "pillow"]
# ///
"""kit.py: the free, local half of a game kit. It never calls an API and never spends anything. Needs numpy and Pillow
(scan and budget need neither); `uv run kit.py ...` brings both without installing them.

  python kit.py scan PROJECT                      engine, resolution, art already there, what is missing or a placeholder
  python kit.py budget KIT.json                   the list with its total and what is spent
         budget KIT.json --yes 0.34               records the person's yes: this sum, for the orders now in the list
         budget KIT.json --next ORDER             whether one more order fits that yes
  python kit.py cut IN OUT.png [--size 128x128]   a picture on a flat key colour -> a real transparent PNG
  python kit.py pieces SHEET OUTDIR --names a,b   several objects on one key colour -> one transparent PNG each
  python kit.py guide OUT.png                     a run in 8 moments, drawn as mannequins: the second picture of a run order
         guide OUT.png --only 5                   one moment alone, to correct one frame with
  python kit.py frames SHEET OUTDIR --name hero_run --size 192x192   the 8 figures that come back -> 8 files that run in
                                                  place: one scale, one ground line, the head on one vertical
         frames ... --replace 5=FILE              frame 5 taken from a picture of its own, brought to the same scale
  python kit.py shade SHEET OUT.png --at X,Y --tone X,Y   the far arms and legs all in the one darker tone some already have
  python kit.py tile IN OUT.png [--size 512x512]  edges blended so the texture repeats, with a 3x3 picture to look at
  python kit.py loop SONG OUT.ogg [--seconds 60]  finds where the song repeats itself and cuts a loop there (needs ffmpeg)
  python kit.py check KIT.json | FILES...         real transparency, right format, right size, nothing cut off
  python kit.py board OUT.png FILES... [--style SHEET]   every file on light and dark, next to the style sheet

cut and pieces: --key auto (default: read from the border) or RRGGBB; --pad 4 (percent of the box); --anchor bottom puts
feet on the file's last row; --pixels 32 --colors 16 snaps to a real pixel grid. cut: --scale 0.05 reuses the scale an
earlier cut printed, for poses of one character. pieces: --same-scale keeps the objects' relative sizes. tile: --blend 4
for drawn art with outlines, or shells and stones near the edge turn into ghosts.
Exit code 1: something to fix, said in words.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def stop(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def need_images():
    """numpy and Pillow, asked for only by the commands that touch pictures."""
    global np, Image, ImageDraw
    try:
        import numpy as np
        from PIL import Image, ImageDraw
    except ImportError:
        stop("This command needs numpy and Pillow. Ask before installing: `uv run kit.py ...` fetches them for one run, `pip install numpy pillow` installs them.")
    Image.MAX_IMAGE_PIXELS = 200_000_000


# ── scan ────────────────────────────────────────────────────────────────────────────────────────────────────────────

PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga", ".svg", ".psd", ".aseprite", ".ase"}
SOUNDS = {".wav", ".ogg", ".mp3", ".flac", ".aif", ".aiff", ".m4a", ".opus"}
MOVIES = {".mp4", ".webm", ".ogv", ".mov"}
MEDIA = PICTURES | SOUNDS | MOVIES
CODE = {".gd", ".cs", ".tscn", ".tres", ".godot", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".html", ".css", ".vue", ".svelte", ".lua", ".py", ".rpy", ".json", ".cpp", ".h", ".ini", ".rs"}
SKIP = {"node_modules", ".git", "library", "temp", "obj", "logs", ".godot", ".import", "build", "builds", "dist", ".next", "binaries", "intermediate", "saved", "deriveddatacache", "__pycache__", ".venv", "venv", "target", "game-kit", "coverage"}
MEDIA_FOLDER = re.compile(r"^(art|arts|assets?|sprites?|textures?|images?|img|icons?|ui|tiles?|tilesets?|backgrounds?|bg|audio|sounds?|sfx|music|voices?|vo|characters?|items?|props?|enemies|fx|vfx)$", re.I)
PLACEHOLDER_NAME = re.compile(r"(^|[_\-. ])(placeholder|temp|tmp|dummy|todo|missing|stub|programmer[_-]?art)([_\-. ]|\d|$)", re.I)
QUOTED_MEDIA = re.compile(r"""["'(]((?:res://|/|\./|\.\./)?[^"'()\s<>|*?{}$]+\.(?:png|jpe?g|webp|gif|svg|wav|ogg|mp3|flac|m4a|mp4|webm|ogv))["')]""", re.I)
DRAWN = re.compile(r"ColorRect|PlaceholderTexture2D|draw_(?:rect|circle|polygon)\(|CreatePrimitive\(|\.fillRect\(|\badd\.(?:rectangle|circle|graphics)\(|new PIXI\.Graphics|new Graphics\(|BoxGeometry\(|love\.graphics\.rectangle|pygame\.draw\.")
WEB_ENGINES = ["phaser", "pixi.js", "three", "kaplay", "kaboom", "excalibur", "@babylonjs/core", "babylonjs", "melonjs", "littlejsengine", "playcanvas"]


def text_of(path, limit=600_000):
    try:
        if os.path.getsize(path) > limit:
            return ""
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def walk(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not (d.startswith(".") and d != ".well-known"))
        yield folder, dirs, sorted(files)


def engine_of(root):
    """(engine, details): by the files each engine always leaves."""
    has = lambda *p: os.path.exists(os.path.join(root, *p))
    if has("project.godot"):
        conf = text_of(os.path.join(root, "project.godot"))
        size = [re.search(rf"window/size/viewport_{side}=(\d+)", conf) for side in ("width", "height")]
        nearest = re.search(r"default_texture_filter=0", conf)
        features = re.search(r"config/features=PackedStringArray\(([^)]*)\)", conf)
        return "Godot", {
            "version": features.group(1).replace('"', "") if features else None,
            "resolution": "x".join(m.group(1) if m else d for m, d in zip(size, ("1152", "648"))) + ("" if all(size) else " (Godot's default)"),
            "look": "pixel art (nearest filter)" if nearest else None,
        }
    if has("Assets") and has("ProjectSettings"):
        version = re.search(r"m_EditorVersion: (\S+)", text_of(os.path.join(root, "ProjectSettings", "ProjectVersion.txt")))
        conf = text_of(os.path.join(root, "ProjectSettings", "ProjectSettings.asset"))
        size = [re.search(rf"defaultScreen{side}: (\d+)", conf) for side in ("Width", "Height")]
        return "Unity", {"version": version.group(1) if version else None, "resolution": "x".join(m.group(1) for m in size) if all(size) else None}
    uproject = next((f for f in sorted(os.listdir(root)) if f.endswith(".uproject")), None)
    if uproject:
        version = re.search(r'"EngineAssociation":\s*"([^"]*)"', text_of(os.path.join(root, uproject)))
        return "Unreal", {"version": version.group(1) if version else None}
    if has("package.json"):
        try:
            package = json.loads(text_of(os.path.join(root, "package.json")) or "{}")
        except ValueError:
            package = {}
        deps = {**(package.get("dependencies") or {}), **(package.get("devDependencies") or {})}
        found = [f"{e} {deps[e]}" for e in WEB_ENGINES if e in deps]
        return "Browser", {"library": ", ".join(found) or None}
    for mark, name in (("main.lua", "LÖVE"), ("game.project", "Defold"), ("Cargo.toml", "Rust (Bevy?)"), ("game/script.rpy", "Ren'Py")):
        if has(*mark.split("/")):
            return name, {}
    if any(f.endswith(".yyp") for f in os.listdir(root)):
        return "GameMaker", {}
    if has("index.html"):
        return "Browser", {"library": None}
    return "unknown", {}


def cmd_scan(a):
    root = os.path.abspath(a.project)
    if not os.path.isdir(root):
        stop(f"No such folder: {root}")
    engine, details = engine_of(root)
    rel = lambda p: os.path.relpath(p, root).replace(os.sep, "/")
    media, empty, code = [], [], []
    for folder, dirs, files in walk(root):
        real = [f for f in files if f not in (".gitkeep", ".keep", ".gdignore", ".DS_Store") and not f.endswith((".meta", ".import", ".uid"))]
        if not real and not dirs and MEDIA_FOLDER.match(os.path.basename(folder)):
            empty.append(rel(folder) + "/")
        for f in real:
            ext = os.path.splitext(f)[1].lower()
            path = os.path.join(folder, f)
            if ext in MEDIA:
                media.append(path)
            elif ext in CODE and f not in ("package-lock.json",):
                code.append(path)

    known = {rel(p).lower() for p in media}
    missing, drawn, web_size = {}, [], None
    for path in code:
        text = text_of(path)
        for m in QUOTED_MEDIA.finditer(text):
            ref = m.group(1)
            if re.match(r"(https?:)?//", ref):
                continue
            tail = re.sub(r"^(res://|\.{0,2}/)+", "", ref).lower()
            # A loader may add its own base folder (Phaser's setPath, a CDN root): a file that ends the same is that file.
            if tail in known or any(k.endswith("/" + tail) for k in known):
                continue
            # "items/%s.png" is a name filled in at run time: missing only if nothing fits it.
            if "%" in tail:
                shape = re.compile("(.*/)?" + re.sub(r"%[\d.]*[a-z]", "[^/]+", re.escape(tail).replace("\\%", "%")) + "$")
                if any(shape.match(k) for k in known):
                    continue
            line = text.count("\n", 0, m.start()) + 1
            missing.setdefault(ref, []).append(f"{rel(path)}:{line}")
        for m in DRAWN.finditer(text):
            drawn.append(f"{rel(path)}:{text.count(chr(10), 0, m.start()) + 1} {m.group(0).rstrip('(')}")
        if engine == "Browser" and not web_size:
            w, h = re.search(r"\bwidth\s*[:=]\s*[\"']?(\d{3,4})\b", text), re.search(r"\bheight\s*[:=]\s*[\"']?(\d{3,4})\b", text)
            if w and h:
                web_size = f"{w.group(1)}x{h.group(1)} ({rel(path)})"
    if web_size:
        details["resolution"] = web_size

    try:
        import numpy as np_
        from PIL import Image as Image_
    except ImportError:
        np_ = Image_ = None
    # A file this kit already replaced may keep its old name ("crab_placeholder.png"), so its links keep working.
    try:
        with open(os.path.join(root, "game-kit", "kit.json"), encoding="utf-8") as f:
            replaced = {str(x.get("file")).lower() for x in json.load(f).get("files") or [] if x.get("status") not in (None, "planned")}
    except (OSError, ValueError, AttributeError):
        replaced = set()
    placeholders, art = [], []
    for path in media:
        ext, note, size = os.path.splitext(path)[1].lower(), None, None
        if os.path.getsize(path) == 0:
            note = "empty file"
        elif rel(path).lower() not in replaced and PLACEHOLDER_NAME.search(os.path.splitext(os.path.basename(path))[0]):
            note = "named a placeholder"
        if Image_ and ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp") and note != "empty file":
            try:
                with Image_.open(path) as im:
                    size = f"{im.width}x{im.height}"
                    small = im.convert("RGBA")
                    small.thumbnail((128, 128), Image_.NEAREST)
                    if len(np_.unique(np_.asarray(small).reshape(-1, 4), axis=0)) <= 3 and not note:
                        note = "one to three flat colours"
            except Exception:
                note = "can't be opened"
        (placeholders if note else art).append((rel(path), size, note))

    report = {
        "engine": engine, **{k: v for k, v in details.items() if v},
        "missing": [{"file": k, "asked_for_in": v[:3]} for k, v in sorted(missing.items())],
        "placeholders": [{"file": f, "size": s, "why": n} for f, s, n in placeholders],
        "empty_folders": empty, "drawn_in_code": drawn,
        "art": [{"file": f, "size": s} for f, s, _ in art],
    }
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return
    print(f"Engine: {engine}" + "".join(f" · {k}: {v}" for k, v in details.items() if v))
    for title, rows in (
        (f"Asked for by the code, not on disk ({len(missing)})", [f"{r['file']}  <- {', '.join(r['asked_for_in'])}" for r in report["missing"]]),
        (f"Placeholders ({len(placeholders)})", [f"{f}  {s or ''}  {n}" for f, s, n in placeholders]),
        (f"Empty art and sound folders ({len(empty)})", empty),
        (f"Shapes drawn in code ({len(drawn)})", drawn),
        (f"Pictures and sounds already there ({len(art)})", [f"{f}  {s or ''}" for f, s, _ in art]),
    ):
        if rows:
            print(f"\n{title}")
            for row in rows[: a.limit]:
                print(f"  {row}")
            if len(rows) > a.limit:
                print(f"  … and {len(rows) - a.limit} more (--limit {len(rows)}, or --json)")
    if engine == "Unreal":
        print("\nUnreal keeps its art inside .uasset files, which this scan can't read: ask the person what is a placeholder.")
    if engine == "Unity":
        print("\nUnity scenes point at art by GUID, not by name: a file replaced under its own name keeps its links; missing ones show in the editor.")


# ── budget ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def money(value, what):
    try:
        n = Decimal(str(value))
    except InvalidOperation:
        stop(f"{what}: {value!r} isn't a price. Write it as text, as estimate_cost gives it: \"0.018\".")
    if not n.is_finite() or n < 0:
        stop(f"{what}: {value!r} isn't a price.")
    return n


def usd(n):
    text = f"{n:.4f}".rstrip("0")
    whole, _, cents = text.partition(".")
    return f"${whole}.{cents.ljust(2, '0')}"


def load_kit(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        stop(f"Can't read {path}.")
    except ValueError as e:
        stop(f"{path} isn't valid JSON: {e}")


def cmd_budget(a):
    kit = load_kit(a.kit)
    orders = kit.get("orders") or []
    if not orders:
        stop('No "orders" in the kit file yet: write the list first.')
    if len({o.get("id") for o in orders}) != len(orders):
        stop("Two orders share an id, or one has none: every line needs its own.")
    once = most = spent = Decimal(0)
    lines = []
    for o in orders:
        price, tries, made = money(o.get("price"), o["id"]), int(o.get("tries", 1)), o.get("made") or []
        # Placed and not finished yet: its price is held, so it counts in full.
        paid = sum((price if m.get("charged") is None else money(m["charged"], o["id"]) for m in made), Decimal(0))
        # A failed or refused order was free, so it isn't a used try.
        used = sum(1 for m in made if m.get("charged") is None or money(m["charged"], o["id"]) > 0)
        once, most, spent = once + price, most + price * max(tries, used), spent + paid
        lines.append((o, price, tries, used, paid))
    approved = money(kit["approved_usd"], "approved_usd") if kit.get("approved_usd") not in (None, "") else None

    if a.yes:
        approved = money(a.yes.lstrip("$"), "--yes")
        if approved < spent:
            stop(f"{usd(spent)} is already spent: the yes has to be a total, not an addition.")
        kit["approved_usd"], kit["approved_orders"] = str(approved), [o["id"] for o in orders]
        with open(a.kit, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(kit, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded: up to {usd(approved)} in all, for {', '.join(kit['approved_orders'])}." + ("" if approved >= most else f" Every retry would come to {usd(most)}, so some tries won't fit."))
        return

    if a.next:
        line = next((l for l in lines if l[0]["id"] == a.next), None)
        if not line:
            stop(f"There is no order {a.next!r} in the list. Something new needs its own line, its price and a yes.")
        o, price, tries, made, _ = line
        if approved is None:
            stop("STOP: no yes yet. Show the list and its total, wait for a clear yes, then record it with --yes.")
        if o["id"] not in (kit.get("approved_orders") or []):
            stop(f"STOP: {o['id']} wasn't in the list the person said yes to. Show the new list and its total, and ask.")
        if spent + price > approved:
            stop(f"STOP: {usd(spent)} spent + {usd(price)} for this goes past the {usd(approved)} approved. Ask first.")
        if made >= tries:
            stop(f"STOP: {o['id']} has used its {tries} {'try' if tries == 1 else 'tries'}. Show the best one and ask whether to pay {usd(price)} for another.")
        print(f"OK: {o['id']}, try {made + 1} of {tries}, {usd(price)}. After it {usd(spent + price)} of {usd(approved)}.")
        return

    width = max(len(str(o.get("what") or o["id"])) for o, *_ in lines)
    for o, price, tries, made, paid in lines:
        print(f"{str(o.get('what') or o['id']):<{width}}  {o.get('model', '')} {o.get('resolution') or ''}  {usd(price)} x {tries}".rstrip() + (f"  spent {usd(paid)} ({made})" if made else ""))
    print(f"\nOne try each: {usd(once)}. With every retry in the list: {usd(most)}, the most it can cost.")
    print(f"Approved: {usd(approved)}. Spent: {usd(spent)}. Left: {usd(approved - spent)}." if approved is not None else "Not approved yet: nothing may be ordered.")
    if approved is not None and spent > approved:
        stop("More is spent than was approved: tell the person now.")


# ── pictures ────────────────────────────────────────────────────────────────────────────────────────────────────────

EMPTY = 16  # alpha below this is dust, not picture


def open_rgba(path):
    try:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGBA")).astype(np.float32)
    except (OSError, ValueError) as e:
        stop(f"Can't open {path}: {e}")


def shifts(arr, fill=0):
    """The four neighbours' values, for every pixel."""
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        moved = np.roll(arr, step, axis=axis)
        edge = [slice(None)] * arr.ndim
        edge[axis] = 0 if step == 1 else -1
        moved[tuple(edge)] = fill
        yield moved


def grow(mask, times):
    for _ in range(times):
        mask = mask | np.logical_or.reduce(list(shifts(mask, False)))
    return mask


def components(mask):
    """4-connected regions: (labels, [area, x0, y0, x1, y1] per label from 1). Runs per row, joined with union-find."""
    h, w = mask.shape
    parent, runs, before = [0], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for y in range(h):
        edges = np.flatnonzero(np.diff(np.concatenate(([0], mask[y].view(np.int8), [0]))))
        now, j = [], 0
        for x0, x1 in zip(edges[::2].tolist(), edges[1::2].tolist()):
            label = 0
            while j < len(before) and before[j][1] <= x0:
                j += 1
            k = j
            while k < len(before) and before[k][0] < x1:
                other = root(before[k][2])
                if label:
                    parent[max(label, other)] = min(label, other)
                    label = min(label, other)
                else:
                    label = other
                k += 1
            if not label:
                label = len(parent)
                parent.append(label)
            now.append((x0, x1, label))
            runs.append((y, x0, x1, label))
        before = now
    names, boxes, labels = {}, [], np.zeros((h, w), np.int32)
    for y, x0, x1, label in runs:
        r = root(label)
        n = names.setdefault(r, len(names) + 1)
        if n > len(boxes):
            boxes.append([0, x0, y, x1, y + 1])
        b = boxes[n - 1]
        b[0] += x1 - x0
        b[1], b[2], b[3], b[4] = min(b[1], x0), min(b[2], y), max(b[3], x1), max(b[4], y + 1)
        labels[y, x0:x1] = n
    return labels, boxes


def border_of(arr):
    band = max(2, min(arr.shape[:2]) // 60)
    return np.concatenate([arr[:band].reshape(-1, arr.shape[2]), arr[-band:].reshape(-1, arr.shape[2]), arr[:, :band].reshape(-1, arr.shape[2]), arr[:, -band:].reshape(-1, arr.shape[2])])


def find_key(rgba, asked):
    if asked != "auto":
        if not re.fullmatch(r"#?[0-9a-fA-F]{6}", asked):
            stop("--key is auto or six hex digits, for example FF00FF.")
        return np.array([int(asked.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)], np.float32)
    edge = border_of(rgba)[:, :3]
    key = np.median(edge, axis=0)
    flat = float((np.linalg.norm(edge - key, axis=1) < 60).mean())
    if flat < 0.75:
        stop(f"The background isn't one flat colour (only {flat:.0%} of the border matches), so it can't be cut cleanly. "
             "Order it again with the flat key colour in the prompt, or split it with a layers model. If the object only touches the border, pass the colour: --key 00FF00.")
    return key


def is_pure(key):
    """Green, magenta and the like: each channel full or empty, so its tint shows in any pixel."""
    high, low = key >= 200, key <= 55
    return bool(high.any() and low.any() and (high | low).all())


def cut_out(rgba, asked="auto", tolerance=70.0):
    """The picture with its flat background gone: soft edges, and no trace of the key colour in them."""
    if (rgba[..., 3] < EMPTY).mean() > 0.01:
        return rgba, None  # already cut
    key = find_key(rgba, asked)
    rgb = rgba[..., :3]
    far = np.linalg.norm(rgb - key, axis=2)
    back = far < tolerance
    if key.max() - key.min() < 120:
        # White, grey or black also lives inside the art: only what reaches the border is background.
        labels, boxes = components(back)
        h, w = back.shape
        outer = [i + 1 for i, b in enumerate(boxes) if b[1] == 0 or b[2] == 0 or b[3] == w or b[4] == h]
        back = np.isin(labels, outer)
    if back.all():
        stop("Everything is background: the key colour matches the whole picture.")
    reach = max(2, round(max(back.shape) / 700))
    band = grow(back, reach) & ~back
    high, low = key >= 200, key <= 55
    pure = is_pure(key)
    if pure:
        # A pure key (green, magenta) isn't in the art: where it still shows, in a narrow gap between two strings, the
        # pixel is part background too.
        tint = rgb[..., high].min(2) - rgb[..., low].max(2)
        band |= ~back & (tint > 70)
    solid = ~back & ~band
    # Each edge pixel is a mix of the key and one art colour deeper in: the one that explains it, or a thin dark outline
    # would take the colour of the skin behind it. A pixel nothing explains is art already, and keeps its own colour.
    depth = np.full(back.shape, reach + 1, np.int16)
    for n in range(reach, 0, -1):
        depth[grow(back, n)] = n
    depth[back] = 0
    h, w = back.shape
    ys, xs = np.nonzero(band)
    here, level = rgb[ys, xs] - key, depth[ys, xs]
    share, colour, weight = np.ones(len(ys), np.float32), np.zeros_like(here), np.zeros(len(ys), np.float32)
    steps = range(-reach - 1, reach + 2)
    for sweep in ("how much", "which colour"):
        for dy, dx in ((dy, dx) for dy in steps for dx in steps):
            y, x = np.clip(ys + dy, 0, h - 1), np.clip(xs + dx, 0, w - 1)
            at = np.flatnonzero(depth[y, x] > level)
            beside = rgb[y[at], x[at]] - key
            part = (here[at] * beside).sum(1) / np.maximum((beside**2).sum(1), 1)
            fits = (np.linalg.norm(here[at] - part[:, None] * beside, axis=1) < 14) & (part > 0)
            if sweep == "how much":
                share[at[fits]] = np.minimum(share[at[fits]], part[fits])
            else:  # the mean of all that fit about as well: one pixel's noise doesn't tint the edge
                fits &= part < share[at] + 0.1
                colour[at[fits]] += beside[fits]
                weight[at[fits]] += 1
    found = (share < 1) & (weight > 0)
    toward = colour / np.maximum(weight, 1)[:, None]
    share = np.where(found, np.clip((here * toward).sum(1) / np.maximum((toward**2).sum(1), 1), 0, 1), 1).astype(np.float32)
    colour = np.where(found[:, None], np.clip(toward + key, 0, 255), rgb[ys, xs])
    lone = ~found
    if pure and lone.any():  # a line thinner than the band: its own colour, less the key in it
        there = np.clip(1 - tint[ys, xs][lone] / float(key[high].min() - key[low].max()), 0, 1)
        colour[lone] = np.clip((rgb[ys, xs][lone] - (1 - there[:, None]) * key) / np.maximum(there[:, None], 0.05), 0, 255)
        share[lone] = there
    art, mix, known = np.where(solid[..., None], rgb, 0), np.zeros(back.shape, np.float32), ~back
    art[ys, xs], mix[ys, xs] = colour, share
    for _ in range(6):  # colour goes on under the clear pixels too: no dark rim when an engine scales the file
        total, count = np.zeros_like(art), np.zeros(known.shape, np.float32)
        for moved, k in zip(shifts(art), shifts(known, False)):
            total += moved
            count += k
        new = ~known & (count > 0)
        art[new] = total[new] / count[new][:, None]
        known |= new
    out = np.zeros_like(rgba)
    out[..., :3] = art
    out[..., 3] = np.where(solid, 255, np.where(band, mix * 255, 0))
    out[..., 3][out[..., 3] < EMPTY] = 0
    return out, key


def shrink(rgba, size):
    """Scaled with the alpha multiplied in, so clear pixels don't tint the edges."""
    a = rgba[..., 3:4] / 255
    planes = [Image.fromarray(p).resize(size, Image.LANCZOS) for p in np.moveaxis(np.concatenate([rgba[..., :3] * a, rgba[..., 3:4]], 2), 2, 0)]
    out = np.stack([np.asarray(p) for p in planes], 2)
    alpha = np.clip(out[..., 3:4], 0, 255)
    out[..., :3] = np.where(alpha > 0, out[..., :3] / np.maximum(alpha / 255, 1e-3), 0)
    return np.clip(np.concatenate([out[..., :3], alpha], 2), 0, 255)


def bounds(alpha):
    ys, xs = np.flatnonzero((alpha >= EMPTY).any(1)), np.flatnonzero((alpha >= EMPTY).any(0))
    if not len(ys):
        stop("Nothing is left after the cut.")
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1


def parse_size(text):
    if not text:
        return None
    m = re.fullmatch(r"(\d+)(?:x(\d+))?", text.lower())
    if not m or not int(m.group(1)):
        stop("--size is WIDTHxHEIGHT in pixels, for example 128x128.")
    return int(m.group(1)), int(m.group(2) or m.group(1))


def fit(rgba, box, pad, anchor, scale=None):
    """The picture trimmed and placed in a box of exactly this size; returns it and the scale used."""
    x0, y0, x1, y1 = bounds(rgba[..., 3])
    art = rgba[y0:y1, x0:x1]
    h, w = art.shape[:2]
    if not box:
        edge = round(max(h, w) * pad / 100)
        out = np.zeros((h + 2 * edge, w + 2 * edge, 4), np.float32)
        out[edge : edge + h, edge : edge + w] = art
        return out, 1.0
    room = [max(1, side - 2 * round(side * pad / 100)) for side in box]
    if anchor == "bottom":  # feet stand on the file's last row, so the sprite stands on the ground, not above it
        room[1] = max(1, box[1] - round(box[1] * pad / 100))
    scale = scale or min(room[0] / w, room[1] / h)
    size = max(1, min(box[0], round(w * scale))), max(1, min(box[1], round(h * scale)))
    art = shrink(art, size)
    out = np.zeros((box[1], box[0], 4), np.float32)
    left = (box[0] - size[0]) // 2
    top = box[1] - size[1] if anchor == "bottom" else (box[1] - size[1]) // 2
    out[top : top + size[1], left : left + size[0]] = art
    return out, scale


def to_pixels(rgba, grid, colors, pad, anchor):
    """A real pixel grid: small, hard edges, few colours."""
    small, _ = fit(rgba, (grid, grid), pad, anchor)
    solid = small[..., 3] >= 128
    flat = Image.fromarray(small[..., :3].astype(np.uint8)).quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    out = np.dstack([np.asarray(flat).astype(np.float32), np.where(solid, 255, 0).astype(np.float32)])
    out[~solid] = 0
    return out


def save(rgba, path):
    if not path.lower().endswith(".png"):
        stop(f"{path}: write a .png, the format every engine reads with its transparency.")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    Image.fromarray(np.rint(rgba).astype(np.uint8), "RGBA").save(path, optimize=True)


def finish(rgba, a, scale=None):
    box = parse_size(a.size)
    if a.pixels:
        out = to_pixels(rgba, a.pixels, a.colors, a.pad, a.anchor)
        if box:
            times = min(box) // a.pixels
            if not times or box[0] != box[1] or box[0] % a.pixels:
                stop(f"--size must be a square multiple of --pixels ({a.pixels}): {a.pixels * 2}, {a.pixels * 4}…")
            out = out.repeat(times, 0).repeat(times, 1)
        return out, 1.0
    return fit(rgba, box, a.pad, a.anchor, scale)


def hexed(key):
    return "#" + "".join(f"{round(float(c)):02X}" for c in key)


def cmd_cut(a):
    need_images()
    art, key = cut_out(open_rgba(a.input), a.key, a.tolerance)
    if a.scale:
        box, (x0, y0, x1, y1) = parse_size(a.size), bounds(art[..., 3])
        if not box or a.pixels:
            stop("--scale needs --size, and doesn't go with --pixels.")
        if (x1 - x0) * a.scale > box[0] + 0.5 or (y1 - y0) * a.scale > box[1] + 0.5:
            stop(f"At scale {a.scale:g} this one is {round((x1 - x0) * a.scale)}x{round((y1 - y0) * a.scale)}, larger than {a.size}: give the whole set a larger --size.")
    out, scale = finish(art, a, a.scale)
    save(out, a.output)
    how = f"key {hexed(key)}" if key is not None else "it was already transparent"
    print(f"{a.output}  {out.shape[1]}x{out.shape[0]}  {(out[..., 3] < EMPTY).mean():.0%} clear, {how}" + (f", scale {scale:.5g}" if a.size and not a.pixels else ""))
    if scale > 1:
        print(f"Enlarged {scale:.1f} times: the picture is smaller than the size asked for, so it will look soft. Order it larger.")


def group(boxes, gap):
    """Regions closer than `gap` pixels are one object (a sword and its sparkle)."""
    groups = [([i + 1], b[1:]) for i, b in enumerate(boxes)]
    joined = True
    while joined:
        joined = False
        for i in range(len(groups)):
            for j in range(len(groups) - 1, i, -1):
                p, q = groups[i][1], groups[j][1]
                if max(q[0] - p[2], p[0] - q[2]) < gap and max(q[1] - p[3], p[1] - q[3]) < gap:
                    groups[i] = (groups[i][0] + groups[j][0], [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])])
                    del groups[j]
                    joined = True
    return groups


def in_reading_order(groups):
    heights = sorted(g[1][3] - g[1][1] for g in groups)
    half = heights[len(heights) // 2] / 2
    rows = []
    for g in sorted(groups, key=lambda g: g[1][1] + g[1][3]):
        middle = (g[1][1] + g[1][3]) / 2
        if rows and middle - rows[-1][0] < half:
            rows[-1][1].append(g)
        else:
            rows.append([middle, [g]])
    return [g for _, row in rows for g in sorted(row, key=lambda g: g[1][0])]


def cmd_pieces(a):
    need_images()
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    if len(set(names)) != len(names) or any(not re.fullmatch(r"[A-Za-z0-9_\-]+", n) for n in names):
        stop("--names: one plain file name per object (letters, digits, _ and -), none twice, in reading order.")
    art, _ = cut_out(open_rgba(a.sheet), a.key, a.tolerance)
    labels, boxes = components(art[..., 3] >= EMPTY)
    long = max(labels.shape)
    big = [b for b in boxes if b[0] > (long * 0.004) ** 2]
    keep = {i + 1 for i, b in enumerate(boxes) if b[0] > (long * 0.004) ** 2}
    index = sorted(keep)
    if not big:
        stop("No objects found on this sheet.")
    # The gap that gives as many objects as there are names; the smallest that does.
    tries = [a.gap] if a.gap is not None else [0, 0.3, 0.6, 1, 1.5, 2, 3, 4, 5]
    for gap in tries:
        groups = group(big, max(1, gap * long / 100))
        if len(groups) == len(names):
            break
    else:
        groups = group(big, max(1, (a.gap if a.gap is not None else 1) * long / 100))
    groups = in_reading_order(groups)
    if len(groups) != len(names):
        numbered = Image.fromarray(np.rint(art).astype(np.uint8), "RGBA")
        page = Image.new("RGBA", numbered.size, (60, 60, 70, 255))
        page.alpha_composite(numbered)
        pen = ImageDraw.Draw(page)
        for n, (_, (x0, y0, x1, y1)) in enumerate(groups, 1):
            pen.rectangle([x0, y0, x1, y1], outline=(255, 210, 0, 255), width=max(2, long // 400))
            pen.text((x0 + 6, y0 + 6), str(n), fill=(255, 210, 0, 255), font_size=max(14, long // 40))
        page.thumbnail((1400, 1400))
        look = os.path.splitext(a.sheet)[0].replace(os.sep, "/") + "_found.png"  # beside the sheet, never in the game's own folder
        page.convert("RGB").save(look)
        stop(f"{len(groups)} objects found, {len(names)} names given: nothing was written. Look at {look}. "
             "One missing: order it alone. Two joined or one split: try --gap 0.5 or --gap 4 (percent of the sheet). Otherwise fix the names.")
    scale = None
    box = parse_size(a.size)
    if a.same_scale:
        if not box or a.pixels:
            stop("--same-scale needs --size, and doesn't go with --pixels.")
        room = [side - 2 * round(side * a.pad / 100) for side in box]
        scale = min(min(room[0] / (g[1][2] - g[1][0]), room[1] / (g[1][3] - g[1][1])) for g in groups)
    for name, (members, _) in zip(names, groups):
        own = art.copy()
        own[..., 3] = np.where(np.isin(labels, [index[m - 1] for m in members]), art[..., 3], 0)
        out, used = finish(own, a, scale)
        path = f"{a.outdir.rstrip(chr(92) + chr(47))}/{name}.png"
        save(out, path)
        print(f"{path}  {out.shape[1]}x{out.shape[0]}" + (f"  enlarged {used:.1f} times: order the sheet larger or with fewer objects" if used > 1 else ""))


# ── guide and frames: a run cycle ───────────────────────────────────────────────────────────────────────────────────
# A picture model can't invent the eight moments of a run, but it can dress a mannequin that already stands in them.

# One stride of the near leg; the other four moments are the same with near and far changed over. Degrees from straight
# down, forward is plus. Per limb: thigh, knee bend, foot pitch; upper arm, elbow bend. lift: feet off the ground, in heights.
RUN = [
    {"name": "contact", "lean": 9, "lift": 0.015, "on": (40, 14, 14), "off": (-26, 72, -50), "on_arm": (-52, 80), "off_arm": (34, 95)},
    {"name": "down", "lean": 12, "lift": 0, "on": (48, 68, 0), "off": (-2, 112, -40), "on_arm": (-34, 88), "off_arm": (16, 95)},
    {"name": "passing", "lean": 10, "lift": 0, "on": (14, 50, 0), "off": (42, 104, -20), "on_arm": (-4, 95), "off_arm": (-10, 90)},
    {"name": "up", "lean": 8, "lift": 0.025, "on": (-29, 11, -48), "off": (64, 82, -6), "on_arm": (34, 98), "off_arm": (-54, 78)},
]
NEAR, FAR, BODY = (31, 111, 235), (255, 140, 26), (214, 217, 224)


def mannequin(moment, head):
    """(near, far, body) as thick lines and discs in units of the figure's height, feet on y = 0, y up, facing right."""
    turn = lambda deg: np.array([np.sin(np.radians(deg)), -np.cos(np.radians(deg))])
    beat = RUN[moment % 4]
    legs, arms = {"on": beat["on"], "off": beat["off"]}, {"on": beat["on_arm"], "off": beat["off_arm"]}
    leg = (1 - head) * 0.27
    trunk = 1 - head - 2 * leg - 0.02
    hip = np.array([0.0, 0.0])
    neck = hip + np.array([np.sin(np.radians(beat["lean"])), np.cos(np.radians(beat["lean"]))]) * trunk
    limbs = {}
    for side in ("on", "off"):
        thigh, knee_bend, pitch = legs[side]
        knee = hip + turn(thigh) * leg
        ankle = knee + turn(thigh - knee_bend) * leg
        toe = ankle + np.array([np.cos(np.radians(pitch)), np.sin(np.radians(pitch))]) * leg * 0.62
        upper, elbow_bend = arms[side]
        shoulder = neck - np.array([0, trunk * 0.14])
        elbow = shoulder + turn(upper) * trunk * 0.52
        hand = elbow + turn(upper + elbow_bend) * trunk * 0.48
        limbs[side] = {"lines": [(hip, knee, 0.078), (knee, ankle, 0.068), (ankle, toe, 0.058)], "arm": [(shoulder, elbow, 0.058), (elbow, hand, 0.052)], "hand": (hand, 0.042)}
    low = min(min(a[1], b[1]) - w / 2 for limb in limbs.values() for a, b, w in limb["lines"])
    raised = np.array([0, beat["lift"] - low])
    middle = neck + np.array([head * 0.16, head * 0.5])
    body = {"trunk": (hip + raised, neck + raised, 0.17), "head": (middle + raised, head / 2), "nose": (middle + raised + np.array([head * 0.5, -head * 0.06]), head * 0.1)}
    for limb in limbs.values():
        limb["lines"] = [(a + raised, b + raised, w) for a, b, w in limb["lines"]]
        limb["arm"] = [(a + raised, b + raised, w) for a, b, w in limb["arm"]]
        limb["hand"] = (limb["hand"][0] + raised, limb["hand"][1])
    return (limbs["on"], limbs["off"], body) if moment < 4 else (limbs["off"], limbs["on"], body)


def draw_mannequin(pen, moment, head, x, ground, tall):
    """Far limbs, then the body, then near limbs, each with a dark edge, so what is in front reads at a glance."""
    near, far, body = mannequin(moment, head)
    at = lambda q: (x + q[0] * tall, ground - q[1] * tall)

    def stroke(parts, colour):
        for edge, tint in ((tall * 0.009, (31, 42, 68)), (0, colour)):
            for part in parts:
                if len(part) == 3:
                    a, b, w = part
                    r = w * tall / 2 + edge
                    (ax, ay), (bx, by) = at(a), at(b)
                    side = np.array([ay - by, bx - ax]) / (np.hypot(bx - ax, by - ay) + 1e-6) * r
                    pen.polygon([(ax + side[0], ay + side[1]), (bx + side[0], by + side[1]), (bx - side[0], by - side[1]), (ax - side[0], ay - side[1])], fill=tint)
                    spots = [(ax, ay, r), (bx, by, r)]
                else:
                    (cx, cy), w = at(part[0]), part[1]
                    spots = [(cx, cy, w * tall + edge)]
                for cx, cy, r in spots:
                    pen.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tint)

    stroke(far["arm"] + [far["hand"]], FAR)
    stroke(far["lines"], FAR)
    stroke([body["trunk"]], BODY)
    stroke(near["lines"], NEAR)
    stroke([body["nose"]], BODY)
    stroke([body["head"]], BODY)
    stroke(near["arm"] + [near["hand"]], NEAR)


def cmd_guide(a):
    need_images()
    if a.only and not 1 <= a.only <= 8:
        stop("--only takes a moment from 1 to 8.")
    width, height = (1024, 1024) if a.only else parse_size(a.size)
    key = tuple(int(v) for v in find_key(None, a.key))
    big = 2
    page = Image.new("RGB", (width * big, height * big), key)
    pen = ImageDraw.Draw(page)
    cell_w, cell_h = width * big / 4, height * big / 2
    tall = min(cell_h * 0.78, cell_w * 0.92)
    if a.only:
        draw_mannequin(pen, a.only - 1, a.head, width * big * 0.47, height * big * 0.88, height * big * 0.76)
    else:
        for n in range(8):
            draw_mannequin(pen, n, a.head, cell_w * (n % 4 + 0.47), cell_h * (n // 4 + 0.93), tall)
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    page.resize((width, height), Image.LANCZOS).save(a.output, optimize=True)
    if a.only:
        print(f"{a.output}  {width}x{height}, moment {a.only} of 8 alone, to fix one frame with.")
        return
    print(f"{a.output}  {width}x{height}, 8 moments of a run in reading order: near leg contact, down, passing, up; then the far leg the same. Near limbs blue, far limbs orange.")


def cmd_shade(a):
    """Limbs of flat, outlined art taken one tone darker: the region under each point, up to its outline."""
    need_images()
    rgba = open_rgba(a.input)
    h, w = rgba.shape[:2]

    weights = np.array([0.299, 0.587, 0.114], np.float32)
    light = rgba[..., :3] @ weights
    apart = (np.linalg.norm(rgba[..., :3] - find_key(rgba, a.key), axis=2) > 120) & (rgba[..., 3] >= 128)

    def limb(point):
        match = re.fullmatch(r"(\d+),(\d+)", point)
        x, y = (int(v) for v in match.groups()) if match else (w, h)
        if x >= w or y >= h:
            stop(f"{point}: a point is X,Y in the picture's own pixels, {w}x{h}.")
        labels, _ = components(apart & (light > 0.5 * light[y, x]))
        inside = labels == labels[y, x]
        if not labels[y, x] or inside.sum() < 200:
            stop(f"{point} is on an outline or on the background. Take a point in the middle of the limb.")
        share = inside.sum() / (w * h)
        if share > 0.08:
            stop(f"The region at {point} covers {share:.0%} of the picture: its outline has a gap, so this would spill over.")
        return inside, np.median(rgba[..., :3][inside], axis=0)

    tone = limb(a.tone)[1]
    out = rgba.copy()
    for point in a.at:
        inside, colour = limb(point)
        out[..., :3][inside] = np.clip(rgba[..., :3][inside] * (tone / np.maximum(colour, 1)), 0, 255)
    save(out, a.output)
    print(f"{a.output}  {len(a.at)} regions one tone darker. Look: nothing but those limbs may have changed.")


def measure(own):
    """One cut figure: its picture without the empty border, the middle of its head across, and the head's width."""
    x0, y0, x1, y1 = bounds(own[..., 3])
    own = own[y0:y1, x0:x1]
    top = own[: round(len(own) * 0.3), :, 3] / 255
    return {
        "art": own,
        "middle": float((top.sum(0) * np.arange(top.shape[1])).sum() / top.sum()),
        "head": int((own[: round(len(own) * 0.36), :, 3] >= 128).any(0).sum()),
    }


def cmd_frames(a):
    """Eight figures cut from one sheet, at one scale, on one ground line, with the head on one vertical: a cycle that runs in place."""
    need_images()
    art, _ = cut_out(open_rgba(a.sheet), a.key, a.tolerance)
    labels, boxes = components(art[..., 3] >= EMPTY)
    long = max(labels.shape)
    index = [i + 1 for i, b in enumerate(boxes) if b[0] > (long * 0.004) ** 2]
    big = [boxes[i - 1] for i in index]
    for gap in (0, 0.3, 0.6, 1, 1.5):
        groups = group(big, max(1, gap * long / 100))
        if len(groups) == 8:
            break
    else:
        stop(f"{len(groups)} figures found, not 8. Look at the sheet: two that touch, or one that is missing, means ordering it again.")
    figures = []
    for members, _ in in_reading_order(groups):
        own = art.copy()
        own[..., 3] = np.where(np.isin(labels, [index[m - 1] for m in members]), art[..., 3], 0)
        figures.append(measure(own))
    usual = float(np.median([f["head"] for f in figures]))
    for f in figures:
        f["own"] = 1.0
    for item in a.replace:
        n, _, path = item.partition("=")
        if n not in list("12345678") or not path:
            stop("--replace takes the frame's number and its picture: --replace 5=game-kit/raw/run-5.png")
        f = measure(cut_out(open_rgba(path), a.key, a.tolerance)[0])
        # Drawn larger or smaller than the sheet: the head has to match, and within 4% the height of the same moment
        # on the other leg, or every second step is a limp.
        head, height = usual / f["head"], figures[(int(n) + 3) % 8]["art"].shape[0] / f["art"].shape[0]
        f["own"] = min(max(height, head * 0.96), head * 1.04)
        figures[int(n) - 1] = f
    box_w, box_h = parse_size(a.size)
    lifts = [RUN[n % 4]["lift"] for n in range(8)]
    tall = [f["art"].shape[0] * f["own"] for f in figures]
    middle = float(np.median(tall))
    # The largest scale at which every frame fits, its head on the same vertical and its feet on the same ground.
    scale = min(
        min((box_h - 1) / (h + lift * middle), (box_w - 2) / 2 / (f["own"] * max(f["middle"], f["art"].shape[1] - f["middle"])))
        for f, h, lift in zip(figures, tall, lifts)
    )
    os.makedirs(a.outdir, exist_ok=True)
    frames = []
    for n, (f, lift) in enumerate(zip(figures, lifts), 1):
        by = scale * f["own"]
        size = max(1, round(f["art"].shape[1] * by)), max(1, round(f["art"].shape[0] * by))
        out = np.zeros((box_h, box_w, 4), np.float32)
        left, top = round(box_w / 2 - f["middle"] * by), box_h - size[1] - round(lift * middle * scale)
        left, top = min(max(left, 0), box_w - size[0]), max(top, 0)
        out[top : top + size[1], left : left + size[0]] = shrink(f["art"], size)
        path = f"{a.outdir.rstrip(chr(92) + chr(47))}/{a.name}_{n}.png"
        save(out, path)
        frames.append(Image.fromarray(np.rint(out).astype(np.uint8), "RGBA"))
    strip = Image.new("RGBA", (box_w * 8, box_h))
    for n, frame in enumerate(frames):
        strip.paste(frame, (n * box_w, 0))
    os.makedirs(a.boards, exist_ok=True)
    strip.save(f"{a.boards}/{a.name}_strip.png", optimize=True)
    shown = []
    for frame in frames:
        page = Image.new("RGBA", frame.size, (238, 238, 238, 255))
        page.alpha_composite(frame)
        shown.append(page.convert("RGB").resize((box_w * 2, box_h * 2), Image.LANCZOS))
    shown[0].save(f"{a.boards}/{a.name}.gif", save_all=True, append_images=shown[1:], duration=round(1000 / a.fps), loop=0)
    heads = [f["head"] * f["own"] for f in figures]
    # The planted heel slides back under the body, frames 1 to 3 and 5 to 7: that is how far the ground has to move.
    heel = []
    for frame in frames:
        solid = np.asarray(frame)[..., 3] >= 128
        last = int(np.nonzero(solid.any(1))[0][-1])
        heel.append(int(np.nonzero(solid[max(0, last - round(box_h * 0.04)) : last + 1].any(0))[0][0]))
    step = (heel[0] - heel[2] + heel[4] - heel[6]) / 4
    print(f"{a.outdir}/{a.name}_1.png to _8.png  {box_w}x{box_h}, one scale ({scale:.4g}), one ground line. Heads vary by {(max(heads) - min(heads)) / np.median(heads):.0%}, heights from {min(tall):.0f} to {max(tall):.0f} px on the sheet.")
    if step > 1:
        print(f"The planted foot moves about {step:.0f} px a frame, so its feet hold the ground at: frames per second = the ground's speed in px a second / {step:.0f}.")
    print(f"All eight in a row: {a.boards}/{a.name}_strip.png. In motion: {a.boards}/{a.name}.gif. Look at both.")


def seam(rgb, axis):
    """How much the two edges differ, against how much neighbours differ inside: about 1 is no seam."""
    a = np.moveaxis(rgb, axis, 0)
    inside = np.abs(np.diff(a, axis=0)).mean() + 0.5
    return float(np.abs(a[0] - a[-1]).mean() / inside)


def cmd_tile(a):
    need_images()
    rgb = open_rgba(a.input)[..., :3]
    axes = {"x": [1], "y": [0], "both": [1, 0]}[a.axis]
    before = [seam(rgb, x) for x in axes]
    for axis in axes:
        t = np.moveaxis(rgb, axis, 0)
        n = len(t)
        m = round(n * a.blend / 100)
        if m < 1 or seam(rgb, axis) < 1.3:
            continue
        ramp = np.linspace(0, 1, m, dtype=np.float32)[:, None, None]
        out = t[: n - m].copy()
        out[:m] = t[n - m :] * (1 - ramp) + t[:m] * ramp
        rgb = np.moveaxis(out, 0, axis)
    box = parse_size(a.size)
    if box:
        # Scaled as part of its own repeat, so the edges keep meeting.
        h, w = rgb.shape[:2]
        wide = Image.fromarray(np.rint(np.tile(rgb, (3, 3, 1))).astype(np.uint8))
        rgb = np.asarray(wide.resize((box[0] * 3, box[1] * 3), Image.LANCZOS)).astype(np.float32)[box[1] : box[1] * 2, box[0] : box[0] * 2]
        if box[0] > w or box[1] > h:
            print("Enlarged: order the texture larger for this size.")
    if not a.output.lower().endswith(".png"):
        stop("Write a .png.")
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    Image.fromarray(np.rint(rgb).astype(np.uint8)).save(a.output, optimize=True)
    look = Image.fromarray(np.rint(np.tile(rgb, (3 if 0 in axes else 1, 3 if 1 in axes else 1, 1))).astype(np.uint8))
    look.thumbnail((1400, 1400))
    os.makedirs(a.boards, exist_ok=True)
    look_path = f"{a.boards}/{os.path.splitext(os.path.basename(a.output))[0]}_repeat.png"
    look.save(look_path)
    after = [seam(rgb, x) for x in axes]
    print(f"{a.output}  {rgb.shape[1]}x{rgb.shape[0]}  seam {', '.join(f'{x:.1f}' for x in before)} -> {', '.join(f'{x:.1f}' for x in after)} (about 1 is none). Look at {look_path} for ghosts and obvious repeats.")


# ── loop ────────────────────────────────────────────────────────────────────────────────────────────────────────────

RATE = 44100


def ffmpeg(args, data=None):
    try:
        done = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], input=data, capture_output=True)
    except FileNotFoundError:
        stop("This command needs ffmpeg.")
    if done.returncode:
        stop(f"ffmpeg: {done.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return done.stdout


def cmd_loop(a):
    """The song is compared with itself: the loop ends where the next seconds sound most like the seconds at its start, so
    it comes out in whole bars without asking for the tempo."""
    need_images()
    if not os.path.isfile(a.input):
        stop(f"No such file: {a.input}")
    song = np.frombuffer(ffmpeg(["-i", a.input, "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"]), np.float32).reshape(-1, 2)
    step, size = RATE // 100, 4096
    mono = song.mean(1)
    count = (len(mono) - size) // step
    if count < 1500:
        stop("Shorter than 15 seconds: too short to look for a loop.")
    # 48 bands from 60 Hz to 9 kHz, a hundred times a second, each moment compared by shape and not by loudness.
    edges = np.geomspace(60, 9000, 49) * size / RATE
    window = np.hanning(size).astype(np.float32)
    bands = np.empty((count, 48), np.float32)
    for i in range(count):
        line = np.abs(np.fft.rfft(mono[i * step : i * step + size] * window))
        bands[i] = [line[int(lo) : max(int(lo) + 1, int(hi))].mean() for lo, hi in zip(edges[:-1], edges[1:])]
    bands = np.log1p(30 * bands)
    bands -= bands.mean(0)
    bands /= np.linalg.norm(bands, axis=1, keepdims=True) + 1e-6

    around, first = 400, 400  # compared over 4 seconds; the loop starts 4 seconds in at the earliest, after any intro
    best = (-1.0, 0, 0)
    for length in range(int(a.seconds * 75), min(int(a.seconds * 120), count - around - first)):
        alike = np.concatenate([[0], np.cumsum((bands[:-length] * bands[length:]).sum(1), dtype=np.float64)])
        score = ((alike[around:] - alike[:-around]) / around)[first:]
        at = int(score.argmax())
        if score[at] > best[0]:
            best = (float(score[at]), length, first + at + around // 2)
    match, length, start = best
    if match < 0:
        stop(f"The song is too short for a loop of about {a.seconds:g} seconds: try a smaller --seconds.")

    start, length, fade = start * step, length * step, RATE
    loop = song[start : start + length].copy()
    ramp = np.linspace(0, np.pi / 2, fade, dtype=np.float32)[:, None]
    loop[-fade:] = loop[-fade:] * np.cos(ramp) + song[start - fade : start] * np.sin(ramp)
    loop *= min(1.0, 0.98 / float(np.abs(loop).max()))
    raw = ["-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-"]
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    codec = {".ogg": ["-c:a", "libvorbis", "-q:a", "5"], ".wav": ["-c:a", "pcm_s16le"], ".mp3": ["-q:a", "2"]}.get(os.path.splitext(a.output)[1].lower())
    if not codec:
        stop("Write an .ogg or a .wav.")
    ffmpeg([*raw, *codec, a.output], loop.tobytes())
    os.makedirs(a.boards, exist_ok=True)
    seam_path = f"{a.boards}/{os.path.splitext(os.path.basename(a.output))[0]}_seam.wav"
    near = min(6 * RATE, length // 2)
    ffmpeg([*raw, seam_path], np.concatenate([loop[-near:], loop[:near]]).tobytes())
    print(f"{a.output}  {length / RATE:.2f} s, from {start / RATE:.2f} to {(start + length) / RATE:.2f} of the song; its end and start are {match:.0%} alike (chance is about 10%).")
    print(f"Hear the seam, in the middle of {seam_path}." + ("" if match >= 0.4 else " A weak match: try the other take, or another --seconds."))
    if a.output.lower().endswith(".mp3"):
        print("An MP3 has a short silence at both ends and will click: use .ogg or .wav for the loop.")


# ── check and board ─────────────────────────────────────────────────────────────────────────────────────────────────

SOUND_MARKS = {".wav": (b"RIFF",), ".ogg": (b"OggS",), ".opus": (b"OggS",), ".flac": (b"fLaC",), ".mp3": (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xfa")}
FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}


def painted_checkers(rgb):
    """A 'transparent' background that was drawn: two light or grey tones taking turns along the border."""
    edge = border_of(rgb)
    if (edge.max(1) - edge.min(1)).mean() > 12:
        return False
    tone = edge.mean(1)
    middle = (np.percentile(tone, 5) + np.percentile(tone, 95)) / 2
    light, dark = tone[tone > middle], tone[tone <= middle]
    if min(len(light), len(dark)) < 0.25 * len(tone) or light.mean() - dark.mean() < 8:
        return False
    if light.std() > 6 or dark.std() > 6:
        return False
    row = rgb[max(2, min(rgb.shape[:2]) // 60) // 2].mean(1) > middle
    return int(np.abs(np.diff(row.astype(int))).sum()) >= 6


def problems_of(path, want_size, want_clear, key):
    if not os.path.isfile(path):
        return ["not there"], None
    ext = os.path.splitext(path)[1].lower()
    if ext in SOUNDS:
        with open(path, "rb") as f:
            head = f.read(4)
        marks = SOUND_MARKS.get(ext)
        return ([f"the file isn't really {ext[1:]}: convert it, don't rename it"] if marks and not head.startswith(marks) else []), None
    if ext not in FORMATS:
        return [], None
    found = []
    with Image.open(path) as im:
        kind, size = im.format, im.size
    if kind != FORMATS[ext]:
        found.append(f"the file is really {kind}: convert it, don't rename it")
    if want_size and list(size) != list(want_size):
        found.append(f"{size[0]}x{size[1]}, the list says {want_size[0]}x{want_size[1]}")
    rgba = open_rgba(path)
    alpha = rgba[..., 3]
    clear = float((alpha < EMPTY).mean())
    if want_clear:
        if clear < 0.01:
            found.append("a transparent background that was painted on (checkers)" if painted_checkers(rgba[..., :3]) else "no real transparency")
        else:
            # Not the last row: a sprite anchored to the bottom stands on it.
            rim = np.concatenate([alpha[0], alpha[:-1, 0], alpha[:-1, -1]])
            if (rim >= EMPTY).any():
                found.append("the art touches the edge of the file: cut off, or no room round it")
            if key is not None:
                seen = alpha >= EMPTY
                near = hinted = np.linalg.norm(rgba[..., :3] - key, axis=2) < 110
                if is_pure(key):
                    tint = rgba[..., :3][..., key >= 200].min(2) - rgba[..., :3][..., key <= 55].max(2)
                    near, hinted = near | (tint > 70), near | (tint > 35)
                edge = seen & grow(~seen, 2)
                rimmed, tinted = float((edge & near).sum() / max(1, edge.sum())), float((seen & hinted).sum() / max(1, seen.sum()))
                if max(rimmed, tinted) > 0.02:
                    found.append(f"the key colour still shows ({rimmed:.0%} of the edge, {tinted:.0%} of the picture): a glow, glass, smoke or a shadow was drawn on it")
    elif want_clear is False and clear > 0:
        found.append("has transparent parts, the list says it is solid")
    elif want_clear is False and key is not None and (np.linalg.norm(rgba[..., :3] - key, axis=2) < 110).mean() > 0.02:
        found.append("the key colour is in the picture")
    return found, f"{size[0]}x{size[1]}" + (f", {clear:.0%} clear" if clear else "")


def cmd_check(a):
    need_images()
    rows, key = [], None
    if len(a.files) == 1 and a.files[0].lower().endswith(".json"):
        kit = load_kit(a.files[0])
        root = a.root or os.path.dirname(os.path.dirname(os.path.abspath(a.files[0])))
        if kit.get("key"):
            key = find_key(None, kit["key"])
        for f in kit.get("files") or []:
            if a.all or f.get("status") not in (None, "planned"):
                rows.append((f["file"], os.path.join(root, f["file"]), f.get("size"), f.get("transparent")))
        if not rows:
            stop("No files to check yet: they are all planned (--all checks them anyway).")
    else:
        rows = [(f, f, None, a.transparent or None) for f in a.files]
        if a.key:
            key = find_key(None, a.key)
    bad = 0
    for name, path, size, clear in rows:
        found, about = problems_of(path, size, clear, key)
        bad += bool(found)
        print(f"{'FIX' if found else 'ok '}  {name}" + (f"  ({about})" if about else "") + (": " + "; ".join(found) if found else ""))
    print(f"\n{len(rows) - bad} of {len(rows)} fine.")
    if bad:
        raise SystemExit(1)


def cmd_board(a):
    need_images()
    cell, line = a.cell, 18
    across = max(1, min(len(a.files), a.across))
    down = -(-len(a.files) // across)
    grid_w, grid_h = across * cell * 2, down * (cell + line)
    style = None
    if a.style:
        style = Image.open(a.style).convert("RGB")
        style.thumbnail((max(480, cell * 4), max(480, grid_h)))
    left = style.width + 16 if style else 0
    page = Image.new("RGB", (left + grid_w, max(grid_h, style.height if style else 0)), (128, 128, 128))
    if style:
        page.paste(style, (0, 0))
    pen = ImageDraw.Draw(page)
    for i, path in enumerate(a.files):
        im = Image.fromarray(open_rgba(path).astype(np.uint8), "RGBA")
        im.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
        x, y = left + (i % across) * cell * 2, (i // across) * (cell + line)
        for k, tone in enumerate(((236, 236, 236), (28, 28, 36))):
            tile = Image.new("RGBA", (cell, cell), (*tone, 255))
            tile.alpha_composite(im, ((cell - im.width) // 2, (cell - im.height) // 2))
            page.paste(tile.convert("RGB"), (x + k * cell, y))
        pen.text((x + 4, y + cell + 3), os.path.basename(path)[: cell // 4], fill=(255, 255, 255))
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    page.save(a.output)
    print(f"{a.output}  {len(a.files)} files, each on light and on dark" + (", next to the style sheet" if style else ""))


def main():
    top = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan")
    p.add_argument("project")
    p.add_argument("--json", action="store_true")
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(run=cmd_scan)

    p = sub.add_parser("budget")
    p.add_argument("kit")
    p.add_argument("--next", metavar="ORDER")
    p.add_argument("--yes", metavar="USD")
    p.set_defaults(run=cmd_budget)

    def cutting(p):
        p.add_argument("--key", default="auto")
        p.add_argument("--tolerance", type=float, default=70)
        p.add_argument("--size")
        p.add_argument("--pad", type=float, default=4)
        p.add_argument("--anchor", choices=("center", "bottom"), default="center")
        p.add_argument("--pixels", type=int)
        p.add_argument("--colors", type=int, default=16)

    p = sub.add_parser("cut")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--scale", type=float, help="the scale another cut printed: one size for all poses of a character")
    cutting(p)
    p.set_defaults(run=cmd_cut)

    p = sub.add_parser("pieces")
    p.add_argument("sheet")
    p.add_argument("outdir")
    p.add_argument("--names", required=True)
    p.add_argument("--gap", type=float)
    p.add_argument("--same-scale", action="store_true")
    cutting(p)
    p.set_defaults(run=cmd_pieces)

    p = sub.add_parser("guide")
    p.add_argument("output")
    p.add_argument("--size", default="2752x1536")
    p.add_argument("--key", default="FF00FF")
    p.add_argument("--head", type=float, default=0.37, help="the head's share of the character's height: 0.37 for a chunky one, 0.14 for a realistic adult")
    p.add_argument("--only", type=int, help="one moment, 1 to 8, large")
    p.set_defaults(run=cmd_guide)

    p = sub.add_parser("frames")
    p.add_argument("sheet")
    p.add_argument("outdir")
    p.add_argument("--name", required=True)
    p.add_argument("--size", required=True)
    p.add_argument("--key", default="auto")
    p.add_argument("--tolerance", type=float, default=70)
    p.add_argument("--fps", type=float, default=12)
    p.add_argument("--replace", action="append", default=[], help="5=FILE: this frame from a picture of its own; may be given again")
    p.add_argument("--boards", default="game-kit/boards")
    p.set_defaults(run=cmd_frames)

    p = sub.add_parser("shade")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--at", action="append", required=True, help="X,Y inside a limb to darken; may be given again")
    p.add_argument("--tone", required=True, help="X,Y inside a limb that already has the right darker tone")
    p.add_argument("--key", default="auto")
    p.set_defaults(run=cmd_shade)

    p = sub.add_parser("tile")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--size")
    p.add_argument("--blend", type=float, default=15)
    p.add_argument("--axis", choices=("both", "x", "y"), default="both")
    p.add_argument("--boards", default="game-kit/boards")
    p.set_defaults(run=cmd_tile)

    p = sub.add_parser("loop")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--seconds", type=float, default=60, help="about how long; it takes the best match from three quarters of it to a fifth more")
    p.add_argument("--boards", default="game-kit/boards")
    p.set_defaults(run=cmd_loop)

    p = sub.add_parser("check")
    p.add_argument("files", nargs="+")
    p.add_argument("--root")
    p.add_argument("--all", action="store_true")
    p.add_argument("--transparent", action="store_true")
    p.add_argument("--key")
    p.set_defaults(run=cmd_check)

    p = sub.add_parser("board")
    p.add_argument("output")
    p.add_argument("files", nargs="+")
    p.add_argument("--style")
    p.add_argument("--cell", type=int, default=160)
    p.add_argument("--across", type=int, default=4)
    p.set_defaults(run=cmd_board)

    a = top.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
