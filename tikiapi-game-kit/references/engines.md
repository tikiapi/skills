# Where files go and how they are wired

**The project's own habits win.** If it already has `Sprites/` and `PascalCase`, follow that. This page is for an empty
one. The safest swap in every engine: put the new file at the placeholder's path, under the placeholder's name, **at
the placeholder's size**, and nothing else has to change. A larger file shows up larger in the game until its scale is
set (Godot `scale` or `expand_mode`, Unity Pixels Per Unit, Phaser `setDisplaySize`); collision shapes stay as they
were. Look at what you overwrite first, and keep a copy unless the project is in git.

| | Pictures | Short sounds | Music, long voices |
|---|---|---|---|
| Godot | PNG | WAV | OGG (Vorbis) |
| Unity | PNG | WAV | OGG |
| Unreal | PNG | WAV | WAV or OGG |
| Browser | PNG, or WebP for size | MP3 or OGG | MP3 or OGG |

TikiAPI's sounds arrive as MP3. Convert them, don't rename them: [sound](sound.md). A run in eight frames, and the speed
at which its feet don't slide, in Godot, Unity and the browser: [run cycle](run-cycle.md).

## Godot

- `assets/characters/`, `assets/icons/`, `assets/ui/`, `assets/tiles/`, `assets/backgrounds/`, `assets/audio/sfx/`,
  `assets/audio/music/`; or beside the scene that uses them. `snake_case`, always: exported games are case-sensitive.
- Put an empty file named `.gdignore` into `game-kit/`, so the engine doesn't import the originals and boards.
- Replace a placeholder under its own name and leave its `.import` file alone: links by path and `uid://` survive.
- A `ColorRect` or `PlaceholderTexture2D` becomes a `Sprite2D` or `TextureRect` with the file as `texture`, at the same
  position and size (`TextureRect`: `expand_mode`, `stretch_mode`; nine-slice: `NinePatchRect` or `StyleBoxTexture`).
- Loops are off after the import: turn on **Loop** in the import tab, or set `loop=true` in `theme.ogg.import` and import
  again (**Loop Offset** if there is an intro). Pixel art: texture filter **Nearest**.
- `godot --headless --path . --import` imports everything and quits. Then `godot --headless --path . --quit-after 3`
  runs the main scene for a moment: "Failed loading resource" names each file still missing.

## Unity

- `Assets/Art/Characters`, `Icons`, `UI`, `Tiles`, `Backgrounds`; `Assets/Audio/SFX`, `Music`, `Voice`. Keep `game-kit/`
  beside `Assets/`, not inside it.
- Every asset's `.meta` file holds the id that scenes and prefabs point at. **Replace the picture, keep its `.meta`.**
  Moving a file without its `.meta` breaks every link to it. New files get theirs when the editor opens.
- Import settings are in the editor or the `.meta`: Texture Type **Sprite (2D and UI)**, Pixels Per Unit the same for
  everything, a sprite's pivot at **Bottom** for characters, borders for nine-slice, Filter Mode **Point** for pixel art.
- Music: Load Type **Streaming**; short effects: **Decompress On Load**.

## Unreal

- Art lives in `.uasset` files that only the editor writes, so an agent outside it can't swap one. Put the files in a
  folder beside `Content/` and give the person the list: which file, into which folder, over which asset (**Reimport
  With New File** on the old asset keeps its links). With the editor's Python plugin on, a script can import them.
- Names: `T_` textures, `M_` / `MI_` materials, `SFX_` or `S_` sounds as the project does, `WBP_` widgets:
  `T_Icon_Key`, `T_Hero_Idle`. UI textures: compression **UserInterface2D (RGBA)**, no mipmaps.

## Browser games

- `public/assets/{sprites,ui,tiles,backgrounds,audio}` with Vite and most bundlers, `assets/` otherwise. Lower case,
  hyphens, no spaces. Paths in the code are relative to the served root.
- Phaser: `this.load.image('key', 'assets/sprites/key.png')` in `preload`, then swap `this.add.rectangle(…)` for
  `this.add.image(x, y, 'key').setDisplaySize(w, h)`, keep the physics body's size, and `this.sound.add('theme',
  { loop: true })`. PixiJS: `Assets.load`. Three.js: `TextureLoader`, and `colorSpace = SRGBColorSpace` for colour maps.
- MP3 adds a short silence at both ends, so a loop clicks: give the browser an OGG with an MP3 beside it
  (`load.audio('theme', ['theme.ogg', 'theme.mp3'])`), as older Safari versions don't play OGG.
- Pack small sprites into one atlas only if the project already does. Total size matters: PNG through a lossless
  optimiser, or WebP.

## Then

Run the game, or at least its import and its build. `kit.py scan` again: the list of missing files should be empty.
Take a screenshot and look: scale, order of layers, feet on the ground, text still readable over the new background.
