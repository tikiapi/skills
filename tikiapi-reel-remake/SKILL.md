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

A reel that already went viral is a tested script. Remake it in **one order**, as an edit of the original: your
character instead of the person, the same clothes in other colours, a place that reads as the target country, and
every motion, face, cut and beat where the source has it. No face-swap chains, no frame-by-frame stages, no splices.
The person comes from one character card; the place from a picture; the sound is the source's own: the model hears
it for the lips, and the original track is laid back at the end.

Calls follow the `tikiapi-generate` skill: the key from `TIKIAPI_KEY` (never printed), the price before the order, one
paid clip at a time. Scripts are in `scripts/`; they need Python 3.10+ with numpy and Pillow, and ffmpeg.

| Step | Script | Costs |
|---|---|---|
| 1. Read the reel | `reel_prep.py` | free |
| 2. Erase burned-in text | `erase_text.py find` / `erase` | free |
| 3. The plan: the character card, the colours, the source person's marks, the place | [character-card](references/character-card.md), `plan.json` ([plan-format](references/plan-format.md)), `place.py` | free; two image edits per place picture |
| 4. Lint and dry run | `remake.py lint`, `remake.py dryrun` | free (the plan's gaps, limits, uploads, price) |
| 5. Order | `remake.py order` | the video |
| 6. Finish and check | `remake.py finish` / `check` | free (`--vlm`: under a cent) |

`--vlm` is any text model on TikiAPI that reads pictures (a Gemini Flash-class model from `list_models`).

## Which recipe this reel needs

Decide after step 1, before the plan. The full account, with every test and its numbers:
[recipes](references/recipes.md).

| The reel | Recipe | What the plan holds |
|---|---|---|
| The source person is clearly another type than the character (age, hair, build) | **A. One sheet** | `card`, `recolour`, `places` |
| The source person is the character's own type, or the reel is a talking close-up, or recipe A came back with a face between the two | **B. Key frames** | `face`, `keyframes` ([keyframes](references/keyframes.md)) |

In both, video 1 is the source with its sound, the place comes from a picture drawn on the source's own frame, and
no action is written in words. **Tattoos and jewellery of the source person stay in both recipes: not solved.** Say so
before the order when the source has them. A worked example with every input picture:
[examples/michelle](examples/michelle/README.md).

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
- **The shots:** how many, the second each starts, and what the camera sees in each. `cuts.txt` only catches hard
  cuts; a whip turn to another angle (the back seat, then both faces from the front) shows on the sheet, not in the
  file. This decides the route: a single take is one order and comes back 1:1; two or three shots need a line per shot
  and a place picture per camera angle; four or more go shot by shot.
- **The people:** everyone in frame, hands included, and where each one is.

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
letter may be left, or the model copies it. Trim the source to what you need.

## 3. The plan: who, what colours, which place mode

The order is a **full replacement of the person**: "replace the woman of video 1 completely with the person of image
1; nothing of her face, hair or build stays; this is not a face swap, the whole person is made again; keep the
video's own sound and sync the lips to it; keep every motion; the same clothes in other colours; the place is image
2". `remake.py` writes it, in Chinese, from `work/plan.json` ([plan-format](references/plan-format.md)); write the
plan's own words in Chinese.

What the tests on one reel showed (five paid clips, 2026-12-12), and what they did not:

| Order | Motion sync | Face to the card / to the source person |
|---|---|---|
| "Edit video 1", two pictures, video muted | 0.87 | 0.55 / 0.65: half the source person |
| "Motion reference only", two pictures, muted | 0.80 | 0.53 / 0.67: half the source person |
| **Full replacement, one card, video with its sound** | 0.75 | **0.67 / 0.52: the character** |

The source person and the card were 0.2 alike to begin with, so 0.5 to the source still means some of her is left. The
video carries its person's looks along with the motion: the closer the motion is followed, the more of her stays. Three
things changed at once in the run that worked (the sound, one card, the list of what must not stay); which one did it
is not known.

**The character is one card** (`card`): the face large, the body full length with bare clean arms. How to draw it,
and with which model: [character-card](references/character-card.md). `"character_pictures": "pair"` sends a head
close-up and a full-length view instead (`remake.py card` cuts them from a sheet).

**The source person's marks** (`source_marks`): look at her bare skin on the contact sheets and list every tattoo,
scar and piece of jewellery by where it is ("右前臂内侧和手腕上有纹身"). The prompt then names each place as clean skin.
Known limit: tattoos on the arms stayed in every test clip, with a general ban in the prompt and clean arms on the
card; naming the places is the next thing to try, not a proven fix. Check the arms at full size in `check`.

Keep the character's glasses and hair as they are: they are what the face is recognised by.

**The clothes stay the source's own; only the colours change**, and `recolour` names positions, never garments:
"上身的衣服改为藏青色，下身的衣服改为卡其色". Name nothing that stays the same. A skirt written as "shorts" came back as
shorts, and the reel's joke (what she takes off from under it) was gone.

**Other people stay as they are** by default (`others: "keep"`).

**The place has two modes** (`place_mode`):

| Mode | What you prepare | What you get |
|---|---|---|
| `prompt` (default) | nothing | One general paragraph, the same for every reel: restage the whole scene so it reads as another place in the country; near surfaces get another make, material and colour in the same positions; the view outside and behind becomes the country's; a few everyday things are added. Seats recoloured, a new street outside, a small prop. |
| `picture` | a place picture per camera angle | The place is unmistakably another one (another car, another room), with the exact things you drew: a team pennant, a store bag. |

For `picture`, each place is a **strict restyle of the source's own frame**:

```bash
ffmpeg -ss <t> -i work/clean.mp4 -frames:v 1 work/first.png
python scripts/place.py pick --geo us --work work/
python scripts/place.py make --work work/ --frame work/first.png --layout "the reclined seat leaning left, the side window upper right, the visor across the top" --restyle "saddle-brown leather seats, a beige roof lining; a ranch road outside"
```

Open `place_compare.jpg`: every outline must sit where it is in the frame (the seat leans the same way, the window is
the same size). A place with another geometry makes the model follow the picture and re-play the motion: on one reel
the motion sync fell from 0.84 to 0.28 for that alone. A new angle in the source gets a picture of its own, drawn from
a frame of that angle. Traces, rotation and fitting the room to the joke: [prompts](references/prompts.md).

### Key frames (recipe B)

When the source person is the character's own type, one sheet is not enough: the model sees her in every frame and
the character once. Give it the character inside the reel's own frames:

```bash
python scripts/remake.py keyframes work/ --at 0,1.5,3.5,6.5,8,9,10,14.5 --image-model nano-banana-3
```

It cuts the source's frame at each second, orders the same frame with the character in it (from `face`, `body` and
the first place picture) and writes `"keyframes"` into the plan. Pick the seconds where a gesture starts or ends, one
every 1-2 s in a talking close-up. Try two picture models on the same frames and choose by eye (`nano-banana-3`,
`gpt-image-2.6-sunburst`, `seedream-5.5`), then look at **every** key frame at full size next to its source frame:
the same pose, whole arms, five fingers, one person and one room in all of them. The order is then the source video,
the key frames with their seconds and the face; `card`, `recolour` and `places` are not sent. On the reel where one
sheet gave a face between the two (0.67 / 0.52, motion 0.75), eight key frames gave the character (0.71 / 0.40) at a
motion sync of 0.84. Prompts, model notes and checks: [keyframes](references/keyframes.md).

