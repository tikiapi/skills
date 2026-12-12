"""The remake itself, from work/plan.json (format: references/plan-format.md).

    python remake.py prompt work/     the Seedance prompt built from the plan, printed
    python remake.py card   work/     a character sheet (plan "card") cut into work/face.png and work/body.png, the two
                                      pictures the order takes (plan "face", "body")
    python remake.py grid   work/ --target source|face|body [--preset light|close|full] [--cols N --rows N --width PX]
                                      a plain grid over a refused reference → work/<name>_grid.png|mp4 (plan "grid": true)
    python remake.py keyframes work/ [--at 0,1.5,3.5] [--image-model nano-banana-3]
                                      key frames for a reel where one sheet blends the face: the source's own frame at
                                      each second (key_src_<t>.png) and, with --image-model, the same frame with the
                                      character in it (key_<t>.png, one picture order each); writes plan "keyframes"
    python remake.py lint   work/     the plan and its prompt checked for what makes a remake drift (free, no uploads)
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
import re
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
    for k in ("source", "original", "sound", "voice", "card", "face", "body", "text"):
        if plan.get(k):
            plan[k] = path(plan[k])
    for pl in plan.get("places") or []:
        pl["image"] = path(pl["image"])
    for kf in plan.get("keyframes") or []:
        kf["image"] = path(kf["image"])
    plan["keyframes"] = sorted(plan.get("keyframes") or [], key=lambda k: k["at"])
    return plan


def fmt(t):
    return f"{t:g}"


COUNTRY_ZH = {"us": "美国", "gb": "英国", "de": "德国", "fr": "法国", "es": "西班牙", "mx": "墨西哥", "br": "巴西"}


def character_pictures(plan):
    """The character's pictures as sent, in order. One sheet (plan "card") by default: the run that gave the character's
    own face (0.67 to the card, 0.52 to the source person) had one sheet; "character_pictures": "pair" sends the head
    close-up and the full-length view cut from it (`remake.py card`) as two pictures."""
    if plan.get("pictures"):
        return None
    how = plan.get("character_pictures") or ("sheet" if plan.get("card") else "pair")
    return [plan["card"]] if how == "sheet" else [plan["face"], plan["body"]]


def sent_pictures(plan):
    """Every picture of the order, in the order it is sent. With "keyframes": the key frames by time, then the face
    close-up if the plan has one. Without: the character's pictures, then the places."""
    if plan.get("keyframes"):
        return [k["image"] for k in plan["keyframes"]] + ([plan["face"]] if plan.get("face") else [])
    return (character_pictures(plan) or []) + [p["image"] for p in plan.get("places") or []]


def keyframe_prompt(plan):
    """The order with key frames (2026-12-12, the reel where the source woman was the character's own type: motion sync
    0.84 and the character's face 0.71, against 0.75 / 0.67 with one sheet and 0.59 / 0.62 with a skeleton video).
    Each key frame is the source's own frame at that second with the person, and the place, already replaced. The
    pictures carry the look and the poses; the prompt names no action at all (an action written in words is acted out
    on top of the source's own)."""
    ks = plan["keyframes"]
    n = len(ks)
    times = "、".join(f"{fmt(k['at'])}秒" for k in ks)
    lines = ["对视频1做人物替换编辑（Character swap edit of @视频1）：成片的时长、镜头、取景和节奏与视频1完全一致。",
             f"图片1到图片{n}按顺序是关键帧，对应的时间是：{times}。每一张关键帧就是视频1在那一刻的画面，只是人物和房间已经替换好了。"
             f"整段视频从头到尾都是关键帧里的这个人物、这身衣服和这个场景。"
             + (f"图片{n + 1}是这个人物的面部特写。" if plan.get("face") else ""),
             "图片只提供人物的外貌、衣服和场景。视频1提供动作、表情、手势、节奏、互动、运镜和取景。"
             "尽可能忠实地保留视频1的原始表演，时间与视频1对齐，不要加入新的动作和新的场景元素。"]
    others = plan.get("others")
    if others:
        lines.append("视频1中的其他人保持不变。" if others == "keep" else others.rstrip("。") + "。")
    if plan.get("voice"):
        lines.append("声音使用音频1，保持不变；口型跟随音频1。")
    elif keeps_sound(plan):
        lines.append("保留视频1的原始声音，人物的口型与视频1中的说话声逐字同步。")
    lines.append(plan.get("look_line") or "真实手机实拍质感，自然光，画面中没有字幕和文字。")
    return "\n".join(lines)


def keeps_sound(plan):
    """Video 1 goes with its own sound unless the plan mutes it or brings a new voice: the model then hears the speech
    and the prompt asks for lips in sync with it."""
    return not plan.get("voice") and not plan.get("mute_source", False)


