---
name: fal-external-api
description: >-
  Creates and retrieves AI video and image assets via the fal.ai API (Seedance 2.5, Veo 3.1, Kling 3.0, Nano Banana 2 / Pro / 3, ChatGPT Image (GPT Image 2.6), and the rest of the fal model catalog). Loads prompts from the bundled prompting guide and model library, authenticates with FAL_KEY (or the fal MCP connector when it is connected), uploads local reference files, and polls queue requests until ready. Use when the user mentions fal, fal.ai, Seedance, Veo, Kling, Nano Banana, Sora, or generating marketing video / image creative.
---

# fal.ai external API

This repo generates everything through **fal.ai**. There are two ways to call it; both are fine and produce the same result:

1. **fal MCP connector** (when the session has `mcp__Fal_MCP__*` tools): `recommend_model` → `run_model` / `submit_jobs` → `wait_for_jobs`; `upload_file` for local references; `estimate_cost` / `get_pricing` for costs. No API key needed — it uses the user's connected fal account.
2. **Repo scripts** (always available, need `FAL_KEY` in `.env`):
   - [`scripts/fal_api.py`](scripts/fal_api.py) — generic: `run <endpoint_id> --input '{json}' --out <dir>`, `upload <files>`, `check`. Any `"@local/path"` string inside the JSON input is uploaded to fal's CDN automatically.
   - `skills/chatgpt-image-ad/scripts/generate_image.py` and `skills/nano-banana-image-ad/scripts/generate_image.py` for Meta image ads.
   - `skills/generate-youtube-thumbnail/scripts/generate-batch.sh` for thumbnail batches.

Prefer the connector when it's present (no key handling); use the scripts for batches, repeatable runs, or when the connector is absent.

## Configuration

- **Queue base:** `https://queue.fal.run/{endpoint_id}`. Storage uploads: `https://rest.fal.ai/storage/upload/initiate`.
- **Auth:** `Authorization: Key $FAL_KEY`. Set `FAL_KEY` in `.env`. Check with `./scripts/check-fal-env.sh` (no charge).
- **Never** print API keys, commit `.env`, or paste keys into `MASTER_CONTEXT.md`.

### If the key is missing or the API returns 401/403

