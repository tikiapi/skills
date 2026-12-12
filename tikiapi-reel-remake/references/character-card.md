# The character card

One picture that carries the whole character into the order: image 1. The run that gave the character's own face had
one sheet; cut into two pictures (`"character_pictures": "pair"`) it is still accepted, but the sheet is the default.

## What is on it

One 16:9 picture, real photographs on a plain light wall, no text, no labels, no frames with titles.

- **The face, large.** One front close-up that takes a third of the card or more, every feature sharp; next to it two
  or three smaller heads: three-quarter, strict profile (the nose points at the edge, one eye visible), and one or two
  expressions the reel needs (an open smile, mouth open mid-word). Heads only, from the hair to under the chin: no
  shoulders, no chest. Six or more expression panels make the faces drift apart; keep it to a few.
- **The body, full length.** Three to five views at the same scale: front, three-quarter, side, back. Arms and legs
  bare and clean: what the skin shows on the card is what the model draws. A card with the body cut at the neck (no
  head on the body views, the face only in its own part) keeps face and body from mixing on the card; in the clip it
  has not yet beaten the plain sheet, so treat it as a variant to try, not a rule.
- **Nothing else.** No round detail insets, no close-ups of jewellery or of a knot on the dress. Glasses and hair stay
  the same in every panel: they are what the face is recognised by.
- **Clothes.** The clip takes the clothes from the source video, recoloured; say so in the prompt (`remake.py` does).
  A sleeve or neckline on the card can still leak into the clip: dress the card plainly, close to what the reels of
  this character usually wear.

## Which model draws it

Try them in this order and keep the first card that is the person:

1. **Seedream 5.5** (2K). Keeps skin as it is in the references and keeps a full figure full.
2. **Nano Banana 3 / Pro** (4K). The cleanest layout and exact panels, but it ages skin: a woman of sixty gets
   wrinkles, veins and a drier figure than her references, even when the prompt forbids it. Good for young skin.
3. **GPT Image**. Follows a layout well; tends to smile and to make limbs sinewy. Use it when the two above fail.

Give two references: a face picture on a neutral background and a full-length picture. A reference with a coloured
room leaks its room; the reference's own shoes and outfit leak too unless the prompt names what she wears.

## The prompt, to adapt

```text
A photoreal character reference card of one woman, 16:9, clean panels on a light warm-grey background. Image 1 is her
face and image 2 is her figure. Left half, the body: four views side by side at the same scale, standing relaxed, arms
slightly away from the body: front, three-quarter, strict side profile, back. [For the headless variant: each view is
framed from the base of the neck down to the bare feet, cut off just above the collarbones: no head, no chin, no hair.]
The figure is exactly image 2: [build in plain words]; [the outfit, plainly]; barefoot.
Right half, the face, exactly the woman of image 1 ([hair], [glasses]): on top one very large front close-up, neutral
and relaxed, the biggest panel of the card. Under it a row of small head-only portraits of the same size:
three-quarter view, strict side profile, a warm open smile with teeth, mouth open mid-word as if speaking.
Every face picture shows the head only: from just above the hair to just under the chin. No shoulders, no chest.
Skin: keep it exactly as smooth as in the references. Never add wrinkles, sagging, age spots or veins anywhere.
Arms, shoulders, hands and legs are clean bare skin: no tattoos, no marks.
Real photographs, natural skin texture, soft even light, no shadows on the wall. No text, no labels, no logos.
```

## Pictures for key frames

A reel that needs key frames ([keyframes](keyframes.md)) takes the character apart instead of one card:

- **face**: one sharp front close-up, head only, neutral. Cut it from the card's big face.
- **body**: the build in four views **without a head**, already wearing the reel's own clothes in their new colours.
- **expressions** (optional): four heads in a row, talking, laughing, surprised, a closed-lip smile. Few and large:
  more than six or eight small panels and the faces start to differ.

The prompts of all three and the finished pictures of one character: [examples/michelle](../examples/michelle/README.md).

## Check the card before it is used

- Is it the person? Compare the big face with the reference at full size, not as a thumbnail.
- The same glasses and hair in every panel; a panel without them is painted out or the card is redone.
- Skin no older than the references; the figure no slimmer.
- Bare arms and legs clean.
- 0.4 to 2.5 wide for its height, and no larger than the clip needs: `remake.py` fits it.