def swap_prompt(plan, who, places):
    """The order as a full replacement of the person (the form of the run that gave the character's own face,
    2026-12-12): what each picture is, a plain list of what must not stay from the source person, the source's own
    sound for the lips, the same clothes in new colours, the place from a picture."""
    ch = plan.get("character") or {}
    pair = len(character_pictures(plan) or [1]) == 2
    pics = "图片1和图片2" if pair else "图片1"
    look = f"：{ch['look']}" if ch.get("look") else ""
    marks = "".join(f"{who}的{m.rstrip('。')}：新人物的这个位置是干净的皮肤。" for m in plan.get("source_marks") or [])
    lines = [(f"把{who}完全替换为图片1和图片2中的人物：图片1是面部特写，图片2是全身照，是同一个人。" if pair else
              f"把{who}完全替换为图片1中的人物。图片1是这个人物的设定图：面部特写和全身照，都是同一个人。"),
             f"新人物的脸型、下颌、鼻子、眼睛、眉毛、发际线、发型、肤色、年龄、皱纹和身材比例在每一帧都与{pics}一致{look}。"
             f"不保留{who}的任何面部特征、发型和体型，新人物与{who}完全不像。这不是只换脸，而是整个人重新生成。"
             f"{marks}新人物的皮肤干净，手臂、手和身体上没有任何纹身、痣和印记。"]
    move = "保留视频1的全部动作、表情、手势、节奏、镜头和剪辑，逐秒对应，不重新表演。"
    if plan.get("voice"):
        lines.append("声音使用音频1，保持不变；口型跟随音频1。" + move)
    elif keeps_sound(plan):
        lines.append("保留视频1的原始声音，新人物的口型与视频1的声音逐字同步。" + move)
    else:
        lines.append(move)
    others = plan.get("others", "keep")
    if others:
        lines.append("视频1中的其他人保持不变。" if others == "keep" else others.rstrip("。") + "。")
    lines.append(f"衣服的款式、长度和裸露的皮肤与视频1相同，不使用图片中的衣服，只改颜色：{plan['recolour'].rstrip('。')}。")
    first = 3 if pair else 2
    if (plan.get("place_mode") or "picture") == "picture" and places:
        parts = []
        for n, pl in enumerate(places, start=first):
            when = pl.get("when") or (f"{fmt(pl['from'])}-{fmt(pl['to'])}秒" if len(places) > 1 else "")
            parts.append(f"{when}场景替换为图片{n}")
        same = f"：{plan['place_summary'].rstrip('。')}" if plan.get("place_summary") else ""
        lines.append(f"{'；'.join(parts)}{same}。人物所在的位置、镜头的距离和角度与视频1相同。")
    elif (plan.get("place_mode") or "picture") == "prompt":
        country = plan.get("country") or COUNTRY_ZH.get(plan.get("geo", "us"), "美国")
        lines.append(f"重新布置视频1的整个场景，让它看起来是在{country}的另一个地方拍的：人物碰到的表面和物体换成{country}常见的"
                     f"另一种款式、材质和颜色，位置、形状和大小不变；窗外和身后的景色换成{country}的街道、住宅或自然风光。")
    for m in plan.get("moments", []):
        lines.append(m if isinstance(m, str) else f"{fmt(m['from'])}-{fmt(m['to'])}秒：{m['what']}")
    if plan.get("grid"):
        lines.append("参考素材上的白色网格线只是遮挡标记：成片中没有任何网格线和叠加层，画面干净。")
    lines.append(plan.get("look_line") or "真实手机实拍质感，自然光，画面中没有字幕和文字。")
    return "\n".join(lines)


def build_prompt(plan):
    """The order as a video EDIT, in Chinese (Seedance picks the task by the prompt's words: 编辑 / 替换 keep this very
    video and change what is named; "reference" wording re-shoots it loosely). Proven on the same reel, 2026-12-11:
    motion sync 0.84 with the character's face, where the "motion reference only" prompt blended the face.
    The plan's own words (source_person, look, recolour, places[].summary, moments) go in as written: write them in
    Chinese. Nothing that stays the same is named: a garment named wrongly ("shorts" for a skirt) is drawn as named."""
    ch = plan.get("character") or {}
    who = plan.get("source_person") or "视频1中的人物"
    country = plan.get("country") or COUNTRY_ZH.get(plan.get("geo", "us"), "美国")
    places = plan.get("places") or []
    mode = plan.get("place_mode") or "picture"
    look = f"、{ch['look']}都与图片1一致" if ch.get("look") else "都与图片1一致"
    if plan.get("prompt"):
        return plan["prompt"]
    if plan.get("keyframes"):
        return keyframe_prompt(plan)
    if plan.get("task") == "motion":
        return motion_prompt(plan, who, look, places)
    if plan.get("task") != "edit":   # the default since 2026-12-12; "edit" keeps the older wording below
        return swap_prompt(plan, who, places)
    lines = ["编辑视频1。",
             f"把{who}替换为图片1和图片2中的人物：面部严格使用图片1，脸型、五官、年龄、皱纹{look}；身材和体型使用图片2。"
             f"这个人物穿{who}身上的同一套衣服，每一件的款式、长度和裸露的皮肤完全不变，只改颜色：{plan['recolour'].rstrip('。')}。"]
    if mode == "picture":
        parts = []
        for n, pl in enumerate(places, start=3):
            when = pl.get("when") or (f"{fmt(pl['from'])}-{fmt(pl['to'])}秒" if len(places) > 1 else "")
            parts.append(f"{when}替换为图片{n}" if when else f"替换为图片{n}")
        same = f"全程是同一个地方：{plan['place_summary'].rstrip('。')}。" if plan.get("place_summary") else ""
        lines.append(f"把视频1的环境和窗外的景色替换为另一个地方：{'；'.join(parts)}。每个表面的位置、形状和大小不变。{same}")
    else:
        lines.append(
            f"重新布置视频1的整个场景，让它看起来是在{country}的另一个地方拍的，不能让人认出是原来的地方。"
            f"场景指画面中除了人物、人物的衣服和人物手里的东西以外的一切，分三层替换：\n"
            f"近处：人物坐着、靠着、碰到的所有表面和物体（座椅、家具、墙面、地面、顶棚、门窗、内饰）都换成另一种款式、材质和颜色，"
            f"是{country}常见的样式；每个表面的位置、形状和大小不变，人物和它们的接触关系不变。\n"
            f"远处：窗外和人物身后的景色换成{country}的街道、住宅或自然风光。\n"
            f"细节：在不挡住人物、不影响动作的位置，加上几件{country}日常生活里常见的小物件。")
    others = plan.get("others", "keep")
    keep = "视频1中的其他人保持不变。" if others == "keep" else (others.rstrip("。") + "。" if others else "")
    lines.append(f"{keep}所有人的动作、表情、口型、手势，镜头运动、剪辑点和节奏都保持不变，与视频1逐秒一致。")
    for m in plan.get("moments", []):
        lines.append(m if isinstance(m, str) else f"{fmt(m['from'])}-{fmt(m['to'])}秒：{m['what']}")
    if plan.get("voice"):
        lines.append("声音使用音频1，保持不变；口型跟随音频1。")
    if plan.get("grid"):
        lines.append("参考素材上的白色网格线只是遮挡标记：成片中没有任何网格线和叠加层，画面干净。")
    lines.append(plan.get("look_line") or "真实手机实拍质感，自然光，画面中没有字幕和文字。")
    return "\n".join(lines)


