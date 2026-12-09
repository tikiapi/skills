"""Put on-screen text back onto a finished remake, in code (generated video garbles letters), with emoji.

    python overlay_text.py video.mp4 text.json out.mp4 [--preview frame.jpg]

text.json is a list of blocks:
  [{"lines": ["👩🏻‍🦳: \\"alcohol really doesn't", "sit well with me\\"", "", "what alcohol does to me:"],
    "start": 0, "end": 7.5,          # seconds; omit for the whole video
    "center_y": 0.21,                # block centre, share of the height (keep it between 0.12 and 0.80: platform UI)
    "size": 0.026,                   # text height, share of the video height
    "style": "label"}]               # label | outline | shadow | plain-dark
Styles: label = black text on white rounded plates (one per line); outline = white text with a black outline;
shadow = white text with a soft dark shadow; plain-dark = dark grey text with a thin white outline.
Pick a style unlike the source's, so the remake doesn't copy its look. The sound is kept.
Needs ffmpeg and ffprobe on PATH, and Python with Pillow (with libraqm for joined emoji, as in the usual wheels).
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

TEXT_FONTS = ["seguisb.ttf", "segoeuib.ttf", "arialbd.ttf", "/System/Library/Fonts/SFNS.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
EMOJI_FONTS = [("seguiemj.ttf", None), ("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
               ("NotoColorEmoji.ttf", 109), ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)]


def load_font(names, size):
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def emoji_font():
    for name, fixed in EMOJI_FONTS:
        try:
            return ImageFont.truetype(name, fixed or 64), fixed
        except OSError:
            pass
    return None, None


def is_emoji(ch):
    o = ord(ch)
    return (0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF or 0x1F3FB <= o <= 0x1F3FF or o in (0x200D, 0xFE0F)
            or 0x2190 <= o <= 0x21FF or 0x2B00 <= o <= 0x2BFF)


def simple_emoji(text):
    """Without libraqm Pillow can't join emoji sequences: keep the first base emoji of each, drop skin tones and joiners."""
    out, skip = [], False
    for ch in text:
        o = ord(ch)
        if o == 0x200D:
            skip = True
            continue
        if skip or 0x1F3FB <= o <= 0x1F3FF or o == 0xFE0F:
            skip = False
            continue
        out.append(ch)
    return "".join(out)


def runs(line):
    """Split a line into (is_emoji, text) runs, keeping joined emoji (ZWJ, skin tones) together."""
    if not features.check("raqm"):
        line = "".join(simple_emoji(t) if e else t for e, t in _split(line))
    return _split(line)


def _split(line):
    out = []
    for ch in line:
        e = is_emoji(ch)
        if out and out[-1][0] == e:
            out[-1][1] += ch
        else:
            out.append([e, ch])
    return out


