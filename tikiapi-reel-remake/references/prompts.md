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

`remake.py prompt` builds it from `plan.json` ([plan-format](plan-format.md)). It is a video **edit**, in Chinese.
Seedance picks the task by the prompt's words: 编辑 / 替换 keep this very video and change what is named; "video 1 is
the motion reference" re-shoots the scene loosely and draws the face anew, half the source person's.

Place by prompt (the default, the same paragraph for every reel):

```text
编辑视频1。
把视频1中的女人替换为图片1和图片2中的人物：面部严格使用图片1，脸型、五官、年龄、皱纹、[灰金色卷发和黑框眼镜]都与图片1一致；身材和体型使用图片2。这个人物穿视频1中的女人身上的同一套衣服，每一件的款式、长度和裸露的皮肤完全不变，只改颜色：[上身的衣服改为藏青色，下身的衣服改为卡其色]。
重新布置视频1的整个场景，让它看起来是在[美国]的另一个地方拍的，不能让人认出是原来的地方。场景指画面中除了人物、人物的衣服和人物手里的东西以外的一切，分三层替换：
近处：人物坐着、靠着、碰到的所有表面和物体（座椅、家具、墙面、地面、顶棚、门窗、内饰）都换成另一种款式、材质和颜色，是[美国]常见的样式；每个表面的位置、形状和大小不变，人物和它们的接触关系不变。
远处：窗外和人物身后的景色换成[美国]的街道、住宅或自然风光。
细节：在不挡住人物、不影响动作的位置，加上几件[美国]日常生活里常见的小物件。
视频1中的其他人保持不变。所有人的动作、表情、口型、手势，镜头运动、剪辑点和节奏都保持不变，与视频1逐秒一致。
真实手机实拍质感，自然光，画面中没有字幕和文字。
```

Place by picture: the third paragraph becomes "把视频1的环境和窗外的景色替换为另一个地方：替换为图片3。每个表面的位置、形状
和大小不变。" with a picture per camera angle.

What each mode gave on one reel (a car, 11 s, the same line):

| | Motion sync | The place |
|---|---|---|
| picture, drawn with another geometry | 0.28: re-played | another car |
| picture, a strict restyle of the frame | 0.84 | another car: new seats, new view |
| prompt, one short sentence | 0.78 | only the view outside changed |
| prompt, the paragraph above | motion kept | seats recoloured, a new view, a small prop |

Rules that each cost a clip to learn:
- Name nothing that stays. The clothes are "the same clothes, only the colours change, by position".
- The place picture lies on the source's frame outline for outline.
- The character is one card with the face large on it ([character-card](character-card.md)); keep the glasses.
- The source goes with its own sound, so the lips follow it; muted only for a commercial music track. `finish` lays the original track back.
- Say what must not stay of the source person: face, hair, build, and each tattoo by where it is.
- No brand, team or film names in the prompt. A recognisable mask or logo in the source: say what plain thing it becomes.

## Fixes

| Symptom | Fix |
|---|---|
| The place drifts back to the original's place | Image 2 too unlike the source's layout: redraw it with prompt 1, naming more shapes |
| The face is half the source person's (her features, the character's hair) | Words don't fix it. Send the face as a picture of its own (`remake.py face`, plan `face`), keep the character's glasses, say how her face differs (`character.unlike`). Still blended: face-swap the source first and send that as video 1 |
| The card's outfit appears | "not her [dress]" in the image 1 line, and the outfit in words |
| The source's colour comes back | Name the new colour on every item: "the same tee in soft aqua instead of white" |
| A garment appears that the source doesn't have | Name what is bare: "below the top only bare hips and bare legs; no shorts, no skirt" |
| She sings along to the music | "Her mouth does exactly what the woman's mouth does; she does not sing" |
| She sits up or the pose changes | The place picture is framed wider than the source: redraw it with the same distance and crop |
| The place looks generic, not local | More traces, bigger and higher in the frame (a jersey over the sofa, not a coaster) |
| Two copies of the character | "one and the same woman in several views" for the card, "one woman only" in the locks |
| Burned-in text comes back | The source still has it: erase it before the upload |
| After a cut the remake stays in the first shot, or the second person vanishes | `shots[]` with a line per shot, a place picture per camera angle, `others[]`; locks without "the same place from the first frame to the last" |
| The source's other person comes back as he was | Give him a look of his own in `others[]` ("a man of about 30 with short dark hair in a white linen shirt"), bound by position |
| A tattoo, glasses or jewellery that the prompt banned | Say what is there instead ("clean bare forearms", "no glasses" once in the character line), and drop the long ban |
| Refused as a protected brand or work | Take brand and team names out of the prompt; if the sound is a commercial track, order on another line or without `sound` and lay the track back with `final_sound: source` |
| A must-keep moment is missing | Make it a timed line with a visible end state; one redo, one change |
| The order is refused | Reword the action plainly, without explicit words; nothing was charged |
