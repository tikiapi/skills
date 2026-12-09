"""Erase burned-in text (captions, stickers, watermarks) from a reel before it becomes a reference video.

    python erase_text.py find  source.mp4 work/            # boxes of static text, drawn on work/find.jpg
    python erase_text.py erase source.mp4 clean.mp4 --box x0,y0,x1,y1 [--box ...] [--dark]

find looks for pixels that stay bright (or dark, with --dark) and still through the whole reel, groups them into
horizontal bands and keeps the bands that look like lettering. Check find.jpg: a box must cover the letters and
nothing the person does. erase refills each box with a blend of the background just above and below it, smoothed
sideways, with a little grain and soft edges; the sound is kept. Boxes are in the source's pixels.
Needs ffmpeg and ffprobe on PATH, and Python with numpy and Pillow.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw


def probe(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", src],
                         check=True, capture_output=True).stdout
    info = json.loads(out)
    s = info["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return s["width"], s["height"], num / den, float(info["format"]["duration"])


def frames(src, w, h, pix="gray", fps=None):
    ch = 1 if pix == "gray" else 3
    args = ["ffmpeg", "-v", "error", "-i", src]
    if fps:
        args += ["-vf", f"fps={fps}"]
    proc = subprocess.Popen(args + ["-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
    size = w * h * ch
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape((h, w) if ch == 1 else (h, w, ch))
    proc.wait()


def box_blur(a, rx, ry):
    """Mean filter of half-widths rx (columns) and ry (rows), edges clamped."""
    out = a.astype(np.float32)
    for axis, r in ((1, rx), (0, ry)):
        if r <= 0:
            continue
        pad = [(0, 0)] * out.ndim
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
        n = out.shape[axis]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
        lo = np.take(c, np.arange(0, n), axis=axis)
        out = (hi - lo) / (2 * r + 1)
    return out


def find(src, work, dark=False):
    w, h, fps, dur = probe(src)
    sample = max(1.0, 40 / max(dur, 0.1))
    stack = np.stack(list(frames(src, w, h, "gray", fps=sample))).astype(np.float32)
    still = stack.std(0) < 2.5     # overlays don't move at all; a person lying still still breathes
    tone = stack.max(0) < 40 if dark else stack.min(0) > 215
    mask = still & tone
    rows = np.where(mask.sum(1) > 3)[0]
    bands, start, prev = [], None, None
    for r in rows:
        if start is None:
            start = prev = r
        elif r - prev > max(8, h // 60):
            bands.append((start, prev))
            start = r
        prev = r
    if start is not None:
        bands.append((start, prev))
    boxes = []
    for y0, y1 in bands:
        cols = np.where(mask[y0:y1 + 1].sum(0) > 0)[0]
        if len(cols) == 0 or y1 - y0 > h * 0.25:
            continue
        x0, x1 = int(cols.min()), int(cols.max())
        part = mask[y0:y1 + 1, x0:x1 + 1]
        fill = part.mean()
        active = part[part.any(1)].astype(np.int8)
        strokes = float(np.median(np.abs(np.diff(active, axis=1)).sum(1))) if len(active) else 0.0
        if 0.03 < fill < 0.6 and strokes >= 6:   # lettering: sparse, many strokes per row; a wall or a blob is not
            pad = 12
            boxes.append((max(0, x0 - pad), max(0, y0 - pad), min(w - 1, x1 + pad), min(h - 1, y1 + pad)))
    # bands of one caption block sit close together: merge them
    merged = []
    for b in sorted(boxes, key=lambda b: b[1]):
        if merged and b[1] - merged[-1][3] < h // 30:
            m = merged[-1]
            merged[-1] = (min(m[0], b[0]), m[1], max(m[2], b[2]), max(m[3], b[3]))
        else:
            merged.append(b)
    os.makedirs(work, exist_ok=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    first = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(h, w, 3)).convert("RGB")
    draw = ImageDraw.Draw(first)
    for b in merged:
        draw.rectangle(b, outline=(255, 0, 0), width=max(3, w // 300))
    first.save(os.path.join(work, "find.jpg"), quality=88)
    for b in merged:
        print("--box %d,%d,%d,%d" % b)
    if not merged:
        print("no static text found; draw the box by hand from first.png" + ("" if dark else ", or try --dark"))


def erase(src, out, boxes):
    w, h, fps, _ = probe(src)
    rng = np.random.default_rng(0)
    plans = []
    for x0, y0, x1, y1 in boxes:
        y0, y1 = max(12, y0), min(h - 13, y1)
        a = np.linspace(0, 1, y1 - y0)[:, None, None].astype(np.float32)
        m = np.zeros((y1 - y0, w), np.float32)
        m[:, max(0, x0):min(w, x1)] = 1
        m = box_blur(box_blur(m, 6, 3), 6, 3)[..., None]
        plans.append((y0, y1, a, m))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                            "-r", f"{fps}", "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-shortest",
                            "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    for f in frames(src, w, h, "rgb24"):
        f = f.astype(np.float32)
        for y0, y1, a, m in plans:
            top = box_blur(f[y0 - 12:y0 - 2], 30, 0).mean(0)
            bot = box_blur(f[y1 + 2:y1 + 12], 30, 0).mean(0)
            fill = (1 - a) * top[None] + a * bot[None]
            fill = box_blur(box_blur(fill, 9, 9), 9, 9)
            fill += rng.normal(0, 1.6, fill.shape).astype(np.float32)
            f[y0:y1] = f[y0:y1] * (1 - m) + fill * m
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        n += 1
    enc.stdin.close()
    enc.wait()
    print(f"{n} frames -> {out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["find", "erase"])
    p.add_argument("src")
    p.add_argument("dest", help="find: a work folder; erase: the clean video")
    p.add_argument("--box", action="append", default=[], help="x0,y0,x1,y1 in source pixels (repeatable)")
    p.add_argument("--dark", action="store_true", help="find dark lettering instead of bright")
    args = p.parse_args()
    if args.mode == "find":
        find(args.src, args.dest, args.dark)
    else:
        if not args.box:
            sys.exit("erase needs at least one --box x0,y0,x1,y1 (run find first)")
        erase(args.src, args.dest, [tuple(int(v) for v in b.split(",")) for b in args.box])


if __name__ == "__main__":
    main()