def motion_prompt(plan, who, look, places):
    """The order as a motion transfer (Seedance's motion-control task: "your character, from a picture, performs the
    same movements, gestures and camera motion as the video"). In an edit the video itself carries the subject's
    identity, so a source person of the character's own type keeps her face; here the video gives the motion only and
    the person is the one in the pictures."""
    lines = [f"严格参考视频1的人物动作、表情、口型、手势和运镜，动作的顺序、节奏和时长与视频1保持一致，逐秒对应。",
             f"执行这些动作的人物是图片1和图片2中的人物：面部严格使用图片1（大头照），脸型、五官、年龄、皱纹{look}；"
             f"身材和体型使用图片2（全身照）。{who}只提供动作，不提供长相。",
             f"这个人物穿的衣服款式、长度和裸露的皮肤与{who}的相同，颜色不同：{plan['recolour'].rstrip('。')}。"]
    if places:
        parts = []
        for n, pl in enumerate(places, start=3):
            when = pl.get("when") or ""
            parts.append(f"{when}场景是图片{n}")
        same = f"：{plan['place_summary'].rstrip('。')}" if plan.get("place_summary") else ""
        lines.append(f"{'；'.join(parts)}{same}。人物所在的位置、镜头的距离和角度与视频1相同。")
    others = plan.get("others", "keep")
    if others and others != "keep":
        lines.append(others.rstrip("。") + "。")
    for m in plan.get("moments", []):
        lines.append(m if isinstance(m, str) else f"{fmt(m['from'])}-{fmt(m['to'])}秒：{m['what']}")
    lines.append(plan.get("look_line") or "真实手机实拍质感，自然光，画面中没有字幕和文字。")
    return "\n".join(lines)


def lint(plan, prompt, work=None):
    """What goes wrong before a cent is spent, each one seen on a paid clip. Returns (errors, warnings)."""
    err, warn = [], []
    places = plan.get("places") or []
    keys = plan.get("keyframes") or []
    how = plan.get("character_pictures") or ("sheet" if plan.get("card") else "pair")
    for k in (() if keys else ("card",) if how == "sheet" else ("face", "body")):
        if not plan.get(k):
            err.append(f"the plan has no \"{k}\": the character goes as one sheet (\"card\", see references/character-card.md) "
                       f"or, with \"character_pictures\": \"pair\", as a head close-up and a full-length view "
                       f"(`remake.py card` cuts both from a sheet)")
    files = sent_pictures(plan) if keys else (
        [plan.get("card")] if how == "sheet" else [plan.get("face"), plan.get("body")]) + [p["image"] for p in places]
    if keys:
        for k in keys:
            if not k["image"].startswith("http") and not os.path.exists(k["image"]):
                err.append(f"key frame {os.path.basename(k['image'])} isn't there: make it first (`remake.py keyframes`)")
        if len(keys) < 2:
            warn.append("one key frame only: it works as a first frame. A talking close-up needs one every 1-2 s")
        gaps = [round(b["at"] - a["at"], 1) for a, b in zip(keys, keys[1:])]
        if gaps and max(gaps) > 3.5:
            warn.append(f"{max(gaps)} s between two key frames: put one where a gesture starts or ends in that stretch")
    seen = {}
    for i, f in enumerate(files):
        if not f or f.startswith("http") or not os.path.exists(f):
            continue
        h = hashlib.sha256(open(f, "rb").read()).hexdigest()
        if h in seen:
            err.append(f"image {i + 1} is the same file as image {seen[h] + 1}")
        seen.setdefault(h, i)
    for i, f in enumerate(files):
        if f and not f.startswith("http") and os.path.exists(f):
            from PIL import Image
            w, h = Image.open(f).size
            if not 0.4 <= w / h <= 2.5:
                err.append(f"image {i + 1} is {w}x{h}: the model takes pictures 0.4 to 2.5 wide for their height; pad or crop it")
    if keys:
        pass   # the key frames already wear the clothes in their new colours and stand in the new place
    elif not plan.get("recolour"):
        err.append("the plan has no \"recolour\": the new colours, by position (\"上身的衣服改为藏青色，下身的衣服改为卡其色\")")
    elif re.search(r"[A-Za-z]{3,}", plan["recolour"] + (plan.get("source_person") or "")):
        warn.append("recolour / source_person are not in Chinese: the tested prompt is Chinese throughout")
    for word in ("短裤", "裙", "裤", "shorts", "skirt", "dress", "连衣裙", "上衣", "T恤"):
        if word in (plan.get("recolour") or ""):
            warn.append(f"recolour names a garment (\"{word}\"): name positions only (上身 / 下身). A skirt called shorts was "
                        f"drawn as shorts and broke the reel's joke")
            break
    mode = plan.get("place_mode") or "picture"
    if mode == "picture" and not places and not keys:
        err.append("the plan has no places[]: draw the place as a strict restyle of the source's own frame (`place.py make`), "
                   "one picture per camera angle. This is the mode that kept the motion 1:1 (sync 0.84)")
    if mode == "prompt":
        warn.append("place_mode is prompt: on three reels the scene was re-shot and the motion re-played (sync 0.42, 0.41, "
                    "-0.19 against 0.79-0.90 before). Use it only when the place matters more than the motion")
    if re.search(r"牛仔|皮革|丝绸|蕾丝|denim|leather|lace|silk", plan.get("recolour") or "", re.I):
        warn.append("recolour names a material (denim, leather): it is drawn as that material. Name plain colours only")
    if keeps_sound(plan):
        warn.append("video 1 goes with its own sound (the lips follow it). A commercial music track inside it was refused "
                    "for copyright on a line that took the same reel muted: for a reel with music set \"mute_source\": true")
    if not plan.get("source_marks"):
        warn.append("no \"source_marks\": look at the source person's bare skin first. Tattoos, scars and jewellery stay on "
                    "the new person unless the prompt names where they are (\"右前臂内侧有纹身\"), and may stay even then")
    if keys:
        warn.append("key frames don't remove the source person's tattoos and jewellery: on the paid run small wrist and "
                    "forearm tattoos stayed although every key frame had clean arms. Not solved yet")
    if plan.get("line"):
        warn.append("the plan pins a line: leave it out, the server picks the cheapest line that takes this order")
    try:
        prof = json.load(open(os.path.join(GEO_DIR, f"{plan.get('geo', 'us')}.json"), encoding="utf-8"))
        named = [b for b in prof.get("brands", []) if b.lower() in prompt.lower()]
    except (OSError, ValueError):
        named = []
    if named:
        warn.append(f"brands named in the prompt ({', '.join(named[:6])}): lines refuse them; keep them in pictures only")
    return err, warn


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
    want = int(plan.get("duration") or max(4, int(src + 0.1)))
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
    n_img = len(sent_pictures(plan))
    if n_img > (c.get("max_reference_images") or 0):
        bad.append(f"{n_img} pictures, {model} takes {c.get('max_reference_images')}")
    if "reference" not in (c.get("image_modes") or ["reference"]):
        bad.append(f"{model} has no reference mode")
    if plan.get("voice"):
        if (c.get("max_reference_audios") or 0) < 1:
            bad.append(f"{model} takes no reference audio")
        elif c.get("max_reference_audio_seconds") and duration(plan["voice"]) > c["max_reference_audio_seconds"] + 0.5:
            bad.append(f"the voice track is longer than {model}'s {c['max_reference_audio_seconds']} s: trim it")
    return bad, c


