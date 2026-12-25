# A character that really runs

A hero that slides with still legs looks broken, and tweens don't hide it. A picture model asked for "eight frames of a
run" has to invent the moments. So the moments come from code: `kit.py guide` draws eight mannequins in the eight
moments of a stride, the model dresses them as the hero, and `kit.py frames` cuts them so that the hero runs in place.

Tried with real orders on one character, a cartoon girl of three heads, seen from the side. Not tried: a walk, a view
from above or at an angle, four legs, a long coat or cape, a weapon in the hands, pixel art. Say so before ordering one
of those, and order it as a try.

## 1. The guide, free

`kit.py guide game-kit/raw/run-guide.png --head 0.37`

`--head` is the head's share of the height: 0.37 for a chunky hero, 0.14 for a realistic adult. Measure it on the
approved picture, or the model has to choose between the guide's body and the hero's. Blue limbs are near the viewer,
orange ones are behind the body. Everything runs to the right.

## 2. One order

Image 1 the approved hero, image 2 the guide, 16:9, 2K. Upload both. A hero who **stands** in image 1 is the better
reference: in our try she was already running there, and one of the eight figures copied that pose instead of its own.

```
Image 1 is <name>, the hero of a 2D game. Image 2 is a pose guide: eight mannequins in 4 columns and 2 rows, the eight
moments of one running stride, all seen exactly from the side and running to the right.
Redraw image 2 with <name> in the place of every mannequin: the same character eight times. Each one takes exactly the
pose, the size and the place of the mannequin in that cell: the same angle of each thigh, knee, foot, upper arm and
elbow, the same height of the head, the same lean.
The colours of the mannequin only tell which limb is which: the BLUE arm and leg are the ones near the viewer, drawn in
front of the body; the ORANGE arm and leg are the far ones, drawn behind the body and one shadow tone darker. Do not
swap them. Always two legs and two arms.
Top row, left to right: 1 near leg reaches forward, heel touching down, far leg bent behind; 2 near foot flat under the
body, knee bent, far foot kicked up behind; 3 standing on the near leg, far knee swinging past it; 4 pushing off, near
leg stretched out behind, far knee lifted high in front.
Bottom row, the same with the legs changed over: 5 far leg reaches forward, heel touching down, near leg bent behind;
6 far foot flat under the body, near foot kicked up behind; 7 standing on the far leg, near knee swinging past it;
8 pushing off, far leg stretched out behind, near knee lifted high in front.
In all eight: <face, hair, clothes, shoes> and proportions exactly as in image 1, the same size every time. No blue or
orange limbs, no grey mannequin parts, no joints or guide lines left.
<style block>
The background is one perfectly flat, uniform, pure chroma magenta #FF00FF from edge to edge, with wide empty gaps
between the figures: no floor, no shadows, no cells, no lines, no numbers, no text.
```

## 3. Look at the sheet, at full size

- Frame 5 is **not** frame 1 again, and 6, 7, 8 are not 2, 3, 4: the leg and the arm in front of the body and those
  behind it have changed places. This is the mistake to expect, and in motion it is a limp.
- Two legs and two arms in every frame. Face, hair, clothes, height and line hold.
- The far limbs are one tone darker in **every** frame, not in some: at the game's size that tone is what lets the eye
  tell the legs apart.

**Uneven tone: free, by code.** Take the tone from a limb that has it and give it to the far limbs that don't. Points
are pixels on the sheet, in the middle of each limb; it fills up to the outline, so it is for flat art with outlines.

`kit.py shade game-kit/raw/run-1.png game-kit/raw/run-shaded.png --tone 902,613 --at 200,612 --at 468,431`

**One wrong frame: order that figure alone, 1:1, 1K.** Sending the whole sheet back with "change only figure 5" changed
nothing in our try, and was charged. What worked is the same recipe for one moment:

`kit.py guide game-kit/raw/run-guide-5.png --only 5`

Image 1 the hero in **another** pose (crop frame 3 or 7 from the sheet, or the standing hero), image 2 that mannequin,
and the prompt above for one figure: "Redraw image 2 with <name> in the place of the mannequin … Take only the looks
from image 1, not the pose", then the pose in words, limb by limb: which arm crosses in front of the shirt, which leg
comes out from behind the other, where each one points. In our try this put the arms right; the shorts still overlapped
as in frame 1, and the darker far leg made it read. Give the new figure the same tone, and cut it in with the
`--replace` below.

## 4. Cut

`kit.py frames game-kit/raw/run-shaded.png assets/characters/run --name hero_run --size 192x186 --replace 5=game-kit/raw/run-5-shaded.png`

Eight files at one scale, feet on one ground line, the head on one vertical, so nothing shakes; a replaced frame is
brought to the size of the others. It also writes the eight in a row and a GIF to `game-kit/boards/`, and prints how far
the planted foot moves in one frame. Look at both: no jump of the head, no frame that flashes, no limp.

## What it costs

One 2K picture for the sheet, and a 1K picture for each frame that has to be ordered alone; everything else is code. Put
both in the list as lines of their own, two tries each, before asking for the yes. In our try on 2026-12-25, with
`nano-banana-3`: the sheet $0.027, one frame $0.018, and $0.027 for the edit that changed nothing. Today's price is what
`estimate_cost` says.

## 5. In the engine

**Frames per second = the ground's speed in pixels a second ÷ the foot's step that `kit.py frames` printed** (times the
sprite's scale, if the engine scales it). Any other number and the feet slide. When the speed changes in the game,
change the animation's speed with it. In the air show frame 4 or 8 and hold it; start again at frame 1 on landing. Take
out the bobbing, tilting or squashing that stood in for the run. Feet are on the file's last row: put that row on the
ground. A running pose is wider than a standing one: play a jump over an obstacle and see that the back foot clears it.

Tried in Godot 4.8. The Unity and browser lines were not run by us: check them in your project.

- **Godot**: an `AnimatedSprite2D` in place of the `Sprite2D`, with a `SpriteFrames` resource: animation `run`, the
  eight files, Loop on, Speed from the formula; animation `jump`, one file. `hero.play("jump" if in_air else "run")`.
- **Unity**: import the eight as Sprites with one Pixels Per Unit and the pivot at Bottom, select all eight and drag
  them into the scene: Unity makes the Animation clip and the Animator. Set the clip's Samples from the formula and Loop
  Time on. The formula wants pixels: the ground's units a second × Pixels Per Unit.
- **Browser, Phaser**: `game-kit/boards/hero_run_strip.png` is the eight in one row. `this.load.spritesheet('run',
  'assets/sprites/hero_run_strip.png', { frameWidth: 192, frameHeight: 186 })`, then `this.anims.create({ key: 'run',
  frames: this.anims.generateFrameNumbers('run', { start: 0, end: 7 }), frameRate: 15, repeat: -1 })` and
  `hero.play('run')` on a `this.add.sprite`. Without a library: draw the part of the strip at `frame * 192`.
