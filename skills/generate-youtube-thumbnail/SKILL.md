---
name: generate-youtube-thumbnail
description: >-
  Generate high-CTR YouTube thumbnails using Nano Banana 2 via fal.ai. Handles reference images (local files or URLs), character likeness alignment, proven CTR-tested prompt formulas, and parallel batch generation. Use when the user asks to create a YouTube thumbnail, video thumbnail, A/B test thumbnail variations, or refers to thumbnail design with their face, brand assets, or product photos.
---

# Generate YouTube Thumbnail

A reusable workflow for creating YouTube thumbnails with Nano Banana 2 on fal.ai with proper character likeness and proven CTR formulas.

## When to use this skill

Trigger on phrases like:
- "make me a YouTube thumbnail"
- "create a thumbnail for this video"
- "I need thumbnail variations / A/B tests"
- "remake this thumbnail with my face"
- "generate 10 thumbnail concepts"
- "thumbnail with [me / my product / my brand]"

## Read order

1. **This file** — workflow, decision tree, batch generation
2. **[shared/skills/generate-youtube-thumbnail/prompting/guide.md](../../shared/skills/generate-youtube-thumbnail/prompting/guide.md)** — likeness alignment, expressions cheat sheet, prompt structure (shared across all generative-AI APIs in this portfolio)
3. **[shared/skills/generate-youtube-thumbnail/prompting/formulas.md](../../shared/skills/generate-youtube-thumbnail/prompting/formulas.md)** — 5 proven thumbnail formulas with templates (shared)
4. **[scripts/generate-batch.sh](scripts/generate-batch.sh)** — fal batch script (local or URL references; calls the nano-banana-image-ad generator)

## Prerequisites

- `.env` with `FAL_KEY` (or the fal MCP connector, using `fal-ai/nano-banana-2/edit` with `image_urls`)
- Reference images as **local files or URLs**. The batch script uploads local files to
  fal's CDN once, then reuses the URLs for every prompt.
- Suggested reference categories (the script reads paths/URLs from an array you fill in):
  - `face/` — 5+ photos of the subject (headshot + 3/4 angles + close-ups + expressions)
  - `logos/` — brand logos
  - `products/` — clean product shots
  - `examples/` — real ad screenshots, comparison material
  - `style/` — example thumbnails the user wants to match aesthetically

If references are missing, or the user pastes images in chat (a pasted image is not a file
the script can read), **ask them to save the files into `references/` (or give URLs)**.

## Workflow

### 1. Gather requirements (in order)

Ask the user for any missing context, but only what you actually need:

1. **Concept** — what's the video about? Single concept, A/B variations, or specific recreation of an existing thumbnail style?
2. **Subject** — who is in the thumbnail (the user themselves, an AI character, no person)?
3. **Brand assets** — which logos / products / brand colors should appear?
4. **Text** — what should the title text say? Will text be baked in, or added in post (Canva/Photoshop)?
5. **Comparison material** — for "real vs AI" thumbnails, what real ad and what AI-generated ad?

### 2. Verify references exist

Every local path must exist and every URL must return `2xx`/`3xx` (the batch script checks
both and stops on the first failure). If one fails, ask the user for a replacement. **Do not proceed with text-only descriptions for brand-specific items** (logos, branded products, branded apparel) — you'll get generic AI approximations that don't match the brand. Generic descriptions are OK for backgrounds, expressions, and clothing.

### 3. Estimate cost and confirm

Always present cost as an **estimate** before firing:

> "Estimated cost: N variations × ~$0.08 (Nano Banana 2, 2K) = ~$X. Exact charges at [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) after the run."

Use the per-image rate from `MASTER_CONTEXT.md` → *Model costs* or the fal connector's `estimate_cost` when available.

### 4. Pick a formula

See **[shared/skills/generate-youtube-thumbnail/prompting/formulas.md](../../shared/skills/generate-youtube-thumbnail/prompting/formulas.md)** for the 5 proven formulas. Match the user's intent:

| User says... | Use formula |
|---|---|
| "Just me with my brand" / "branding thumbnail" | **Peace-sign / branding** |
| "Real vs AI" / "compare" / "before/after" | **Real vs AI comparison** |
| "Show the process" / "with the terminal" | **Terminal flow** |
| "Surprised face" / "shocked reaction" | **Reaction shock** |
| "Replace" / "alternative" / "swap out" | **Before/after split** |

### 5. Compose prompts

Follow the template in **[shared/skills/generate-youtube-thumbnail/prompting/guide.md](../../shared/skills/generate-youtube-thumbnail/prompting/guide.md)**:

```
YouTube thumbnail, 16:9 landscape.
[SUBJECT — likeness block + clothing + framing + "no hands" if applicable]
Expression: [specific expression from expressions cheat sheet]
[LEFT visual element + reference]
[RIGHT visual element + reference]
Across the top in massive bold yellow block letters with thick black outline reads [TITLE].
Background: [color + glow]
Style: [aesthetic notes]
Avoid: distorted face, extra fingers, hands visible, blurry logos, generic face
```

