"""Get a reel ready to read: timed contact sheets, the first frame, the sound, loudness and hard cuts.

    python reel_prep.py source.mp4 work/

Writes into work/:
  first.png          the first frame (the empty place is drawn from it)
  sheet_first5.jpg   the first 5 s at 6 fps, each frame stamped with its time
  sheet_all.jpg      the whole reel at 3 fps, stamped
  sound.mp3          the sound, for `audio 1` (only if the reel has sound)
  loudness.txt       RMS loudness in dB every 0.25 s
  cuts.txt           times of hard cuts (scene change above 0.3)
Needs ffmpeg and ffprobe on PATH, and Python with numpy and Pillow.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def run(args, **kw):
    return subprocess.run(args, check=True, capture_output=True, **kw)


def probe(src):
    out = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
               "-of", "json", src]).stdout
    info = json.loads(out)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    num, den = (int(x) for x in video["r_frame_rate"].split("/"))
    return {"duration": float(info["format"]["duration"]), "width": video["width"], "height": video["height"],
            "fps": num / den, "audio": any(s["codec_type"] == "audio" for s in info["streams"])}


def font(size):
    for name in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def sheet(src, out, fps, start=0.0, length=None, cols=6, thumb_w=240):
    with tempfile.TemporaryDirectory() as tmp:
        args = ["ffmpeg", "-v", "error", "-y", "-ss", f"{start}", "-i", src]
        if length:
            args += ["-t", f"{length}"]
        run(args + ["-vf", f"fps={fps},scale={thumb_w}:-2", os.path.join(tmp, "f%05d.jpg")])
        names = sorted(os.listdir(tmp))
        if not names:
            return 0
        thumbs = [Image.open(os.path.join(tmp, n)).convert("RGB") for n in names]
        w, h = thumbs[0].size
        rows = (len(thumbs) + cols - 1) // cols
        board = Image.new("RGB", (cols * w, rows * h), "black")
        draw = ImageDraw.Draw(board)
        f = font(max(14, w // 12))
        for i, im in enumerate(thumbs):
            x, y = (i % cols) * w, (i // cols) * h
            board.paste(im, (x, y))
            t = start + i / fps
            draw.text((x + 6, y + 4), f"{t:.2f}s", fill="yellow", font=f, stroke_width=2, stroke_fill="black")
        board.save(out, quality=88)
        return len(thumbs)


def loudness(src, out, step=0.25):
    sr = 16000
    raw = run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = int(sr * step)
    lines = []
    for i in range(0, len(x), hop):
        seg = x[i:i + hop]
        db = 20 * np.log10(np.sqrt(float((seg ** 2).mean())) + 1e-9) if len(seg) else -120.0
        lines.append(f"{i / sr:6.2f}s  {db:6.1f} dB")
    open(out, "w").write("\n".join(lines) + "\n")


def cuts(src, out, threshold=0.3):
    err = subprocess.run(["ffmpeg", "-v", "info", "-i", src, "-vf", f"select='gt(scene,{threshold})',showinfo",
                          "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    times = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", err)]
    open(out, "w").write("\n".join(f"{t:.2f}s" for t in times) + ("\n" if times else "none\n"))
    return times


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    info = probe(src)
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-frames:v", "1", os.path.join(work, "first.png")])
    n5 = sheet(src, os.path.join(work, "sheet_first5.jpg"), 6, 0, min(5.0, info["duration"]))
    na = sheet(src, os.path.join(work, "sheet_all.jpg"), 3, 0, None, cols=8, thumb_w=200)
    if info["audio"]:
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
             os.path.join(work, "sound.mp3")])
        loudness(src, os.path.join(work, "loudness.txt"))
    found = cuts(src, os.path.join(work, "cuts.txt"))
    print(json.dumps({**info, "sheet_first5_frames": n5, "sheet_all_frames": na, "cuts": found}, indent=1))


if __name__ == "__main__":
    main()
