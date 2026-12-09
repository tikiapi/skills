---
name: tikiapi-reel-remake
description: >-
  Remake a viral short video (an Instagram Reel, TikTok or YouTube Short) for US traffic or any country's, in one
  Seedance order on TikiAPI: your own character instead of the person, the original clothes in another colour, a fresh
  place that reads as the target country in every frame (local sockets, brands, teams, window views), the original's
  on-screen text translated and restyled, and the same motion, timing, camera, joke and sound 1:1. Scripts read the
  reel, erase burned-in text, draw the local place from the first frame (never the same room twice), build the order
  from one plan file, show the price in a free dry run, then finish and check the result side by side. Use whenever
  someone wants to "redo this viral reel with my character", get American (or any country's) viewers or traffic from
  a reel, localise, clone or recreate a trend for another country, or make an AI influencer repeat a viral video.
license: MIT
---

# TikiAPI: reel remake

A reel that already went viral is a tested script. Remake it in **one order** from the original: no face-swap
chains, no frame-by-frame stages, no splices. The video model takes the original as `video 1` for the motion, the
timing and the camera; the person comes from a character card, the place from one picture, the timing of mouths and
gestures from the original sound (`audio 1`). Everything else is new: the face, the clothes, the room, the look of
the text. Only the motion, the sound and the joke carry over, and they carry over **1:1**: every duck, turn, gesture
and face at the source's second. Measured on the same reel, Seedance with the original as `video 1` kept the motion
as closely as a face swap of the original (motion sync 0.86 vs 0.84); a model that re-plays the action from a
reference picture or a loose guide scored 0.18 and on a fast reel -0.04, and the joke was gone. Keep this route.

Calls follow the `tikiapi-generate` skill: the key from `TIKIAPI_KEY` (never printed), the price before the order, one
paid clip at a time. Scripts are in `scripts/`; they need Python 3.10+ with numpy and Pillow, and ffmpeg.

| Step | Script | Costs |
|---|---|---|
| 1. Read the reel | `reel_prep.py` | free |
| 2. Erase burned-in text | `erase_text.py find` / `erase` | free |
| 3. Pick and draw the place | `place.py pick` / `make` | two image edits |
| 4. Write the plan, read the text | `plan.json` ([plan-format](references/plan-format.md)), `remake.py text` | under a cent |
| 5. Dry run | `remake.py dryrun` | free (limits, uploads, price) |
| 6. Order | `remake.py order` | the video |
| 7. Finish and check | `remake.py finish` / `check` | free (`--vlm`: under a cent) |

`--vlm` is any text model on TikiAPI that reads pictures (a Gemini Flash-class model from `list_models`).

## 0. Ask for the geo

The target country: the United States by default, any country works. Everything localises to it: the place, the
objects and brands, the sports teams, the money, the on-screen text and the speech.

Why it matters: recommendation systems read what is in a video (objects, signs, on-screen language, speech) along
with the account and its audience. A reel that reads as one country everywhere sends no mixed signals, so it is
easier to show to viewers in that country, and those viewers watch, comment and buy more. It is one signal among
several, not a guarantee.

Each country is one file, `references/geo/<code>.json` (`us`, `gb`, `de`, `fr`, `es`, `mx`, `br`): room styles,
teams, traces, brands, money, text language. For another country, copy the closest file, fill it from
[country-markers](references/country-markers.md) and show the list to the person first. Format:
[geo/README](references/geo/README.md).

## 1. Read the reel before touching it

```bash
python scripts/reel_prep.py source.mp4 work/prep
```

It writes contact sheets with time stamps (the first 5 s at 6 fps, the whole reel at 3 fps), the first frame,
`sound.mp3`, the loudness every quarter second and the hard cuts. Look at the sheets and listen. Then write:
- **Why it works:** the frame that stops the scroll, what the viewer believes, what pays off, and the small detail
  people rewatch or comment on (a trace on the lips, a glance, a sound). Miss it and the remake fails.
- **Must-keep moments:** each with its time and a visible end state ("by 2.7 s her arm rests above her head").
- **The on-screen text:** its words, where it sits, when it shows.

How to read it: [read-the-reel](references/read-the-reel.md). If `rea-video` is installed, its report (shots, stems,
timeline) helps on long or cut-heavy reels; point its vision model at TikiAPI with `REA_VLM_BASE_URL`,
`REA_VLM_API_KEY` and `REA_VLM_MODEL`. Its OCR misses non-Latin captions, so still run step 2.

## 2. Erase burned-in text

```bash
python scripts/erase_text.py find source.mp4 work/          # finds still text, saves find.jpg with boxes
python scripts/erase_text.py erase source.mp4 work/clean.mp4 --box x0,y0,x1,y1
```

`find` looks for pixels that stay still while the video moves, so it works for any language and any font
(`--dark` for black text). Check `find.jpg`, then erase. A soft smear is fine because the place is redrawn anyway; no
letter may be left, or the model copies it. Trim the source to what you need: its seconds are billed.

## 3. The place: a new room every time

```bash
ffmpeg -i work/clean.mp4 -frames:v 1 work/first.png        # the clean first frame
python scripts/place.py pick --geo us --work work/          # fresh style, team, window and props → place_pick.json
python scripts/place.py make --work work/ --frame work/first.png --layout "the grey sofa along the bottom half, the cream pillow at the left" --restyle "warm beige walls, a light grey sofa"
```

`make` does two edits from the source's clean **first frame**: (1) remove the person and keep the camera's distance,
angle and crop and every big shape in the same spot and size, so the character has somewhere to be exactly where the
original person is; (2) add the country's traces in the parts of the frame that show, such as a strip of wall. A picture
framed wider than the source makes the model change the pose (she sits up instead of lying), so check the crop first. It saves `place_1.png`, `place_2.png` and `place_compare.jpg`.

- **In bulk and local:** 6–10 traces per place, from walls to windows: a local sports team's jersey, pennant or
  poster, store bags, drinks, outlets, a thermostat, a street view. The national flag at most once in five places.
- **Never the same twice:** `place.py` logs every place (`~/.tikiapi-remake/places_log.jsonl`) and skips the styles,
  teams and props of the last reels. Two reels with the same flag, window or truck look like a template.
- **Check `place_compare.jpg`:** the same distance and crop as the first frame (the same objects cut by each edge),
  the layout matches, the traces are visible and not where the person will be, nobody is left, no text. Redraw if the
  camera moved back or the layout moved. When the source cuts to the same room, one place serves the whole reel; a
  frame where the person covers least of the room is the best one to draw from.
- **Fit the room to the joke:** a reel about truck guys reads best in a Texas bedroom, not a New York flat. Pass
  `--style` when the rotation's pick fights the joke, and rewrite props that the room type doesn't have (no fireplace
  in a bedroom) in `place_pick.json` before `make`.

Prompts and fixes: [prompts](references/prompts.md).

## 4. The character, the outfit, the plan

The character is one **card**: a single sheet with a face close-up and full-length views of one person (see
`tikiapi-character`). The prompt says what to take from it (face, glasses, hair, figure) and what not (the card's
own outfit).

The **outfit** is by default the source's own clothes in **another colour**: the same cut, fit, length and bare
skin. That keeps the reel intact and still makes it not a copy. Never add a garment: no shorts over bare legs, no
loose tee over a tight top, no jacket. Covering the skin the joke rests on kills the reel. Name in the plan what is
bare ("below the crop top only bare hips and bare legs, no shorts").

Write `work/plan.json` ([plan-format](references/plan-format.md)): the files, the character, the outfit, the place
with its traces and where the person is in it, the must-keep moments, the order settings, the text. Then
`python scripts/remake.py prompt work/` prints the prompt it will send.

The **on-screen text**:

```bash
python scripts/remake.py text work/ --box x0,y0,x1,y1 --vlm <model> [--dark] [--style label]
```

It finds when the caption in that box changes (white letters stay still while the video moves; `--dark` for black
ones), reads each caption with the vision model, translates it into the geo's language (an English caption stays as
it is), and writes `work/text.json` with the source's timing and place, in a style unlike the source's. Use the box
`erase_text.py find` printed, widened to the longest caption. Read the file before going on: the words carry the joke.

