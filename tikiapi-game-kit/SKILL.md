---
name: tikiapi-game-kit
description: >-
  Make the art and sound of a game from the coding session with TikiAPI, all in one approved style: characters and
  their run cycle, item icons, UI, tiles, backgrounds, sound effects, songs, voice lines and a teaser clip, cut out
  with real transparency, sized, named and wired into a Godot, Unity, Unreal or browser project, the whole list priced
  before anything is spent. Use whenever someone builds a game and needs game assets, sprites, a soundtrack, voices,
  key art or a trailer, wants placeholders, grey boxes or programmer art replaced, says "I can code but I can't draw",
  or complains that the game's pictures don't look like one game, came with a fake transparent background, or that the
  hero slides without moving its legs. Doesn't make 3D models or rigs.
license: MIT
---

# TikiAPI: game kit

The person can code and can't draw. They get files that look like one game, cut out, sized, named and in the project's
own folders, for a total they said yes to, without leaving this session.

Calls follow the `tikiapi-generate` skill: the key from `TIKIAPI_KEY`, never printed; models, limits and prices only
from `list_models`; a slow order is waited for, never placed twice. Model names here are examples of what is on sale.

| Step | What comes out | Stop |
|---|---|---|
| 1. Look | Engine, sizes, what is missing | At most three questions |
| 2. Style | A style sheet picture and `STYLE.md` | Its price first, then **yes to the look** |
| 3. List | Every file, a price on every line, one total | **Yes to the total** |
| 4. First slice | One of each kind, inside the running game | Yes |
| 5. The rest | Pictures in batches: checked, cut, placed | Each batch shown |
| 6. Sound | Effects, songs, voices | One voice take per character |
| 7. Teaser | One clip from the approved art | Its price again |
| 8. Hand over | Everything wired in, the manifest, what it cost | |

**Say early what this doesn't make:** 3D models, rigs and skeletal animation. It makes pictures, sounds, songs, voices
and clips. A 3D game can still get its textures, icons, UI, key art and sound here. A 2D character seen from the side can
get a **real run in 8 frames** ([run cycle](references/run-cycle.md)): put it in the list whenever the hero runs, as
a hero sliding on still legs looks broken. Everything else (idle, jump, hurt) is a separate still pose. Only the run has
been tried: offer a walk, an attack or another view as a try, never as a promise.

`scripts/kit.py` does the local half for free: it reads the project, guards the budget, cuts, sizes and checks files,
and finds where a song loops.
Run it from the game's root, by its path in this skill's folder. It needs Python with numpy and Pillow:
`uv run <path>/kit.py …` brings both for one run; ask before installing them.

**In a chat without the project's files** (claude.ai, ChatGPT) the order and the stops are the same: keep the list and
the running total in the conversation. Run `kit.py` on the results if code can run there; if it can't, get real
transparency from a layers model, or say that the flat colour is still to be cut out. Give every link with the file
name and folder it belongs in.

## 1. Look

```bash
python <this skill>/scripts/kit.py scan .
```

It prints the engine, the game's resolution, files the code asks for that aren't on disk, placeholders, empty art
folders, shapes drawn in code, and the art already there. Then open the main scene, the item or enemy data and the
README: names in the code say what the game needs better than a question does.

Ask only what the project can't answer, three questions at most, in one message:
1. How should it look? Three words, or a picture of theirs.
2. Which part first: the whole game, or the first level?
3. The most they want to spend.

No project yet, or no access to the files: ask for the game in one sentence, the engine and view, and the look.

Work in `game-kit/` at the project's root, outside the folder the engine imports: `STYLE.md`, `style-sheet.png`,
`kit.json` (the list, the budget and the manifest in one), `raw/` for originals, `boards/` for pictures to look at.

## 2. Style

Pictures drift apart when each one is made from words alone. So first one picture that shows the whole look, and every
later picture is made with it as a reference. Start `kit.json` with this one order, price it with one retry, ask,
record the yes (step 3), make it, show it, and don't go on without a yes to the look. Then write `STYLE.md`: the view,
line, light, palette in hex, proportions, sizes, the key colour, and the **style block**, 60–90 words that open every
later prompt word for word. The sheet's prompt and the template: [style](references/style.md).

If the game already has art the person likes, that art is image 1 of the sheet, and the new pictures follow it.

## 3. List and price, then stop

