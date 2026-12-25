# The teaser, and what a store asks

## The teaser clip

Only when the art is approved, and priced on its own. A made clip is a mood shot: it can't show how the game plays.
Say so, and offer to mix it with a screen recording of the real game, which is what players and stores want first.

1. **The frame.** One 16:9 key-art picture: the style sheet as image 1, the approved hero as image 2, the place and the
   moment, "no text, no logo". Approve it as a picture; it costs far less than a clip.
2. **The clip.** From `list_models`, a video model with `first_frame` in its `image_modes`. `generate` with
   `image_mode: "first_frame"` and the approved frame as the one image, 16:9, the resolution the store asks for.
   Prompt: one movement of the hero, one of the camera, what the world does, how it ends; "keep the drawing style,
   outline and colours of the frame exactly, nobody speaks". Don't send the style sheet: the model would show it.
3. **The price, then a yes, then one order.** Two takes at once is twice the money. Look at the frames that come back
   before saying it is good: has the drawing turned into 3D or a photo, has the hero changed?
4. **The cut.** `edit_video`, `operation: "assemble"`, `size: "source"` for a wide trailer (without it the result is
   vertical), the clips in order with their trims, the game's own song as `audio_url`, `clip_volume: 0` when the clips'
   sound is in the way. A screen recording goes in through `upload_media`. The first clip sets the frame size. The
   title and "Wishlist now" are the engine's or an editor's text, or one more still, never drawn by a video model.

For a longer trailer with shots and a voice, go on with `tikiapi-director` and `tikiapi-launch-video`.

**Steam, read on 2026-12-25** ([trailers](https://partner.steamgames.com/doc/store/trailer)): it recommends that the
first trailer be mostly gameplay, and has a separate "Teaser" category; up to 1920×1080, 16:9 preferred, 30 or 60
frames a second, H.264 with AAC in `.mp4` among others, 5,000 Kbps or more. Open the page: this can change.

## Telling players about AI

Stores ask, and the answer is public. **Open the page and read today's wording before you draft anything**, quote what
you read with its date, and let the person send it: it is their promise, not yours.

- **Steam** ([content survey](https://partner.steamgames.com/doc/gettingstarted/contentsurvey), the section on
  generative AI). Read on 2026-12-25: it is about AI used for content that ships with the game and is consumed by
  players, artwork, sound, narrative and localization included; tools that only make the work faster are not its
  focus. It separates content made before release from content made live while playing, which needs a description of
  the guardrails. The developer promises that nothing in the game is illegal or infringing. Files from this skill are
  the first kind, and so are store pictures and trailers worth mentioning.
- **itch.io** ([quality guidelines](https://itch.io/docs/creators/quality-guidelines)). Read on 2026-12-25: it asks to
  tag projects that contain generative AI, and is strict about pages that sell assets or soundtracks.
- Any other store, a publisher, a game jam: ask for its rules. Many jams forbid AI art, so ask before making it.

Draft from the manifest, true and short, for example: "Character art, item icons, backgrounds, sound effects and music
were made with generative AI tools before release, then chosen, edited and placed by us. Nothing is generated while you
play." Take out whatever isn't true for this game: a hand-drawn hero stays hand-drawn in the text.

## Rights, in plain words

What TikiAPI's [terms](https://tikiapi.com/terms) say, and nothing beyond: the person keeps the rights they have in
their prompts and files; within what the law and the model owners allow, the results are theirs to use; they are
responsible for how. So:

- don't call anything royalty-free, cleared, copyrighted to them, exclusive or safe from claims;
- in many countries it is unsettled whether an AI picture can be protected by copyright: for a logo, a main character
  or anything they mean to sell on its own, suggest an artist's hand or a lawyer's advice;
- no real person's face or voice without their consent, nobody else's character, brand or tune, not even "inspired by".

## What this doesn't make, and where it comes from

| Needed | Say |
|---|---|
| 3D models, rigs, 3D animation | Not here. Modelling software, an asset store, or a 3D generator; the textures, UI, icons, key art and sound can still come from here |
| A run seen from the side | Here: 8 frames, [run cycle](run-cycle.md) |
| Other cycles (walk, attack, climbing), other views | Not tried: a try at its own price, or still poses with tweens |
| Skeletal files | Not here. Cut the approved hero into parts and rig it in the engine or a skeletal tool |
| Fonts | A font with a licence that allows games |
| Whole tilesets with matching corners | Plain textures here; edges by the tilemap or by hand |
