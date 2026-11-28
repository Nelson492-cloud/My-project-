# OpenSpeaker API Documentation

Base URL: https://api.ai33.pro

## Authentication

External API endpoints use the `xi-api-key` header unless an endpoint explicitly says otherwise.

```http
xi-api-key: <YOUR_API_KEY>
```

v3 endpoints accept the same `xi-api-key` header, or `Authorization: <YOUR_API_KEY>` (raw key, no `Bearer` prefix).

## Rate Limits

Every authenticated API, including v3, returns the same rate-limit response headers:

| Header | Meaning |
|---|---|
| `X-RateLimit-Limit` | Sustained token refill rate per second for the current workload |
| `X-RateLimit-Burst` | Maximum token capacity for the current workload |
| `X-RateLimit-Remaining` | Remaining tokens currently available |
| `X-RateLimit-Scope` | Workload bucket: `create`, `poll`, `read`, `upload`, or `command` |
| `Retry-After` | Seconds to wait before retrying; returned when the API responds with HTTP 429 |

Task-detail polling costs 1 token; task-list polling costs 2 tokens. API keys and JWTs belonging to the same user share one quota because rate limiting is based on the authenticated user, not the credential.

On HTTP 429, read `Retry-After`, wait that many seconds, then retry with exponential backoff and jitter. HTTP 503 with code `server_busy` is temporary server capacity pressure and should also be retried; it is not a user rate-limit violation.

## Common Task Flow

Most generation APIs are asynchronous. Create endpoints return `task_id`; poll `GET /v1/task/{task_id}` or pass `receive_url` for webhook delivery.
Task detail and list responses include `text` limited to 1,000 Unicode characters, the original `text_length`, and `text_truncated`. Fetch `GET /v1/task/{task_id}/full` with the same authentication only when you need the complete text. This endpoint returns `{ id, text, text_length, text_truncated: false }`.

```bash
curl "https://api.ai33.pro/v1/task/$task_id" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY"
```

```json
{
  "id": "uuid_task_id",
  "created_at": "2026-06-15T00:00:00.000Z",
  "status": "doing",
  "error_message": null,
  "credit_cost": 1,
  "metadata": {},
  "progress": 60,
  "type": "tts"
}
```

Common task utilities:

```bash
curl "https://api.ai33.pro/v1/tasks?page=1&limit=20&type=tts" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY"

curl -X POST "https://api.ai33.pro/v1/task/delete" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY" \
  --data-raw '{"task_ids":["uuid_task_id"]}'

curl "https://api.ai33.pro/v1/credits" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY"

curl "https://api.ai33.pro/v1/health-check" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY"
```

## V3 APIs

### Text To Speech (v3)

Unified v3 endpoint. Send FormData; `voice_id` must use a provider prefix: `elevenlabs_`, `minimax_`, `clone_`, `edge_`, `kokoro_`, `vbee_`, or `fishaudio_`.

```bash
curl -X POST "https://api.ai33.pro/v3/text-to-speech" \
  -H "xi-api-key: $API_KEY" \
  -F text="Xin chào, đây là API v3." \
  -F voice_id="minimax_male-qn-qingse" \
  -F speed="1" \
  -F with_transcript="false" \
  -F receive_url="https://your-site.com/api/callback"
```

Fields: `voice_id` required; `text` required (max 1,000,000 chars); `speed` 0.5-1.5 (default 1); `with_transcript` optional (default false); `file_name` optional; `receive_url` optional; `pronunciation_dictionary_id` optional (apply a pronunciation dictionary — only affects audio). Returns `{ success, task_id }`.

### Text To Dialogue (v3)

`speakers` is a JSON array; text labels `A>`, `B>`, `C>` map to speakers by index.

```bash
curl -X POST "https://api.ai33.pro/v3/text-to-speech/dialogue" \
  -H "xi-api-key: $API_KEY" \
  -F text=$'A> Xin chào.\nB> Chào bạn.\nC> Mình là Edge voice.' \
  -F speakers='[{"voice_id":"elevenlabs_hpp4J3VqNfWAUOO0d1Us","speed":1},{"voice_id":"minimax_male-qn-qingse","speed":1},{"voice_id":"edge_vi-VN-HoaiMyNeural"}]' \
  -F delay="0.4" \
  -F with_transcript="true"
```

