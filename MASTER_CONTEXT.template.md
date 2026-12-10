<!-- DO NOT EDIT — this file is auto-generated.
     The repo-specific section lives in MASTER_CONTEXT.template.tail.md; edit there. -->

# Master context (project + agents)

**Purpose:** One place for humans and AI agents to capture **decisions**, **brand voice**, **API quirks**, and **what we learned** while using this repo.

## How agents should use this file

- **At the start of substantive work:** Read this file for project-specific context that is not in the skill.
- **After meaningful changes:** Append a new **dated entry** under [Changelog](#changelog) (Decision / What changed / Why).
- **If fields are empty:** Offer to populate them — ask the user once and write the values back.

## Brand (optional)

_Edit or replace with your real brand blocks. A starter template lives at `skills/<this-repo's-api>-external-api/prompting/brand-voice-starter.md` (e.g. `skills/arcads-external-api/...` in the Arcads repo, `skills/fal-external-api/...` in this repo)._

- **Tone:**
- **Audience:**
- **Words to use / avoid:**

## Reference images

Drop reference images into the `references/` folder at the repo root:
- `references/influencers/` — face/body photos to recreate as AI people
- `references/products/` — product photos for showcase workflows
- `references/aesthetics/` — mood boards, lighting references, style inspiration

The agent checks this folder when composing prompts. (If the API in this repo requires hosted URLs rather than local file uploads, also fill in your hosting strategy in the API-specific section below.)

## Universal prompting principles

These apply across all generative-image and generative-video APIs.

### UGC realism

- **Imperfection block (camera):** Every UGC image/video prompt must include camera imperfections: motion blur, overexposure, grain, lens distortion, off-center framing, soft focus. Without this, output looks too polished.
- **Skin realism block (mandatory):** Include 3–4 subtle skin cues inline with character description: "visible pores, slight unevenness in skin tone, minor undereye shadows, hint of shine from natural oils." Do NOT use: acne, pimples, breakouts, blemishes, redness. Goal is "real person, not retouched" — not "person with skin problems."
- **Reference image order:** character hero first (strongest identity signal), then product, then style refs.

### Influencer / character recreation

- Two-step flow: (1) generate a still image with the reference image as input, (2) show user for approval, (3) only then generate video using the approved still as the start frame / reference.
- Never skip the approval step — video is expensive, stills are cheap to iterate.

### Image QA

- Visually review still images after generation (hands, fingers, limbs, face, merged objects, artifacts).
- If defective, regenerate with refined prompt — up to **2 retries** (3 attempts total).
- QA retries skip a second credit confirmation but still bill credits.

### Video prompting

- **No subtitles, no captions, no text overlays** — append this clause to every prompt; many video models burn captions in by default.
- **Human motion cues are mandatory** for person-on-screen videos: 3–4 cues per prompt (breaking eye contact, head tilts, weight shifts, grip adjustments). Without these, subjects look like frozen mannequins.

## Meta ad deployment

Used by the **`meta-ad-builder`** shared skill (`shared/skills/meta-ad-builder/`) — publishes
finished creatives as Meta (Facebook/Instagram) ads. Fill in your account IDs once; the skill
reads them so you don't paste them every run. These are account identifiers, not secrets, but
the file is gitignored either way.

- **Default ad account** (`META_AD_ACCOUNT_ID`):
- **Facebook Page ID** (`META_PAGE_ID`):
- **Instagram user ID** (`META_IG_USER_ID`):
- **Meta Pixel ID** (`META_PIXEL_ID`):
- **Default destination URL / offer link:**
- **Default ad set(s) to deploy into** (name → ID):
- **Default CTA type** (e.g. `SIGN_UP`, `LEARN_MORE`):

The access token itself (`META_ACCESS_TOKEN`) lives in `.env`, never here. Every ad the skill
creates is **PAUSED** — review and un-pause in Meta Ads Manager.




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
