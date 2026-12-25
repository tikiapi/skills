# MCP tools and REST endpoints

The MCP server and the REST API run the same code: the same checks, the same prices, the same orders.

| MCP tool | REST | What it does |
|---|---|---|
| `list_models` | `GET /v1/models` | Models, their limits and prices |
| `estimate_cost` | `POST /v1/generations/estimate` | The price of an order; nothing is made or charged |
| `generate` | `POST /v1/generations` | Places an order (MCP waits up to about a minute; `wait: false` answers at once) |
| `get_generation` | `GET /v1/generations/{id}` | Status and result, with a preview |
| `wait_for_generations` | | Up to 12 orders, one wait of up to 50 s: the finished ones and the ones still running |
| `list_generations` | `GET /v1/generations?limit=&before=` | Past orders, newest first |
| `upload_media` | `POST /v1/uploads` | A local file as a 48-hour link and id: base64, a signed PUT (`mode: "prepare"`), or a public link |
| `get_account` | `GET /v1/account` | Balance, how many orders may run at once (`at_once`: `limit`, `running`, `free` for video, image, audio, text) and the top-up link |
| `create_character`, `list_characters` | | A saved person, reused by `character_id` in `generate` |
| `speak`, `transcribe` | `POST /v1/audio/speech`, `POST /v1/audio/transcriptions` | Voice-over from text; speech to text, with an `id` that captions take |
| `edit_video`, `get_edit` | `POST /v1/edits`, `GET /v1/edits/{id}` | `reframe` a clip, or `assemble` clips, a sound track and burned subtitles (`captions: { "transcription_id" }`) at -14 LUFS; the answer shows a sheet of the cut's frames |

The same request again within 10 minutes (`generate`, `edit_video`, `speak`, `transcribe`) is the same order or call,
charged once, and its answer says `"repeated": true`; `run_again: true` makes another on purpose. `list_models` leaves
text (chat) models out unless `kind` is `text`: they run over REST only.

Check each tool's own fields in its schema: the tools above the line are stable, the ones below are newer.

## The helper script

`scripts/tikiapi.mjs` reads `TIKIAPI_KEY` and never prints it. JSON goes to stdout, progress and errors to stderr.

```bash
node scripts/tikiapi.mjs models
node scripts/tikiapi.mjs estimate '{"model":"seedance-2.5","duration":4,"resolution":"720p","images":["https://…/frame.png"],"image_mode":"first_frame"}'
node scripts/tikiapi.mjs generate @order.json --wait     # waits, polling the same id
node scripts/tikiapi.mjs get <id> --wait
node scripts/tikiapi.mjs upload ./frame.png             # -> {"url": …} for images / videos / audios
node scripts/tikiapi.mjs download <id> ./out
```

`generate` sends an idempotency key made from the body and the current 10-minute window, so running the same command
again after a dropped connection returns the same order instead of paying twice. `--again` places a new one.

## Plain curl

```bash
curl https://api.tikiapi.com/v1/generations \
  -H "Authorization: Bearer $TIKIAPI_KEY" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: my-order-001" \
  -d '{"model":"nano-banana-pro","prompt":"…","aspect_ratio":"9:16","resolution":"2K"}'

curl https://api.tikiapi.com/v1/uploads -H "Authorization: Bearer $TIKIAPI_KEY" --data-binary @frame.png
```

## An order's fields

| Field (REST / MCP) | Notes |
|---|---|
| `model` | An id from the model list |
| `prompt` | Up to 4,000 characters; English works best |
| `aspect_ratio` | `9:16`, `16:9`, `1:1`, … (the model list says which) |
| `resolution` | Images `1K` / `2K` / `4K`; video `720p` / `1080p` where sold |
| `duration` | Video seconds; you pay for exactly these |
| `images` / `image_urls` | Public https links or upload links |
| `image_mode` | `reference`, `first_frame`, `first_last_frame` |
| `videos` / `video_urls`, `audios` / `audio_urls` | Reference clips and sounds (video models only) |
| `audio` | `false` for a silent clip where allowed |
| `webhook_url` | REST only: we POST the finished order there |

## Statuses

`queued` → `running` → `succeeded` (charged, `outputs` filled) or `failed` (not charged, `error.code` says why) or
`canceled`. Test keys are never charged.
