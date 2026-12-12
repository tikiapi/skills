# Key frames

A key frame is **the source's own frame at one second, with the person already replaced**. The model then sees your
character inside the very reel it is remaking, as often as you choose, instead of once on a sheet. Use them when one
sheet gives a face between the character and the source person ([recipes.md](recipes.md)).

## Which seconds

Look at the source two frames a second (`reel_prep.py`) and pick the moments where a pose starts or ends:

- the first frame, always;
- every gesture at its clearest: hands on hips, an open palm, fists at the chin;
- the last second;
- a talking close-up: one every 1-2 s. Fewer where nothing changes, more where the face matters.

Eight frames carried a 15-second talking reel: nine pictures in the order with the face. The dry run stops a plan
with more pictures than the model takes. `remake.py lint` warns about a gap longer than 3.5 s.

## Making them

What you need in the work folder: `face` (a sharp close-up of the character's face), optionally `body` (the build,
best without a head, in the reel's clothes: [character-card.md](character-card.md)) and one place picture in
`places` if the room changes.

```bash
# the source's frames only, and the picture prompt in keyframe_prompt.txt (free)
python scripts/remake.py keyframes work/ --at 0,1.5,3.5,6.5,8,9,10,14.5

# the same, and each frame ordered with the character in it (one picture order per frame)
python scripts/remake.py keyframes work/ --at 0,1.5,3.5,6.5,8,9,10,14.5 --image-model nano-banana-3
```

The second form writes `key_<t>.png` and `"keyframes"` into `plan.json`. Three plan fields, in plain English, shape
the picture prompt:

| Field | What to write | Example |
|---|---|---|
| `keyframe_who` | who is replaced in the frame | `"the woman"` |
| `keyframe_look` | what the eye must find on the character | `"She has silver-grey curly shoulder-length hair and black rectangular glasses, a large bust"` |
| `keyframe_clothes` | the new colours, by position | `"a plain sage-green top with no print, navy-blue bottoms"` |

The picture prompt (images: the source frame, the face, the body, the place):

```text
Image 1 is one frame of a phone video. Make exactly the same frame with another person in it: replace the woman of
image 1 completely with the person of images 2 and 3, and change nothing else about the shot. Image 2 is the new
person's face: exactly this face, this hair, these glasses if there are any, this skin. Image 3 is the new person's
body: this build and these proportions. She has silver-grey curly shoulder-length hair and black rectangular glasses,
a large bust. The new person is in exactly the pose of the person in image 1: the same position and size in the frame,
the same lean and head tilt, the same arms, hands and fingers in the same places, the same open or closed mouth and
the same expression of the moment, the same camera framing. The clothes are the garments of image 1, the same cut,
length and bare skin, in new colours: a plain sage-green top with no print, navy-blue bottoms. Nothing of the person
of image 1 stays: not the face, the hair, the build, the jewellery or the tattoos. Both arms are whole natural arms
with complete hands and five fingers each; an arm that leaves the picture simply goes out through the edge and is
never cut short, blurred or ending in a stump. Clean bare skin, no tattoos anywhere. The room becomes the place of
image 4, seen from the same camera position as the room in image 1, every surface where it is in image 1. No blurred
band, caption or logo anywhere in the picture. A real unedited phone video frame, natural light, natural skin texture,
no text.
```

## Which picture model

Try two on the same frames and choose by eye: the character differs, and so does the answer. On our character (a
woman of about sixty, grey curls, glasses):

| Model | What it did well | What to watch |
|---|---|---|
| `nano-banana-3` (2K) | younger, smoother skin; the same room in every frame | hair a little straighter than the character's; a slimmer build; one frame with the palms turned another way |
| `gpt-image-2.6-sunburst` (1K) | the character's curls and build; exact poses and hands | skin a little older; one frame with the bust exaggerated; the room drifts between frames |
| `seedream-5.5` (2K) | the cleanest character sheets | on a frame with an arm reaching to the camera it once ended the arm in a stump |

The video is 720p, so 1K is enough for a key frame. `--image-resolution` sets it.

## Check every key frame before the video

At full size, next to its source frame (`key_src_<t>.png`):

- the pose is the source's: the same hands in the same places, the same lean, the same mouth;
- both arms whole, five fingers on each hand, no stump at the picture's edge;
- one person in all the frames: the same hair, glasses, build and clothes;
- one room in all the frames;
- no tattoos, no jewellery of the source person, no caption or blurred band left from the source.

Redo a frame that fails; one bad frame is copied into its second of the video.

## The order

With `keyframes` in the plan, `remake.py dryrun` and `order` build this order: video 1 (the source, with its sound),
the key frames in time order, then `face`. `card`, `recolour` and `places` are not needed for the video: the key
frames already wear the clothes and stand in the room. The prompt, written by the script:

```text
对视频1做人物替换编辑（Character swap edit of @视频1）：成片的时长、镜头、取景和节奏与视频1完全一致。
图片1到图片8按顺序是关键帧，对应的时间是：0秒、1.5秒、3.5秒、6.5秒、8秒、9秒、10秒、14.5秒。每一张关键帧就是视频1在那一刻的画面，只是人物和房间已经替换好了。整段视频从头到尾都是关键帧里的这个人物、这身衣服和这个场景。图片9是这个人物的面部特写。
图片只提供人物的外貌、衣服和场景。视频1提供动作、表情、手势、节奏、互动、运镜和取景。尽可能忠实地保留视频1的原始表演，时间与视频1对齐，不要加入新的动作和新的场景元素。
保留视频1的原始声音，人物的口型与视频1中的说话声逐字同步。
真实手机实拍质感，自然光，画面中没有字幕和文字。
```

In English: a character swap edit of video 1 with its length, camera and rhythm; pictures 1-8 are key frames at these
seconds, each the source's frame of that moment with the person and the room already replaced; the pictures give the
look, the clothes and the place, the video gives the motion, the faces, the gestures, the timing and the camera; keep
the performance, add no new action; keep the source's sound with the lips in sync.

Nothing in it names an action. A gesture written in words is acted on top of the source's.

## What key frames do not do

- They do not remove the source person's tattoos and jewellery: small wrist and forearm tattoos stayed on the paid
  run although every key frame had clean arms. Not solved.
- They do not repair a wrong frame in the middle: if one part fails, redo the whole clip, or from the nearest real cut
  of the source. Never patch inside a shot.