def video_one(work, plan):
    """Video 1 as it is sent: with its own sound, so the model hears the speech the lips must follow. Muted with
    "mute_source": true (a commercial track inside the video was refused for copyright where the same reel passed
    muted) or when the plan brings a new voice; `finish` lays the source's own track back either way."""
    if plan["source"].startswith("http") or keeps_sound(plan):
        return plan["source"]
    out = os.path.join(work, "_video1_muted.mp4")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(plan["source"]):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", plan["source"], "-an", "-c:v", "copy", out], check=True)
    return out


def clip_seconds(source):
    """The order's length for a source: its whole seconds, never more. An edit keeps the source's own timing; asking for
    13 s of a 12.1 s reel made the model stretch and re-time it (the close-up of second 3 came at second 6)."""
    d = duration(source)
    return max(4, int(d + 0.1))


def fitted(work, path, long_side):
    """A picture no larger than the result (the model's own guide: bigger references add artefacts)."""
    from PIL import Image
    if path.startswith("http"):
        return path
    im = Image.open(path).convert("RGB")
    if max(im.size) <= long_side:
        return path
    k = long_side / max(im.size)
    os.makedirs(os.path.join(work, "_send"), exist_ok=True)
    out = os.path.join(work, "_send", os.path.splitext(os.path.basename(path))[0] + ".png")
    im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(out)
    return out