The **on-screen text**:

```bash
python scripts/remake.py text work/ --box x0,y0,x1,y1 --vlm <model> [--dark] [--style label]
```

It finds when the caption in that box changes, reads each caption with the vision model, translates it into the geo's
language and writes `work/text.json` with the source's timing and place, in a style unlike the source's.

## 4. Lint and dry run: the order without the order

```bash
python scripts/remake.py lint work/        # free, no uploads
python scripts/remake.py dryrun work/      # uploads, the exact order, the price; nothing is generated
```

`lint` stops a plan without the card or the colours, a picture outside the model's 0.4–2.5 width-to-height,
one picture sent twice; it warns about a garment named in `recolour`, brand names, a pinned line. `dryrun` then checks
the model's limits in the live catalog, sends each picture no larger than the result, sends video 1 **with its sound**, asks
the price and writes `dryrun.md` and `dryrun.jpg`. Show both to the person.

- **The sound.** Video 1 goes with its own sound and the prompt asks for lips in sync with it; `finish` then lays the
  source's own track back over the result. A commercial music track inside the video was refused for copyright on a
  line that took the same reel muted: for a reel with music set `"mute_source": true`.
- **No line is pinned.** The server goes from the cheapest line that takes this order to the next. A refusal costs
  nothing.
- **What the source shows matters.** A reel is a real person in a reference video: some lines refuse that outright,
  some refuse what happens in it. A recognisable mask, logo or character in the source: say in `others` what plain
  thing it becomes.

## When a line refuses

A refusal costs nothing and says which part failed. The fix is yours to make before ordering again; the service does
not alter an order by itself.