1. If the fal MCP connector is connected, just use it — no key needed.
2. **Editor-first (default):** Ensure `.env` exists (copy from `.env.example`). Ask the user to paste `FAL_KEY` **only inside** `.env`. Keys are created at **[fal.ai/dashboard/keys](https://fal.ai/dashboard/keys)** (the *API* preset is enough).
3. **Chat-assisted:** If they paste the key in chat, write `.env` for them, confirm "saved to `.env`" **without repeating the key**, and remind them to rotate it if the chat could be shared.
4. A 403 can also mean the account is out of credit or locked — send them to **[fal.ai/dashboard/billing](https://fal.ai/dashboard/billing)**.

Before the first call, confirm `.gitignore` excludes `.env`.

## Read order

1. Repo root **`MASTER_CONTEXT.md`** when present (brand voice, decisions, quirks, confirmed endpoints).
2. This skill's **[reference.md](reference.md)** for endpoint ids, input fields, queue/polling shapes.
3. **[prompting/guide.md](prompting/guide.md)** then the right **`prompting/prompt-library/`** file for the model (see table below).

## Model map (fal endpoint ids)

fal's catalog moves fast. These ids were verified 2026-12-10; if one 404s, search the catalog (`search_models` on the connector, or [fal.ai/models](https://fal.ai/models)) and record the replacement in `MASTER_CONTEXT.md` → *Confirmed endpoints*.

| Family | Use | Endpoint ids |
|---|---|---|
| **Seedance 2.5** (flagship video, native audio, 4–30s) | text → video · image → video (start/end frame) · reference → video (up to 30 images, 10 videos, 10 audio; cite as `@Image1` etc.) | `bytedance/seedance-2.5/us/text-to-video` · `.../us/image-to-video` · `.../us/reference-to-video`. Cheaper/faster drafts: `bytedance/seedance-2.5/flash/...` (480p/720p) |
| **Veo 3.1** (4/6/8s, 16:9 or 9:16, audio) | text → video · image → video · first+last frame · reference images | `fal-ai/veo3.1` · `fal-ai/veo3.1/image-to-video` · `fal-ai/veo3.1/first-last-frame-to-video` · `fal-ai/veo3.1/reference-to-video`. Cheaper: `fal-ai/veo3.1/fast[/...]`, `fal-ai/veo3.1/lite[/...]` |
| **Kling 3.0** (3–15s, audio, multi-shot) | b-roll, cinematic scenes | `fal-ai/kling-video/v3/pro/text-to-video` · `.../v3/pro/image-to-video` (and `standard` tier) |
| **Nano Banana 2** (default image) | photoreal, lifestyle, multi-reference (up to 14) | `fal-ai/nano-banana-2` · `fal-ai/nano-banana-2/edit` (any call with reference images) |
| **Nano Banana Pro** | premium brand / product work | `fal-ai/nano-banana-pro` · `fal-ai/nano-banana-pro/edit` |
| **Nano Banana 3** | newest Gemini image model; transparent backgrounds, up to 8K | `google/nano-banana-3` · `google/nano-banana-3/edit` |
| **ChatGPT Image (GPT Image 2.6)** | typography, dense text, UI mimicry (up to 16 refs, masks) | `openai/gpt-image-2.6/flare/text-to-image` · `.../flare/edit`; premium tier `.../sunburst/...` |
| **Sora 2** | **retired on fal.** Route Sora requests to Seedance 2.5 (closest feel, longest clips) or Veo 3.1 and say so. The `sora-2.md` prompt guide still applies to prompt structure. | — |

The prompt libraries named "seedance-2…" and "gpt-image-2" were written for Seedance 2.0 and GPT Image 2; their formulas carry over to Seedance 2.5 and GPT Image 2.6.

## Decision tree: which flow?

| User goal | fal flow | Prompt library |
|-----------|----------|----------------|
| **Seedance** video (UGC, premium reveal, product hero, lookbook, feature walkthrough) | Seedance 2.5 text-to-video, or image-to-video from an approved still | [seedance-2.md](prompting/prompt-library/seedance-2.md) + the matching `seedance-2-*.md` formula |
| **Veo 3.1** video | `fal-ai/veo3.1` (text) · `/image-to-video` (one start frame) · `/first-last-frame-to-video` (two frames) · `/reference-to-video` (subject refs) | [veo-3-1.md](prompting/prompt-library/veo-3-1.md) |
| **Sora 2** asked for by name | Tell the user Sora 2 is retired on fal; offer Seedance 2.5 (default) or Veo 3.1 | [sora-2.md](prompting/prompt-library/sora-2.md) for prompt structure |
| **Nano Banana still image** (standalone OR start frame for video) | `fal-ai/nano-banana-2` (or `/edit` with refs) | [nano-banana.md](prompting/prompt-library/nano-banana.md) |
| **Kling 3.0** video (b-roll / scene / cinematic) | `fal-ai/kling-video/v3/pro/...` | [kling-3.md](prompting/prompt-library/kling-3.md) |
| **Recreate an influencer** from a reference photo | **Two-step:** (1) Nano Banana 2 `/edit` with the reference → still; get user approval; (2) approved still → Veo 3.1 or Seedance 2.5 image-to-video. **Never skip the approval step.** | [influencer-recreation.md](prompting/prompt-library/influencer-recreation.md) |
| **Product showcase** — AI person holds/uses a product and talks | **Two-step:** (1) Nano Banana 2 `/edit` with product reference → starting frame; (2) user approves; (3) image-to-video. | [product-showcase.md](prompting/prompt-library/product-showcase.md) |
| **UGC / selfie-style** reels | Seedance 2.5 or Veo 3.1 | [ugc-selfie-style.md](prompting/prompt-library/ugc-selfie-style.md) |
| **Create a new AI influencer** (character sheet — Nano Banana, default) | **Two-pass:** (1) hero front portrait; approval; (2) 9 more angles with the hero URL in `image_urls` (up to 14 refs). Save all 10 to `references/influencers/`. | [character-sheet.md](prompting/prompt-library/character-sheet.md) |
| **Create a new AI influencer** (character sheet — **ChatGPT Image**) | Same two-pass flow on `openai/gpt-image-2.6/flare/edit` (up to 16 refs, any aspect ratio). Pick for stylized / editorial looks. | [character-sheet-gpt-image-2.md](prompting/prompt-library/character-sheet-gpt-image-2.md) |
| **UGC product selfie** still | Nano Banana `/edit` with character hero + product + style refs. Include the imperfection block. | [ugc-product-selfie.md](prompting/prompt-library/ugc-product-selfie.md) |
| **Pixar-style 3D animated ad** | (1) Lock cast sheet; (2) ChatGPT Image storyboard still per beat (prior frame as reference); (3) Seedance 2.5 image-to-video per beat; (4) ffmpeg-stitch + captions. | [../../shared/skills/pixar-style-ad/prompting/guide.md](../../shared/skills/pixar-style-ad/prompting/guide.md) — see *Shared skills on fal* below |
| **Claymation / Aardman-style ad** | (1) Cast sheet; (2) ChatGPT Image for 8 storyboard stills (fallback `nano-banana-pro` for clay close-ups); (3) Seedance 2.5 per beat; (4) ffmpeg-stitch (optional `fps=12,fps=24` judder) + captions. | [../../shared/skills/claymation-ad/prompting/guide.md](../../shared/skills/claymation-ad/prompting/guide.md) |
| **Add captions to a finished video** | Out of band (no fal call): hyperframes transcribe → captions HTML over `#ff00ff` → chroma-key overlay. | [../../shared/skills/caption-video/prompting/guide.md](../../shared/skills/caption-video/prompting/guide.md) |

Prefer the **shortest** path: if the user only needs text-to-video, skip any image pre-step.

### Shared skills on fal

Files under `shared/` are synced from upstream and still describe KIE endpoints (`/api/v1/jobs/createTask`, `/gpt4o-image/generate`, `KIE_API_KEY`, `tempfile.kie.ai`). **Keep their creative guidance; swap the API mechanics** using this table:

| Shared docs say (KIE) | Do this on fal |
|---|---|
| `POST /api/v1/jobs/createTask` with `model: "nano-banana-2"` and `input.image_input` | `fal-ai/nano-banana-2` (no refs) or `fal-ai/nano-banana-2/edit` with `image_urls` |
| `POST /api/v1/gpt4o-image/generate` with `size`, `filesUrl`, `maskUrl` | `openai/gpt-image-2.6/flare/text-to-image` or `/edit` with `image_size`, `image_urls`, `mask_url` |
| Seedance 2.0 via `createTask` (`bytedance/seedance-2`) | `bytedance/seedance-2.5/us/image-to-video` (`image_url`, optional `end_image_url`) or `/reference-to-video` |
| `recordInfo` / `record-info` polling, `taskId`, `resultJson` | fal queue: `request_id` → `status_url` → `response_url` (scripts and connector do this) |
| "Host references at a public URL first" | Not needed: upload local files (`fal_api.py upload`, `"@path"` in `--input`, or connector `upload_file`) |
| `KIE_API_KEY`, credits, kie.ai/logs | `FAL_KEY`, USD, [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) |
| Shared bash scripts that `curl api.kie.ai` (e.g. pixar-style-ad `generate-*.sh`, `poll-and-download.sh`, `upload-*.sh`) | Don't run them. Run each beat with `fal_api.py run ...` or the connector instead. |

## Reference images: local files are fine

fal accepts URLs for every image/video/audio input. Local files are uploaded to fal's CDN first:

- **Scripts:** pass the local path straight to `--image-url` / `--source-url` / `--mask-url` (image-ad scripts), use `"@path"` inside `fal_api.py run --input`, or `fal_api.py upload <file>` to get a URL to reuse.
- **Connector:** `upload_file` (base64 for <1 MB; `prepare_upload` + HTTP PUT for larger local files; or a public `url`).
- **Already hosted** (CDN/bucket) URLs can be passed as-is.

Uploaded files live on fal's CDN (`*.fal.media`) and are reachable by link — don't upload anything the user wants kept private without telling them.

## Creative layer

- **MANDATORY:** Before composing any prompt, **read the relevant `prompting/prompt-library/*.md` file** for the chosen model/workflow.
- Build **one** clear prompt paragraph; avoid keyword soup.
- Merge slot values from the user and from **`MASTER_CONTEXT.md`** when it conflicts with defaults.

## Session setup: dated output folder

1. Get today's date as `YYYY-MM-DD`.
2. Create `outputs/{YYYY-MM-DD}-{brief-slug}/` for downloads.
3. Every generation is logged to `logs/fal-api.jsonl` (see [logs/README.md](../../logs/README.md)). The scripts log automatically; for connector runs, append the entry yourself.
4. fal result URLs are on its CDN; still download everything into the session folder.

## Cost estimation (MANDATORY — show before generating)

Before firing **any** generation, present the estimated total in **USD** and **wait for the user to confirm**.

- **Connector:** `estimate_cost` for the exact input (best), or `get_pricing` for list prices.
- **Otherwise:** `MASTER_CONTEXT.md` → *Model costs* table, refined by prior runs of the same endpoint in `logs/fal-api.jsonl`.
- Prices depend on resolution, duration and audio settings. Always call totals **estimates** and point to **[fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing)** for exact charges.

```
Cost estimate:
  Seedance 2.5 (us, 720p, 10s)  × 2 = 2 × ~$X
  Nano Banana 2 (2K)            × 4 = 4 × ~$0.08
  ─────────────────────────────
  Total: ~$Y (estimate — exact charges at fal.ai/dashboard/usage-billing)

Proceed? (yes/no)
```

**Exception — QA-fix retries (still images only):** after the user confirms a batch, automatic regenerations to fix visible defects (see [Generated image QA](#generated-image-qa-mandatory)) don't need a new confirmation. Note each extra request when summarizing.

## Generation count: multiple variations per prompt

Ask how many variations (default 1). Send **N separate requests** with the same payload (the image-ad scripts do this with `--n`; the connector takes several `requests` in one `submit_jobs`). Present results as a numbered list.

## Queue pattern (async)

`POST https://queue.fal.run/{endpoint_id}` returns `request_id`, `status_url`, `response_url`. Poll `status_url` (`IN_QUEUE` → `IN_PROGRESS` → `COMPLETED`), then `GET response_url` for the output. A failed request is also `COMPLETED` — the status has `error` / `error_type`, and the result GET returns the error. Images arrive as `images[].url`; videos as `video.url`. Typical times: Nano Banana ~10–20s, GPT Image ~20–60s, Veo 3.1 ~1–3 min, Seedance / Kling ~2–6 min. Webhooks: pass `--webhook-url` (scripts) — fal POSTs the result there too.

**Keep request ids.** If a wait times out, check the same request later; never resubmit to "recover" it (that bills twice).

## Nano Banana image: model choice

- **Nano Banana 2** (default) — fast, high quality, up to 14 refs.
- **Nano Banana Pro** — premium; established brand / product look.
- **Nano Banana 3** — newest; transparent backgrounds, 8K, editable layers.

Before the first Nano Banana call in a workflow, ask: *"Nano Banana 2 (default), Pro, or 3?"* No preference → Nano Banana 2.

## Script and dialogue

For any video with a person speaking, **ask for the exact script**.

- **Seedance 2.5 / Veo 3.1 / Kling 3.0** all generate native audio — embed dialogue in the prompt as `She says: "..."`.
- **Images:** no speech.

## Script length → video duration (auto-select)

~**2.5 words per second**. Round **up** to an allowed duration.

| Model | Allowed durations | Max words (approx.) |
|---|---|---|
| Seedance 2.5 | 4–30 s (any whole second) or `auto` | ~75 |
| Kling 3.0 | 3–15 s | ~37 |
| Veo 3.1 | `4s` / `6s` / `8s` | ~20 |

If the script is longer than the model allows: tell the user the word/duration math, then offer to **split** at sentence boundaries (one request per segment) or **switch** to Seedance 2.5 (longest). Offer to stitch segments with `ffmpeg -f concat -safe 0 -i list.txt -c copy output.mp4`.

## Veo 3.1: picking the endpoint

| Input | Endpoint | Fields |
|---|---|---|
| Prompt only | `fal-ai/veo3.1` | `prompt`, `aspect_ratio` (`16:9`/`9:16`), `duration` (`4s`/`6s`/`8s`), `resolution` (`720p`/`1080p`/`4k`), `generate_audio`, `negative_prompt` |
| One start frame | `fal-ai/veo3.1/image-to-video` | + `image_url` |
| Start + end frame | `fal-ai/veo3.1/first-last-frame-to-video` | + `first_frame_url`, `last_frame_url` |
| Reference photos of a person/product | `fal-ai/veo3.1/reference-to-video` | + `image_urls` |

Use `/fast` variants for cheaper drafts. Check exact field names with `get_model_schema` (connector) or [reference.md](reference.md).

## Image handling: auto-upscale small inputs

Before using a reference image: if the longest side is below **1024 px**, upscale (Lanczos) so it reaches **1080 px**, convert to RGB JPEG (q 90–95), then upload the resized file.

## Generated image QA (mandatory)

After each still image completes, **look at it**. Check for extra/missing fingers, wrong limb count, distorted or duplicated faces, melted objects, artifacts, garbled text.

If something is wrong, **regenerate with a revised prompt** that names the fix (e.g. "exactly two hands, five fingers each"). Don't resend the identical payload. **Cap: 2 regenerations per requested image** (3 attempts total); then stop, show the best attempt, and ask. Every attempt is billed — include them in the session total.

Checklist: [prompting/prompt-library/nano-banana.md](prompting/prompt-library/nano-banana.md).

## Execution checklist (agent)

1. **Session folder:** create/reuse `outputs/{YYYY-MM-DD}-{slug}/`.
2. **Model + endpoint:** pick from the model map / decision tree; confirm field names in [reference.md](reference.md) or with `get_model_schema`.
3. **Script/dialogue** for speaking videos; auto-select duration; offer splits.
4. **Image model choice** (Nano Banana 2 / Pro / 3, or ChatGPT Image) for still images.
5. **Variation count** (default 1).
6. **Cost estimate → user confirmation.** Do not proceed without it.
7. **References:** check `references/influencers/`, `references/products/`, `references/aesthetics/`; upscale small images; upload local files.
8. **Submit** N requests; keep every `request_id`.
9. **Wait** for completion (scripts / `wait_for_jobs`); log each request to `logs/fal-api.jsonl`.
10. **Image QA** with up to 2 regenerations.
11. **Download** results to the session folder.
12. **Present** local paths (and URLs), numbered if several. Explain failures with fal's `error_type` and message.
13. **Stitch** split segments if needed.

## Errors (user-facing)

- **401:** bad or missing `FAL_KEY` — rerun setup. **403:** key lacks permission, or the account is out of credit / locked (billing page).
- **404:** wrong endpoint id — re-check the model map; it may have been renamed.
- **422:** input validation (enum value, missing field, unsupported ratio/duration) or content policy — fix the field or soften the prompt.
- **429:** rate limited — back off with jitter (scripts retry automatically).
- **5xx:** retry later; if repeated, stop and report.

## Supporting files

- [reference.md](reference.md) — endpoints, inputs/outputs, queue + upload protocol, examples.
- [scripts/fal_api.py](scripts/fal_api.py) — generic runner / uploader / key check.
- [prompting/guide.md](prompting/guide.md) — marketing brief → API.
- [prompting/prompt-library/](prompting/prompt-library/) — per-model prompting (Seedance, Veo, Kling, Nano Banana, character sheets, UGC, product showcase, influencer recreation).
- [prompting/brand-voice-starter.md](prompting/brand-voice-starter.md) — template to copy into `MASTER_CONTEXT.md`.