def dryrun(work):
    plan = load(work)
    errors, warnings = lint(plan, build_prompt(plan), work)
    if errors:
        raise SystemExit("The plan isn't ready:\n- " + "\n- ".join(errors))
    bad, caps = limits(plan)
    if bad:
        raise SystemExit("The plan doesn't fit the model:\n- " + "\n- ".join(bad))
    side = {"480p": 854, "720p": 1280, "1080p": 1920}.get(plan.get("resolution", "720p"), 1280)
    pictures = sent_pictures(plan)
    if plan.get("pictures"):   # a test of another picture set: the plan lists the files itself, in order
        pictures = [os.path.join(work, f) for f in plan["pictures"]]
    with_sound = keeps_sound(plan)
    body = {"model": plan.get("model", "seedance-2.5"), "resolution": plan.get("resolution", "720p"),
            "aspect_ratio": plan.get("aspect_ratio", "9:16"),
            "duration": int(plan.get("duration") or clip_seconds(plan["source"])),
            "audio": bool(plan.get("voice")) or with_sound, "image_mode": "reference",
            "prompt": build_prompt(plan),
            "images": [cached_upload(work, fitted(work, f, side)) for f in pictures],
            "videos": [cached_upload(work, video_one(work, plan))]}
    if plan.get("voice"):
        body["audios"] = [cached_upload(work, plan["voice"])]
    if plan.get("line"):   # a line tester's own pick: the order runs on that line only
        body["line"] = plan["line"]
    try:
        price = tiki.estimate(body)
    except Exception as e:   # a model that always makes sound: ask for it, `finish` replaces the track anyway
        if "audio" not in str(e):
            raise
        body["audio"] = True
        price = tiki.estimate(body)
    json.dump({"body": body, "estimate": price, "at": time.strftime("%Y-%m-%d %H:%M")},
              open(os.path.join(work, "dryrun.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    money = price.get("price_usd") or price.get("price") or price
    mode = plan.get("place_mode") or "picture"
    md = [f"# Dry run — {time.strftime('%Y-%m-%d %H:%M')}", "",
          f"- model `{body['model']}`, {body['resolution']}, {body['aspect_ratio']}, {body['duration']} s; no line pinned: "
          f"the server goes from the cheapest line that takes the order",
          "- place: in the key frames" if plan.get("keyframes") else f"- place: by {mode}",
          f"- video 1: {os.path.basename(plan['source'])} ({duration(plan['source']):.2f} s"
          + (", with its own sound)" if with_sound else ", sent muted; `finish` lays the source's sound back)")]
    chars = character_pictures(plan) or []
    if plan.get("pictures"):
        md += [f"- image {i + 1}: {os.path.basename(f)}" for i, f in enumerate(pictures)]
    elif plan.get("keyframes"):
        md += [f"- image {i + 1}: {os.path.basename(k['image'])} (key frame at {fmt(k['at'])} s)" for i, k in enumerate(plan["keyframes"])]
        if plan.get("face"):
            md.append(f"- image {len(plan['keyframes']) + 1}: {os.path.basename(plan['face'])} (the character's face)")
    else:
        md += [f"- image {i + 1}: {os.path.basename(f)} (the character{'' if len(chars) == 1 else ', face' if i == 0 else ', full length'})"
               for i, f in enumerate(chars)]
        md += [f"- image {i + 1 + len(chars)}: {os.path.basename(p['image'])} (place)" for i, p in enumerate(plan.get("places") or [])]
    if plan.get("voice"):
        md.append(f"- audio 1: {os.path.basename(plan['voice'])} (new voice)")
    md += [f"- price: {json.dumps(money)}"]
    if plan.get("keyframes"):
        md += ["- look at every key frame at full size before the order: whole arms, five fingers, the pose of the source's "
               "frame, the same person and the same room in all of them"]
    if warnings:
        md += ["", "## Look at these first", ""] + [f"- {w}" for w in warnings]
    md += ["", "## Prompt", "", "```text", body["prompt"], "```", "",
           "## Check before the order", "",
           "- [ ] the character sheet shows the face large and sharp and the body with bare, clean arms (references/character-card.md)",
           "- [ ] source_marks lists every tattoo, scar and piece of jewellery on the source person's bare skin",
           "- [ ] recolour names positions and colours only, no garment",
           "- [ ] a place picture is a strict restyle of the source's own frame: every outline where it is in the video",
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
    pics = [Image.open(tmp)] + [Image.open(p["image"]) for p in plan.get("places") or []]
    pics += [Image.open(plan[k]) for k in ("face", "body") if plan.get(k) and not plan[k].startswith("http")]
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
    # An order already placed for this video: resume it, never place a second one. Only the video's own orders count:
    # a picture's order left in this file (older versions wrote them here) was once "resumed" and saved as the clip.
    mine = [r for r in (json.loads(l) for l in open(rec, encoding="utf-8") if l.strip())
            if r.get("model") == dr["body"]["model"]] if os.path.exists(rec) else []
    if mine:
        last = mine[-1]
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
        if plan.get("final_sound", "result" if plan.get("voice") else "source") == "source" else ["-map", "0:v", "-map", "0:a?"]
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


FACE_MODELS = {"face_detection_yunet_2023mar.onnx": "face_detection_yunet", "face_recognition_sface_2021dec.onnx": "face_recognition_sface"}


def face_tools():
    """OpenCV's own small face models (YuNet finds, SFace compares), fetched once to ~/.tikiapi-remake/models."""
    import urllib.request
    import cv2
    home = os.path.join(os.path.expanduser("~"), ".tikiapi-remake", "models")
    os.makedirs(home, exist_ok=True)
    for name, folder in FACE_MODELS.items():
        dst = os.path.join(home, name)
        if not os.path.exists(dst) or os.path.getsize(dst) < 100_000:
            urllib.request.urlretrieve(f"https://github.com/opencv/opencv_zoo/raw/main/models/{folder}/{name}", dst)
    det = cv2.FaceDetectorYN.create(os.path.join(home, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.6)
    rec = cv2.FaceRecognizerSF.create(os.path.join(home, "face_recognition_sface_2021dec.onnx"), "")

    def biggest(img):
        det.setInputSize((img.shape[1], img.shape[0]))
        found = det.detect(img)[1]
        return None if found is None else max(found, key=lambda r: r[2] * r[3])

    def vector(img, f):
        import numpy as np
        e = rec.feature(rec.alignCrop(img, f)).flatten()
        return e / (np.linalg.norm(e) + 1e-9)
    return biggest, vector


def video_frames(video, step=0.5, size=(540, 960)):
    import numpy as np
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={1 / step},scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8)[:n * w * h * 3].reshape(n, h, w, 3)


GRID_PRESETS = {   # columns x rows, line width for a 1024 px picture, as the public grid tools for Seedance set them
    "light": (3, 3, 10),     # the lightest that works: start here
    "close": (6, 6, 12),     # a face that fills the frame, or a dark background
    "full": (4, 4, 15),      # a full-length figure
}


def grid(work, target, preset="light", cols=None, rows=None, width=None, colour="white", opacity=1.0):
    """A plain grid over a whole reference, picture or video, for a reference a line refuses as "a real person" although
    the person in it is drawn, rendered or AI-made (the check errs on the safe side), or whose person is replaced in
    the result anyway. A few opaque lines across the whole frame, the same on every frame: not a mesh on the face.
    Use the lightest preset that passes; lines can show in the clip, so the prompt gets "no grid lines" (plan "grid")."""
    plan = load(work)
    src = plan.get(target) if target in ("source", "face", "body") else target
    if not src or src.startswith("http") or not os.path.exists(src):
        raise SystemExit(f"no file for {target}")
    c, r, w = GRID_PRESETS[preset]
    c, r = cols or c, rows or r
    ww, hh = [int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                               "stream=width,height", "-of", "csv=p=0", src], capture_output=True,
                                              text=True, check=True).stdout.strip().splitlines()[0].split(",")[:2]]
    t = width or max(2, round(w * min(ww, hh) / 1024))
    root, ext = os.path.splitext(os.path.basename(src))
    video = ext.lower() in (".mp4", ".mov", ".webm", ".mkv")
    out = os.path.join(work, f"{root}_grid{'.mp4' if video else '.png'}")
    # The outer border is cropped off the drawing: only the inner lines stay, as the tools draw them.
    vf = (f"drawgrid=x=-{t // 2}:y=-{t // 2}:w=iw/{c}:h=ih/{r}:t={t}:c={colour}@{opacity}")
    codec = ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy"] if video else ["-frames:v", "1"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, *codec, out], check=True)
    print(json.dumps({"grid": out, "cells": f"{c}x{r}", "line_px": t, "colour": colour, "opacity": opacity,
                      "next": f"set \"{target}\" to this file and \"grid\": true in plan.json; look at it first"}))


def card_split(work):
    """A character sheet cut into the two pictures the order takes: work/face.png (the biggest face, close) and
    work/body.png (one full-length view, the one whose face is seen most from the front). Look at both: a sheet with
    odd spacing wants the crop by hand."""
    import cv2
    plan = load(work)
    card = cv2.imread(plan["card"])
    det_all = cv2.FaceDetectorYN.create(os.path.join(os.path.expanduser("~"), ".tikiapi-remake", "models",
                                                     "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.6)
    face_tools()   # fetches the models on a first run
    det_all.setInputSize((card.shape[1], card.shape[0]))
    found = det_all.detect(card)[1]
    if found is None:
        raise SystemExit("no face found on the card")
    faces = sorted(found, key=lambda r: -r[2] * r[3])
    x, y, w, h = faces[0][:4]
    cx, cy, r = x + w / 2, y + h / 2, max(w, h) * 0.95
    x0, y0, x1, y1 = (int(max(0, cx - r * 0.8)), int(max(0, cy - r * 1.1)), int(min(card.shape[1], cx + r * 0.8)),
                      int(min(card.shape[0], cy + r * 0.9)))
    out = {"face": os.path.join(work, "face.png")}
    cv2.imwrite(out["face"], cv2.resize(card[y0:y1, x0:x1], (1024, int(1024 * (y1 - y0) / (x1 - x0))),
                                        interpolation=cv2.INTER_LANCZOS4))
    small = [f for f in faces[1:] if f[2] < w * 0.6]
    if small:
        # The frontal view: eyes furthest apart for the face's width (landmarks 4..7 are the two eyes).
        fx, fy, fw, fh = max(small, key=lambda f: abs(f[4] - f[6]) / f[2])[:4]
        bx0, bx1 = int(max(0, fx + fw / 2 - fw * 1.9)), int(min(card.shape[1], fx + fw / 2 + fw * 1.9))
        by0 = int(max(0, fy - fh * 0.9))
        body = card[by0:card.shape[0], bx0:bx1]
        k = 1280 / body.shape[0]
        body = cv2.resize(body, (int(body.shape[1] * k), 1280), interpolation=cv2.INTER_LANCZOS4)
        # Seedance takes pictures 0.4 to 2.5 wide for their height: a lone standing figure is narrower, so the
        # backdrop is carried out to the sides (a line refused a 0.32 picture, 2026-12-11).
        need = int(1280 * 0.5) - body.shape[1]
        if need > 0:
            body = cv2.copyMakeBorder(body, 0, 0, need // 2, need - need // 2, cv2.BORDER_REPLICATE)
        out["body"] = os.path.join(work, "body.png")
        cv2.imwrite(out["body"], body)
    else:
        out["note"] = "no full-length view found on the card: give a full-length picture as \"body\""
    print(json.dumps({**out, "next": "set \"face\" and \"body\" in plan.json and look at both pictures"}))


def identity(card, source, result):
    """Whose face is in the remake: the card's or the source person's. Cosine of face vectors, 0.36 and up is the same
    person. A remake at 0.6 to the card and 0.2 to the source is the character; 0.4 and 0.65 is the source's face with
    the character's hair (seen when the source person is of the character's own type)."""
    import cv2
    import numpy as np
    biggest, vector = face_tools()
    c = cv2.imread(card)
    cf = biggest(c)
    if cf is None:
        return {"error": "no face found on the card"}
    ce = vector(c, cf)
    a, b = video_frames(source), video_frames(result)
    to_card, to_src, worst = [], [], []
    for i in range(min(len(a), len(b))):
        fb = biggest(b[i].copy())
        if fb is None:
            continue
        eb = vector(b[i], fb)
        to_card.append(float(eb @ ce))
        fa = biggest(a[i].copy())
        if fa is not None:
            to_src.append(float(eb @ vector(a[i], fa)))
        if to_card[-1] < 0.36:
            worst.append(round(i * 0.5, 1))
    if not to_card:
        return {"error": "no face found in the remake"}
    tc, ts = float(np.mean(to_card)), float(np.mean(to_src)) if to_src else None
    verdict = ("the character" if tc >= 0.5 and (ts is None or ts < tc - 0.1) else
               "blended with the source person" if ts is not None and ts >= tc - 0.1 and ts >= 0.36 else
               "not the character" if tc < 0.36 else "look closely")
    return {"to_card": round(tc, 2), "to_source": None if ts is None else round(ts, 2), "verdict": verdict,
            "weak_seconds": worst[:20]}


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
    who = plan.get("face") or plan.get("card")
    if who and not who.startswith("http"):
        try:
            out["identity"] = identity(who, orig, final)
        except Exception as e:   # no OpenCV or no network for the models: the sheet still shows the faces
            out["identity"] = {"error": f"not measured: {e}"}
    if vlm:
        moments = "\n".join(f"- {m['from']}-{m['to']} s: {m['what']}" for m in plan.get("moments", [])) or "- none listed"
        ask = (f"Image 1 is a check sheet: in each pair the source video's frame ('src') is above the remake's frame "
               f"('new') at the same second. Image 2 is the character's face ({(plan.get('character') or {}).get('name', 'the character')}). Answer only "
               f"JSON with keys identity, pose_and_motion, camera, clothes, mouth, place, text, moments, verdict "
               f"('pass' or 'fail'), notes. identity: is 'new' the card's person in every frame. pose_and_motion: does "
               f"'new' have the same pose and movement as 'src' at each second (lying stays lying, the same arm up), list "
               f"the seconds that differ. camera: same distance and crop as 'src', or wider/closer. clothes: the plan "
               f"wants the source's own clothes recoloured ({plan.get('recolour', '')}); list any garment in 'new' that 'src' does not have (shorts, a jacket, a loose "
               f"top) and any skin covered that is bare in 'src'. mouth: does the 'new' mouth do what the 'src' mouth "
               f"does, or does it sing or talk where 'src' does not. place: does every 'new' frame read as "
               f"'{plan.get('geo', 'us')}' and stay the same place; list anything foreign. text: any letters in 'new' "
               f"apart from brand or team logos and the plan's own captions. moments: for each line below, is it visible "
               f"at its time:\n{moments}")
        content = [{"type": "text", "text": ask}, {"type": "image_url", "image_url": {"url": data_url(sp, 2000)}}]
        if who and not who.startswith("http"):
            content.append({"type": "image_url", "image_url": {"url": data_url(who)}})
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


def bill(work):
    """What the remake cost: the video order first, then everything else the work used (place pictures, a character
    card, text reading), each with its model, what it is, and what was charged. Reads every *.jsonl order record in the
    folder (orders.jsonl is the video; plan "extra_orders" adds ids made elsewhere) and asks the service for each one:
    a refused or failed order shows as 0."""
    plan = load(work)
    seen, rows = set(), []
    names = sorted(f for f in os.listdir(work) if f.endswith(".jsonl"))
    names.sort(key=lambda f: f != "orders.jsonl")   # the video first
    for name in names:
        for line in open(os.path.join(work, name), encoding="utf-8"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("id") and rec["id"] not in seen:
                seen.add(rec["id"])
                rows.append((name, rec.get("label") or "", rec["id"]))
    for gid in plan.get("extra_orders") or []:
        if gid not in seen:
            seen.add(gid)
            rows.append(("extra", "", gid))
    main_done, lines, total = False, [], 0.0
    for name, label, gid in rows:
        try:
            g = tiki.call("GET", f"/generations/{gid}")
        except SystemExit as e:
            lines.append(("other", f"{gid}: {str(e)[:80]}", 0.0))
            continue
        charged = float(g.get("charged") or 0)
        total += charged
        what = {"video": "video", "image": "picture", "audio": "sound", "text": "text"}.get(g.get("kind"), g.get("kind") or "")
        i = g.get("input") or {}
        shape = " ".join(str(v) for v in (i.get("duration") and f"{i['duration']} s", i.get("resolution")) if v)
        is_main = name == "orders.jsonl" and g.get("kind") == "video" and g.get("status") == "succeeded" and not main_done
        main_done = main_done or is_main
        lines.append(("main" if is_main else "other",
                      f"{g.get('model')} · {what}{' · ' + shape if shape else ''}{' · ' + label if label else ''} · {g.get('status')}", charged))
    md = [f"# Bill — {os.path.basename(os.path.abspath(work))}", "", "## The order", ""]
    md += [f"- {t}: ${c:.2f}" for k, t, c in lines if k == "main"] or ["- no delivered video yet"]
    rest = [(t, c) for k, t, c in lines if k != "main"]
    if rest:
        md += ["", "## What else the work used", ""] + [f"- {t}: ${c:.3f}".rstrip("0").rstrip(".") if c else f"- {t}: $0" for t, c in rest]
        md += ["", f"Other spend: ${sum(c for _, c in rest):.2f}"]
    md += ["", f"**Total: ${total:.2f}**"]
    open(os.path.join(work, "bill.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))


KEYFRAME_PICTURE = (
    "Image 1 is one frame of a phone video. Make exactly the same frame with another person in it: replace {who} of "
    "image 1 completely with the person of {refs}, and change nothing else about the shot. Image 2 is the new person's "
    "face: exactly this face, this hair, these glasses if there are any, this skin.{body} {look}The new person is in "
    "exactly the pose of the person in image 1: the same position and size in the frame, the same lean and head tilt, "
    "the same arms, hands and fingers in the same places, the same open or closed mouth and the same expression of the "
    "moment, the same camera framing. {clothes} Nothing of the person of image 1 stays: not the face, the hair, the "
    "build, the jewellery or the tattoos. Both arms are whole natural arms with complete hands and five fingers each; "
    "an arm that leaves the picture simply goes out through the edge and is never cut short, blurred or ending in a "
    "stump. Clean bare skin, no tattoos anywhere. {place} No blurred band, caption or logo anywhere in the picture. A "
    "real unedited phone video frame, natural light, natural skin texture, no text.")


def keyframe_picture_prompt(plan):
    """The words for one key frame: the source's own frame with only the person (and the place) replaced. In English:
    the three picture models were tried with this text. plan "keyframe_look" says what the eye must find (hair, glasses,
    build) and "keyframe_clothes" the new colours; both are plain English."""
    body = bool(plan.get("body"))
    place = (plan.get("places") or [{}])[0].get("image")
    n_place = 3 + (1 if body else 0)
    return KEYFRAME_PICTURE.format(
        who=plan.get("keyframe_who") or "the person",
        refs="images 2 and 3" if body else "image 2",
        body=" Image 3 is the new person's body: this build and these proportions." if body else "",
        look=(plan["keyframe_look"].rstrip(". ") + ". ") if plan.get("keyframe_look") else "",
        clothes=("The clothes are the garments of image 1, the same cut, length and bare skin, in new colours: "
                 + plan["keyframe_clothes"].rstrip(". ") + ".") if plan.get("keyframe_clothes") else
                "The clothes are the garments of image 1 with the same cut, length and bare skin.",
        place=(f"The room becomes the place of image {n_place}, seen from the same camera position as the room in image 1, "
               f"every surface where it is in image 1." if place else "The room stays exactly as it is in image 1."))


def keyframes(work, at, image_model=None, resolution=None):
    """Key frames for the order. Cuts the source's frame at each second of `at` (key_src_<t>.png). With an image model:
    orders the same frame with the character in it (key_<t>.png) from the source frame, plan "face", plan "body" and
    the first place picture, one order per frame, recorded in keyframes_orders.jsonl, and writes "keyframes" into
    plan.json. Without a model: only the frames and the picture prompt, to make the pictures any other way."""
    plan = load(work)
    raw = json.load(open(os.path.join(work, "plan.json"), encoding="utf-8"))
    times = [float(t) for t in at.split(",")] if at else [float(k["at"]) for k in plan.get("keyframes") or []]
    if not times:
        end = clip_seconds(plan["source"])
        times = [round(t * 2.0, 1) for t in range(int(end // 2) + 1) if t * 2.0 < end - 0.2]
    prompt = keyframe_picture_prompt(plan)
    open(os.path.join(work, "keyframe_prompt.txt"), "w", encoding="utf-8").write(prompt + "\n")
    done = []
    refs = None
    for t in times:
        src = os.path.join(work, f"key_src_{fmt(t)}.png")
        frame(plan["source"], t, src)
        out = os.path.join(work, f"key_{fmt(t)}.png")
        if image_model and not os.path.exists(out):
            if not plan.get("face"):
                raise SystemExit("key frames need plan \"face\": a close-up of the character's face (references/character-card.md)")
            if refs is None:
                place = (plan.get("places") or [{}])[0].get("image")
                refs = [cached_upload(work, f) for f in (plan["face"], plan.get("body"), place) if f]
            res = resolution or ("1K" if image_model.startswith("gpt-image") else "2K")
            tiki.generate({"model": image_model, "resolution": res, "aspect_ratio": plan.get("aspect_ratio", "9:16"),
                           "prompt": prompt, "images": [cached_upload(work, src)] + refs},
                          out, os.path.join(work, "keyframes_orders.jsonl"))
        if os.path.exists(out):
            done.append({"at": t, "image": os.path.basename(out)})
    if done:
        raw["keyframes"] = done
        json.dump(raw, open(os.path.join(work, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"source_frames": [f"key_src_{fmt(t)}.png" for t in times], "keyframes": done,
                      "picture_prompt": "keyframe_prompt.txt",
                      "next": "look at every key frame at full size next to its source frame, then `remake.py dryrun`"
                              if done else "make key_<t>.png for each source frame (the prompt is in keyframe_prompt.txt), "
                                           "or run again with --image-model"}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["prompt", "card", "grid", "keyframes", "lint", "dryrun", "text", "order", "finish", "check", "bill"])
    ap.add_argument("work")
    ap.add_argument("--vlm", help="a text model on TikiAPI that reads images (check, text)")
    ap.add_argument("--box", help="text: x0,y0,x1,y1 of the caption in source pixels (erase_text.py find prints it)")
    ap.add_argument("--target", default="source", help="grid: source, face, body, or a file path")
    ap.add_argument("--preset", default="light", choices=list(GRID_PRESETS), help="grid: light 3x3, close 6x6, full 4x4")
    ap.add_argument("--cols", type=int)
    ap.add_argument("--rows", type=int)
    ap.add_argument("--width", type=int, help="grid: line width in pixels")
    ap.add_argument("--colour", default="white")
    ap.add_argument("--opacity", type=float, default=1.0)
    ap.add_argument("--dark", action="store_true", help="text: dark letters instead of white")
    ap.add_argument("--style", default="label", help="text: label | outline | shadow | plain-dark, unlike the source's")
    ap.add_argument("--at", help="keyframes: the seconds to cut, comma-separated (0,1.5,3.5); default one every 2 s")
    ap.add_argument("--image-model", help="keyframes: the picture model that puts the character into each frame "
                                          "(nano-banana-3, gpt-image-2.6-sunburst, seedream-5.5)")
    ap.add_argument("--image-resolution", help="keyframes: the picture size (default 2K, 1K for gpt-image)")
    a = ap.parse_args()
    if a.mode == "keyframes":
        keyframes(a.work, a.at, a.image_model, a.image_resolution)
    elif a.mode == "prompt":
        print(build_prompt(load(a.work)))
    elif a.mode == "card":
        card_split(a.work)
    elif a.mode == "grid":
        grid(a.work, a.target, a.preset, a.cols, a.rows, a.width, a.colour, a.opacity)
    elif a.mode == "lint":
        plan = load(a.work)
        errors, warnings = lint(plan, build_prompt(plan), a.work)
        print("\n".join([f"ERROR: {e}" for e in errors] + [f"look: {w}" for w in warnings]) or "nothing found")
        sys.exit(1 if errors else 0)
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
    elif a.mode == "bill":
        bill(a.work)
    else:
        check(a.work, a.vlm)


if __name__ == "__main__":
    main()
