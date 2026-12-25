# Sound: effects, songs, voices

Every result is an MP3 link. The recipes need `ffmpeg`; without it, hand over the MP3 files and say what is left to do.
Keep originals in `game-kit/raw/`.

One sound direction, like the art's: write three lines into `STYLE.md` (instruments, dry or roomy, bright or dark,
real or toy-like) and open every sound prompt with them.

## Effects

`generate` with a sound-effect model (`audio.task: "sound_effect"` in `list_models`): the description in `prompt`,
whole seconds in `duration`, at least the model's `min_seconds`. It is priced by length, so ask for the shortest that
holds the sound.

- Say the thing, the action, the material and the end: "A single small coin picked up: one bright, short metallic
  ping, dry, close, no music, no reverb tail." "Single" and "one" matter, or you get a burst.
- Sounds heard hundreds of times (steps, hits, coins) tire the ear: order two or three variants with different words
  (or `run_again`), and let the engine shift the pitch a little each time, which is free variety.
- Ambience (rain, a cave, a harbour): the model's longest length, then the loop recipe below.

Cut the silence at both ends, mono, WAV, ready to fire at once:

```bash
ffmpeg -i raw/jump.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse" -ac 1 -ar 44100 jump.wav
```

Listen, or at least look at the length and the level (`ffmpeg -i jump.wav -af volumedetect -f null -`): an empty file
means the threshold ate a quiet sound. Set how loud things are against each other in the engine's mixer.

## Songs and background music

A music model (`audio.task: "music"`): `style` for the genre, tempo, instruments and mood, `instrumental: true` for
music under play, `lyrics` for a sung title song, `duration` in seconds. One order gives two takes, so send both and
let the person choose; keep the other as a variation.

- For a loop ask in `style` for "steady level from start to end, no intro, no fade-out, no ending, one tempo", and
  order more than you need: 90 seconds for a loop of 60.
- Music under play leaves room for effects: few leads, no vocals. One theme in three moods (menu, play, danger) holds
  a game together better than three strangers: keep the style words, change only the energy.
- Describe the sound, never an artist or a known song.

**A loop without a click.** `kit.py loop game-kit/raw/theme-1.mp3 assets/audio/music/theme.ogg --seconds 60`

It compares the song with itself and cuts where it repeats best, which comes out in whole bars, so nobody has to know the
tempo. It takes a length from three quarters of what you ask to a fifth more, and prints how alike the two ends are:
under 40%, try the other take or another length. It also writes twelve seconds across the seam into `game-kit/boards/`:
send those to the person, because you can't hear them. Turn looping on in the engine ([engines](engines.md)).

## Voices

`speak`: the lines in `text`, who speaks in `voice`, a `[bracketed]` cue before a sentence for its emotion. Billed per
character read, the direction included, up to the model's `max_characters` a call.

1. **Audition.** One call per character: 12–15 seconds of its real lines, so the take can serve as the model later.
   Send the link, get a yes.
2. **Hold the voice.** Words alone give a slightly different person each time. For every later call send the approved
   take's link as `reference_audio_url` (10–30 seconds of clean speech) and its words as `reference_text`. Keep the
   file: links die after 30 days, and a fresh `upload_media` link does the same job.
3. **Many short barks in one call**, each a sentence of its own, then split at the pauses:

```bash
ffmpeg -i raw/guard.mp3 -af "silencedetect=noise=-40dB:d=0.5" -f null -
ffmpeg -i raw/guard.mp3 -ss 3.42 -to 5.10 -ac 1 -ar 44100 guard_halt.wav
```

   Cut in the middle of a pause, then run the silence recipe. Check the words with `transcribe` when a name matters.
4. Name files after the line's id in the game (`guard_halt.wav`), and keep the text in the manifest: subtitles need it.

Clone only a voice the person owns or has clear permission for: their own, or an actor who agreed to exactly this.
Never a celebrity, a streamer, or a character from another game.