## 5. Dry run: the order without the order

```bash
python scripts/remake.py dryrun work/
```

It first checks the plan against the model's limits in the live catalog (reference video and audio seconds, clip
length, resolution, aspect ratio, number of pictures) and stops with the reason if one is off. Then it uploads the
files (cached for 40 h), builds the exact order body, asks the price, and saves `dryrun.md` (settings, prompt, price,
checklist) and `dryrun.jpg` (first frame, place, card side by side). Nothing is generated and nothing is charged.
Show both to the person. Check:
- the price: a reference video is billed for the result's seconds **plus** its own, so 11 s from 10.9 s ≈ 22 s;
- the place, the outfit, the mouth line, the timed moments, no text left in the source.

Seedance notes: the reference video sets the length limit (Seedance 2.0 takes up to 15 s, 2.5 up to 30 s: read the
catalog, it changes); sound must be on with a video reference; 720p is enough for Reels, the master is scaled to 1080.
A refused order costs nothing: reword the action plainly, without explicit words, and dry-run again.

## 6. Order

```bash
python scripts/remake.py order work/
```

One order, after the person's go. The id goes to `orders.jsonl` before polling; running it again resumes the same
id and never orders twice. `queued` or `running` is not failed. The order body: `image_mode: reference`, `audio:
true` (lines refuse silent clips with a video reference), images = card then places, videos = the clean source,
audios = the source's sound.

