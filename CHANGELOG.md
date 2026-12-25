# Changelog

## 0.7.0 (2026-12-25)

New skill:
- `tikiapi-game-kit`: for people who build a game with an agent and can't draw. It reads the project, fixes one style
  first (a style sheet picture and `STYLE.md`, approved before anything else), prices the whole list and waits for a
  yes, makes one of each kind and shows it in the running game, then the rest: characters, icons, tiles, backgrounds,
  parallax, UI, sound effects, songs, voices and a teaser clip.
- `scripts/kit.py`, its free local half (Python, numpy and Pillow): what the project is missing, a budget that says STOP
  past the approved sum or for an order that wasn't in the approved list, a flat key colour cut into real transparency,
  a sheet of icons cut into files, repeating textures, a song cut into a loop where it repeats itself, and checks for
  painted-on checkerboards, wrong sizes and renamed formats.
- Tried with real orders on a small beach runner in Godot 4.8: one style sheet, then a hero, an enemy, nine items on one
  sheet, a sand texture, a jump sound and a theme. Every picture was usable on its first try and one was corrected by
  an edit that changed only what was asked. Not tried with real orders: voices, layers, a teaser, Unity and Unreal.
- **A hero that really runs** (`references/run-cycle.md`): `kit.py guide` draws the eight moments of a stride as
  mannequins with the near and far limbs in two colours, one picture order dresses them as the approved hero, and
  `kit.py frames` cuts eight files at one scale on one ground line and says at what speed the feet don't slide. With the
  way to load them in Godot, Unity and the browser. Tried with real orders on the runner's hero: seven of eight
  figures were right on the first sheet, the eighth was ordered alone; the far limbs got one tone by `kit.py shade`.
  Only a run seen from the side was tried, on one character.
- Says plainly what it doesn't make: 3D models, rigs and skeletal files. Ends with a draft of the store's AI
  disclosure, written after reading the store's own page.

## 0.6.0 (2026-12-12)

`tikiapi-reel-remake`, after eight paid clips of one hard reel and a look at how others swap characters:

- **Key frames** (`remake.py keyframes`, plan `keyframes`): the source's own frame at chosen seconds with the
  character already in it, sent with their seconds next to the source video. On the reel whose source woman was the
  character's own type this gave motion 0.84 and the character's face 0.71 / 0.40, where one sheet gave 0.75 and
  0.67 / 0.52. The command cuts the frames and can order the pictures on a model of your choice.
- **`references/recipes.md`**: which recipe a reel needs (one sheet or key frames), three questions to tell, and every
  test with its numbers, including what did not work: a muted source, a place in words, a depth map, a skeleton
  video, a first frame drawn from scratch, prohibitions in the prompt.
- **`references/keyframes.md`**: which seconds, the picture prompt, three picture models compared, the checks.
- **`examples/michelle/`**: one character's full set (card, face, expressions, headless body, place, eight key
  frames, the plan) with the prompt of each picture; the same files on cdn.tikiapi.com.
- `remake.py bill`: the video order first, then every picture and other call of the work, each with its price.
- Known limit, unchanged: the source person's tattoos and jewellery stay in the clip.

## 0.5.0 (2026-12-12)

`tikiapi-reel-remake`, after five paid clips of one reel measured for whose face they have:

- **The order is a full replacement of the person**: nothing of the source person's face, hair or build stays, "not a
  face swap, the whole person is made again". On the same reel "edit video 1" and "motion reference" prompts gave a
  face half the source person's (0.55 / 0.65 and 0.53 / 0.67 to the card / to the source); this one gave the
  character (0.67 / 0.52) at a motion sync of 0.75.
- **Video 1 goes with its own sound** and the prompt syncs the lips to it; `"mute_source": true` for a reel with a
  commercial music track. `finish` still lays the original track back.
- **The character is one card** (`card`), with a manual: `references/character-card.md` (the layout, the prompt, and
  the models in the order to try them: Seedream, Nano Banana, GPT Image). `"character_pictures": "pair"` keeps the
  two-picture form.
- **`source_marks`**: where the source person has tattoos, scars or jewellery; the prompt names each place as clean
  skin. Known limit, written into the guide: tattoos stayed in every test clip.