Fields: `text` required; `speakers` required (JSON array, min 2; each `{ voice_id, speed? }`, mapped by label index); `delay` 0-5 (default 0); `with_transcript` top-level (default false); `receive_url`/`file_name` optional; `pronunciation_dictionary_id` optional (applies to all lines, speaker labels untouched). Transcript is controlled only by the top-level `with_transcript` — do not put it inside `speakers`.

### Voice Library (v3)

Lists ElevenLabs, Minimax, cloned, Edge, Kokoro, Vbee, and Fish Audio voices in one normalized format. Use the returned `voice_id` directly (already prefixed) in v3 TTS, dialogue, voice changer, and dubbing.

```bash
curl "https://api.ai33.pro/v3/voices?provider=edge&language=Vietnamese&gender=Female" \
  -H "xi-api-key: $API_KEY"
```

Query params: `provider` required (`elevenlabs`, `minimax`, `clone`, `edge`, `kokoro`, `vbee`, `fishaudio`); `search`/`q`/`keywords`; `page` (default 1); `page_size`/`limit` (default 30, max 100); plus CSV filters `tags`/`tag_list`, `language`, `locale`, `gender`, `age`, `accent`, `category`, `use_case`(s), `descriptive`(s)/`style`(s). Provider-specific: vbee `voice_ownership` (`community` | `vbee` | `all`) + `locale` (`northern`/`central`/`southern`) + `category`; fishaudio `sort` (`score`/`task_count`/`created_at`/`trending`) + `tag`. Returns `{ success, data[], pagination }`.

### Clone Voice (v3)

```bash
curl -X POST "https://api.ai33.pro/v3/text-to-speech/voice-clone" \
  -H "xi-api-key: $API_KEY" \
  -F voice_name="My cloned voice" \
  -F audio_file=@sample.mp3
```

Fields: `voice_name` required; `audio_file` required (max 10MB). Returns `data.voice_id`; use it as `clone_<voice_id>` in v3 TTS, dialogue, voice changer, and dubbing.

### Delete Clone Voice (v3)

```bash
curl -X DELETE "https://api.ai33.pro/v3/text-to-speech/voice-clone/$voice_clone_id" \
  -H "xi-api-key: $API_KEY"
```

Returns `{ success: true }`.

### Pronunciation Dictionary (v3)

Rules that replace text before synthesis to fix pronunciation. Attach via `pronunciation_dictionary_id` in v3 TTS/dialogue — only the audio changes. JSON body; `xi-api-key` or Supabase JWT.

```bash
curl -X POST "https://api.ai33.pro/v3/dictionaries" \
  -H "xi-api-key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"Brand names","rules":[{"from":"AI","to":"Ây Ai","matchType":"word","caseSensitive":true}]}'
```

Rule: `{ from, to, matchType, caseSensitive }`; `matchType` = `word` | `contains` (default `word`). Other endpoints: `GET /v3/dictionaries` (list), `GET/PUT/DELETE /v3/dictionaries/{id}`, `POST /v3/dictionaries/preview` (`{ text, rules }` → `{ input, output }`). Use the returned `id` as `pronunciation_dictionary_id` in TTS/dialogue.

## ElevenLabs APIs (v1)

### Dubbing (v3)

Speech-to-text on the source, translation of the transcript, then text-to-speech with the voice you choose. The result is voice-only: music and background sound from the source are not kept. `POST /v1/task/dubbing` is retired and returns `410 ENDPOINT_RETIRED`.

```bash
curl -X POST "https://api.ai33.pro/v3/text-to-speech/dubbing" \
  -H "xi-api-key: $API_KEY" \
  -F input=@audio.mp3 \
  -F voice_id="elevenlabs_TX3LPaxmHKxFdv7VOQHJ" \
  -F language="en" \
  -F source_language="vi" \
  -F receive_url="https://your-site.com/api/callback"
```

