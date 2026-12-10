---
name: chatgpt-image-ad
description: >-
  Generate one or more standalone Meta image-ad creatives with ChatGPT Image (OpenAI GPT Image 2.6, the successor to gpt-image-2) through fal.ai. Auto-strips platform chrome, enforces edge-safe layouts and glyph-safety inside body text. Use when the user asks for a "gpt-image ad", "ChatGPT Image ad", "Image 2 ad creative", or anchors on a need for typography-heavy / dense-text / UI-mimicry ad creatives (chat threads, comparison tables, fake search results, iOS dialogs, Slack snapshots, ChatGPT-conversation ads, Apple Notes lists). Does NOT trigger on Nano Banana cues — use nano-banana-image-ad for those.
---

# chatgpt-image-ad (fal.ai)

Generate one or more **standalone Meta ad image creatives** with OpenAI's GPT Image model on fal:

- no references → `openai/gpt-image-2.6/flare/text-to-image`
- references, a source image or a mask → `openai/gpt-image-2.6/flare/edit`
- `--tier sunburst` swaps in the premium `sunburst` endpoints (finer detail, slower, pricier).

The shared prompting docs call this model **gpt-image-2**; everything they say about gpt-image-2 applies to GPT Image 2.6. Hands the image paths off to the `meta-ad-builder` skill.

## Read order

1. **This file** — fal endpoints, auth, workflow phases.
2. **[shared/skills/chatgpt-image-ad/prompting/guide.md](../../shared/skills/chatgpt-image-ad/prompting/guide.md)** — model-specific prompting. (Ignore its KIE endpoint details — see *Shared skills on fal* in [fal-external-api](../fal-external-api/SKILL.md).)
3. **[shared/skills/image-ad-prompting/prompting/prompt-library.md](../../shared/skills/image-ad-prompting/prompting/prompt-library.md)** — validated templates with per-model notes.
4. **[shared/skills/image-ad-prompting/prompting/safety-suffixes.md](../../shared/skills/image-ad-prompting/prompting/safety-suffixes.md)** — the 3 always-on guards.
5. **[scripts/generate_image.py](scripts/generate_image.py)** — the helper script.

## Hard rules — never relax

1. **GPT Image only.** The script only targets `openai/gpt-image-*` endpoints. For Nano Banana, use `nano-banana-image-ad`.
2. **No platform/screenshot chrome.** `NO_CHROME_SUFFIX` always on (override only with `--allow-chrome`).
3. **Edge-safe + glyph-safety suffixes always on** unless `--no-safe-zone` is explicit.
4. **Max 16 reference images** (source image included).
5. **No Meta upload from this skill.** Image generation only.
6. **Always present a cost estimate** (USD) before generating and wait for confirmation.

## Prerequisites

- `FAL_KEY` in `.env` (check with `./scripts/check-fal-env.sh`) — or use the fal MCP connector directly with the same endpoints and inputs.
- Reference images: local files or URLs. Local files are uploaded to fal's CDN automatically.

## Generation modes

| Mode | When to use | Required | Optional |
|---|---|---|---|
| `image` (default) | Brand-new ad image. | `--prompt`, `--aspect-ratio` | `--image-url` (refs → edit endpoint) |
| `image_edit` | Modify a `--source-url` image; inpaint with `--mask-url` (white = edit, black = keep). | `--prompt`, `--source-url` | `--mask-url`, `--image-url`, `--aspect-ratio` (default: keep source size) |

## Aspect ratios and size

