
## Project snapshot — fal.ai

- **API:** fal.ai queue (`https://queue.fal.run/{endpoint_id}`); uploads via `https://rest.fal.ai/storage/upload/initiate`. Migrated from KIE.ai on 2026-12-10.
- **Auth:** `Authorization: Key $FAL_KEY` (see `.env.example`), or the fal MCP connector.
- **Skills:**
  - `.claude/skills/fal-external-api/` and `.cursor/skills/fal-external-api/` (sync from `skills/fal-external-api/` via `scripts/sync-skill.sh`). Generic runner: `skills/fal-external-api/scripts/fal_api.py`.
  - `.claude/skills/generate-youtube-thumbnail/` (and Cursor equivalent) for YouTube thumbnails.
- **Dashboard:** [usage & billing](https://fal.ai/dashboard/usage-billing) · [keys](https://fal.ai/dashboard/keys) · [pricing](https://fal.ai/pricing) · [models](https://fal.ai/models)

## Image hosting

fal accepts local files: the scripts upload them to fal's CDN (`*.fal.media`) automatically, and the MCP connector has `upload_file`. No separate host is needed. Note any team rule here (e.g. "never upload unreleased product shots"):

- **Upload policy:** _(optional)_

## Model costs

_List prices snapshot 2026-12-10 (USD). They change and can depend on resolution, duration and audio — always present totals as estimates, prefer the connector's `estimate_cost`, and update this table from real charges at [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing)._

| Model | fal endpoint | List price | Notes |
|-------|--------------|------------|-------|
| Nano Banana 2 (default image) | `fal-ai/nano-banana-2[/edit]` | $0.08 / image | ~10–20s |
| Nano Banana Pro | `fal-ai/nano-banana-pro[/edit]` | $0.15 / image | |
| Nano Banana 3 | `google/nano-banana-3[/edit]` | variable units | use `estimate_cost` |
| ChatGPT Image (GPT Image 2.6 Flare) | `openai/gpt-image-2.6/flare/{text-to-image,edit}` | variable units | use `estimate_cost`; Sunburst tier costs more |
| Seedance 2.5 (US) | `bytedance/seedance-2.5/us/{text,image,reference}-to-video` | $0.0214 / 1K video tokens | tokens scale with resolution × duration |
| Seedance 2.5 Flash | `bytedance/seedance-2.5/flash/...` | $0.014 / 1K video tokens | 480p/720p drafts |
| Veo 3.1 | `fal-ai/veo3.1` (+ `/image-to-video`, `/first-last-frame-to-video`, `/reference-to-video`) | $0.40 / second | 4/6/8s |
| Veo 3.1 Fast | `fal-ai/veo3.1/fast[/...]` | $0.15 / second | |
| Kling 3.0 Pro | `fal-ai/kling-video/v3/pro/{text,image}-to-video` | $0.14 / second | 3–15s |
| Sora 2 | — | retired on fal | use Seedance 2.5 or Veo 3.1 |

## Confirmed endpoints

Record fal endpoint ids you've verified in real runs (the catalog renames and versions models):

- 2026-12-10 — catalog check (not yet run live): all endpoints in the table above exist on fal.

## API learnings — fal.ai

Confirmed behaviors of the fal API. Add new learnings here as you discover them.

### Auth

- `Authorization: Key $FAL_KEY` on every request (note: `Key`, not `Bearer`).
- Check: `./scripts/check-fal-env.sh` (no generation, no charge). 403 can mean out of credit — see [billing](https://fal.ai/dashboard/billing).

### Queue

- Submit `POST https://queue.fal.run/{endpoint_id}` → `request_id`, `status_url`, `response_url`.
- Poll `status_url`: `IN_QUEUE` → `IN_PROGRESS` → `COMPLETED`. A failed request is also `COMPLETED` (check `error` / `error_type`; the result GET returns the error).
- Result: images in `images[].url`, videos in `video.url`.
- Webhook: `?fal_webhook=<url>` on the submit URL.
- Never resubmit to recover — keep and re-poll the `request_id`.

### Reference images

- Upload local files (`fal_api.py upload`, `"@path"` inside `fal_api.py run --input`, or the image-ad scripts' `--image-url <path>`).
- Nano Banana: references only on the `/edit` endpoints (`image_urls`, ≤14). GPT Image edit: `image_urls` ≤16, `mask_url` (white = edit).
- Minimum longest side **1024 px** is a good default; upscale (Lanczos) to 1080 px if smaller.

### Video

- Seedance 2.5: `duration` `auto` or 4–30s; `aspect_ratio` incl. `9:16`, `1:1`, `21:9`; `resolution` 480p–4k; native audio on by default; `draft: true` for a cheap 480p preview, finished later via `/draft/complete`.
- Veo 3.1: `duration` `4s`/`6s`/`8s`; `aspect_ratio` `16:9`/`9:16`; separate endpoints per input mode (image, first+last frame, references).
- Kling 3.0: `duration` 3–15s; `multi_prompt` for multi-shot; image-to-video uses `start_image_url` / `end_image_url`.
- **No subtitles** clause still applies to every video prompt.

### Output URLs

- Results live on fal's CDN; download into `outputs/{YYYY-MM-DD}-{slug}/` right away.

## Changelog

### 2026-12-10 — Moved from KIE.ai to fal.ai
- **Decision:** Every image and video generation goes through fal.ai (MCP connector or `FAL_KEY` scripts). KIE is no longer called.
- **What changed:** `skills/kie-external-api` → `skills/fal-external-api` with a new stdlib runner (`scripts/fal_api.py`). The image-ad and thumbnail scripts were rewritten for fal endpoints. Env check is now `scripts/check-fal-env.sh`. Logs go to `logs/fal-api.jsonl`. Costs are shown as USD estimates. Sora 2 is retired on fal, so Seedance 2.5 or Veo 3.1 replace it.
- **Why:** fal was already integrated. It accepts local reference files (uploaded automatically), has no 20-minute result-URL expiry, and has no aspect-ratio limits on GPT Image.
