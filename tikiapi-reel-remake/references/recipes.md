# Which recipe for which reel

One Seedance order remakes a reel, but not every reel takes the same order. This page says how to tell which one a
reel needs, what each costs, and everything that was tried on the way, with the numbers. Read it before the plan.

Two numbers are used throughout, both from `remake.py check`:

- **motion**: how closely the remake moves with the source, second by second. 0.75 and up is a copy, below 0.5 the
  action was acted again in its own time.
- **face**: likeness to the character's picture / to the person in the source. 0.36 and up means "the same person".
  A good remake is high on the first and low on the second.

## Why one reel is easy and another is not

The model changes the person only as far as it is forced to. It sees the source person in hundreds of frames and your
character in one picture.

- The source person is clearly another type than the character (a young brunette, the character a grey-haired woman
  in glasses): nothing fits, the model has to replace everything, and the face comes out as the character's.
- The source person is the character's own type (the same age, a similar build): she "almost fits", so the model
  keeps her face and body and only repaints the hair. The result is a mean of the two.
- A talking close-up makes it worse: the face is large and in the frame all the time, so any mix is seen.

## Three questions before the order

1. Is the source person the character's own type: age, hair, build? Judge by eye on a frame; the face number does not
   catch it (the source woman of our hard reel scored only 0.19-0.24 against the character's pictures and still
   blended).
2. Is there anything on the source person's bare skin: tattoos, scars, jewellery?
3. What carries the reel: the motion, or the face and the speech?

| The reel | Recipe | Extra cost |
|---|---|---|
| Another type, clean skin, any content | **A. One sheet** | none |
| The character's own type, or a talking close-up, or A came back blended | **B. Key frames** | one picture per key frame |
| One sheet blended and the reel is short and simple | **B with a single key frame** (a first frame) | one picture |
| Tattoos or jewellery on the source person | A or B as above; **the marks stay**, see below | |

Always, in every recipe:

- Video 1 is the source as it is, **with its sound**. The lips follow the speech the model hears.
- The place is a picture drawn on the source's own frame (`place.py make`), or it is already inside the key frames.
  A place described in words re-shoots the scene.
- No action is described in words. The video carries the motion, the pictures carry the look.

## Recipe A: one sheet

`plan.json` with `card`, `recolour`, `places` — the default of `remake.py`. The prompt is a full replacement of the
person, with the source's sound kept.

Worked on: a car reel (two people, a camera turn; motion 0.84, face 0.52 / 0.30) and a 20-second reel of a woman
running in and out of a door (13 s frame for frame, face 0.46 / 0.19; the last scene was acted again). In both the
source woman was young and nothing like the character.

Did not work on: a 15-second talking reel in a bathroom whose source woman was the character's own type. Motion 0.75,
but the face came out between the two (0.67 / 0.52) and her tattoos stayed.

## Recipe B: key frames

For each moment that matters, take **the source's own frame** at that second and replace only the person in it (and
the room, if the place changes) with a picture model. Send the source video, these frames in order with their seconds,
and one close-up of the face. How to make them: [keyframes.md](keyframes.md).

On the bathroom reel, eight key frames over 15 s gave motion **0.84** and face **0.71 / 0.40**: the gestures on their
own seconds, the character's hair and glasses, the new room, the same clothes in new colours. It is the best run of
that reel on both numbers.

A key frame is a picture order (a few cents each); the video order costs what it cost without them.

## Not solved: tattoos and jewellery

Small tattoos on the source woman's wrist and forearms came through into every remake of that reel, and so did her
necklace, in recipe A and in recipe B, although every picture of the character had clean arms. Naming the places in
the prompt (`source_marks`) and the line "no tattoos" did not remove them. A control video (below) did remove them,
but lost more than it gained.

Until this is solved: pick a source with clean bare skin when you can, look at the arms in `check_sheet.jpg` at full
size, and tell the person before the order that the marks may stay.

## Everything that was tried on the hard reel

One 15-second talking reel, the source woman of the character's own type, the same line and price each time.

| What was sent | Motion | Face (character / source) | What happened |
|---|---|---|---|
| Source video muted, face + body, "edit video 1" | 0.87 | 0.55 / 0.65 | the source woman with grey hair |
| The same pictures, "video 1 is a motion reference" | 0.80 | 0.53 / 0.67 | the same |
| Source video with sound, one sheet, full replacement (recipe A) | 0.75 | 0.67 / 0.52 | a mean of the two; tattoos |
| The same with a sheet of a headless body + heads | 0.81 | 0.56 / 0.57 | a mean; sleeves from the sheet's dress |
| A depth map instead of the video, one sheet, place | 0.87 | 0.68 / 0.33 | no tattoos; the source's hair shape and figure |
| A depth map, face + expressions + body, place | 0.86 | 0.52 / 0.36 | livelier face; still the source's hair shape |
| A skeleton video, a drawn first frame, face, expressions | 0.59 | 0.62 / 0.32 | the character, but her own gestures |
| **Source video with sound, 8 key frames, face (recipe B)** | **0.84** | **0.71 / 0.40** | the character, the gestures kept; tattoos |

What this says:

- **The more of the source person the model sees, the closer the motion and the more of her stays.** Key frames are
  the one way found to keep the source video and still get the character.
- **A muted source starves the lips.** Send the sound.
- **A depth map** (the video turned into grey shapes) keeps the motion and drops the tattoos, but the grey silhouette
  carries the source's hair and figure into the result.
- **A skeleton video** drops the look entirely and follows the gestures only loosely: the hands on the hips and the
  fists at the chin were gone.
- **A first frame drawn from scratch** is weaker than the source's real frame with the person replaced: the pose and
  the camera must be the source's own.
- **Words do not fix it.** "Never blend", "no tattoos", a list of what must not stay: no measurable effect. An action
  written into the prompt is acted on top of the source's.
- **Hiding the source's face** (blur, a grid) hides the mouth the lips are copied from. Not for a talking reel.

Other reels, the same lessons:

- A place described in words instead of a picture: the scene was re-shot and the motion acted again (0.42, 0.41 and
  -0.19 on three reels that gave 0.79-0.90 with a picture).
- A place picture drawn wider or from another angle than the source's frame: the model followed the picture, not the
  video (motion 0.28; the same reel with the place drawn on the frame: 0.84).
- A cut to another camera angle needs its own place picture and its own line; four cuts or more are better ordered
  shot by shot.

## Testing for yourself

Everything here was measured on our reels and our character. Yours may differ, and the tools to find out are in the
skill:

1. `remake.py dryrun` is free: it shows the exact order and its price.
2. Make the pictures on two or three picture models and compare them side by side before any video
   ([keyframes.md](keyframes.md), [character-card.md](character-card.md)). A picture costs a few cents, a clip about
   twenty times more.
3. One clip at a time. After each: `remake.py finish`, `remake.py check`, then look at `check_sheet.jpg` and at three
   or four frames at full size (arms, hands, skin).
4. Change one thing between two clips, or the numbers tell you nothing.
5. `remake.py bill` adds up what the work cost: the video first, then every picture.

A worked example with every input picture: [examples/michelle](../examples/michelle/README.md).