| The refusal says | What to do |
|---|---|
| The sound or music didn't pass a copyright check | Set `"mute_source": true`: video 1 goes without sound and `finish` lays the track back. With a `voice`, try another voice file. |
| A real person in a reference picture or video | Order again as is: the server moves to a line that takes such references. If every line refuses and the person in the picture is drawn, rendered or AI-made (the check errs on the safe side), or is replaced in the result anyway, put a grid over that reference (below). |
| The content of the video or the prompt | Change what is shown or said: trim the seconds that draw the refusal, reword the action plainly, turn a recognisable mask, logo or character into a plain thing in `others`. |
| A brand, a film, a character | Take the name out of the prompt; in a place picture keep it small or drop it. |
| The picture's shape | Each picture is 0.4 to 2.5 wide for its height: `remake.py card` pads a narrow full-length view. |
| Timed out, unavailable, maintenance | Not the order's fault: order again, the server takes another line. |

**The grid**, as the public grid tools for Seedance set it: a few opaque white lines across the **whole** frame, the
same on every frame. Not a mesh drawn on the face, not a faint overlay.

```bash
python scripts/remake.py grid work/ --target source          # 3x3, white, opaque: the lightest, start here
python scripts/remake.py grid work/ --target face --preset close   # 6x6: a face that fills the frame, a dark background
python scripts/remake.py grid work/ --target body --preset full    # 4x4: a full-length figure
```

| Preset | Cells | Line (on a 1024 px picture) | For |
|---|---|---|---|
| `light` | 3 x 3 | 10 px | the default: the lightest that works |
| `close` | 6 x 6 | 12 px | a close-up face, a dark background |
| `full` | 4 x 4 | 15 px | a full-length figure |

Point the plan at the new file and set `"grid": true`: the prompt then says that the grid lines are only marks and
the clip has none. Lines can still show in a clip, so use the lightest preset that passes and look at the result.
This is for a reference whose person is not a real one or does not appear in the result. A real person's photo as
the look of the character is refused on purpose, and a grid is not the way around that.

## 5. Order

```bash
python scripts/remake.py order work/
```

One order, after the person's go. The id goes to `orders.jsonl` before polling; running it again resumes the same id
and never orders twice. `queued` or `running` is not failed.

## 6. Finish and check

```bash
python scripts/remake.py finish work/              # 1080×1920 master, the sound, the text on top, compare.mp4
python scripts/remake.py check work/ --vlm <model>  # the source above the remake every second → check_sheet.jpg
python scripts/remake.py bill work/                # what it all cost → bill.md
```

**The bill goes to the person with the result.** `bill` puts the video order first and under it everything else the
work used (place pictures, a character card, text reading), each with its model and what was charged; a refused or
failed order shows as 0. It reads every `*.jsonl` order record in the folder; pictures made outside it go into the
plan as `"extra_orders": ["<generation id>", …]`.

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

`check.json` also has `identity`: how close the remake's face is to the card (`to_card`) and to the source person
(`to_source`); 0.36 and up means the same person. The character reads about 0.6 to the card and 0.2 to the source.
Near 0.4 and 0.65 it is the source's face with the character's hair: a fail, even when every frame looks pleasant.

Check in this order and stop at the first failure. Never judge the remake alone: always next to the source.
1. Sync and identity: the motion sync is ≥ 0.75; `identity.verdict` is "the character" (closer to the card than to
   the source person), every second.
2. Each must-keep moment at its time.
3. The place stays the same and stays local, first frame to last.
4. The clothes are the source's cut in another colour, with nothing added.
5. No stray text; the overlay reads well in the safe zone.
6. Mouths and gestures against the sound: the mouth does what the source's mouth does; music alone never makes the
   character sing along.

What the result tells you: a clip that follows the first shot and loses the rest wants `shots[]` and a place per
angle, not a retry; a refusal for content or a protected work wants other words or another line, not the same order
again; "unavailable", "maintenance" and timeouts are the line, not the prompt: order without pinning a line so the
next one takes it.

A redo changes one thing at a time. A refused order costs nothing: reword the action plainly, never fall back to a
still picture. Hand back the final video and `compare.mp4`.

## New speech

When the source speaks another language than the geo's: translate the words, keep their length and pauses, voice
them (`tikiapi-generate`, a text-to-speech or voice-clone model), and set it as `voice` in the plan: it goes as audio 1, video 1 goes
muted, and the prompt says the lips follow audio 1.

## Rights

The original's people never carry over: their face, body, clothes and tattoos are replaced, and the prompt says so.
The original's sound is someone's recording. It travels inside video 1 for timing, and when posting, attach the platform's
own copy of the trending sound, or a sound you may use.

## Related skills

`tikiapi-character` for the card, `tikiapi-location` for places, `tikiapi-motion-transfer` for copying only a movement
or a camera move into a new scene, `tikiapi-generate` for the calls.
