# Pictures: the route for each kind

| Kind | Order | Then |
|---|---|---|
| Hero, enemy, prop | One object on the key colour | `kit.py cut` |
| Item icons, small props | Up to nine on one sheet, on the key colour | `kit.py pieces` |
| Poses of one character | One order per pose, the approved hero as image 2 | `kit.py cut --anchor bottom` |
| A run, 8 frames | One sheet: the approved hero and a pose guide drawn by `kit.py guide` | `kit.py frames`, see [run cycle](run-cycle.md) |
| Ground, wall, fabric texture | One flat texture, edge to edge | `kit.py tile` |
| Background | One scene without characters | Resize |
| Parallax planes | The approved background, split by a layers model | Resize every plane alike |
| Smoke, glow, see-through glass, fire | On black for an additive blend, or a layers split | Look below |
| Buttons, panels, frames | Empty, no words, on the key colour | `cut`, then nine-slice in the engine |
| Key art, app icon, store pictures | One scene, the hero as a reference | Resize |

Every prompt opens with the roles and the style block from [style](style.md). `<…>` below is yours to fill.
`aspect_ratio` and `resolution` come from the model's `capabilities`. The real pixels can differ from the name of the
resolution, and the file may be a JPEG, PNG or WebP: always save through `kit.py` or an image library, never by
renaming.

## One object on the key colour

```
<roles> <style block>
<The subject: who or what, pose, direction it faces.> One single object, whole, nothing cut off, centred, filling
about 80% of the frame. The background is one perfectly flat, uniform, pure chroma magenta #FF00FF from edge to edge:
no floor, no shadow, no gradient, no glow, no reflections. No magenta anywhere on the object. No text.
```

`kit.py cut game-kit/raw/hero.png assets/characters/hero.png --size 256x256 --anchor bottom`

- "The background isn't one flat colour": the picture came on white or with a gradient. Order it again, with the
  background sentence first.
- "Traces of the key colour": something soft or see-through is in the picture (hair wisps, glow, glass). Remove it
  from the prompt, change the key colour, or use a layers split.
- Glass and gems: "drawn opaque, pale blue", in the prompt, and they cut as cleanly as the rest.
- Say which way it faces, once and for all characters ("facing right"); the engine mirrors the other side.

## Icon sheet

```
<roles> <style block>
Nine separate game items in a 3 by 3 arrangement, all at the same scale and angle, with very wide empty gaps between
them, no item touching another or the edge. In reading order: 1 <a brass key>, 2 <a red potion bottle>, … 9 <…>.
Each one a single object. Glass is drawn opaque, pale blue. The background is one perfectly flat, uniform, pure chroma magenta #FF00FF from edge to
edge: no cells, no lines, no frames, no shadows, no text. No magenta on the items.
```

`kit.py pieces game-kit/raw/icons-1.png assets/icons --names key,potion,… --size 128x128`

It cuts by the gaps, not by equal cells, because a drawn grid is never even, and names them in reading order. If it
finds more or fewer objects than names it cuts nothing and leaves a numbered picture beside the sheet: look, then drop
a name, raise `--gap` (an item in two parts), or order the sheet again. Things that must keep their relative size (a small and
a big coin) need `--same-scale`. **Look at the names afterwards**: a model may swap two items.

Nine at 2K leaves about 600 pixels each, plenty for an icon. A hero, an enemy or anything seen large gets its own order.

## Poses of one character

First the approved standing hero. Then one order per pose, image 1 the sheet, image 2 the hero: "Image 2 is the same
character: keep the face, colours, clothes and proportions exactly. New pose only: <jumping, knees up, arms back>. The
same size in the frame as in image 2." Cut the standing hero first, with `--anchor bottom` and a `--size` with room for
the widest pose. It prints its scale: give that to the other poses as `--scale`, or a crouching hero is stretched to the
height of a standing one. Then compare them on one board. Give the engine these as separate textures.

Frames of a movement ordered one by one, or described in words, don't fit together. A run is ordered as one sheet over a
drawn guide: [run cycle](run-cycle.md).

## Ground, walls, textures

```
<roles> <style block>
A seamless game texture seen straight from above: <wet sand with a few shells>. Even light, no shadows from outside,
no single object that stands out, no perspective, no border, filling the whole square.
```

`kit.py tile game-kit/raw/sand.png assets/tiles/sand.png --size 512x512 --blend 4` blends the edges and writes a 3×3
picture to `game-kit/boards/`: look for a repeating spot and for half-faded stones. `--blend 4` is for drawn art with
outlines; a painted or photographic texture hides its seam better with the default, 15. The larger the file, the later
the eye finds the repeat: a 128-pixel strip of ground can show the top of a 512-pixel texture. `--axis x` is for a strip
that repeats sideways only.
Corners, slopes and edge tiles of a full tileset don't come out matching from one prompt: make the plain textures, and
let the engine's tilemap, masks or a drawn border do the edges.

## Backgrounds and parallax

Background: the roles, the style block, the place, the empty area where play happens ("the lower third is plain and
low in contrast"), "no characters, no text", at the game's own shape.

Parallax: get the flat background approved, then send it as the one picture to a layers model (the ids with `layers`
in `list_models`), naming the planes back to front: "Split this picture into 4 layers: the sky; the far islands; the
palms; the front rocks. Fill in what was hidden behind each." It gives the back plane as an opaque picture and the
others as PNG files with real transparency, all the full size of the canvas, so they stack at 0,0 without aligning.
`exact_images` in `list_models` says how many pictures it takes. It may cut the planes otherwise than you asked: look
at each one. The planes don't repeat sideways: `kit.py tile --axis x` helps with an opaque plane; for the others make
the plane wider than the level, or mirror every second copy.

## Glow, smoke, fire, see-through glass

A key colour shows through them. Either ask for the effect "on a pure black background" and draw it with an additive
blend, where black disappears (Godot `CanvasItemMaterial` blend Add, Unity's additive particle shader, Phaser
`setBlendMode('ADD')`), or use a layers split. Often the engine's own particles do it better, for free.

## UI

Buttons, panels and bars are ordered **empty**: "no words, no icons, a plain flat middle, corners all alike". Text
belongs to the engine: it must be translated, resized and read by a screen reader. Cut, then set nine-slice margins so
that the corners don't stretch. Make hover and pressed states with the engine's tint, not with more orders.

A logo or a title is the one picture with words: use the model `list_models` describes as good with text, and read
every letter.

## Key art, icon, store pictures

One scene with the approved hero, at the shape the store asks for today (its own page; sizes change). Leave the space
for the title empty and set the title in the editor. The app icon is one face or object, close, readable at 48 px, no
words. Store pictures must show what the game really has.

## Check before "done"

1. `kit.py check game-kit/kit.json` (or the files with `--transparent`): fake checkerboards, no alpha, wrong format,
   wrong size, art touching the edge, key-coloured fringe.
2. `kit.py board game-kit/boards/icons.png assets/icons/*.png --style game-kit/style-sheet.png`: each file on light and
   on dark, next to the sheet. Look at it yourself, then show it.
3. In the game, at its real size. This one decides.