Fields: `input` required (audio or video, max 300MB and 5 hours); `voice_id` required, a provider-prefixed v3 voice ID from `GET /v3/voices` (`elevenlabs_`, `minimax_`, `clone_`, `edge_`, `vbee_`, `fishaudio_`; Kokoro is not supported); `language` required (target language code); `source_language` optional (omit to auto-detect; unsupported languages are rejected with HTTP 400 before any credit is charged); `file_name` and `receive_url` optional. One request dubs into one target language. Credit: `ceil((ceil(minutes × 1000) × 1.15) × 2)`, rounded per step. Returns `{ success, task_id }`.

Poll `GET /v1/task/{task_id}`. On success `output_uri` and `metadata.audio_url` are the dubbed audio, `metadata.srt_url` the translated SRT and `metadata.original_srt_url` the source transcript:

```json
{
  "status": "done",
  "output_uri": "https://example.com/dubbed.mp3",
  "metadata": {
    "audio_url": "https://example.com/dubbed.mp3",
    "srt_url": "https://example.com/translated.srt",
    "original_srt_url": "https://example.com/original.srt"
  },
  "type": "v3_dubbing"
}
```

### Speech To Text

```bash
curl -X POST "https://api.ai33.pro/v1/task/speech-to-text" \
  -H "xi-api-key: $API_KEY" \
  -H "Content-Type: multipart/form-data" \
  -F file=@audio.mp3 \
  -F tag_audio_events=true \
  -F receive_url="https://your-site.com/api/callback"
```

Fields: `file` required; supported formats include mp3, aac, aiff, ogg, opus, wav, webm, flac, m4a; max 200MB.

### Sound Effect

```bash
curl -X POST "https://api.ai33.pro/v1/task/sound-effect" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY" \
  -d '{
    "text": "Thunder rolling with heavy rain",
    "duration_seconds": 5,
    "prompt_influence": 0.3,
    "loop": false,
    "model_id": "eleven_text_to_sound_v3",
    "receive_url": "https://your-site.com/api/callback"
  }'
```

`model_id`: `eleven_text_to_sound_v2` (default) or `eleven_text_to_sound_v3` (SFX v3). Other values are rejected without charging credits.

Credit cost (same for both models): auto duration costs 300 credits; specified duration costs 60 credits per second (rounded up); minimum 60 credits.

### Voice Changer

```bash
curl -X POST "https://api.ai33.pro/v1/task/voice-changer" \
  -H "xi-api-key: $API_KEY" \
  -F 'file=@audio.mp3' \
  -F 'voice_id=21m00Tcm4TlvDq8ikWAM' \
  -F 'model_id=eleven_multilingual_sts_v2' \
  -F 'voice_settings={"stability":0.5,"similarity_boost":0.75,"style":0.2,"use_speaker_boost":true}' \
  -F 'remove_background_noise=true'
```

### Voice Isolate

```bash
curl -X POST "https://api.ai33.pro/v1/task/voice-isolate" \
  -H "xi-api-key: $API_KEY" \
  -F 'file=@audio.mp3'
```

## Suno Music Generation

Create an asynchronous Suno music generation task. The endpoint returns a `task_id`; poll the common task endpoint or use `receive_url` for webhook delivery.

### POST /v1s/task/music-generation

Simple mode creates a song from a short description.

```bash
curl -X POST "https://api.ai33.pro/v1s/task/music-generation" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY" \
  -d '{
    "create_mode": "simple",
    "gpt_description_prompt": "Percussive indie pop song about the border between two lives",
    "make_instrumental": false,
    "receive_url": "https://your-site.com/api/suno-callback"
  }'
```

Custom mode creates a song from title, lyrics, and style tags.

```bash
curl -X POST "https://api.ai33.pro/v1s/task/music-generation" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY" \
  -d '{
    "create_mode": "custom",
    "title": "Border Lights",
    "lyrics": "[Verse 1]\nI walk the line between two lives",
    "tags": "indie pop, emotional, cinematic drums",
    "vocal_gender": "f",
    "receive_url": "https://your-site.com/api/suno-callback"
  }'
```