**Always include the CRITICAL CHARACTER LIKENESS block** when the subject is a real person. See `shared/skills/generate-youtube-thumbnail/prompting/guide.md`.

### 6. Generate (use the batch script)

Copy `scripts/generate-batch.sh` to a new versioned script (`scripts/generate-thumbnails-vN.sh`) and modify:

1. Update the `COMMON_REFS` array with your reference images (local paths or URLs, max 14)
2. Replace the `PROMPTS` array entries with your composed prompts
3. Run with `bash scripts/generate-thumbnails-vN.sh > output/run.log 2>&1 &`
4. Monitor with `tail -F output/run.log | grep -E "DONE|FAILED|request_id"`

The script handles:
- Uploading local references to fal's CDN once
- Parallel submits to `fal-ai/nano-banana-2/edit` (via `skills/nano-banana-image-ad/scripts/generate_image.py`; `MODEL=nano-banana-pro` / `RESOLUTION=4K` env overrides)
- Retry on failure (once, after 15s) plus HTTP backoff inside the client
- Polling fal's queue until `COMPLETED` and downloading the image
- Logging every request to `logs/fal-api.jsonl`
- Session folder organization under `output/thumbnails-<timestamp>/<n>/`

### 7. Review and present

After all generations complete, read each thumbnail with the Read tool and present:

- Brief verdict per thumbnail (likeness, readability, emotional impact)
- Top 3 picks ranked by CTR potential
- Specific reasons for the picks (which expression, which color contrast, which formula)
- Offer next-step refinements (different expression, background color, copy variation)

### 8. Mandatory disclosures

- **Always label cost totals as estimates** and direct the user to [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) for exact charges
- **Cost data:** record real per-image costs in `MASTER_CONTEXT.md` → *Model costs* after the first run
- **Generation time:** typically 10-30 seconds per image on Nano Banana 2
- **Parallel budget:** fal queues requests; 10 parallel is comfortable. Raise `STAGGER` if you hit 429s

## Quirks and pitfalls

### Uploaded references are reachable by link

Local files are uploaded to fal's CDN (`*.fal.media`). Anyone with the link can open them,
so mention this before uploading private photos.

### Image preprocessing

Small or low-quality reference images produce weak likenesses. Upsample with Lanczos to
~1080px longest side and flatten to RGB JPEG before the run.

### `image_urls` is an array of plain URL strings

Not objects. Up to 14 per request. Any request with references must go to the `/edit`
endpoint — the plain `fal-ai/nano-banana-2` endpoint takes no images.

### Chat-pasted images are not files

If the user pastes an image directly in chat, ask them to save it into `references/` so
the script can read it.

### Likeness drift without enough references

With 1-2 face references the AI generalizes to "generic bearded man with glasses." With
5+ face references from different angles it locks in the specific person. **Always use
5+ face references for character work.**

### macOS bash 3.2

Default macOS bash doesn't support `declare -A` (associative arrays). The batch script
uses indexed arrays and jq / python3 for JSON work.

### Model variants on fal

- `nano-banana-2` (default) — `fal-ai/nano-banana-2[/edit]`
- `nano-banana-pro` (higher fidelity) — `fal-ai/nano-banana-pro[/edit]`
- `nano-banana-3` (newest, up to 8K) — `google/nano-banana-3[/edit]`

The batch script defaults to `nano-banana-2`; set `MODEL=nano-banana-pro` for
higher-stakes hero shots.

### Brand-specific items need real reference URLs

Text descriptions of brand-specific items (logos, branded apparel, custom merchandise)
will produce generic approximations. For pixel-accurate brand reproduction, pass the
actual brand asset file as a reference.

## Cost reference

List price snapshot (2026-12-10): Nano Banana 2 ~$0.08/image, Nano Banana Pro ~$0.15/image.
Record real costs in `MASTER_CONTEXT.md` after the first run.

| Operation | Estimate (Nano Banana 2) |
|---|---|
| 1 thumbnail | ~$0.08 |
| 6-variation batch (first exploration) | ~$0.48 |
| 10-variation batch (refinements) | ~$0.80 |
| 20-variation batch (broad exploration) | ~$1.60 |

Always present as estimates; exact charges at [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing).

## See also

- **[shared/skills/generate-youtube-thumbnail/prompting/guide.md](../../shared/skills/generate-youtube-thumbnail/prompting/guide.md)** — likeness alignment, expressions, prompt structure (shared across APIs)
- **[shared/skills/generate-youtube-thumbnail/prompting/formulas.md](../../shared/skills/generate-youtube-thumbnail/prompting/formulas.md)** — 5 proven CTR formulas with prompt templates (shared)
- **[scripts/generate-batch.sh](scripts/generate-batch.sh)** — fal bash batch generator
- **[fal-external-api skill](../fal-external-api/SKILL.md)** — underlying fal reference (model map, queue, uploads, costs)
