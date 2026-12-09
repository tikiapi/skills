# plan.json — one remake, one file

`scripts/remake.py` reads `plan.json` from the work folder. Relative paths resolve against that folder.
Every later step (`prompt`, `dryrun`, `order`, `finish`, `check`) uses the same file, so a fix is one edit.

```json
{
  "original": "src.mp4",
  "source": "clean.mp4",
  "sound": "prep/sound.mp3",
  "card": "card.png",
  "geo": "us",
  "source_person": "the woman",
  "character": {
    "name": "Michelle",
    "pronoun": "she",
    "who": "about 60: black rectangular glasses, shoulder-length curly grey hair, a full curvy figure",
    "take": "her face, glasses, hair and figure",
    "not": "her coral dress or her necklace"
  },
  "outfit": "the woman's fitted short-sleeve cropped tee in soft aqua instead of white; below it only bare hips and bare legs, no shorts",
  "places": [
    {"image": "place_2.png", "from": 0, "to": 7.5,
     "summary": "a Florida living room with a Miami Dolphins flag, a Honeywell thermostat, white plantation shutters",
     "where": "she lies on her back on the grey sofa of image 2, her head on the cream pillow, where the woman of video 1 lies"}
  ],
  "moments": [
    {"from": 2, "to": 2.7, "what": "she flings her free arm up over her head; by 2.7 s it rests bent above her head"}
  ],
  "model": "seedance-2.5",
  "resolution": "720p",
  "aspect_ratio": "9:16",
  "duration": 8,
  "text": "text.json",
  "final_sound": "result",
  "look": "Real unedited phone video, natural light, natural colours, no text, no captions.",
  "locks": "one person only, Michelle's face in every frame, no garment added, the same place from the first frame to the last"
}
```

| Field | Needed | What it is |
|---|---|---|
| `original` | no | The downloaded reel, untouched. Used for the side-by-side and when `final_sound` is `source`. Defaults to `source`. |
| `source` | yes | The reel with its burned-in text erased (`erase_text.py`). This is video 1. Its seconds are billed too. |
| `sound` | no, but almost always | The source's soundtrack (`reel_prep.py` writes `sound.mp3`). Goes as audio 1, so lips, laughs and the music stay the source's. Leave it out only when the remake gets new speech. |
| `card` | yes | The character card (one sheet, one person, several views). Local path or a TikiAPI upload URL. Image 1. |
| `geo` | no | Country code of the geo profile (`references/geo/<code>.json`). Default `us`. Only used by `check`. |
| `source_person` | no | How the prompt names the person in video 1: "the woman", "the man", "the girl on the left". |
| `character.name` | yes | The character's name, used in every line that binds the card. |
| `character.pronoun` | no | `she` (default), `he` or `they`. |
| `character.who` | yes | Age and the look that must hold: face marks, glasses, hair, figure. No clothes here. |
| `character.take` / `not` | no | What to take from the card and what to leave there (the card's own dress, jewellery). |
| `outfit` | yes | By default the source's own clothes in another colour: the same cut, fit, length and bare skin; say what is bare ("the same fitted cropped tee in soft aqua; below it only bare hips and bare legs, no shorts"). Never add a garment. |
| `places[]` | yes, 1 or more | One entry per place picture (`place.py make`). `from`/`to` in seconds; more than one place only when the source cuts to another room. |
| `places[].summary` | yes | The place in one line, naming its country traces. Copy the picked items from `place_pick.json`. |
| `places[].where` | yes | Where the character is in that picture, in the words of the source's pose. |
| `moments[]` | no | The beats that must land, each with a visible end state ("by 2.7 s her arm rests above her head"). Second-level only when the sound needs it. |
| `model` / `resolution` / `aspect_ratio` / `duration` | no | Order settings. `duration` defaults to the source's length rounded up. Check `estimate` first: some lines refuse video references at some resolutions. |
| `text` | no | `overlay_text.py` blocks (`text.json`) that `finish` burns on top: the source's words, translated to the geo's language, in a different style from the source's. `remake.py text` drafts it (times, words, place); each block can keep the source's words under `source`. |
| `final_sound` | no | `result` (default: the clip's own sound, which followed audio 1) or `source` (lay the original sound back on the result). |
| `look` / `locks` | no | Override the last two prompt lines. Keep the locks short: the three most costly things to redo. |

The order body that `dryrun` shows and `order` sends:
`audio: true` (lines refuse silent clips with a video reference), `image_mode: "reference"`,
`images: [card, place…]`, `videos: [source]`, `audios: [sound]`.
