"""The remake itself, from work/plan.json (format: references/plan-format.md).

    python remake.py prompt work/     the Seedance prompt built from the plan, printed
    python remake.py dryrun work/     uploads, the exact order and its price; writes dryrun.json, dryrun.md, dryrun.jpg.
                                      Nothing is generated.
    python remake.py text   work/ --box x0,y0,x1,y1 --vlm MODEL [--dark] [--style label]
                                      reads the source's burned-in text in that box: when it changes, what it says,
                                      translated to the geo's language → work/text.json (a new style, the same timing)
    python remake.py order  work/     sends exactly the order in dryrun.json, waits, saves work/result.mp4
    python remake.py finish work/     the text back on in code (plan "text"), the sound (plan "final_sound": "result"
                                      or "source"), then work/final.mp4 and work/compare.mp4 (original | remake)
    python remake.py check  work/ [--vlm MODEL]
                                      the motion sync with the source (a number: below 0.5 the action is re-played,
                                      not copied), the source above the remake every second and at every must-keep
                                      moment → check_sheet.jpg; with --vlm a vision model on TikiAPI judges identity, pose and
                                      motion, added clothes, the mouth, the place, text and moments → check.json
Needs TIKIAPI_KEY, ffmpeg/ffprobe on PATH, and Python with Pillow.
"""
import argparse
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tiki  # noqa: E402


def load(work):
    plan = json.load(open(os.path.join(work, "plan.json"), encoding="utf-8"))
    base = os.path.abspath(work)

    def path(p):
        return p if (p is None or p.startswith("http") or os.path.isabs(p)) else os.path.join(base, p)
    for k in ("source", "original", "sound", "card", "text"):
        if plan.get(k):
            plan[k] = path(plan[k])
    for pl in plan.get("places", []):
        pl["image"] = path(pl["image"])
    return plan


def fmt(t):
    return f"{t:g}"


def build_prompt(plan):
    ch = plan["character"]
    places = plan["places"]
    who = plan.get("source_person", "the person")
    he, his = {"he": ("he", "his"), "they": ("they", "their")}.get(ch.get("pronoun", "she"), ("she", "her"))
    lines = [
        f"Video 1 is the motion reference only: follow its camera, framing, {who}'s body movement, poses, gestures, head "
        f"motion, lips and timing second by second. Take nothing else from video 1: not {who}'s face, hair, body, skin, "
        f"tattoos, clothes, jewellery or accessories, not the place, not any text.",
        f"Image 1 is {ch['name']}'s character card: one and the same person in several views; take {ch.get('take', 'the face, hair and figure')} "
        f"from it" + (f", not {ch['not']}" if ch.get("not") else "") + ".",
    ]
    for i, pl in enumerate(places):
        n = i + 2
        span = "" if len(places) == 1 else f" for {fmt(pl['from'])}-{fmt(pl['to'])} s"
        lines.append(f"Image {n} is the empty place{span}, seen from the camera of video 1.")
    if plan.get("sound"):
        lines.append(f"Audio 1 is the soundtrack: keep it exactly. The mouth does what {who}'s mouth does in video 1: it moves "
                     f"with audio 1 only where {who} speaks or sings; music alone never makes it sing along.")
    lines.append(f"{ch['name']} is {ch['who']}; {he} {'wear' if he == 'they' else 'wears'} {plan['outfit']}: the same cut, fit "
                 f"and bare skin as {who}'s, nothing added over what is bare.")
    for i, pl in enumerate(places):
        n = i + 2
        span = "" if len(places) == 1 else f"{fmt(pl['from'])}-{fmt(pl['to'])} s: "
        lines.append(f"{span}The place is image {n}, exactly: {pl['summary']}; {pl['where']}.")
    for m in plan.get("moments", []):
        lines.append(f"{fmt(m['from'])}-{fmt(m['to'])} s: {m['what']}")
    lines.append(plan.get("look", "Real unedited phone video, natural light, natural colours, no text, no captions."))
    locks = plan.get("locks") or (f"one person only, {ch['name']}'s face in every frame, no garment added, the same place "
                                  f"from the first frame to the last")
    lines.append(f"Locks: {locks}.")
    return "\n".join(lines)


