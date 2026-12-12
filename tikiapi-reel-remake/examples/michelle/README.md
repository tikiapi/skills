# Example: Michelle

Michelle is TikiAPI's own AI character: a woman of about sixty with silver-grey curls and black rectangular glasses.
These are the exact pictures of one paid remake, a 15-second talking reel shot in a bathroom, whose source woman was
Michelle's own type. One sheet gave a face between the two; these key frames gave Michelle (motion 0.84, face 0.71 to
her picture and 0.40 to the source woman). Take the files as a pattern for your own character, or use them as they are
to try the skill.

The source reel is not here: it is somebody else's video. Bring your own.

| File | What it is | Made with |
|---|---|---|
| [card.jpg](card.jpg) | the character card for recipe A: a headless body in four views, a large face, small heads | `seedream-5.5`, 2K |
| [face.jpg](face.jpg) | the face close-up: `face` in the plan, the last picture of the order | cut from a card |
| [expressions.jpg](expressions.jpg) | four expressions, heads only | `seedream-5.5`, 2K |
| [body.jpg](body.jpg) | the build without a head, already in the reel's clothes and new colours | `seedream-5.5`, 2K |
| [place.jpg](place.jpg) | the new room, drawn on the source's own first frame | `place.py make` |
| [key_0.jpg](key_0.jpg) … [key_14.5.jpg](key_14.5.jpg) | eight key frames: the source's frame at that second with Michelle in it | `nano-banana-3`, 2K |
| [keyframes_sheet.jpg](keyframes_sheet.jpg) | the eight key frames side by side | |
| [plan.json](plan.json) | the plan of that order | |

The same files are at `https://cdn.tikiapi.com/examples/reel-remake/michelle/<file>`.

![The eight key frames](keyframes_sheet.jpg)

## How each picture was made

**The card** — the prompt in [character-card.md](../../references/character-card.md), the headless variant, with a face
picture and a full-length picture as the two references.

**The expressions** (reference: the face picture):

```text
A photoreal expression sheet of one woman, 16:9, on a light warm-grey background. Image 1 is her: exactly this face
(face shape, eyes, nose, lips, smile lines), these silver-grey shoulder-length curls, these black rectangular glasses
in every picture. Four large portraits of the same size in one row, front view, looking into the lens. Each shows the
head only, from just above the hair to just under the chin, with her neck down to its base: no shoulders, no chest, no
clothes. Left to right: 1) talking, mouth open mid-word, lively eyes; 2) a wide warm laugh with teeth; 3) surprised,
brows raised, mouth in a small O; 4) a playful knowing smirk, one brow slightly up, lips closed. Skin: keep it exactly
as smooth as in image 1. Never add wrinkles, sagging, age spots or veins. Real photographs, natural skin texture, soft
even light, a plain light warm-grey wall. No text, no labels, no logos.
```

**The body** (reference: a full-length picture):

```text
A photoreal body reference sheet, 16:9, on a light warm-grey background. Image 1 is a full-length photo of a woman: use
her figure only, not her dress. Four views of the same body side by side at the same scale, standing relaxed, arms
slightly away from the body: front, three-quarter, strict side profile, back. Every view is framed from the base of the
neck down to the bare feet: the picture is cut off just above the collarbones, so there is no head, no chin, no hair
and no glasses in the picture at all. The figure is exactly the woman of image 1 in every view: [her build in plain
words]. Do not slim her. She wears a loose sleeveless tank top in plain sage green, no print and no text on it, and
short navy-blue shorts; barefoot. Arms, shoulders, hands and legs are smooth, clean bare skin: no tattoos, no marks.
Real photographs, natural skin texture, soft even light. No text, no labels, no logos.
```

The clothes on the body sheet are the source reel's own garments in the new colours: a key frame then has one answer
to "what does she wear".

**The key frames** — `remake.py keyframes work/ --at 0,1.5,3.5,6.5,8,9,10,14.5 --image-model nano-banana-3`; the
prompt and the checks are in [keyframes.md](../../references/keyframes.md).

## What it cost

Eight key frames on `nano-banana-3`: 8 picture orders. One 15-second 720p Seedance order. `remake.py bill` prints the
prices of your own run.

## What is still wrong in the result

The source woman's small wrist and forearm tattoos and her necklace came through, although every key frame has clean
arms. This is the open problem of the method: [recipes.md](../../references/recipes.md).