`--aspect-ratio` accepts `1:1`, `4:5`, `5:4`, `2:3`, `3:2`, `9:16`, `16:9`, `3:4`, `4:3`, `21:9` — the full Meta set. The script converts it to an exact `image_size` (long edge `--long-edge`, default 2048 px; multiples of 16; within fal's pixel limits). E.g. `4:5` → 1632×2048, `9:16` → 1152×2048, `1:1` → 2048×2048.

## Variants (`--n`)

`--n 1..5` fires N parallel single-image requests (one `request_id` each) and downloads each to its own file.

## Workflow

### Phase 1: Preflight

1. `FAL_KEY` set (`./scripts/check-fal-env.sh`), or the fal connector is connected.
2. Reference files exist / URLs are reachable (the script HEAD-probes URLs unless `--skip-url-check`).

### Phase 2: Gather inputs

Seed prompt, mode, source image (if edit), references, variant count, aspect ratio.

### Phase 3: Prompt rewrite

Read the [prompt library](../../shared/skills/image-ad-prompting/prompting/prompt-library.md). Match a template (check its `Model notes` — proceed if `gpt-image-2` is clean or preferred). Fill placeholders. Show the user and ask for approval.

For fresh prompts, follow [shared/skills/chatgpt-image-ad/prompting/guide.md § Phase 3b](../../shared/skills/chatgpt-image-ad/prompting/guide.md).

### Phase 4: Cost confirmation (MANDATORY)

Estimate with the connector's `estimate_cost` for the exact input, or from `MASTER_CONTEXT.md` → *Model costs* and earlier `openai/gpt-image-2.6/*` entries in `logs/fal-api.jsonl`. Present it as an **estimate** (exact charges: [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing)). Wait for explicit confirmation.

### Phase 5: Generate

```bash
python3 skills/chatgpt-image-ad/scripts/generate_image.py \
  --prompt "<rewritten>" \
  --aspect-ratio 4:5 \
  --n <N> \
  --image-url references/products/product.jpg \
  [--image-url https://cdn.example.com/style-board.jpg] \
  --out outputs/<YYYY-MM-DD>-<slug>

# Edit / inpaint:
python3 skills/chatgpt-image-ad/scripts/generate_image.py \
  --mode image_edit \
  --prompt "<edit-instruction>" \
  --source-url outputs/<...>/existing.png \
  [--mask-url outputs/<...>/mask.png] \
  --n <N> \
  --out outputs/<YYYY-MM-DD>-<slug>
```

Useful flags: `--tier sunburst`, `--quality xhigh`, `--long-edge 3072`, `--endpoint <id>` (if fal ships a newer GPT Image version). Each stdout line is one JSON variant (`path`, `request_id`, `url`, `width`, `height`). Every request is logged to `logs/fal-api.jsonl` automatically.

### Phase 6: Visual QA (MANDATORY)

For each variant, **read the image** and check for garbled small text, wrong element counts, UI proportion drift, wordmark drift. If defective, regenerate with a revised prompt per [the guide's Retry mode](../../shared/skills/chatgpt-image-ad/prompting/guide.md). Cap at 2 retries.

### Phase 7: Confirm and hand off

Show all paths. Ask "Use all / use these / regenerate / cancel." Selected variants go to `meta-ad-builder`.

## Out of scope

- **Meta upload** — `meta-ad-builder`.
- **Nano Banana** — `nano-banana-image-ad`.
- **Video / carousel / DCO** — image only.
- **Editing the shared library** — `image-ad-clone`.

## Common errors

- **401** — `FAL_KEY` invalid. **403** — key lacks permission, or the account is out of credit ([billing](https://fal.ai/dashboard/billing)).
- **404** — endpoint renamed; search the catalog for the current GPT Image version and pass `--endpoint`.
- **422** — invalid input (size, mask dimensions must match the source) or moderation; fix or soften the prompt.
- **429 / 5xx** — retried automatically with backoff.

## Files this skill owns

- `skills/chatgpt-image-ad/SKILL.md` — this file
- `skills/chatgpt-image-ad/scripts/generate_image.py` — fal GPT Image caller (shared helpers in `skills/fal-external-api/scripts/`)

## See also

- **[fal-external-api](../fal-external-api/SKILL.md)** — fal conventions, model map, costs
- **[nano-banana-image-ad](../nano-banana-image-ad/SKILL.md)** — sibling skill for photoreal templates
- **[image-ad-clone](../image-ad-clone/SKILL.md)** — reverse-engineer an existing ad into a library entry
