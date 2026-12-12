# Reel remake for US traffic (or any country's): an AI agent skill

Remake a viral Instagram Reel, TikTok or YouTube Short with **your own AI character** in a place that reads as **the
country you want views from**: the United States by default, or the UK, Germany, France, Spain, Mexico, Brazil or any
other country. The motion, timing, camera, joke and sound stay **1:1**; everything that tells a platform where a video
comes from is new. One Seedance video order through [TikiAPI](https://tikiapi.com), with the price shown first.

Works in Claude Code, Codex, Cursor and other agents that load Markdown skills.

```
Set me up and remake this reel for US viewers: https://www.instagram.com/reel/…
```

New to TikiAPI? Drop [AGENT_GUIDE.md](./AGENT_GUIDE.md) into your agent: it walks you through sign-up, credits, the API
key, the install and your first remake.

## The geo know-how: why a local remake gets local viewers

A platform picks a reel's first viewers from what is in the reel. Instagram reads the reel itself, its audio and its
picture frame by frame ([Instagram's ranking overview, via Social Media Today](https://www.socialmediatoday.com/news/instagram-provides-new-overview-of-how-its-reels-algorithm-works/)).
TikTok weighs captions, sounds and hashtags, and tunes the feed to the viewer's region and to the language of the
viewer and of the author ([TikTok newsroom](https://newsroom.tiktok.com/en-us/how-tiktok-recommends-videos-for-you/),
[TikTok transparency center](https://www.tiktok.com/transparency/recommendation-system/)).

So a viral reel from Kyiv, Madrid or São Paulo keeps telling the platform where it is from: the room, the sockets, the
window view, the brands on the table, the captions. A face swap changes only the face and leaves every one of those
signals behind. This skill changes all of them and keeps what made the reel go viral:

| What the platform sees | Face swap | This remake |
|---|---|---|
| The room, the furniture, the window view | the original country | a fresh room in the target country, a new one every reel |
| Sockets, switches, thermostats, mail, plates | the original country | local, 6–10 traces per place |
| Brands and sports teams in the frame | the original country | local brands, a local team's flag or poster |
| On-screen text | the original language | erased and put back translated, in a new style |
| The person | a new face on the original body and clothes | your character, in the original clothes recoloured |
| Motion, timing, camera, joke, sound | kept | kept 1:1, checked second by second |

A reel that says "America" in every frame sends one clear signal instead of mixed ones. The account counts too: its
language, its region and who already follows it. The skill makes the video; post it from an account set up for that
country.

## What you get

- `final.mp4`: the remake at full size (1080×1920 for 9:16), the original sound, the text back on in your language.
- `compare.mp4`: the original on the left and the remake on the right, playing together with the original sound:
  the way to judge the 1:1.
- A check report: identity, pose and motion, camera, clothes, mouth, place, text, and a motion-sync number per second.

## How it works

| Step | Script | Costs |
|---|---|---|
| 1. Read the reel: timed contact sheets, sound, loudness, cuts | `reel_prep.py` | free |
| 2. Find and erase burned-in text in any language | `erase_text.py` | free |
| 3. The character card; the plan: who, new colours, the source person's marks, the place picture | `references/character-card.md`, `plan.json`, `place.py` | free; two image edits per place picture |
| 4. Read the on-screen text | `remake.py text` | under a cent |
| 5. Lint and dry run: the plan's gaps, model limits, uploads, the exact price | `remake.py lint`, `remake.py dryrun` | free |
| 6. One video order: the person replaced in the original, sent with its sound | `remake.py order` | the video |
| 7. Finish (full size, text back on) and check against the original | `remake.py finish`, `check` | free |

The order **replaces the person in the original**: your character is made again from the card, nothing of the source
person's face, hair or build is kept, the lips follow the original sound, the place comes from a picture, the clothes
keep their cut and change colour. On one reel this gave the character's own face (0.67 to the card, 0.52 to the
source person) at a motion sync of 0.75, where "edit video 1" and "motion reference" prompts gave a face half the
source person's. Known limits: some of the source person can still show, and her tattoos have stayed. If a line refuses a reference, [SKILL.md](SKILL.md#when-a-line-refuses) says what to change.

## Which reel needs what

A reel whose person is nothing like your character takes one character sheet. A reel whose person is your character's
own type, or a talking close-up, takes **key frames**: the reel's own frames with your character already in them. How
to tell, every test behind it with its numbers, and what is still unsolved (the source person's tattoos stay):
[references/recipes.md](references/recipes.md). How to make the pictures: [character-card](references/character-card.md),
[keyframes](references/keyframes.md). A full worked set of one character's pictures to copy from:
[examples/michelle](examples/michelle/README.md).

## Countries

Ready profiles in [references/geo](./references/geo):

- 🇺🇸 **United States**, the default: ten regional home styles (a Florida home, a Texas ranch, a New York apartment,
  a Midwest farmhouse, a California modern house, a New England home, a mountain cabin and more), each with its own
  local teams, wall pieces, window views and branded props.
- 🇬🇧 United Kingdom, 🇩🇪 Germany, 🇫🇷 France, 🇪🇸 Spain, 🇲🇽 Mexico, 🇧🇷 Brazil: local sockets, windows, rooms and
  streets, real local brands, money and the text language.

Every profile also lists the "tells" that give a place away as foreign (round-pin sockets in an American home, roller
shutters, Cyrillic signs), and the prompt keeps them out. For any other country the agent writes a profile from
[country-markers](./references/country-markers.md) and shows it to you first. A log keeps rooms, teams and props from
repeating across your reels, so a feed of remakes never shows the same room twice.

## Install

```
/plugin marketplace add tikiapi/skills
/plugin install tikiapi@tikiapi
```

Or `npx skills add tikiapi/skills`, or copy this folder into `~/.claude/skills/tikiapi-reel-remake`. The scripts need
Python 3.10+ with numpy and Pillow, and ffmpeg. Your key goes in `TIKIAPI_KEY` (create one at
[tikiapi.com/dashboard/keys](https://tikiapi.com/dashboard/keys)), never in the chat.

## What it costs

One video order per reel at the live Seedance price, two image edits for the place and a fraction of a cent for
reading the text. Prices change, so the skill never quotes one from memory: the dry run prints the exact price of your
order before anything is paid, and a failed or refused order costs nothing.

## FAQ

**How do I get US traffic on Reels or TikTok from outside the US?** Make the video read as American in every frame:
an American home, American sockets and brands, a local team, English captions. That is what this skill does to a reel
that already proved itself. Post it from an account set up for the US.

**Is it a face swap?** No. A face swap keeps the original room, clothes and text, which keep pointing at the original
country. The remake redraws the place and the person and keeps only the motion, the timing, the joke and the sound.

**Can I use an AI influencer or AI UGC character?** Yes: two pictures of any character you own (a head close-up and one full-length view; a sheet is cut
into them for you), an invented person, or a real person who agreed. The original creator's face, body and tattoos never carry over.

**Which reels work best?** One-take reels with a clear joke, up to the longest clip the video model takes (the dry run
reads the limit from the live model list and stops if the plan doesn't fit).

**Does it keep the original sound?** Yes. The original is sent without its sound (a commercial track inside a
reference gets orders refused) and the same track is laid back on the result. When you post, attach the platform's own
copy of the trending sound.

**Which country by default?** The United States. Say any other country and the place, brands, teams, money and text
follow it.

## License

MIT. Part of [TikiAPI skills](https://github.com/tikiapi/skills).