| Field | Mode | Required | Default | Notes |
|---|---|---|---|---|
| `create_mode` | all | no | `simple` | `simple` or `custom` |
| `receive_url` | all | no | - | Webhook URL called when task completes/errors |
| `gpt_description_prompt` | simple | yes | - | 1-500 characters |
| `make_instrumental` | simple | no | `false` | Instrumental output, simple mode only |
| `title` | custom | no | empty | Max 80 characters |
| `lyrics` | custom | conditional | empty | Max 5000 characters; `lyrics` or `tags` is required |
| `tags` | custom | conditional | empty | Max 1000 characters; `lyrics` or `tags` is required |
| `vocal_gender` | custom | no | - | `f` or `m` |

Success response:

```json
{
  "success": true,
  "task_id": "uuid_task_id",
  "ec_remain_credits": "9500"
}
```

## Common Task Polling

Use this endpoint for Suno and other async tasks.

```bash
curl "https://api.ai33.pro/v1/task/$task_id" \
  -H "Content-Type: application/json" \
  -H "xi-api-key: $API_KEY"
```

Suno completed task response includes final audio URLs and generated metadata.

```json
{
  "id": "uuid_task_id",
  "status": "done",
  "progress": 100,
  "type": "suno_music",
  "metadata": {
    "create_mode": "custom",
    "major_model_version": "v4.5-all",
    "title": "Border Lights",
    "lyrics": "[Verse 1]\nI walk the line between two lives",
    "image_url": "https://cdn2.suno.ai/image_xxx.jpeg",
    "audio_url": "https://cdn1.suno.ai/xxx.mp3",
    "all_audio_urls": [
      "https://cdn1.suno.ai/xxx.mp3",
      "https://cdn1.suno.ai/yyy.mp3"
    ],
    "suno_result": {
      "clips": [
        {
          "id": "clip_id",
          "title": "Border Lights",
          "audio_url": "https://cdn1.suno.ai/xxx.mp3",
          "image_url": "https://cdn2.suno.ai/image_xxx.jpeg",
          "duration": 187.96,
          "tags": "indie pop, emotional, cinematic drums"
        }
      ]
    }
  }
}
```

When a Suno task is still processing, `metadata.stream_url` and `metadata.suno_stream_result.clips[].stream_url` may be available for preview. Final files are in `metadata.audio_url` and `metadata.suno_result.clips[].audio_url` when `status` is `done`.

## Imagen v3

### Generate images

`POST /v3/image`

Start an asynchronous task to generate images from a prompt or edit reference images.

- `prompt` — Required. Describe the image or edit in up to 5,000 characters.
- `resolution` — Choose `1K`, `2K` or `4K`. Defaults to `1K`.
- `aspect_ratio` — Defaults to `auto`. Works for both text-to-image and reference edits, or choose a fixed ratio from `GET /v3/image/models`.
- `generations_count` — Generate 1–4 images. Defaults to 1.
- `model_parameters` — Set `output_format` to `webp` (default) or `png`. Optionally set an integer `seed` from 0 to 2,147,483,647.
- `receive_url` — Optional public HTTPS URL on port 443 for a callback when the task finishes or fails.

Imagen 2 generation and price endpoints return `410 Gone`. Use `POST /v3/image` for generation and `POST /v3/image/price` for quotes.

**Request**

```bash
curl -X POST "https://api.ai33.pro/v3/image" \
-H "xi-api-key: $API_KEY" \
-H "Content-Type: application/json" \
-d '{
  "prompt": "A handmade ceramic teapot on a pale green shelf",
  "resolution": "1K",
  "aspect_ratio": "auto",
  "generations_count": 2
}'
```

**HTTP 202 response**

```json
{
  "success": true,
  "task_id": "643c8f8e-792b-4be0-9221-763af429ef21",
  "credits_used": 1100,
  "remain_credits": 8900
}
```

### Quote credits

`POST /v3/image/price`

1K costs 550, 2K costs 1200, 4K costs 2800 credits per output. Each reference adds 200 credits per output.

