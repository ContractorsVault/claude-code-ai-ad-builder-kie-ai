# fal.ai external API — reference

Docs: **[fal.ai/docs](https://fal.ai/docs)** · Model catalog: **[fal.ai/models](https://fal.ai/models)** · Pricing: **[fal.ai/pricing](https://fal.ai/pricing)** · Keys: **[fal.ai/dashboard/keys](https://fal.ai/dashboard/keys)** · Usage & billing: **[fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing)**

Every model page on fal (`https://fal.ai/models/<endpoint_id>/api`) lists the exact input and output schema. With the MCP connector, `get_model_schema` returns the same thing.

## Authentication

```
Authorization: Key $FAL_KEY
Content-Type: application/json
```

- **Env:** `FAL_KEY` — loaded from `.env`, never committed. An *API*-preset key covers model calls, status/result reads and uploads.
- **Check:** `./scripts/check-fal-env.sh` (calls `skills/fal-external-api/scripts/fal_api.py check`; no generation, no charge).

## Queue protocol (all generations)

```bash
# 1. submit
curl -sS -X POST "https://queue.fal.run/fal-ai/nano-banana-2" \
  -H "Authorization: Key $FAL_KEY" -H "Content-Type: application/json" \
  -d '{"prompt": "…", "aspect_ratio": "4:5", "resolution": "2K"}'
# → {"request_id": "…", "status_url": "…/requests/<id>/status", "response_url": "…/requests/<id>", "status": "IN_QUEUE"}

# 2. poll (202 while running, 200 when COMPLETED)
curl -sS "$STATUS_URL" -H "Authorization: Key $FAL_KEY"
# → {"status": "IN_QUEUE" | "IN_PROGRESS" | "COMPLETED", "queue_position": 0, "error": "...?", "error_type": "...?"}

# 3. result
curl -sS "$RESPONSE_URL" -H "Authorization: Key $FAL_KEY"
# → model output, e.g. {"images": [{"url": "https://v3b.fal.media/files/…png", "width": …, "height": …}]}
#                  or {"video": {"url": "https://v3b.fal.media/files/…mp4"}}
```

- The endpoint id is the whole path (`bytedance/seedance-2.5/us/image-to-video`). Always use the `status_url` / `response_url` the submit returned.
- A **failed or cancelled** request is also `COMPLETED`: read `error` / `error_type` on the status, and the result GET returns the error.
- **Webhook:** add `?fal_webhook=https://…` to the submit URL; fal POSTs the result when done.
- **Cancel:** `PUT …/requests/<id>/cancel`.
- Useful headers: `X-Fal-Store-IO: 0` (don't keep payloads in request history), `X-Fal-No-Retry: 1`.
- `https://fal.run/<endpoint_id>` is the synchronous variant (blocks until done) — fine for quick images, avoid for video.

## Uploading local files

```bash
# initiate → get a signed upload URL + the final CDN URL
curl -sS -X POST "https://rest.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3" \
  -H "Authorization: Key $FAL_KEY" -H "Content-Type: application/json" \
  -d '{"file_name": "bottle.png", "content_type": "image/png"}'
# → {"upload_url": "…", "file_url": "https://v3b.fal.media/files/…/bottle.png"}
curl -sS -X PUT "$UPLOAD_URL" -H "Content-Type: image/png" --data-binary @bottle.png
# use file_url as model input
```

Shortcut: `python3 skills/fal-external-api/scripts/fal_api.py upload references/products/bottle.png`. In `fal_api.py run --input`, any string `"@path/to/file"` is uploaded and replaced with its URL. `data:` URIs are also accepted by most models for small files.

## Endpoint map (verified 2026-12-10)

### Images

| Model | Text → image | With references / edit | Key inputs |
|---|---|---|---|
| **Nano Banana 2** (default) | `fal-ai/nano-banana-2` | `fal-ai/nano-banana-2/edit` | `prompt`, `aspect_ratio` (`auto`, `1:1`, `4:5`, `9:16`, `16:9`, `21:9`, … incl. `4:1`/`1:4`/`8:1`/`1:8`), `resolution` (`0.5K`/`1K`/`2K`/`4K`), `num_images`, `output_format`, `seed`; edit adds `image_urls` (≤14) |
| **Nano Banana Pro** | `fal-ai/nano-banana-pro` | `fal-ai/nano-banana-pro/edit` | same; `resolution` `1K`/`2K`/`4K`; `enable_web_search` |
| **Nano Banana 3** | `google/nano-banana-3` | `google/nano-banana-3/edit` | same plus `background` (`transparent` needs png), `resolution` up to `8K`, `thinking_level`; edit adds `mask_url`, `pdf_url`, `video_url` |
| **ChatGPT Image (GPT Image 2.6 Flare)** | `openai/gpt-image-2.6/flare/text-to-image` | `openai/gpt-image-2.6/flare/edit` | `prompt`, `image_size` (`{width,height}` multiples of 16, long edge ≤3840, ≤3:1, 0.66–8.3 MP; or presets / `auto`), `quality` (`low`…`max`, default `high`), `background`, `num_images`, `output_format`; edit adds `image_urls` (≤16, required), `mask_url` (white = edit), `markup_image_url` |
| **GPT Image 2.6 Sunburst** (premium) | `openai/gpt-image-2.6/sunburst/text-to-image` | `openai/gpt-image-2.6/sunburst/edit` | same as Flare; slower, finer detail |

Nano Banana: the plain endpoint takes **no** image inputs — any call with references goes to `/edit`.

### Video

| Model | Endpoint | Key inputs |
|---|---|---|
| **Seedance 2.5** text → video | `bytedance/seedance-2.5/us/text-to-video` | `prompt`, `duration` (`auto` or `4`…`30`), `aspect_ratio` (`auto`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`), `resolution` (`480p`/`720p`/`1080p`/`4k`), `generate_audio` (default on), `draft` (480p preview + `draft_id`) |
| **Seedance 2.5** image → video | `bytedance/seedance-2.5/us/image-to-video` | + `image_url` (start frame, required), `end_image_url`; aspect ratio follows the image |
| **Seedance 2.5** reference → video | `bytedance/seedance-2.5/us/reference-to-video` | `image_urls` (≤30), `video_urls`, `audio_urls`; cite as `@Image1`, `@Video1`, `@Audio1` in the prompt; `task` (`reference`/`editing`/`extension`) |
| Seedance 2.5 Flash (cheaper/faster) | `bytedance/seedance-2.5/flash/{text,image,reference}-to-video` | same shapes; 480p/720p only |
| Seedance 2.5 draft → final | `bytedance/seedance-2.5/us/draft/complete` | `draft_id` → re-render at 1080p/4K |
| **Veo 3.1** text → video | `fal-ai/veo3.1` | `prompt`, `aspect_ratio` (`16:9`/`9:16`), `duration` (`4s`/`6s`/`8s`), `resolution` (`720p`/`1080p`/`4k`), `generate_audio`, `negative_prompt`, `auto_fix` |
| **Veo 3.1** image → video | `fal-ai/veo3.1/image-to-video` | + `image_url` (≥720p, 16:9 or 9:16 — otherwise cropped) |
| **Veo 3.1** first + last frame | `fal-ai/veo3.1/first-last-frame-to-video` | + `first_frame_url`, `last_frame_url` |
| **Veo 3.1** reference → video | `fal-ai/veo3.1/reference-to-video` | + `image_urls` (subject consistency) |
| Veo 3.1 Fast / Lite | `fal-ai/veo3.1/fast` (+ `/image-to-video`, `/first-last-frame-to-video`), `fal-ai/veo3.1/lite` (+ `/image-to-video`) | same shapes, cheaper |
| **Kling 3.0 Pro** text → video | `fal-ai/kling-video/v3/pro/text-to-video` | `prompt` or `multi_prompt` (multi-shot), `duration` (`3`…`15`), `aspect_ratio` (`16:9`/`9:16`/`1:1`), `generate_audio`, `negative_prompt`, `cfg_scale` |
| **Kling 3.0 Pro** image → video | `fal-ai/kling-video/v3/pro/image-to-video` | + `start_image_url` (required), `end_image_url`, `elements` (characters/objects cited as `@Element1`) |
| Kling 3.0 Standard | `fal-ai/kling-video/v3/standard/...` | same, cheaper |
| **Sora 2** | retired on fal (`fal-ai/sora-2/*` deprecated) | use Seedance 2.5 or Veo 3.1 |

Outputs: images → `images[].url`; videos → `video.url` (Seedance can also return `last_frame` when `return_last_frame: true` — handy for chaining shots).

## List prices (snapshot 2026-12-10, USD — estimates only)

| Endpoint | Price |
|---|---|
| Nano Banana 2 / edit | $0.08 per image (base; higher resolutions can cost more) |
| Nano Banana Pro / edit | $0.15 per image |
| Nano Banana 3, GPT Image 2.6 (Flare / Sunburst) | billed in variable "units" (depends on size/quality) — use `estimate_cost` |
| Veo 3.1 (all input modes) | $0.40 per second |
| Veo 3.1 Fast | $0.15 per second |
| Kling 3.0 Pro (text / image → video) | $0.14 per second |
| Seedance 2.5 US | $0.0214 per 1,000 video tokens (tokens scale with resolution × duration) |
| Seedance 2.5 Flash | $0.014 per 1,000 video tokens |

Always prefer `estimate_cost` (connector) for the exact input, and record real charges from [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) into `MASTER_CONTEXT.md`.

## Examples

```bash
FAL=skills/fal-external-api/scripts/fal_api.py

# Seedance 2.5 UGC clip, 9:16, 12s, from a local approved still
python3 $FAL run bytedance/seedance-2.5/us/image-to-video --out outputs/2026-12-10-ugc --name ugc \
  --input '{"prompt": "…", "image_url": "@outputs/2026-12-10-ugc/hero.png", "duration": "12", "resolution": "720p"}'

# Veo 3.1 vertical text-to-video
python3 $FAL run fal-ai/veo3.1 --out outputs/2026-12-10-veo \
  --input '{"prompt": "…", "aspect_ratio": "9:16", "duration": "8s"}'

# Nano Banana 2 with two local refs (image-ad script handles suffixes, variants, QA dims)
python3 skills/nano-banana-image-ad/scripts/generate_image.py --prompt "…" --aspect-ratio 4:5 --n 3 \
  --image-url references/products/bottle.png --image-url references/aesthetics/kitchen.jpg \
  --out outputs/2026-12-10-static
```

## Rate limits and retries

- fal queues requests rather than rejecting them; concurrency is per account (it grows with credit purchases). Fire variants in parallel.
- On **429** or **5xx**, back off with jitter and retry (`fal_api.py` retries up to 4 times).
- Never resubmit to recover a request that timed out on our side — poll the same `request_id`.

## Output URLs

Results live on fal's CDN (`*.fal.media`). Download them into `outputs/{YYYY-MM-DD}-{slug}/` immediately; don't rely on CDN retention.
