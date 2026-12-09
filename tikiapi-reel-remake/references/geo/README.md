# Geo profiles

One file per target country, `<code>.json` (ISO 3166 alpha-2, lower case). `place.py pick --geo <code>` reads it and
draws a fresh place from it; `remake.py check` and the text step use `text_language`.

| Key | Needed | What it is |
|---|---|---|
| `code`, `name` | yes | `"us"`, `"United States"` |
| `text_language` | yes | The language of the on-screen text after the remake |
| `speech` | yes | The language and accent of any new speech |
| `money` | yes | Currency sign and how prices are written (`$4.99`, `4,99 €`) |
| `markers` | yes | Lists of visible traces per room type: `living_room`, `kitchen`, `bedroom`, `bathroom`, `backyard`, `car`, `street`, `any_indoor` |
| `brands` | yes | Real local brands people see at home: stores, drinks, snacks, cars |
| `tells` | yes | What gives a place away as foreign: write what to avoid (a wrong socket, a wrong plate) |
| `quiet_markers` | no | Small traces that go into every place (the socket and the switch, a thermostat) |
| `flag` | no | `rule` (how often the national flag may appear) and `options` |
| `styles` | no | Named room styles: `room` (one line), `wall[]`, `views[]` (window views), `props[]`, `teams[]` |
| `team_items` | no | Templates with `{team}`: `"a {team} pennant on the wall"`, `"a {team} throw blanket over the sofa"` |
| `how_many` | no | How many traces per place |

A profile with `styles` gives the most variety: `pick` takes a style, a team and props that the last reels did not
use. A profile without `styles` falls back to `markers[--room] + markers.any_indoor`, which repeats more; add styles
to a country before making many reels for it.

## A new country

1. Copy the closest profile (`gb` for Ireland, `es` for Portugal, `mx` for Colombia).
2. Answer the questions in [country-markers](../country-markers.md): sockets and switches, windows and blinds, the
   street (plates, mailboxes, cars), the shops and drinks, the sports, the money, the language on signs.
3. Use real local brands and teams; nothing generic.
4. Show the list to the person before the first place is drawn.
