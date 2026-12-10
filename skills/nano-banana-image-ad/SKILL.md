---
name: nano-banana-image-ad
description: >-
  Generate one or more standalone Meta image-ad creatives with Nano Banana 2 / Nano Banana Pro / Nano Banana 3 (Google Gemini image family) through fal.ai. Locks the model family, auto-strips platform chrome, enforces edge-safe layouts. Use when the user asks for a "Nano Banana ad", "Gemini image ad", "nano-banana-2 ad creative", or anchors on a need for photoreal / lifestyle / multi-reference / handheld-object / clay-texture ad creatives (sticky-note flatlays, held-whiteboard signs, lifestyle portraits, ingredient collages, OOH photography). Does NOT trigger on ChatGPT Image cues — use chatgpt-image-ad for those.
---

# nano-banana-image-ad (fal.ai)

Generate one or more **standalone Meta ad image creatives** with the Nano Banana family on fal:

| `--model` | No references | With references / edit |
|---|---|---|
| `nano-banana-2` (default) | `fal-ai/nano-banana-2` | `fal-ai/nano-banana-2/edit` |
| `nano-banana-pro` | `fal-ai/nano-banana-pro` | `fal-ai/nano-banana-pro/edit` |
| `nano-banana-3` | `google/nano-banana-3` | `google/nano-banana-3/edit` |

Hands the image paths off to the `meta-ad-builder` skill — this skill does not upload to Meta.

## Read order

1. **This file** — fal endpoints, auth, workflow phases.
2. **[shared/skills/nano-banana-image-ad/prompting/guide.md](../../shared/skills/nano-banana-image-ad/prompting/guide.md)** — model-specific prompting. (Ignore its KIE endpoint details — see *Shared skills on fal* in [fal-external-api](../fal-external-api/SKILL.md).)
3. **[shared/skills/image-ad-prompting/prompting/prompt-library.md](../../shared/skills/image-ad-prompting/prompting/prompt-library.md)** — validated templates with per-model notes.
4. **[shared/skills/image-ad-prompting/prompting/safety-suffixes.md](../../shared/skills/image-ad-prompting/prompting/safety-suffixes.md)** — the 3 always-on guards.
5. **[scripts/generate_image.py](scripts/generate_image.py)** — the helper script (Python stdlib only).

## Hard rules — never relax

1. **Nano Banana family only** (`nano-banana-2`, `nano-banana-pro`, `nano-banana-3`). Anything else is refused.
2. **No platform/screenshot chrome.** `NO_CHROME_SUFFIX` always on.
3. **Edge-safe + glyph-safety suffixes always on** unless `--no-safe-zone` is explicit.
4. **Max 14 reference images.**
5. **No Meta upload from this skill.** Image generation only.
6. **Always present a cost estimate** (USD) before generating and wait for confirmation (`nano-banana-pro` costs about 2× `nano-banana-2`).

## Prerequisites

- `FAL_KEY` in `.env` (check with `./scripts/check-fal-env.sh`) — or use the fal MCP connector with the same endpoints and inputs.
- Reference images: local files (uploaded automatically) or URLs.

## Generation modes

| Mode | When to use | Required | Optional |
|---|---|---|---|
| `image` (default) | Brand-new ad image. | `--prompt`, `--aspect-ratio` | `--image-url` (up to 14) |
| `image_edit` | Modify a `--source-url` image. | `--prompt`, `--source-url` | `--image-url` (additional refs), `--aspect-ratio` |

## Supported aspect ratios

`1:1`, `4:5`, `5:4`, `2:3`, `3:2`, `9:16`, `16:9`, `3:4`, `4:3`, `21:9`. **Default to `4:5` for Meta feed-portrait.**

## Resolution (`--resolution`)

Default **`2K`** (keeps the short side of 4:5 and 9:16 above the 1024 px floor). `1K` is cheaper for drafts; `4K` (and `8K` on Nano Banana 3) for hero shots. Higher resolution can cost more — include it in the estimate.

## Model variants (`--model`)

- **`nano-banana-2`** (default) — fast, high quality.
- **`nano-banana-pro`** — hero stills, identity continuity, material-realism-critical shots.
- **`nano-banana-3`** — newest; transparent backgrounds, up to 8K.

Confirm with the user before the first call in a session if not already in `MASTER_CONTEXT.md`.

