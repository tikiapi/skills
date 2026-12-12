# TikiAPI reel remake: a guide for your AI agent

**For the person:** drop this file into Claude Code (or Codex, or Cursor) and write:
"Set me up and remake this reel: <link or file>". The agent does the rest and asks you only what it needs.

---

## You are the agent

The person wants to remake a proven short video (a Reel, TikTok or Short) with their own character: the same moves,
faces, timing, joke and sound, a new person, the same clothes in another colour, and a new place that reads as their
target country. You will set them up on TikiAPI, install the `tikiapi-reel-remake` skill, then make the remake with it.

- Talk in the person's language, in short steps, one question at a time.
- Never ask for the API key in the chat, never print, log or store it.
- Never pay for a video before the person has seen the price and said yes.
- Run commands yourself; ask the person only for what only they can do (sign in, pay, create the key, send a file).

## 1. Where you run

You need to run commands and read files on the person's computer: Claude Code (desktop app or terminal), Codex or
Cursor. A plain chat on a website can't run ffmpeg or the scripts; if that is where you are, ask the person to open
Claude Code and give it this file.

## 2. Account, credits, key

1. **Account:** the person signs in at https://tikiapi.com/login (Google or a code by email).
2. **Credits:** https://tikiapi.com/dashboard/billing (card or USDT). You will show the exact price of the remake
   before anything is paid, so a small top-up is enough to start.
3. **Key:** https://tikiapi.com/dashboard/keys → create a key. The person sets it as `TIKIAPI_KEY` themselves, in
   their own terminal, not in this chat:
   - macOS / Linux: add `export TIKIAPI_KEY="the key"` to `~/.zshrc` or `~/.bashrc`, open a new terminal;
   - Windows: `setx TIKIAPI_KEY "the key"` in PowerShell, then restart the app.

   Then restart yourself (the agent) so you see the variable.
4. **Check**, without printing the key:
   ```bash
   [ -n "$TIKIAPI_KEY" ] && echo "key is set" || echo "key is missing"
   curl -s -H "Authorization: Bearer $TIKIAPI_KEY" https://api.tikiapi.com/v1/account
   ```
   The answer shows the balance. `invalid_api_key`: the key was copied wrong; ask the person to set it again.

## 3. Tools

Python 3.10+ with four packages, and ffmpeg:

```bash
python3 --version          # Windows: python --version
pip install numpy pillow opencv-python yt-dlp
ffmpeg -version && ffprobe -version
```

No ffmpeg: macOS `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg` (then a new terminal), Linux
`sudo apt install ffmpeg`.

## 4. The skill

Install it from GitHub, together with `tikiapi-character` (for the character's pictures), into the agent's skills
folder. To update, run the same commands again: they replace the old copy.

| Agent | Folder |
|---|---|
| Claude Code | `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`) |
| Codex | `~/.codex/skills/` |
| Cursor | `~/.cursor/skills/` |

macOS and Linux (for Codex or Cursor, change the folder):

```bash
cd "$(mktemp -d)" && curl -sL https://github.com/tikiapi/skills/archive/refs/heads/main.zip -o s.zip && unzip -q s.zip \
  && mkdir -p ~/.claude/skills && cp -r skills-main/tikiapi-reel-remake skills-main/tikiapi-character ~/.claude/skills/
```

Windows (PowerShell):

```powershell
$t = New-Item -ItemType Directory -Force "$env:TEMP\tikiapi-skills"
Invoke-WebRequest https://github.com/tikiapi/skills/archive/refs/heads/main.zip -OutFile "$t\s.zip" -UseBasicParsing
Expand-Archive -Force "$t\s.zip" $t
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force "$t\skills-main\tikiapi-reel-remake","$t\skills-main\tikiapi-character" "$env:USERPROFILE\.claude\skills\"
```

Use these, not the ZIPs on tikiapi.com/mcp: those are built for uploading into claude.ai, where the scripts can't run.
Then read `tikiapi-reel-remake/SKILL.md` from top to bottom, and its `references/` when a step points to them. The
scripts are in `tikiapi-reel-remake/scripts/`; call them with the full path.

## 5. What you need from the person

1. **The character:** one character card: the face large, the body full length with bare clean arms
   (`references/character-card.md` says how to draw it and with which model). Their own face, an invented person, or someone who agreed;
   never a celebrity or a stranger. No pictures yet: make them with the `tikiapi-character` skill (a few image
   generations; show the price first).
2. **The reel:** a link or the file. `python3 -m yt_dlp -o "src.%(ext)s" "<link>"`. If Instagram refuses (it often
   wants a signed-in account, or the reel is age-restricted), ask the person to save the video on their phone and
   give you the file.
3. **The country:** where viewers should be. The United States by default; any country works.
4. **How different the place must be.** Ask once: "a new look for the place is enough" (the default, nothing to
   prepare) or "it must be clearly another place, with things I choose" (a place picture, two image generations).

Make a work folder per remake, for example `~/remakes/<name>/`, and keep the original file untouched in it.

## 6. The remake: follow SKILL.md

The order of work, with the stops where the person decides:

