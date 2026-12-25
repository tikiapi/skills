# TikiAPI skills: remake viral Reels for US traffic (or any country), AI video and ads

Agent skills for Claude Code, Codex, Cursor and other agents that load Markdown skills. They make images, video and
sound with [TikiAPI](https://tikiapi.com) (Seedance, Gemini Omni, Nano Banana, GPT Image, Seedream, Suno and more at
live prices) and carry the playbooks around them: a viral reel remade for another country's feed, consistent
characters and locations, a director for Seedance scenes, motion transfer, story bibles for a series, launch videos,
a game's art and sound in one style, and a whole ad from the script to the finished cut.

## New: a viral reel, remade for the country you want views from

[`tikiapi-reel-remake`](./tikiapi-reel-remake) takes a Reel, TikTok or Short that already went viral and remakes it
with your own AI character, in a place that reads as the target country in every frame: the United States by default,
or the UK, Germany, France, Spain, Mexico, Brazil or any other country. The motion, timing, camera, joke and sound stay
1:1, in one Seedance order with the price shown first.

**The know-how.** A platform picks a reel's first viewers from what is in the reel: Instagram reads its audio and its
picture frame by frame, TikTok weighs captions and sounds and tunes the feed to region and language
([sources](./tikiapi-reel-remake#the-geo-know-how-why-a-local-remake-gets-local-viewers)). A face swap keeps the
original room, sockets, window view, brands and captions, and they keep pointing at the original country. The remake
replaces every one of them:

- a fresh local room drawn from the first frame at the same crop, with 6–10 traces of the country (sockets and
  switches, a local team's flag, window views, branded props), never the same room twice;
- burned-in text found in any language, erased and put back translated, in a new style;
- your character instead of the creator, in the original clothes recoloured;
- the original sound kept, every gesture and face at the source's second, checked side by side.

```
Set me up and remake this reel for US viewers: <link or file>
```

New to TikiAPI? Drop [AGENT_GUIDE.md](./tikiapi-reel-remake/AGENT_GUIDE.md) into your agent: sign-up, credits, the key,
the install and the first remake, step by step.

## Install

### Claude Code

```
/plugin marketplace add tikiapi/skills
/plugin install tikiapi@tikiapi
```

The plugin also adds the TikiAPI MCP server (`.mcp.json`), which reads your key from `TIKIAPI_KEY`.

### Any agent

```bash
npx skills add tikiapi/skills
```

### By hand

```bash
git clone --depth 1 https://github.com/tikiapi/skills.git
```

Then link or copy each `tikiapi-*` folder into your agent's skills folder (Claude Code: `~/.claude/skills/<name>`;
Codex: `~/.codex/plugins/tikiapi`; Cursor: `~/.cursor/plugins/tikiapi`). An agent can do it for you:
[INSTALL_FOR_AGENTS.md](./INSTALL_FOR_AGENTS.md).

## Your key

1. Create a key at [tikiapi.com/dashboard/keys](https://tikiapi.com/dashboard/keys). A `tk_test_` key is free and
   returns sample results; a `tk_live_` key spends your balance. Give an agent its own key with a daily limit.
2. Put it in your environment, not in a chat: `export TIKIAPI_KEY=tk_live_…` (in your shell profile, or your agent's
   secure environment settings), then restart the agent.

The skills read the key from `TIKIAPI_KEY` and never print it. To use the MCP server without the plugin, see
[tikiapi.com/mcp](https://tikiapi.com/mcp) for Claude Code, Cursor and Codex.

## Skills

| Skill | What it does |
|---|---|
| [`tikiapi-generate`](./tikiapi-generate) | Any model through MCP or REST: the live model list, the price before the order, waiting without re-ordering, links back. A small REST client in `scripts/tikiapi.mjs` |
| [`tikiapi-character`](./tikiapi-character) | One person who looks the same in every picture and clip: built face → details → outfit → sheet on neutral grey, the identity block, a saved character reused by id |
| [`tikiapi-location`](./tikiapi-location) | One place that stays the same: an empty plate, characters placed into it as a video's first frame, an angle set with the same geometry and light, one-detail edits |
| [`tikiapi-director`](./tikiapi-director) | A scene into a director's brief, a reference list, a shot breakdown with timings and a twelve-block Seedance prompt; long scenes split into clips |
| [`tikiapi-motion-transfer`](./tikiapi-motion-transfer) | A reference video's movement onto your character with Seedance: copy the body, only the camera, or the body under a new camera; the mouth decided first |
| [`tikiapi-reel-remake`](./tikiapi-reel-remake) | A viral reel remade for US traffic or any country's, in one Seedance order: your character, the original clothes recoloured, a fresh room that reads as the target country, the same motion, timing, joke and sound 1:1; text erased and put back translated; free dry run with the price |
| [`tikiapi-story-bible`](./tikiapi-story-bible) | Interviews you about your world and writes a project skill you install, so every later prompt keeps the characters, places, look and timeline |
| [`tikiapi-ad-video`](./tikiapi-ad-video) | A vertical ad end to end: script, audience test, cast, frames, 4-second Seedance clips, narrator voice, word-timed captions, the cut at -14 LUFS. Stops for your go before any video is paid for |
| [`tikiapi-ad-script`](./tikiapi-ad-script) | A short, funny ad script with one idea that a child gets, as a beat table with honest numbers |
| [`tikiapi-audience`](./tikiapi-audience) | Four cold viewers test a script or a cut: a kid of 8, a muted viewer, an audio-only listener and a skeptic |
| [`tikiapi-look`](./tikiapi-look) | A colour look measured in CIELAB numbers, turned into prompt words and a colour board, then checked on the clip |
| [`tikiapi-launch-video`](./tikiapi-launch-video) | A project or a website as a 20-second launch video: free motion graphics, or with generated shots, music, an effect and a voice line, priced first |
| [`tikiapi-game-kit`](./tikiapi-game-kit) | Your game's pictures, sounds, songs, voices and a teaser in one approved style: reads the project (Godot, Unity, Unreal, a browser game), prices the whole list and waits for your yes, cuts real transparent PNGs, names and sizes the files and puts them in place of the placeholders. A 2D hero seen from the side gets a run in 8 frames. No 3D models or rigs |

They chain:
- **An ad:** `tikiapi-ad-script` → `tikiapi-audience` → your yes → `tikiapi-character` → `tikiapi-ad-video` (frames,
  clips, voice, edit).
- **A series or a film scene:** `tikiapi-story-bible` → `tikiapi-character` and `tikiapi-location` →
  `tikiapi-director` (with `tikiapi-motion-transfer` when a movement comes from a clip).
- **A viral reel for another country's feed:** `tikiapi-character` (the card) → `tikiapi-reel-remake`.
- **A launch:** `tikiapi-launch-video`, with or without generation.
- **A game:** `tikiapi-game-kit`, then `tikiapi-director` or `tikiapi-launch-video` for a longer trailer.

`tikiapi-look` sets the colour, and `tikiapi-generate` sits underneath every call.

## How they spend

- Models, limits and prices change often, so no skill trusts a number from memory: each reads them from
  `list_models` (`GET /v1/models`). The model names in the skills are examples.
- Every video and every paid batch is priced with `estimate_cost` first, and the agent tells you the price.
- One paid item at a time, each shown before the next. The ad flow stops for your go before any clip.
- A failed or refused order costs nothing. A slow one is waited for, never placed twice.
- The agent never tops up your balance; it gives you the top-up link.

## MCP scenarios

Several of the playbooks also ship as prompts on the MCP server (`ad-video`, `ad-script`, `audience-room`,
`consistent-character`, `voiceover-captions`, `ugc-ad`, `look-match`, `product-photo`, `thumbnail`, `reel-remake`). In Claude Code
they appear as `/mcp__tikiapi__ad-video` and so on.

## Changes

See [CHANGELOG.md](./CHANGELOG.md).

## License

MIT, see [LICENSE](./LICENSE). Two reference files are adapted from the Seedance 2.5 Skill by AtlasCloudAI and stay
under CC BY 4.0. `tikiapi-launch-video` is adapted from brag-slim in [brag](https://github.com/latent-spaces/brag)
(MIT, Copyright (c) 2026 Shunit Haviv Hakimi). Both notices, and whose ideas `tikiapi-game-kit` learned from, are in
[NOTICE](./NOTICE).
