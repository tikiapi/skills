# Prompts

Fill the square brackets. Keep the reference roles in the first lines, the timed moments in the middle and the
costliest locks at the end. Plain words, no "cinematic", "8k", "masterpiece": the goal is a real phone video.

## 1. The empty place (image model, the source's first frame as the only reference)

```text
Edit this photo. Remove [the woman] completely, with [her phone and her hands]: nobody is in the frame.
Keep the layout exactly as it is, every shape in the same position, size and outline, seen from the same camera:
[the big back cushion filling the right half, the round armrest at the left edge, the blanket heaped across the
bottom left, the shelf along the top edge] where they are now.
Only restyle the materials and colours into [a cozy American suburban living room]: [the grey wall becomes a warm
white painted wall; the pink corduroy cushions become light oatmeal linen; the black blanket becomes a caramel brown
sherpa throw].
Real unedited phone photo, the same light and time of day, natural colours, no text, no people.
```

Name every big shape and where it is in the frame ("the right half", "the left edge", "the bottom left"). A model
told only "keep the layout" moves the furniture back and shows more of the room.

## 2. The country's traces (the same model, the picture from prompt 1 as the reference)

`place.py pick` writes this prompt for you from the geo profile, with a fresh style and team each time. By hand:

```text
Edit this photo. Keep the camera, the framing, the layout and every piece of furniture exactly as they are, and
nothing on the seat or the bed where a person would be. Make it [a Southern suburban home: crown molding, warm beige
walls], full of [United States] details, placed on the walls, shelves, sills and edges where a person lying or sitting
there would not cover them: [a signed Tennessee Volunteers jersey in a frame; a Tennessee Volunteers foam finger on a
shelf; a ceiling fan; a framed family portrait in a gold frame; a Chick-fil-A cup; a white American duplex power
outlet and a white rocker light switch; a round white Honeywell thermostat]. A window shows [a lawn with a sprinkler
and a minivan].
Real unedited phone photo, natural daylight, natural colours, no people, no written words except brand and team logos.
```

- **In bulk:** 6–10 traces per place. One flag on a wall is a prop; ten small things are a country.
- **Local before national:** a local sports team (a jersey, a pennant, a poster, a blanket, a cap), a store bag, a
  drink, a thermostat. The national flag at most once in five places and never twice in a row.
- **Never the same twice:** a new room style, team, window view and props every reel. `place.py` keeps a log
  (`~/.tikiapi-remake/places_log.jsonl`) and skips what the last reels used.

Put the traces where the person won't cover them: above the head, beside the body, in a window. The lists per
country are in [country-markers](country-markers.md) and `geo/<code>.json`.

## 3. The Seedance order

```text
Video 1 is the motion reference only: follow its camera, framing, her body movement, poses, hand gestures, head
motion, lips and timing second by second. Take nothing else from video 1: not her face, hair, clothes, skin,
tattoos, the place or any text.
Image 1 is [Michelle]'s character card: one and the same woman in several views; take her face, glasses, hair and
figure from it, not her [coral dress]. Image 2 is the empty place, seen from the camera of video 1.
Audio 1 is the soundtrack: keep it exactly; her lips, breathing, laughs and gestures follow it.
She is [Michelle, about 60: black rectangular glasses, shoulder-length curly grey hair, a full curvy figure]; she
wears [the woman's fitted short-sleeve cropped tee in soft aqua instead of white; below it only bare hips and bare
legs, no shorts], nothing added; clean skin, no tattoos.
The place is image 2, exactly: [a Florida living room with a Miami Dolphins pennant, a Honeywell thermostat, white
plantation shutters]; she [lies back on the grey sofa] of image 2 where the woman of video 1 [lies].
[0-2 s: ...]
[6.5-7 s: she lowers her hand; a small drop of white lotion on her lower lip, small but clearly visible for a moment;
she licks it off once and it is gone.]
Real unedited phone video, natural light, natural colours, no text, no captions.
Locks: one woman only, [Michelle]'s face and glasses in every frame, no tattoos, the same place from the first frame
to the last.
```

Notes:
- Write timed lines only for the must-keep moments. The motion already comes from video 1, and extra timestamps
  fight it.
- A tiny detail must be described as "small but clearly visible". "Barely visible" gets dropped.
- If the person's mouth is hidden for most of the reel (behind a hand, out of frame), say so. The sound still sets
  the timing of the body.
- For two people, bind them by position: "the person on the left in video 1 becomes the woman of image 1".
- The outfit is the source's own clothes in another colour: the same cut, fit, length and bare skin. Name what is
  bare and what must not appear ("bare hips and bare legs, no shorts, no skirt"). Never add a garment: a loose tee and
  shorts over a reel whose joke is skin kill the joke.
- The mouth copies the source's mouth: "her mouth does exactly what the woman's mouth does: slack and half open; she
  does not sing and does not mouth the words of the music". Never write "lips moving with the sound" for a music track.
- `remake.py prompt` builds this prompt from `plan.json` ([plan-format](plan-format.md)).

## Fixes

| Symptom | Fix |
|---|---|
| The place drifts back to the original's place | Image 2 too unlike the source's layout: redraw it with prompt 1, naming more shapes |
| The original person's face shows through | Add "not her face, hair, skin or tattoos" to the video 1 line; put the identity lock at the end |
| The card's outfit appears | "not her [dress]" in the image 1 line, and the outfit in words |
| The source's colour comes back | Name the new colour on every item: "the same tee in soft aqua instead of white" |
| A garment appears that the source doesn't have | Name what is bare: "below the top only bare hips and bare legs; no shorts, no skirt" |
| She sings along to the music | "Her mouth does exactly what the woman's mouth does; she does not sing" |
| She sits up or the pose changes | The place picture is framed wider than the source: redraw it with the same distance and crop |
| The place looks generic, not local | More traces, bigger and higher in the frame (a jersey over the sofa, not a coaster) |
| Two copies of the character | "one and the same woman in several views" for the card, "one woman only" in the locks |
| Burned-in text comes back | The source still has it: erase it before the upload |
| A must-keep moment is missing | Make it a timed line with a visible end state; one redo, one change |
| The order is refused | Reword the action plainly, without explicit words; nothing was charged |