## Workflow

### Phase 1: Preflight

1. `FAL_KEY` set (`./scripts/check-fal-env.sh`), or the fal connector is connected.
2. Reference files exist / URLs reachable (the script HEAD-probes URLs unless `--skip-url-check`).

### Phase 2: Gather inputs

Seed prompt, mode, source image (if edit), references (up to 14), variant count, aspect ratio, model variant.

### Phase 3: Prompt rewrite

Read the [prompt library](../../shared/skills/image-ad-prompting/prompting/prompt-library.md). Match a template (check `Model notes` — proceed if `nano-banana` is preferred or clean). Fill placeholders. Show the user and ask for approval.

For fresh prompts, follow [shared/skills/nano-banana-image-ad/prompting/guide.md § Phase 3b](../../shared/skills/nano-banana-image-ad/prompting/guide.md).

### Phase 4: Cost confirmation (MANDATORY)

Estimate with the connector's `estimate_cost`, or from `MASTER_CONTEXT.md` → *Model costs* and earlier entries in `logs/fal-api.jsonl` (list price ~$0.08/image for Nano Banana 2, ~$0.15 for Pro). Present it as an **estimate**; exact charges at [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing). Wait for explicit confirmation.

### Phase 5: Generate

```bash
python3 skills/nano-banana-image-ad/scripts/generate_image.py \
  --prompt "<rewritten>" \
  --aspect-ratio 4:5 \
  --n <N> \
  --image-url references/products/product.jpg \
  [--image-url references/influencers/hero.jpg] \
  --out outputs/<YYYY-MM-DD>-<slug>

# Higher-stakes hero shot:
python3 skills/nano-banana-image-ad/scripts/generate_image.py \
  --model nano-banana-pro --resolution 4K \
  --prompt "<rewritten>" --aspect-ratio 4:5 --n <N> \
  --image-url references/products/product.jpg \
  --out outputs/<YYYY-MM-DD>-<slug>

# Edit run:
python3 skills/nano-banana-image-ad/scripts/generate_image.py \
  --mode image_edit \
  --prompt "<edit-instruction>" \
  --source-url outputs/<...>/existing.png \
  [--image-url references/aesthetics/guidance.png] \
  --n <N> \
  --out outputs/<YYYY-MM-DD>-<slug>
```

Each stdout line is one JSON variant (`variant`, `path`, `request_id`, `url`, `width`, `height`, `endpoint`, `model`, …). Every request is logged to `logs/fal-api.jsonl` automatically.

### Phase 6: Visual QA (MANDATORY)

For each variant, **read the image** and check for garbled small text, extra fingers / wrong limb count, wordmark drift, character identity drift across variants. If defective, regenerate with a revised prompt per [the guide's Retry mode](../../shared/skills/nano-banana-image-ad/prompting/guide.md). Cap at 2 retries per variant.

### Phase 7: Confirm and hand off

Show all paths. Ask "Use all / use these / regenerate / cancel." Selected variants go to `meta-ad-builder`.

## Out of scope

- **Meta upload** — `meta-ad-builder`.
- **ChatGPT Image** — `chatgpt-image-ad`.
- **Video / carousel / DCO** — image only.
- **Editing the shared library** — `image-ad-clone`.

## Common errors

- **401** — fix `FAL_KEY` in `.env`. **403** — permission, or the account is out of credit ([billing](https://fal.ai/dashboard/billing)).
- **404** — endpoint renamed; check the catalog and update the `MODELS` table in the script.
- **422** — invalid input (resolution/aspect value) or moderation; fix or soften the prompt.
- **429 / 5xx** — retried automatically with backoff.

## Files this skill owns

- `skills/nano-banana-image-ad/SKILL.md` — this file
- `skills/nano-banana-image-ad/scripts/generate_image.py` — fal Nano Banana caller (shared helpers in `skills/fal-external-api/scripts/`)

## See also

- **[fal-external-api](../fal-external-api/SKILL.md)** — fal conventions (sessions, costs, QA, logs)
- **[chatgpt-image-ad](../chatgpt-image-ad/SKILL.md)** — sibling skill for typography-heavy / UI-mimicry templates
- **[image-ad-clone](../image-ad-clone/SKILL.md)** — reverse-engineer an existing ad into a library entry
