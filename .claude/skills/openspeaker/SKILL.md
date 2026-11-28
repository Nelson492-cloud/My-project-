---
name: openspeaker
description: Use the OpenSpeaker API (api.ai33.pro) for text-to-speech, multi-speaker dialogue, voice library lookup, voice cloning, pronunciation dictionaries, dubbing, speech-to-text, sound effects, voice changer, voice isolation, Suno music generation and Imagen v3 image generation. Use whenever the user asks to generate or process audio, voices, music or images via OpenSpeaker / ai33 / ai33.pro, or mentions these endpoints.
---

# OpenSpeaker API

Base URL: `https://api.ai33.pro`. Full endpoint reference: `references/api.md` — read the relevant section before building a request.

## Auth

- Header `xi-api-key: $OPENSPEAKER_API_KEY` (v3 also accepts `Authorization: <key>`, no `Bearer`).
- Read the key from the `OPENSPEAKER_API_KEY` env var. Never hard-code it, print it, or commit it.
- In a cloud session with no key set, request it with the credential tool for host `api.ai33.pro`, header `xi-api-key` (the proxy injects it; send a dummy header value).

## Workflow

1. Most create endpoints are async and return `task_id`. Poll `GET /v1/task/{task_id}` (Imagen v3: `GET /v3/task/{task_id}`, result under `data.metadata.result_images`) until `status` is `done` or `error`. Or pass `receive_url` for a webhook.
2. Poll gently (every 3–5 s). On HTTP 429 wait `Retry-After` seconds, then back off with jitter. Retry 503 `server_busy` too.
3. Results are URLs in `output_uri` / `metadata.audio_url` (Suno also `metadata.all_audio_urls`). Download them into the project if the user wants files.
4. Generations spend credits: never resend a create call just to "retry" — poll the existing task. Check `GET /v1/credits` or `POST /v3/image/price` first for expensive jobs (dubbing, 4K images, long SFX).

`scripts/openspeaker.sh` wraps create + poll:

```bash
# multipart create (form fields), then poll until done
.claude/skills/openspeaker/scripts/openspeaker.sh form /v3/text-to-speech \
  text="Hello world" voice_id="edge_en-US-AriaNeural"
# JSON create
.claude/skills/openspeaker/scripts/openspeaker.sh json /v1s/task/music-generation \
  '{"create_mode":"simple","gpt_description_prompt":"lofi study beat"}'
# poll an existing task
.claude/skills/openspeaker/scripts/openspeaker.sh poll <task_id>
```

## Default voice

The user's default voiceover voice is **Mike – Animation, Explainers & Gaming**: `elevenlabs_cBTYF7NiJbR8Bvmdeuse` (American male, casual, expressive, comedic; for animation, explainers and gaming).

- Use it for every voiceover, TTS and narration request unless the user names another voice. Don't ask which voice to use.
- In dialogue, use it as speaker A unless told otherwise; pick contrasting voices from `GET /v3/voices` for the other speakers.
- Use it for dubbing and voice changer targets too, unless the user names another voice.
- Cost is roughly 1 credit per character (179 credits for ~160 chars). For long scripts, mention the estimate before generating.
- Save outputs to `output/` with a descriptive file name, and send the file to the user.

## Key rules

- v3 `voice_id`s need a provider prefix: `elevenlabs_`, `minimax_`, `clone_`, `edge_`, `kokoro_`, `vbee_`, `fishaudio_`. Get real IDs from `GET /v3/voices?provider=...` — never invent one.
- Dialogue: `speakers` JSON array (min 2), text lines labeled `A>`, `B>`, `C>`; `with_transcript` is top-level only.
- Dubbing is `POST /v3/text-to-speech/dubbing` (the v1 endpoint returns 410). Kokoro voices not supported.
- Imagen 2 endpoints return 410; use `POST /v3/image`.
- Sound effect `model_id`: `eleven_text_to_sound_v2` (default) or `eleven_text_to_sound_v3` only.
- With curl, pass user-supplied text with `--form-string`, not `-F` (the script does this).