def cached_upload(work, path):
    cache_path = os.path.join(work, "uploads.json")
    cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}
    if path.startswith("http"):
        return path
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    hit = cache.get(h)
    if hit and time.time() - hit["at"] < 40 * 3600:   # uploads live 48 h
        return hit["url"]
    url = tiki.upload(path)
    cache[h] = {"url": url, "at": time.time(), "file": os.path.basename(path)}
    json.dump(cache, open(cache_path, "w", encoding="utf-8"), indent=1)
    return url


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def frame(video, t, out, width=None):
    vf = ["-vf", f"scale={width}:-2"] if width else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", *vf, out], check=True)
    return out


GEO_DIR = os.path.join(HERE, "..", "references", "geo")


def limits(plan):
    """The plan against the model's limits in the live catalog. Returns (problems, capabilities)."""
    model = plan.get("model", "seedance-2.5")
    items = tiki.call("GET", "/models").get("data", [])
    m = next((x for x in items if x.get("id") == model), None)
    if not m:
        return [f"model {model} is not in list_models now; pick one with reference videos and audio"], {}
    c = m.get("capabilities") or {}
    src = duration(plan["source"])
    want = int(plan.get("duration") or -(-src // 1))
    bad = []
    if (c.get("max_reference_videos") or 0) < 1:
        bad.append(f"{model} takes no reference video")
    if c.get("max_reference_video_seconds") and src > c["max_reference_video_seconds"]:
        bad.append(f"the source is {src:.1f} s, {model} takes reference videos up to {c['max_reference_video_seconds']} s: trim it")
    if c.get("min_seconds") and want < c["min_seconds"] or c.get("max_seconds") and want > c["max_seconds"]:
        bad.append(f"duration {want} s is outside {model}'s {c.get('min_seconds')}-{c.get('max_seconds')} s")
    if plan.get("resolution", "720p") not in (c.get("resolutions") or [plan.get("resolution", "720p")]):
        bad.append(f"{model} has no {plan.get('resolution', '720p')}: {c.get('resolutions')}")
    if plan.get("aspect_ratio", "9:16") not in (c.get("aspect_ratios") or [plan.get("aspect_ratio", "9:16")]):
        bad.append(f"{model} has no {plan.get('aspect_ratio', '9:16')}: {c.get('aspect_ratios')}")
    n_img = 1 + len(plan["places"])
    if n_img > (c.get("max_reference_images") or 0):
        bad.append(f"{n_img} pictures, {model} takes {c.get('max_reference_images')}")
    if "reference" not in (c.get("image_modes") or ["reference"]):
        bad.append(f"{model} has no reference mode")
    if plan.get("sound"):
        if (c.get("max_reference_audios") or 0) < 1:
            bad.append(f"{model} takes no reference audio")
        elif c.get("max_reference_audio_seconds") and duration(plan["sound"]) > c["max_reference_audio_seconds"] + 0.5:
            bad.append(f"the sound is longer than {model}'s {c['max_reference_audio_seconds']} s: trim it")
    return bad, c


def dryrun(work):
    plan = load(work)
    bad, caps = limits(plan)
    if bad:
        raise SystemExit("The plan doesn't fit the model:\n- " + "\n- ".join(bad))
    body = {"model": plan.get("model", "seedance-2.5"), "resolution": plan.get("resolution", "720p"),
            "aspect_ratio": plan.get("aspect_ratio", "9:16"),
            "duration": int(plan.get("duration") or -(-duration(plan["source"]) // 1)),
            "audio": True, "image_mode": "reference", "prompt": build_prompt(plan),
            "images": [cached_upload(work, plan["card"])] + [cached_upload(work, p["image"]) for p in plan["places"]],
            "videos": [cached_upload(work, plan["source"])]}
    if plan.get("sound"):
        body["audios"] = [cached_upload(work, plan["sound"])]
    price = tiki.estimate(body)
    json.dump({"body": body, "estimate": price, "at": time.strftime("%Y-%m-%d %H:%M")},
              open(os.path.join(work, "dryrun.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    money = price.get("price_usd") or price.get("price") or price
    md = [f"# Dry run — {time.strftime('%Y-%m-%d %H:%M')}", "",
          f"- model `{body['model']}`, {body['resolution']}, {body['aspect_ratio']}, {body['duration']} s, sound on "
          f"(limits checked: reference video up to {caps.get('max_reference_video_seconds')} s, "
          f"{caps.get('min_seconds')}-{caps.get('max_seconds')} s clips)",
          f"- video 1: {os.path.basename(plan['source'])} ({duration(plan['source']):.2f} s, billed too)",
          f"- image 1: {os.path.basename(plan['card'])}"]
    md += [f"- image {i + 2}: {os.path.basename(p['image'])}" for i, p in enumerate(plan["places"])]
    if plan.get("sound"):
        md.append(f"- audio 1: {os.path.basename(plan['sound'])}")
    md += [f"- price: {json.dumps(money)}", "", "## Prompt", "", "```text", body["prompt"], "```", "",
           "## Check before the order", "",
           "- [ ] each place keeps the source's camera distance and crop (not wider), its layout, 6-10 traces, no people",
           "- [ ] the outfit is the source's clothes in another colour: same cut and bare skin, no garment added",
           "- [ ] the mouth line copies the source's mouth (no singing along to music)",
           "- [ ] every must-keep moment is a timed line with a visible end state",
           "- [ ] the source has no burned-in text left",
           "- [ ] the price is what the person agreed to"]
    open(os.path.join(work, "dryrun.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    try:
        sheet_dryrun(work, plan)
    except Exception as e:  # the sheet is a convenience
        print(f"(no dryrun.jpg: {e})")
    print("\n".join(md))


def sheet_dryrun(work, plan):
    from PIL import Image
    tmp = os.path.join(work, "_f0.jpg")
    frame(plan["source"], 0, tmp)
    pics = [Image.open(tmp)] + [Image.open(p["image"]) for p in plan["places"]]
    if not plan["card"].startswith("http"):
        pics.append(Image.open(plan["card"]))
    h = 720
    pics = [p.convert("RGB").resize((int(p.width * h / p.height), h)) for p in pics]
    s = Image.new("RGB", (sum(p.width for p in pics) + 10 * len(pics), h), "white")
    x = 0
    for p in pics:
        s.paste(p, (x, 0))
        x += p.width + 10
    s.save(os.path.join(work, "dryrun.jpg"), quality=85)
    os.remove(tmp)


def order(work):
    dr = json.load(open(os.path.join(work, "dryrun.json"), encoding="utf-8"))
    out = os.path.join(work, "result.mp4")
    if os.path.exists(out):
        print(f"{out} already exists")
        return
    rec = os.path.join(work, "orders.jsonl")
    if os.path.exists(rec):   # an order already placed: resume it, never place a second one
        last = [json.loads(l) for l in open(rec, encoding="utf-8") if l.strip()][-1]
        gen = tiki.wait(last["id"])
        if gen["status"] == "succeeded":
            tiki.download(gen, out)
            print(out)
            return
        raise SystemExit(f"order {last['id']} {gen['status']}: {json.dumps(gen.get('error'))[:300]}. "
                         "Fix the plan, run dryrun again, then delete orders.jsonl to order anew.")
    tiki.generate(dr["body"], out, rec)
    print(out)


def finish(work):
    plan = load(work)
    res = os.path.join(work, "result.mp4")
    stage = os.path.join(work, "_master.mp4")   # 1080 wide (Reels' size), the chosen sound
    sound = ["-i", plan.get("original") or plan["source"], "-map", "0:v", "-map", "1:a", "-shortest"] \
        if plan.get("final_sound", "result") == "source" else ["-map", "0:v", "-map", "0:a?"]
    size = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350), "3:4": (1080, 1440),
            "4:3": (1440, 1080)}.get(plan.get("aspect_ratio", "9:16"))
    fit = (f"scale={size[0]}:{size[1]}:force_original_aspect_ratio=increase:flags=lanczos,crop={size[0]}:{size[1]}"
           if size else "scale=1080:-2:flags=lanczos")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", res, *sound, "-vf", f"{fit},setsar=1,format=yuv420p",
                    "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-c:a", "aac", "-b:a", "192k", stage], check=True)
    final = os.path.join(work, "final.mp4")
    if plan.get("text"):
        subprocess.run([sys.executable, os.path.join(HERE, "overlay_text.py"), stage, plan["text"], final], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", stage, "-c", "copy", "-movflags", "+faststart", final], check=True)
    os.remove(stage)
    orig = plan.get("original") or plan["source"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", orig, "-i", final, "-filter_complex",
                    "[0:v]scale=540:960,setsar=1[a];[1:v]scale=540:960,setsar=1[b];[a][b]hstack", "-map", "1:a?",
                    "-shortest", "-c:v", "libx264", "-crf", "20", "-c:a", "aac", os.path.join(work, "compare.mp4")], check=True)
    print(json.dumps({"final": final, "compare": os.path.join(work, "compare.mp4")}))


def data_url(img, size=1024):
    from PIL import Image
    im = (Image.open(img) if isinstance(img, str) else img).convert("RGB")
    im.thumbnail((size, size))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def ask_json(vlm, content, max_tokens=900):
    """One vision call on TikiAPI; the answer's JSON (a fenced block is fine) and the call's cost."""
    r = tiki.call("POST", "/chat/completions", {"model": vlm, "messages": [{"role": "user", "content": content}],
                                                "max_tokens": max_tokens})
    text = r["choices"][0]["message"]["content"] or ""
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    raw = text[min(starts):] if starts else text
    try:
        return json.JSONDecoder().raw_decode(raw)[0], (r.get("usage") or {}).get("cost")
    except ValueError:
        return {"unparsed": text}, (r.get("usage") or {}).get("cost")


def motion_curve(video, fps=12, width=64):
    """How much the picture changes from frame to frame, normalised: the ducks, turns and gestures as a curve."""
    import numpy as np
    ww, hh = [int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                               "stream=width,height", "-of", "csv=p=0", video], capture_output=True,
                                              text=True, check=True).stdout.strip().splitlines()[0].split(",")[:2]]
    h = int(round(width * hh / ww / 2)) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale={width}:{h},format=gray", "-f",
                          "rawvideo", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (width * h)
    f = np.frombuffer(raw, np.uint8)[:n * width * h].reshape(n, h, width).astype(np.float32)
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
    return (d - d.mean()) / (d.std() + 1e-6)


def sync(source, result, fps=12):
    """Does the remake move when the source moves? The correlation of the two motion curves over the whole clip and per
    2-second window. Measured 2026-12: a swap of the original 0.84, Seedance with the original as video 1 0.86, a
    model that re-plays the action from a reference 0.18 and -0.04 (the joke was lost). Below 0.5 is a fail."""
    import numpy as np
    x, y = motion_curve(source, fps), motion_curve(result, fps)
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    whole = float(np.corrcoef(x, y)[0, 1])
    windows = []
    for st in range(0, max(1, n - fps), fps):
        e = min(n, st + 2 * fps)
        if e - st >= fps:
            windows.append({"from": round(st / fps, 1), "to": round(e / fps, 1),
                            "sync": round(float(np.corrcoef(x[st:e], y[st:e])[0, 1]), 2)})
    verdict = "ok" if whole >= 0.75 else "look closely" if whole >= 0.5 else "fail: the motion is re-played, not copied"
    return {"whole": round(whole, 2), "verdict": verdict, "drifts": [w for w in windows if w["sync"] < 0.3],
            "windows": windows}


def check(work, vlm=None):
    """The source above the remake at every second and every must-keep moment: today's failures (a pose that changed,
    a garment added, a mouth singing to the music, a wider place) show only next to the source."""
    from PIL import Image, ImageDraw
    plan = load(work)
    final = os.path.join(work, "final.mp4") if os.path.exists(os.path.join(work, "final.mp4")) else os.path.join(work, "result.mp4")
    orig = plan.get("original") or plan["source"]
    dur = min(duration(final), duration(orig))
    times = sorted({round(t, 2) for t in [x * 1.0 for x in range(int(dur) + 1)] +
                    [(m["from"] + m["to"]) / 2 for m in plan.get("moments", [])] if t < dur - 0.05})
    pairs = []
    for t in times:
        col = []
        for v, tag in ((orig, "src"), (final, "new")):
            fp = os.path.join(work, f"_c{tag}{t:.2f}.jpg")
            frame(v, t, fp, 240)
            im = Image.open(fp).convert("RGB")
            im.load()
            os.remove(fp)
            ImageDraw.Draw(im).text((6, 4), f"{tag} {t:.1f}s", fill="yellow")
            col.append(im)
        pairs.append(col)
    w, h = pairs[0][0].size
    per_row = 8
    rows = -(-len(pairs) // per_row)
    sheet = Image.new("RGB", (min(len(pairs), per_row) * w, rows * 2 * h + (rows - 1) * 12), "black")
    for i, (a, b) in enumerate(pairs):
        x, y = (i % per_row) * w, (i // per_row) * (2 * h + 12)
        sheet.paste(a, (x, y))
        sheet.paste(b.resize((w, h)), (x, y + h))
    sp = os.path.join(work, "check_sheet.jpg")
    sheet.save(sp, quality=85)
    out = {"sheet": sp, "times": times, "sync": sync(plan["source"], os.path.join(work, "result.mp4")
                                                         if os.path.exists(os.path.join(work, "result.mp4")) else final)}
    if vlm:
        moments = "\n".join(f"- {m['from']}-{m['to']} s: {m['what']}" for m in plan.get("moments", [])) or "- none listed"
        ask = (f"Image 1 is a check sheet: in each pair the source video's frame ('src') is above the remake's frame "
               f"('new') at the same second. Image 2 is the character card of {plan['character']['name']}. Answer only "
               f"JSON with keys identity, pose_and_motion, camera, clothes, mouth, place, text, moments, verdict "
               f"('pass' or 'fail'), notes. identity: is 'new' the card's person in every frame. pose_and_motion: does "
               f"'new' have the same pose and movement as 'src' at each second (lying stays lying, the same arm up), list "
               f"the seconds that differ. camera: same distance and crop as 'src', or wider/closer. clothes: the plan "
               f"wants '{plan['outfit']}'; list any garment in 'new' that 'src' does not have (shorts, a jacket, a loose "
               f"top) and any skin covered that is bare in 'src'. mouth: does the 'new' mouth do what the 'src' mouth "
               f"does, or does it sing or talk where 'src' does not. place: does every 'new' frame read as "
               f"'{plan.get('geo', 'us')}' and stay the same place; list anything foreign. text: any letters in 'new' "
               f"apart from brand or team logos and the plan's own captions. moments: for each line below, is it visible "
               f"at its time:\n{moments}")
        content = [{"type": "text", "text": ask}, {"type": "image_url", "image_url": {"url": data_url(sp, 2000)}}]
        if not plan["card"].startswith("http"):
            content.append({"type": "image_url", "image_url": {"url": data_url(plan["card"])}})
        out["vlm"], out["vlm_cost"] = ask_json(vlm, content)
    json.dump(out, open(os.path.join(work, "check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log = os.path.join(os.path.dirname(os.path.abspath(work)), "remake_log.jsonl")
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "work": os.path.abspath(work),
                            "geo": plan.get("geo"), "model": plan.get("model"), "vlm": out.get("vlm")},
                           ensure_ascii=False) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


def text_segments(video, box, dark=False, min_len=0.4):
    """Where the burned-in text in the box changes: [(start, end, ink share)]. Text pixels are near-white (or near-black
    with --dark) and stay still while the text is up; a moving bright background does not. So: cut where the ink jumps,
    keep per piece only the pixels that are ink in 90% of its frames, and merge neighbours whose still ink is the same."""
    import numpy as np
    x0, y0, x1, y1 = box
    x0, y0 = x0 - x0 % 2, y0 - y0 % 2                     # ffmpeg crops yuv420 video to even sizes: read what it gives
    w, h = (x1 - x0) - (x1 - x0) % 2, (y1 - y0) - (y1 - y0) % 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"crop={w}:{h}:{x0}:{y0},format=gray", "-f",
                          "rawvideo", "-"], capture_output=True, check=True).stdout
    fps_s = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                            "-of", "csv=p=0", video], capture_output=True, text=True, check=True).stdout
    num, den = (fps_s.strip().splitlines()[0].strip(", ").split("/") + ["1"])[:2]
    fps = float(num) / float(den or 1)
    n = len(raw) // (w * h)
    ink = ((np.frombuffer(raw, np.uint8)[:n * w * h].reshape(n, h, w) < 40) if dark else
           (np.frombuffer(raw, np.uint8)[:n * w * h].reshape(n, h, w) > 235))
    d = np.array([0.0] + [np.abs(ink[i].astype(np.int8) - ink[i - 1].astype(np.int8)).mean() for i in range(1, n)])
    jump = max(0.05, float(np.median(d)) * 6)
    cuts = [0]
    for i in range(1, n):
        if d[i] > jump and (i - cuts[-1]) / fps >= min_len:
            cuts.append(i)
    cuts.append(n)
    pieces = []
    for a, b in zip(cuts, cuts[1:]):
        still = ink[a:b].mean(axis=0) >= 0.9
        if pieces:
            pa, pb, ps = pieces[-1]
            inter, union = (still & ps).sum(), (still | ps).sum()
            if union and inter / union > 0.6:      # the same caption: the background moved, not the text
                pieces[-1] = (pa, b, ink[pa:b].mean(axis=0) >= 0.9)
                continue
        pieces.append((a, b, still))
    segs = [(round(a / fps, 3), round(b / fps, 3), float(st.mean())) for a, b, st in pieces if st.mean() > 0.004]
    return segs, fps


def read_text(work, box, vlm, dark=False, style="label"):
    """Draft work/text.json: the source's text, segment by segment, read and translated by a vision model."""
    from PIL import Image
    plan = load(work)
    orig = plan.get("original") or plan["source"]
    prof = json.load(open(os.path.join(GEO_DIR, f"{plan.get('geo', 'us')}.json"), encoding="utf-8"))
    lang = prof.get("text_language", "English")
    segs, _ = text_segments(orig, box, dark)
    if not segs:
        raise SystemExit("no text found in that box")
    x0, y0, x1, y1 = box
    pad = (y1 - y0)
    crops = []
    for a, b, _ in segs:
        fp = os.path.join(work, "_t.png")
        frame(orig, (a + b) / 2, fp)
        im = Image.open(fp).convert("RGB")
        crops.append(im.crop((max(0, x0 - pad), max(0, y0 - 2 * pad), min(im.width, x1 + pad), min(im.height, y1 + 2 * pad))))
        H = im.height
        os.remove(fp)
    ask = (f"Each image is a crop of a vertical video around its on-screen caption, in order. For each image give the "
           f"exact caption: its lines as shown, emoji kept, then the same lines translated into {lang} (unchanged if they "
           f"already are), short and natural, keeping the joke. Answer only JSON: "
           f'{{"captions": [{{"source": ["line", ...], "lines": ["line in {lang}", ...]}}, ...]}} with one entry per image.')
    content = [{"type": "text", "text": ask}] + [{"type": "image_url", "image_url": {"url": data_url(c, 900)}} for c in crops]
    if len(crops) > 12:
        raise SystemExit(f"{len(crops)} caption changes found: check the box (erase_text.py find) or write text.json by hand")
    got, cost = ask_json(vlm, content, 400 + 150 * len(crops))
    caps = got.get("captions") if isinstance(got, dict) else None
    if not caps or len(caps) != len(segs):
        raise SystemExit(f"could not read the captions: {json.dumps(got, ensure_ascii=False)[:400]}")
    size = round(min(0.05, max(0.022, (y1 - y0) / H * 0.55 / max(1, len(caps[0].get("lines") or [1])))), 3)
    blocks = [{"lines": c["lines"], "source": c.get("source"), "start": a, "end": b,
               "center_y": round((y0 + y1) / 2 / H, 3), "size": size, "style": style}
              for (a, b, _), c in zip(segs, caps)]
    blocks[-1]["end"] = round(duration(orig) + 0.1, 3)
    out = os.path.join(work, "text.json")
    json.dump(blocks, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"text": out, "blocks": blocks, "cost": cost}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["prompt", "dryrun", "text", "order", "finish", "check"])
    ap.add_argument("work")
    ap.add_argument("--vlm", help="a text model on TikiAPI that reads images (check, text)")
    ap.add_argument("--box", help="text: x0,y0,x1,y1 of the caption in source pixels (erase_text.py find prints it)")
    ap.add_argument("--dark", action="store_true", help="text: dark letters instead of white")
    ap.add_argument("--style", default="label", help="text: label | outline | shadow | plain-dark, unlike the source's")
    a = ap.parse_args()
    if a.mode == "prompt":
        print(build_prompt(load(a.work)))
    elif a.mode == "dryrun":
        dryrun(a.work)
    elif a.mode == "text":
        if not (a.box and a.vlm):
            sys.exit("text needs --box and --vlm")
        read_text(a.work, [int(v) for v in a.box.split(",")], a.vlm, a.dark, a.style)
    elif a.mode == "order":
        order(a.work)
    elif a.mode == "finish":
        finish(a.work)
    else:
        check(a.work, a.vlm)


if __name__ == "__main__":
    main()
