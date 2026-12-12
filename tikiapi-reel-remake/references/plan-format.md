# plan.json — one remake, one file

`scripts/remake.py` reads `plan.json` from the work folder. Relative paths resolve against that folder. Every step
(`card`, `prompt`, `lint`, `dryrun`, `order`, `finish`, `check`) uses the same file, so a fix is one edit.

The order is a video **edit** in Chinese: "edit video 1, replace the person with the person of images 1 and 2,
restage the place, change only the colours of the clothes, keep every motion". Write the plan's own words in Chinese;
they go into the prompt as written.

```json
{
  "original": "src.mp4",
  "source": "clean.mp4",
  "card": "card.png",
  "source_marks": ["右前臂内侧和手腕上有纹身"],
  "geo": "us",
  "source_person": "视频1中的女人",
  "character": {"name": "Grace", "look": "灰金色卷发和黑框眼镜"},
  "recolour": "上身的衣服改为藏青色，下身的衣服改为卡其色",
  "place_mode": "prompt",
  "others": "keep",
  "model": "seedance-2.5",
  "resolution": "720p",
  "aspect_ratio": "9:16",
  "text": "text.json"
}
```

| Field | Needed | What it is |
|---|---|---|
| `original` | no | The downloaded reel, untouched: the side-by-side and the sound laid back by `finish`. Defaults to `source`. |
| `source` | yes | The reel with its burned-in text erased. This is video 1. It is sent with its own sound (see `mute_source`). |
| `card` | yes | The character card: one sheet, the face large, the body full length with bare clean arms ([character-card](character-card.md)). Image 1. |
| `character_pictures` | no | `"sheet"` (default with a `card`) or `"pair"`: a head close-up `face` and a full-length `body` as images 1 and 2 (`remake.py card` cuts them from the card). |
| `source_marks` | no | Where the source person has tattoos, scars or jewellery on bare skin, in Chinese, one string each ("右前臂内侧和手腕上有纹身"). The prompt names each place as clean skin. Tattoos have stayed without it. |
| `geo` / `country` | no | The country the place must read as: a code (`us`, `gb`, `de`, `fr`, `es`, `mx`, `br`) or `country` in Chinese for any other. Default `us`. |
| `source_person` | yes | Who is replaced, by position and look, never by clothes: "视频1中的女人", "视频1中左边的男人". |
| `character.look` | no | Two or three marks that must hold, in Chinese: hair, glasses. Keep the character's glasses: they are the strongest mark. |
| `recolour` | yes | The new colours **by position**, nothing else: "上身的衣服改为藏青色，下身的衣服改为卡其色". Never name a garment: the clothes stay the source's own, and a skirt called "shorts" was drawn as shorts and broke the reel's joke. |
| `place_mode` | no | `prompt` (default): the place is restaged by one general paragraph, the same for every reel; nothing to draw. `picture`: the place comes from pictures (`places[]`) for a place that must be unmistakably another one. |
| `places[]` | picture mode | One picture per camera angle, each a **strict restyle of the source's own frame** (`place.py make`): every outline where it is in the video. A picture with another geometry makes the model follow the picture and re-play the motion. `when` says in Chinese when it applies ("0-6秒镜头朝向她的座位时"); with one picture leave it out. |
| `place_summary` | no | Picture mode: one Chinese line that ties the pictures into one place ("棕色皮革座椅，米色车顶"). No brand or team names. |
| `others` | no | `keep` (default): everyone else in video 1 stays as they are. Or one Chinese sentence for another rule. |
| `moments[]` | no | Chinese lines with whole seconds for a beat the reel is watched for, only when a first clip lost it. |
| `keyframes[]` | recipe B | Key frames, `{"at": seconds, "image": file}` each: the source's own frame at that second with the person (and the room) already replaced ([keyframes](keyframes.md)). `remake.py keyframes` writes them. With key frames the order is video 1, the key frames in time order, then `face`; `card`, `recolour` and `places` are not sent and not required. |
| `face` / `body` | recipe B | `face`: a sharp close-up of the character's face, the last picture of a key-frame order and a reference for making the frames. `body`: the build, best without a head and in the reel's clothes; used only to make the frames. |
| `keyframe_who` / `keyframe_look` / `keyframe_clothes` | no | Plain English for the key-frame picture prompt: who is replaced ("the woman"), what the eye must find on the character ("silver-grey curly hair, black rectangular glasses"), the new colours by position ("a plain sage-green top, navy-blue bottoms"). |
| `extra_orders` | no | Generation ids of pictures or other calls made for this remake outside the work folder: `remake.py bill` adds them to the bill. |
| `mute_source` | no | `false` (default): video 1 goes with its own sound and the prompt syncs the lips to it. `true` for a reel with a commercial music track (refused for copyright on a line that took the same reel muted). `finish` lays the source's track back either way. |
| `task` | no | Left out: the full replacement prompt. `"edit"`: the older "edit video 1" wording (motion 0.84-0.87, but the source person's face stays when she is of the character's type). |
| `grid` | no | `true` when a reference carries a grid (`remake.py grid`): the prompt says the lines are marks and the clip has none. |
| `voice` | only for new speech | A new voice track: sent as audio 1, and the clip's own sound is kept. |
| `model` / `resolution` / `aspect_ratio` / `duration` | no | Order settings. No line is pinned: the server goes from the cheapest line that takes the order. |
| `text` | no | `overlay_text.py` blocks that `finish` burns on top. |
| `final_sound` | no | `source` (default) or `result` (default with a `voice`). |

The order body that `dryrun` shows and `order` sends: `images: [card, place…]` (each no larger than the result),
`videos: [source, with its sound]`, `audios: [voice]` only with a new voice.

With `keyframes`: `images: [key frame…, face]`, `videos: [source, with its sound]`.

`remake.py lint work/` stops a plan without the two pictures or the colours, one picture sent twice, and warns about a
garment named in `recolour`, a pinned line, brand names.