def render_line(line, px, fonts):
    """The line as an RGBA image of height ~px*1.3, text in white (recoloured by the style)."""
    tf, (ef, efixed) = fonts
    pieces = []
    for emo, text in runs(line):
        if emo and ef is not None:
            size = efixed or 64
            tmp = Image.new("RGBA", (size * (len(text) + 1) * 2, int(size * 1.4)), (0, 0, 0, 0))
            d = ImageDraw.Draw(tmp)
            d.text((0, 0), text, font=ef, embedded_color=True,
                   **({"layout_engine": ImageFont.Layout.RAQM} if features.check("raqm") else {}))
            box = tmp.getbbox()
            if box:
                tmp = tmp.crop(box)
                h = int(px * 1.15)
                tmp = tmp.resize((max(1, int(tmp.width * h / tmp.height)), h), Image.LANCZOS)
                pieces.append(("emoji", tmp))
        else:
            pieces.append(("text", text))
    # measure
    asc, desc = tf.getmetrics()
    height = int(max(asc + desc, px * 1.3))
    width = 0
    for kind, p in pieces:
        width += p.width + int(px * 0.08) if kind == "emoji" else int(tf.getlength(p))
    img = Image.new("RGBA", (max(1, width), height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 0
    for kind, p in pieces:
        if kind == "emoji":
            img.alpha_composite(p, (x, max(0, (height - p.height) // 2)))
            x += p.width + int(px * 0.08)
        else:
            d.text((x, (height - (asc + desc)) // 2), p, font=tf, fill=(255, 255, 255, 255))
            x += int(tf.getlength(p))
    return img


def colourise(mask_img, rgb):
    """Text pixels (white) in the given colour; emoji keep their colours."""
    r, g, b, a = mask_img.split()
    solid = Image.new("RGBA", mask_img.size, rgb + (255,))
    grey = Image.merge("RGBA", (r, g, b, a))
    # pixels that are pure white text become rgb; coloured emoji pixels stay
    px = grey.load()
    sp = solid.load()
    out = grey.copy()
    op = out.load()
    for y in range(grey.height):
        for x in range(grey.width):
            pr, pg, pb, pa = px[x, y]
            if pa and pr > 240 and pg > 240 and pb > 240:
                op[x, y] = sp[x, y][:3] + (pa,)
    return out


def block_image(block, W, H):
    px = int(H * block.get("size", 0.026))
    fonts = (load_font(TEXT_FONTS, px), emoji_font())
    style = block.get("style", "label")
    lines = block["lines"]
    rendered = [render_line(l, px, fonts) if l.strip() else None for l in lines]
    gap = int(px * 0.35)
    pad_x, pad_y = int(px * 0.45), int(px * 0.22)
    row_h = int(px * 1.3) + 2 * pad_y
    total_h = sum(row_h if r is not None else int(px * 0.8) for r in rendered) + gap * (len(rendered) - 1)
    canvas = Image.new("RGBA", (W, total_h + 40), (0, 0, 0, 0))
    y = 20
    for r in rendered:
        if r is None:
            y += int(px * 0.8) + gap
            continue
        x = (W - r.width) // 2
        if style == "label":
            plate = Image.new("RGBA", (r.width + 2 * pad_x, r.height + 2 * pad_y), (0, 0, 0, 0))
            ImageDraw.Draw(plate).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), radius=int(px * 0.35),
                                                    fill=(255, 255, 255, 245))
            canvas.alpha_composite(plate, (x - pad_x, y))
            canvas.alpha_composite(colourise(r, (17, 17, 17)), (x, y + pad_y))
        elif style in ("outline", "plain-dark"):
            fill, edge, width = ((255, 255, 255), (0, 0, 0), max(2, px // 9)) if style == "outline" else \
                                ((40, 40, 40), (255, 255, 255), max(2, px // 12))
            a = r.split()[3]
            ring = a.filter(ImageFilter.MaxFilter(2 * width + 1))
            canvas.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", r.size, edge).split(), ring)), (x, y + pad_y))
            canvas.alpha_composite(colourise(r, fill), (x, y + pad_y))
        else:  # shadow
            a = r.split()[3].filter(ImageFilter.GaussianBlur(px / 8))
            shadow = Image.merge("RGBA", (*Image.new("RGB", r.size, (0, 0, 0)).split(), a.point(lambda v: v * 0.8)))
            canvas.alpha_composite(shadow, (x + px // 14, y + pad_y + px // 14))
            canvas.alpha_composite(r, (x, y + pad_y))
        y += row_h + gap
    return canvas


def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "json", video], check=True, capture_output=True).stdout
    s = json.loads(out)["streams"][0]
    return s["width"], s["height"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("text_json")
    p.add_argument("out")
    p.add_argument("--preview", help="also save one frame with the text as a JPEG")
    a = p.parse_args()
    blocks = json.load(open(a.text_json, encoding="utf-8"))
    W, H = probe(a.video)
    with tempfile.TemporaryDirectory() as tmp:
        inputs, chain, last = [], [], "0:v"
        for i, b in enumerate(blocks):
            img = block_image(b, W, H)
            path = os.path.join(tmp, f"b{i}.png")
            img.save(path)
            inputs += ["-i", path]
            y = int(H * b.get("center_y", 0.21) - img.height / 2)
            en = f":enable='between(t,{b['start']},{b['end']})'" if "start" in b and "end" in b else ""
            chain.append(f"[{last}][{i + 1}:v]overlay=0:{y}{en}[v{i}]")
            last = f"v{i}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, *inputs, "-filter_complex", ";".join(chain),
                        "-map", f"[{last}]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17", "-preset", "slow",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.out], check=True)
        if a.preview:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", a.out, "-frames:v", "1", a.preview], check=True)
    print(json.dumps({"out": a.out, "blocks": len(blocks), "raqm": features.check("raqm")}))


if __name__ == "__main__":
    sys.exit(main())