- `resolution` — Defaults to `1K`.
- `generations_count` — Number of outputs (1–4). Defaults to 1.
- `asset_count` — Number of reference images (0–8). Defaults to 0.
- `aspect_ratio` — Optional. Use `GET /v3/image/models` for supported ratios, exact pixel dimensions, and service availability.

**Request**

```bash
curl -X POST "https://api.ai33.pro/v3/image/price" \
-H "xi-api-key: $API_KEY" \
-H "Content-Type: application/json" \
-d '{
  "resolution": "2K",
  "generations_count": 2,
  "asset_count": 1
}'
```

**Response**

```json
{
  "success": true,
  "base_per_image": 1200,
  "asset_surcharge_per_image": 200,
  "credits_per_image": 1400,
  "credits": 2800
}
```

**Supported dimensions and limits**

```bash
curl "https://api.ai33.pro/v3/image/models" \
-H "xi-api-key: $API_KEY"
```

### Edit with references

`POST /v3/image`

Attach up to eight JPEG, PNG or WebP files, each up to 5 MiB. In the prompt, `@img1` and `@img2` refer to the first and second attachments.

- `assets` — Repeat this field once per file when submitting multipart form data. Encode `model_parameters` as a JSON string if supplied.
- `asset_upload_ids` — For a JSON request, supply the ordered list of upload IDs instead of multipart files.

For JSON uploads, reserve each file with `POST /v3/uploads` using `kind: image_asset`, `filename`, `content_type` and the file size in `size_bytes`. PUT the file to the returned `put_url` with the same content type, then replace the example ID in `asset_upload_ids` with its `upload_id`.

**Multipart request**

```bash
curl -X POST "https://api.ai33.pro/v3/image" \
-H "xi-api-key: $API_KEY" \
-F 'prompt=Change the background of @img1 to a warm cream wall' \
-F 'aspect_ratio=auto' \
-F 'assets=@reference.png;type=image/png'
```

**JSON request with an uploaded reference**

```bash
curl -X POST "https://api.ai33.pro/v3/image" \
-H "xi-api-key: $API_KEY" \
-H "Content-Type: application/json" \
-d '{
  "prompt": "Change the background of @img1 to a warm cream wall",
  "aspect_ratio": "auto",
  "asset_upload_ids": [
    "dca46934-7dda-4a94-a9cd-394cc4219be5"
  ]
}'
```

### Read task status and images

`GET /v3/task/{task_id}`

Poll the task returned by the generation endpoint. A task is `doing` while queued or running, `done` on success, or `error` on failure.

Read completed images from `data.metadata.result_images` when polling. Each result includes `imageUrl`, `width`, `height`, and `seed`.

A callback posts the terminal task object directly. Its results are in `metadata.result_images`. You can still poll the task if callback delivery fails.

**Get a task**

```bash
curl "https://api.ai33.pro/v3/task/$TASK_ID" \
-H "xi-api-key: $API_KEY"
```

**List Imagen v3 tasks**

```bash
curl "https://api.ai33.pro/v3/tasks?type=v3_image&page=1&limit=20" \
-H "xi-api-key: $API_KEY"
```

**Completed response excerpt**

```json
{
  "success": true,
  "data": {
    "id": "643c8f8e-792b-4be0-9221-763af429ef21",
    "type": "v3_image",
    "status": "done",
    "progress": 100,
    "metadata": {
      "result_images": [
        {
          "imageUrl": "https://example.com/output.webp",
          "width": 1344,
          "height": 768,
          "seed": 1234
        }
      ]
    }
  }
}
```

## Typical Success Response Shape

Create endpoints usually return:

```json
{
  "success": true,
  "task_id": "uuid_task_id",
  "ec_remain_credits": "9500"
}
```

Polling completed task example:

```json
{
  "id": "uuid_task_id",
  "created_at": "2026-06-15T00:00:00.000Z",
  "status": "done",
  "error_message": null,
  "credit_cost": 3600,
  "metadata": {
    "audio_url": "https://example.com/output.mp3"
  },
  "progress": 100,
  "type": "suno_music"
}
```