1. Write the list into `kit.json`: `files`, one per file the game loads, with its path, size and what it replaces; and
   `orders`, one per thing to pay for. Several small files can come from one order: nine icons on one sheet.
2. Price every distinct order with `estimate_cost`: the same model, size and length cost the same, so ask once per
   kind. Speech has no estimate: characters read × the price per million in `list_models`.
3. Give every picture two tries in the budget: people who published their counts kept one picture of every two or three.
4. `kit.py budget game-kit/kit.json` adds it up.

Show one table (what, how many files, price, tries, most it can cost), the total with every retry, and what one retry
costs. Check `get_account` for the balance. **Wait for a clear yes to that total**, then record it:
`kit.py budget game-kit/kit.json --yes <total>`. It covers the orders now in the list and nothing added later. The
format, a short example, and ways to make the list cheaper: [list and price](references/list-and-price.md).

**Never go past the yes.** Before every order run `budget … --next <order id>`: `STOP` means ask. After every order
write its id and `charged` into the line. Something new gets its own line, its price and a new yes. Suggest an API key
of its own with a daily limit (tikiapi.com/dashboard/keys): then our side stops too.

## 4. First slice

Before the batch, make one of each kind the game shows together: the hero, one icon sheet, one tile or background. Cut
them, place them, run the game and look at a screenshot at its real size. That is where a wrong scale, a wrong outline
or a muddy silhouette shows, and fixing the style block now costs one picture instead of thirty.

## 5. The rest of the pictures

The route for each kind, with prompts: [pictures](references/pictures.md). In short:

1. **Order in batches.** `generate` with `wait: false` for each, no more at once than `get_account` shows free under
   `at_once`, then one `wait_for_generations` (up to 12 ids). Every order sends the style sheet; a returning character
   also sends its approved picture. Download each result into `game-kit/raw/` as soon as it is done.
2. **Transparency is made, not asked for.** Asking for "a transparent background" can paint a checkerboard. Ask for one
   flat key colour the art doesn't use, then cut it here, free: `kit.py cut`, or `kit.py pieces` for a sheet. For glow,
   smoke, see-through glass and parallax planes, order a split from a layers model: it returns real transparent PNGs.
3. **Check every file:** `kit.py check game-kit/kit.json` for transparency, format and size, then `kit.py board` with
   the style sheet beside it, and look: line, light, palette, proportions, and whether it reads at its real size.
4. **Fix, don't re-roll.** Nearly right: send the picture back as image 1 with "change only …, keep everything else
   exactly as it is", and name the colour in hex and the background again.
   Off style: order it again with the sheet as image 1. Both cost a try. After the last try show the best and ask.
5. **A hero that moves gets the run:** `kit.py guide` draws the eight poses, one order dresses them as the approved hero,
   `kit.py frames` cuts them into files that run in place: [run cycle](references/run-cycle.md).
6. Save under the final name in the game's folder ([engines](references/engines.md)) and mark the file `made`.

## 6. Sound

Effects, then songs, then voices: [sound](references/sound.md). A song order brings two takes: send both. Play one voice
take per character to the person before the rest of its lines. Results are MP3: `kit.py loop` turns a song into an OGG
that repeats without a click, and short effects become WAV.

## 7. Teaser

Last, because it is made from approved art: a key-art frame, its yes, the clip's price, its yes, then one order. How,
and what stores say about trailers: [teaser and store](references/teaser-and-store.md).

## 8. Hand over

- Put the files in place of the placeholders: the same path, name and size keeps every link and layout. Where the code
  draws a shape, change the code to load the file. Run the game or its import, and fix what it reports. Commit only if asked.
- `kit.json` is the manifest: every file with its prompt, model and price. Update the statuses and keep it with the
  game: a new icon next month starts from `STYLE.md` and the sheet.
- Say what was made, what it cost (the sum of `charged`) against the yes, what is still missing, and what they need to
  find elsewhere.
- **AI disclosure.** Stores ask. Open the store's own page, read today's wording, and draft the answer from the
  manifest: [teaser and store](references/teaser-and-store.md).
- **Rights.** Say only what TikiAPI's terms say: within what the law and the model owners allow, the results are the
  person's to use, and they are responsible for how. No file comes with a licence document. Never call a song or a
  voice "royalty-free", "cleared" or "exclusive".
- Links die after 30 days: every original they may need sits in `game-kit/raw/`.
