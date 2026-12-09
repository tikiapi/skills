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

Python 3.10+ with three packages, and ffmpeg:

```bash
python3 --version          # Windows: python --version
pip install numpy pillow yt-dlp
ffmpeg -version && ffprobe -version
```

No ffmpeg: macOS `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg` (then a new terminal), Linux
`sudo apt install ffmpeg`.

## 4. The skill

Install it from GitHub, together with `tikiapi-character` (for the character card), into the agent's skills folder:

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

1. **The character:** one card, a single picture of one person: a face close-up and full-length views. Their own
   face, an invented person, or someone who agreed; never a celebrity or a stranger. No card yet: make one with the
   `tikiapi-character` skill from their photos (a few image generations; show the price first).
2. **The reel:** a link or the file. `python3 -m yt_dlp -o "src.%(ext)s" "<link>"`. If Instagram refuses (it often
   wants a signed-in account, or the reel is age-restricted), ask the person to save the video on their phone and
   give you the file.
3. **The country:** where viewers should be. The United States by default; any country works.

Make a work folder per remake, for example `~/remakes/<name>/`, and keep the original file untouched in it.

## 6. The remake: follow SKILL.md

The order of work, with the stops where the person decides:

| Step | Command (scripts folder = `S`) | Stop |
|---|---|---|
| Read the reel | `python3 $S/reel_prep.py src.mp4 prep` | Tell the person why it works and which moments must stay |
| Erase burned-in text | `erase_text.py find` → `erase … --box` | |
| The place | `place.py pick --geo us --work .` → `place.py make …` | Show `place_compare.jpg`: same crop as the source? |
| The plan and the text | `plan.json`, then `remake.py text . --box … --vlm <model>` | |
| Dry run (free) | `remake.py dryrun .` | Show the price and `dryrun.jpg`; wait for **yes** |
| Order | `remake.py order .` | One order; running it again resumes, never re-orders |
| Finish | `remake.py finish .` | |
| Check | `remake.py check . --vlm <model>` | Deliver only if it passes |

`<model>` is any text model from `GET /v1/models` that reads pictures (a fast, cheap one is enough).

## 7. Rules that make it work

Each of these comes from a remake that failed without it.

- **1:1 or nothing.** Every duck, turn, gesture and face at the source's second. `check` measures the motion sync:
  below 0.5 the action was re-played, not copied, and the remake fails however good the frames look. Never judge
  the remake alone; always next to the source (`compare.mp4`, `check_sheet.jpg`).
- **The same clothes, another colour.** The same cut, fit and bare skin; never add a garment.
- **The place keeps the source's crop.** A place picture framed wider than the source makes the person sit up
  instead of lying, or stand elsewhere. Redraw it until the same objects are cut by the same edges.
- **A new place every time,** with 6–10 local traces, chosen to fit the joke.
- **The mouth copies the source's mouth.** Music alone never makes the character sing along.
- **The text comes back:** the same words translated into the country's language, the same place and timing, a
  different style. It never covers the face for longer than a duck or a turn.
- **The original sound goes in as `audio 1`.** When posting, attach the platform's own copy of the trending sound.

## 8. If something goes wrong

| What you see | What to do |
|---|---|
| `invalid_api_key` | The person sets `TIKIAPI_KEY` again; restart the agent |
| Not enough balance | The person tops up at https://tikiapi.com/dashboard/billing |
| The dry run stops: "doesn't fit the model" | Do what it says (trim the source, change the length or the model) |
| The order is refused | Nothing was charged. Reword the action plainly, without explicit words; dry-run again |
| `queued` / `running` for a long time | It is not failed. Run `order` again later: it resumes the same order |
| The sync is below 0.5 | Don't deliver. Check the place crop and the plan's moments, then one redo with one change |
| Instagram won't download | Ask for the file |
| `ffmpeg` not found | Install it (step 3) and open a new terminal |

## 9. At the end

Give the person `final.mp4` (ready to post, 1080×1920) and `compare.mp4` (the source next to the remake), say what it
cost, and offer the next reel. Every place is logged, so the next remake gets a different room on its own.
