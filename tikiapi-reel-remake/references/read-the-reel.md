# Read the reel

The remake keeps what made the original work. Find that first, in writing, with times.

## Look densely where it matters

- **The first 3–5 seconds:** the frame that stops the scroll, the first sound, the first movement, and what the
  viewer thinks is going on. `reel_prep.py` gives this part at 6 fps.
- **Around every reveal, payoff and punchline:** look at it frame by frame (`ffmpeg -ss 6.0 -i source.mp4 -t 1.5 -vf
  fps=10,scale=360:-2,tile=5x3 detail.jpg`).
- **Elsewhere:** the 3 fps sheet is enough.

Split the reel into beats where the **meaning** changes (she hides her face, she reveals the lip, she leans back), not
every N seconds. For each beat write the start and end time, what it does for the viewer, and its visible end state.

## The detail people come back for

Viral reels often hang on something small: a trace on the lips, a look at the camera, an object in the background,
a sound. Comments name it ("did anyone else see…"). If you can read the comments, read them. If the reel is a meme
with on-screen text, the text tells you the setup ("I can't go out, I'm busy" / "meanwhile me:"). The text is erased
before the order and put back at the end, translated into the geo's language and in a different style, so write down
its words, where it sits and when it shows.

## Sound map

From `loudness.txt` and by ear: who speaks, sings, laughs or moans, and when; whether their mouth is visible at that
moment; music or none. A hidden mouth means the sound can carry the moment without exact lip sync. A visible singing
mouth means the sound inside video 1 is essential: never mute the source unless a new voice replaces it.

## Cuts

`reel_prep.py` lists the hard cuts it finds. For every cut, check both sides: the background, the clothes, the props,
the camera, the light. A one-shot reel (no cuts) is the easiest remake. A reel with cuts still goes in as one video,
but the prompt names each shot with its time.

## Actions as a chain

An action with several steps (she picks it up → opens it → drinks) is a chain: each step has a visible end state, and
no step may be skipped. A correct final frame does not make up for a missing middle step.

## The gate

Before paying for the video, the list must say:
- why the reel works, in one or two sentences;
- the must-keep moments with times and visible end states;
- the sound map;
- the place and the country.

After the order, a missing must-keep moment, a wrong identity or a visible foreign place fails the remake, whatever
else is right.