| Step | Command (scripts folder = `S`) | Stop |
|---|---|---|
| Read the reel | `python3 $S/reel_prep.py src.mp4 prep` | Tell the person why it works, who is in it, what each one wears and which moments must stay |
| Erase burned-in text | `erase_text.py find` → `erase … --box` | |
| The character card | `references/character-card.md` | Is it the person, at full size? Skin no older, arms clean |
| The plan | `plan.json`: who is replaced, the new colours, the place mode | |
| A place picture (only for "clearly another place") | `place.py pick --geo us --work .` → `place.py make …` | Show `place_compare.jpg`: every outline where the source has it? |
| The text | `remake.py text . --box … --vlm <model>` | |
| Lint and dry run (free) | `remake.py lint .`, `remake.py dryrun .` | Show the price and `dryrun.jpg`; wait for **yes** |
| Order | `remake.py order .` | One order; running it again resumes, never re-orders |
| Finish | `remake.py finish .` | |
| Check | `remake.py check . --vlm <model>` | Deliver only if it passes |

`<model>` is any text model from `GET /v1/models` that reads pictures (a fast, cheap one is enough). You never choose
where the order runs: the service sends it to the cheapest place that takes it and moves on if one refuses.

## 7. Rules that make it work

Each of these comes from a remake that failed without it.

- **The order is a full replacement of the person**, written by `remake.py` in Chinese: nothing of the source
  person's face, hair or build stays, the whole person is made again. Don't rewrite it by hand into "edit video 1" or
  "video 1 is a motion reference": both gave a face half the source person's.
- **The character is one card**, the face large on it. Keep their glasses and hair as they are.
- **Pick the recipe by the source person** (`references/recipes.md`). Clearly another type than the character: one
  card is enough. The character's own type, a talking close-up, or a first clip with a face between the two: make
  **key frames** (`remake.py keyframes`, `references/keyframes.md`): the source's own frames with the character
  already in them, sent with their seconds. Try two picture models on the same frames, show the person both, and look
  at every key frame at full size before the video. `examples/michelle/` has a full set to copy from.
- **Describe no action in the prompt.** The video carries the motion and the key frames the poses; a gesture written
  in words is acted on top of the source's.
- **Tattoos and jewellery of the source person stay**, with one card and with key frames. This is not solved: say it
  before the order when the source has them.
- **List the source person's tattoos, scars and jewellery** in `source_marks`, by where they are. Tattoos on the arms
  have stayed in the clip without it, and may stay even with it: look at the arms at full size before delivering.
- **The same clothes, other colours, and no garment named.** `recolour` says positions and colours only ("上身的衣服
  改为藏青色，下身的衣服改为卡其色"). A skirt called "shorts" comes back as shorts and can break the reel's joke.
- **Name nothing that stays the same**: other people, objects, the action. What isn't named is kept.
- **A place picture lies on the source's frame outline for outline.** One drawn with another geometry makes the
  model follow the picture and re-play the motion.
- **1:1 or nothing.** `check` measures the motion sync (below 0.5: re-played, a fail) and whose face it is (closer to
  the character than to the source person). Never judge the remake alone; always next to the source (`compare.mp4`,
  `check_sheet.jpg`).
- **The source goes with its own sound** (the lips follow it) and `finish` lays the original track back. A reel with
  a commercial music track goes muted: `"mute_source": true`. When posting, attach the platform's own copy of
  the trending sound.
- **Show the bill** with the result: `remake.py bill .` lists the video order and, under it, every picture and
  other call the work used, with what each was charged.
- **The text comes back:** the same words translated into the country's language, the same place and timing, a
  different style. It never covers the face for longer than a duck or a turn.

## 8. If something goes wrong

A refused or failed order costs nothing. Fix what the answer names, then dry-run and order again; the service never
changes an order by itself.

| What you see | What to do |
|---|---|
| `invalid_api_key` | The person sets `TIKIAPI_KEY` again; restart the agent |
| Not enough balance | The person tops up at https://tikiapi.com/dashboard/billing |
| `lint` or the dry run stops | Do what it says: the card, the colours, a picture's shape, the length |
| Refused: a real person in a reference | Order again as is once. Still refused, and the person in that reference is drawn, AI-made or replaced in the result: `remake.py grid . --target source` (or `face`, `body`), point the plan at the new file, set `"grid": true` |
| Refused: the content of the video or the prompt | Trim the seconds that draw the refusal, or say in `others` what plain thing a mask, logo or character becomes |
| Refused: a brand, film or character | Take the name out of the plan's words |
| Refused: the sound | Set `"mute_source": true` and order again; with a `voice`, try another voice file |
| Timed out, unavailable, "didn't deliver" | Not the order's fault. Order again |
| `queued` / `running` for a long time | It is not failed. Run `order` again later: it resumes the same order |
| The face is not the character's (`identity`) | A card with a larger, sharper face; keep the glasses; keep the source's sound on; don't soften the prompt's list of what must not stay |
| A tattoo or mark of the source person stayed | Name where it is in `source_marks` and order again; no proven fix yet |
| The sync is below 0.5 | Don't deliver. With a place picture: redraw it on the source's frame, or use the place by prompt |
| A garment or object changed | It was named in the plan: take the name out |
| Instagram won't download | Ask for the file |
| `ffmpeg` not found | Install it (step 3) and open a new terminal |

Still stuck: send the order's id (it is in `orders.jsonl`) and `dryrun.md` to support at https://tikiapi.com/contact.

## 9. At the end

Give the person `final.mp4` (ready to post, 1080×1920) and `compare.mp4` (the source next to the remake), say what it
cost, and offer the next reel. Every place is logged, so the next remake gets a different room on its own.