- A place by picture is the default again: the place by prompt re-played the motion on three reels.
- The clip is never ordered longer than the source; `order` no longer resumes a place picture's order as the video.

## 0.4.0 (2026-12-11)

`tikiapi-reel-remake`, rebuilt on what paid remakes showed:

- **The order is a video edit**, written in Chinese by `remake.py`: "edit video 1, replace the person, restage the
  place, change only the colours". An edit keeps the source's motion second by second; the old "video 1 is a motion
  reference" prompt re-shot the scene and gave a face half the source person's.
- **The character is two pictures**, a head close-up and one full-length view (`remake.py card` cuts them from a
  sheet), each within the model's 0.4-2.5 shape and no larger than the result.
- **Two place modes**: by prompt (the default: one general paragraph for any reel, nothing to draw) or by picture, a
  strict restyle of the source's own frame.
- **Clothes by colour only**: positions and colours, never a garment's name.
- **The source goes muted** and `finish` lays its sound back; no audio reference unless there is a new voice.
- **`remake.py grid`**: a plain grid over a refused reference, picture or video, with the presets the public grid
  tools use; **`remake.py lint`**: the plan's gaps before anything is uploaded; `check` now measures whose face the
  remake has.
- A table of refusals and what to do about each, in SKILL.md and AGENT_GUIDE.md. No line is ever chosen: the service
  routes the order.

## 0.3.0 (2026-12-10)

New skill:
- `tikiapi-reel-remake`: a viral Reel, TikTok or Short remade for US traffic or any country's, in one Seedance order:
  your character, the original clothes in another colour, a new place that reads as the target country in every frame
  (the US by default, any country), and the original's motion, timing, joke and sound 1:1, checked side by side with
  a motion-sync score. `AGENT_GUIDE.md` takes a new user from sign-up and the key to a finished remake. Scripts: `reel_prep.py` (timed contact sheets, sound, loudness, cuts), `erase_text.py` (finds and
  erases burned-in text in any language), `place.py` (a fresh local room from the first frame, with 6–10 country
  traces; a log keeps styles, teams and props from repeating), `remake.py` (one `plan.json` → prompt, free dry run
  with the price, order that never repeats, finish with the text translated and restyled, check), `overlay_text.py`.
  Geo profiles for US, GB, DE, FR, ES, MX, BR.

## 0.2.0 (2026-11-16)

New skills:
- `tikiapi-director`: a scene into a short brief, a reference list, a shot breakdown with timings and a Seedance
  prompt in twelve fixed blocks; long scenes split into clips that cut together.
- `tikiapi-location`: one consistent place for image models: an empty plate, characters placed into it as a video's
  first frame, an angle set that keeps the geometry and light, and one-detail edits; light by direction, quality and
  colour temperature; wording per model.
- `tikiapi-motion-transfer`: a reference video's motion onto new characters with Seedance 2.x reference video: copy
  the body, only the camera, or the body under a new camera, with the mouth decided first.
- `tikiapi-story-bible`: interviews the person about their world and writes a project skill they install, so every
  later prompt keeps the characters, places, rules, look, sound and timeline.
- `tikiapi-launch-video`: a project or a website as a short launch video, adapted from brag-slim (MIT): free motion
  graphics, or upgraded with generated shots, a music bed, a sound effect and a voice line, priced before spending.

Changed:
- `tikiapi-character`: built in four stages (face, details, outfit, sheet) on neutral light-grey references; detail
  pictures saved as extra images; the sheet is for people, never a model reference.
- `tikiapi-generate`: limits and prices only from the live model list; music, sound-effect and speech models in the
  usual picks; references named by kind ("video 1", "audio 1").
- Every skill reads current limits from `list_models` and prices paid steps with `estimate_cost`; model names are
  examples, never fixed limits or prices.

## 0.1.0 (2026-11-15)

First release: `tikiapi-generate`, `tikiapi-character`, `tikiapi-ad-video`, `tikiapi-ad-script`, `tikiapi-audience`,
`tikiapi-look`, with plugin manifests for Claude Code, Codex and Cursor.
