# The list, the price and the yes

## Where the list comes from

`kit.py scan` first, then the code: item tables, enemy data, scene nodes, `play("…")` calls, menu screens. Put the
files the code already asks for on top, under exactly the names it uses. Don't pad the list. What people forget: the
app icon, an empty state, button states, the pause and game-over screens, UI clicks.

## kit.json

One file is the list, the budget and the manifest. Prices are strings in dollars, copied from `estimate_cost`; the
numbers and model names below are made up.

```json
{
  "game": "Tide Runner",
  "engine": "godot",
  "key": "FF00FF",
  "orders": [
    { "id": "style", "what": "Style sheet", "model": "<model id>", "resolution": "2K", "price": "0.10", "tries": 2, "made": [] },
    { "id": "icons-1", "what": "9 item icons on one sheet", "model": "<model id>", "resolution": "2K", "price": "0.10", "tries": 2, "made": [] },
    { "id": "sfx-jump", "what": "Jump sound, 1 s", "model": "<model id>", "seconds": 1, "price": "0.01", "tries": 2, "made": [] }
  ],
  "files": [
    { "file": "assets/icons/key.png", "from": "icons-1", "size": [128, 128], "transparent": true, "status": "planned" },
    { "file": "assets/audio/jump.wav", "from": "sfx-jump", "status": "planned" }
  ]
}
```

- `orders[].made` gets one entry per order placed, **as soon as it is placed**: `{ "id": "<order id>" }`, then
  `"charged": "…"` when it is done. An entry without `charged` still counts at full price. A failed or refused order
  costs nothing: write `"charged": "0"`.
- `approved_usd` and `approved_orders` are written by `kit.py budget … --yes`, never by hand and never before the
  person has answered.
- `files[].status`: `planned` → `made` → `approved` → `wired`. Add `prompt` and `model` when a file is made: with the
  orders' ids, that is the manifest a store's AI question is answered from.
- `size` and `transparent` are what `kit.py check` tests the file against.

## Pricing it

- `estimate_cost` takes the same fields as `generate`, so price the order you will really place, with its resolution,
  length and references. One estimate covers every order of the same shape.
- `speak` has no estimate: price = characters of the text, direction included, × the price per million characters
  of that voice model in `list_models`.
- `kit.py cut`, `pieces`, `tile`, `check` and `board`, and what the engine does itself, cost nothing.
- **Tries.** One wanted picture is about two or three made ones, by the counts game teams have published. Two tries is
  a fair budget; leave a third for the hero and key art. Sounds: two. A song: one, because it brings two takes. Clips:
  one, and price a retry apart.

## What to show

```
Tide Runner, art and sound                       price    tries   at most
Style sheet, 2K                                   $…       2        $…
9 item icons (one sheet, 2K)                      $…       2        $…
…
If every first try is right: $…      The most it can cost: $…
One more try of a picture: $…   of a song: $…   Balance: $…
Not included: the teaser, priced once the art is approved.
```

Then: "Shall I go ahead, up to $… in all?" A yes to the style sheet isn't a yes to this.

```bash
kit.py budget game-kit/kit.json --yes 0.90          # their total, the style sheet included
kit.py budget game-kit/kit.json --next icons-1      # before each order: OK, or STOP and why
```

## If it is too much

In this order: small items share a sheet; the first level only; 1K where the file is small in the game; colour
variants made by the engine's tint instead of an order; one music loop used in two places at another speed; free
library sounds for footsteps and clicks. Don't cut the style sheet.