## 7. Finish and check

```bash
python scripts/remake.py finish work/              # 1080×1920 master, the sound, the text on top, compare.mp4
python scripts/remake.py check work/ --vlm <model>  # the source above the remake every second → check_sheet.jpg
```

`check` first measures the **motion sync**: how closely the remake moves when the source moves, as one number and per
2-second window (≥ 0.75 ok, 0.5–0.75 look closely, below 0.5 the action was re-played, not copied: a fail, whatever
the frames look like). Then it puts the source's frame above the remake's at every second and every must-keep moment,
because the usual failures only show next to the source: a pose that changed (she sits instead of lying), a garment the source doesn't
have, a mouth singing to the music, a camera pulled back. With `--vlm` a vision model answers those questions in
`check.json`; it is lenient, so look at the sheet yourself too.

**The text goes back**, in the geo's language and in a **different style** from the source's (`text.json` blocks for
`overlay_text.py`: styles `label`, `outline`, `shadow`, `plain-dark`; emoji work). Same words, timing and place, so
the joke lands; a new look, so it is not a copy. Keep the source's place unless it covers the character's face in
the remake; a caption across her face for longer than a duck or a turn is moved.

Check in this order and stop at the first failure. Never judge the remake alone: always next to the source.
1. Sync and identity: the motion sync is ≥ 0.75 and the character's face is there every second.
2. Each must-keep moment at its time.
3. The place stays the same and stays local, first frame to last.
4. The clothes are the source's cut in another colour, with nothing added.
5. No stray text; the overlay reads well in the safe zone.
6. Mouths and gestures against the sound: the mouth does what the source's mouth does; music alone never makes the
   character sing along.

A redo changes one thing at a time. A refused order costs nothing: reword the action plainly, never fall back to a
still picture. Hand back the final video and `compare.mp4`.

## New speech

When the source speaks another language than the geo's: translate the words, keep their length and pauses, voice
them (`tikiapi-generate`, a text-to-speech or voice-clone model), lay that track as `audio 1` instead of the source's
sound, and say in the prompt that the lips follow audio 1.

## Rights

The original's people never carry over: their face, body, clothes and tattoos are replaced, and the prompt says so.
The original's sound is someone's recording. Use it as `audio 1` for timing, and when posting, attach the platform's
own copy of the trending sound, or a sound you may use.

## Related skills

`tikiapi-character` for the card, `tikiapi-location` for places, `tikiapi-motion-transfer` for copying only a movement
or a camera move into a new scene, `tikiapi-generate` for the calls.
