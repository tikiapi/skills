# The style: one picture and one page of rules

Two things hold a game's look together: a picture every order can see, and the same words at the start of every prompt.
Make both before any asset.

## Choose what to describe

From the person's three words, their references, the genre and the screenshots, decide eight things. Offer two or
three clearly different directions in a sentence each if they have no idea; don't ask eight questions.

| | Decide | For example |
|---|---|---|
| View | The camera of the game itself | side view at eye level; three-quarter from above; flat top-down |
| Shapes | The silhouette rule | round and chunky, nothing thinner than a finger |
| Line | Outline or none, its weight and colour | dark navy outline, even, 3 px at 128 px |
| Shading | How many tones | flat colour with one hard shadow tone |
| Light | One direction for everything | soft light from the upper left |
| Palette | 8–12 hex colours, each with a job | hero coral `#FF7A59`, danger `#D7263D`, pickups `#FFC857` |
| Detail | How much, at the size it is seen | reads at 48 px: three details at most |
| Proportions | Characters and objects | three heads tall, big hands |

Describe properties, never "in the style of" a living artist, a studio or another game: it is weaker than eight plain
decisions, and it invites a claim the person would have to answer.

**The key colour** is picked now too, for every picture that will be cut out: magenta `#FF00FF`, or green `#00FF00`
when the palette has pinks and purples. It must be far from every palette colour.

## The style sheet

One order on a model that takes several reference images (`max_reference_images` in `list_models`), 2K, 16:9.
If the person has art they like, send it as image 1 and start with "Image 1 is this game's own art: match its line,
shading, palette and proportions exactly."

```
A style sheet for a 2D game: one picture that shows how everything in the game looks.
<the style block>
On a plain light grey background, with wide gaps between the items, all drawn by one hand:
left: the hero, <who they are>, standing, full body, in the game's own view;
top right: four items from the game: <key, potion, coin, torch>;
middle right: one enemy, <what it is>, at the same scale as the hero;
bottom right: a small piece of ground with <two level elements>, and one empty UI button and panel.
No text, no letters, no labels, no logo, no colour swatches, no grid lines.
```

Look at it before showing it: is it the game's view, is the light the same on every item, does the smallest item still
read when you shrink it (`kit.py board` shows it)? Then show it and ask one thing: "Is this your game?" Change what
they name with an edit order: the sheet as image 1, "change only …, keep everything else".

Keep the approved file at `game-kit/style-sheet.png`. Orders can use its result link for 30 days; after that send the
file through `upload_media` again (uploads live 48 hours). It is a reference for pictures only: a video model given a sheet
draws a sheet.

## STYLE.md

```markdown
# <Game>: style

Approved <date> · sheet: game-kit/style-sheet.png · model: <id>, <resolution>

## Style block (starts every prompt, word for word)
<60–90 words: view, shapes, line, shading, light, palette with hex, detail, proportions>

## Palette
| Hex | Job |

## Sizes
| Kind | In game | File | Key colour |
| hero and enemies | 96 px tall | 192×192 at scale 0.5, feet on the bottom edge | FF00FF |
| item icons | 48 px | 96×96 at scale 0.5 | FF00FF |
| ground tiles | 64 px | 64×64, repeats | none |
| backgrounds | full screen | 1920×1080 | none |

## Never
<text in pictures, gradients, photographic textures, whatever this game must not have>
```

**A file that replaces a placeholder has the placeholder's size** (`kit.py scan` prints it), or everything in the game
suddenly changes size. Make it twice as large only if the game is shown larger than it is laid out, on dense screens
or in full screen, and then halve its scale where it is used. The sizes above are examples: take yours from the project.

## How every later prompt is built

1. **Roles first:** "Image 1 is the style reference: take its line, shading, palette, light and proportions. Don't copy
   its objects." When the subject is on the sheet itself: "The hero is the girl on the left of image 1: keep her face,
   hair, clothes and colours exactly", without the last sentence. With a returning character: "Image 2 is <name>: keep
   the face, colours and clothes exactly."
2. **The style block**, unchanged. Rewording it is how drift starts.
3. **The subject**, one short paragraph: what it is, its pose, its view, where it sits in the frame.
4. **The background:** the key colour line, or the scene.
5. **What must not be there:** "no text, no shadow on the ground, no frame".

## When a picture drifts

Compare it with the sheet on one `kit.py board`, and name the one thing that is off: thicker outline, softer shading,
warmer light, wrong proportions. Then:

- one thing off: an edit order, the picture as image 1, the sheet as image 2, "redraw image 1 with the line and
  shading of image 2, keep its subject and pose";
- everything off: a new order with the style sheet and the best approved asset of the same kind beside it;
- the same drift three times: the style block is missing a rule. Add it to `STYLE.md`, and say so.

Don't chain edits of edits: after two, go back to the sheet, because each pass loses a little.

**Pixel art** is its own risk: models draw pictures that look like pixel art, with uneven "pixels" and soft edges.
`kit.py cut … --pixels 32 --colors 16` snaps a picture to a true grid with a fixed number of colours. Make one sprite
this way and show it at game size before pricing a whole list.
