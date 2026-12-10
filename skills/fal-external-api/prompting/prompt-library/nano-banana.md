# Nano Banana — prompts for fal.ai

**Vendor guide:** [Google Cloud — Ultimate prompting guide for Nano Banana](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana)

## fal endpoints

| User-facing name | No references | With references / editing | When to use |
|------------------|---------------|---------------------------|-------------|
| **Nano Banana 2** (default) | `fal-ai/nano-banana-2` | `fal-ai/nano-banana-2/edit` | Use unless the user asks for Pro or 3. |
| **Nano Banana Pro** | `fal-ai/nano-banana-pro` | `fal-ai/nano-banana-pro/edit` | Premium brand / product work; when the user asks for Pro. |
| **Nano Banana 3** | `google/nano-banana-3` | `google/nano-banana-3/edit` | Newest; transparent backgrounds, up to 8K. |

Use these for influencer recreation stills ([influencer-recreation.md](influencer-recreation.md)), product showcase starting frames ([product-showcase.md](product-showcase.md)) and standalone images. The plain endpoints take **no** images — any call with references goes to `/edit`.

**Agent behavior:** Default to Nano Banana 2. Before the first image call in a session, ask once: *"Nano Banana 2 (default), Pro, or 3?"*

**Cost:** ~$0.08/image (Nano Banana 2), ~$0.15 (Pro) at list price; check `estimate_cost` or `MASTER_CONTEXT.md` → *Model costs*.

**Easiest call:** `skills/nano-banana-image-ad/scripts/generate_image.py` (Meta ads; adds safety suffixes) or `skills/fal-external-api/scripts/fal_api.py run <endpoint> --input '{...}'` (anything else). Both accept local files for references.

## Input fields — verified 2026-12-10

See [reference.md](../../reference.md) for the full schema. Key fields:

- `prompt` (required) — follow the template and checklist below
- `image_urls` (`/edit` only) — array of image URLs (up to 14) used as references. Local files: upload first (`fal_api.py upload`, or `"@path"` inside `--input`).
- `aspect_ratio` — `auto` (default), `1:1`, `1:4`, `1:8`, `2:3`, `3:2`, `3:4`, `4:1`, `4:3`, `4:5`, `5:4`, `8:1`, `9:16`, `16:9`, `21:9`
- `resolution` — `0.5K` (NB2 only) / `1K` / `2K` / `4K` (`8K` on Nano Banana 3)
- `output_format` — `png` (default), `jpeg`, `webp`
- `num_images`, `seed` (optional)

Output: `images[].url`.

**Generation time:** ~10–20 seconds typical for Nano Banana 2 (varies).

## Checklist

- [ ] Follow the vendor guide for framing **subject**, **style**, and **constraints**.
- [ ] State whether the output should be **photoreal**, **illustration**, **product hero**, etc.
- [ ] Call out **text on image** only if the pipeline supports legible text for your use case.
- [ ] Use the right endpoint (`/edit` whenever there are reference images).
- [ ] After `state: success`, run **post-generation QA** (see below) before treating the image as final.

### Post-generation QA (mandatory)

After downloading or viewing the result, check for:

- Extra or missing **hands** or **fingers**; wrong finger count; fused or blurred digits
- Wrong number of **limbs**; duplicated or missing arms/legs; impossible **joints** or poses
- **Face:** duplicate or merged features, asymmetry beyond natural range, distorted eyes or teeth
- **Objects:** merged geometry, floating items, melted product edges (product shots)
- **Artifacts:** obvious seams, texture soup, stray body parts at frame edges

If anything looks off, follow **Regeneration loop** — do not pass a defective still to the user as the only option without at least one retry (unless the user explicitly waives QA).

### Regeneration loop

1. **Inspect** the image (`images[0].url` in the output, or the local download).
2. If **defective:** compose a **new prompt** that names the fix (e.g. "exactly two hands visible, five fingers each," "single coherent face," "product label sharp and readable"). Keep the rest of the creative intent; add corrective constraints rather than resending the exact same JSON.
3. Submit to the same endpoint again with the same `aspect_ratio`, `resolution` and `image_urls` unless you are intentionally changing them.
4. **Cap:** at most **2** regeneration attempts after the first image (**3** total generations per deliverable). After that, describe remaining issues, list result URLs, and ask the user how to proceed.
5. **Cost:** each generation bills separately — note the cumulative cost when reporting. QA retries use the [QA-fix exception](../../SKILL.md) (no second pre-confirmation, but still billed).

Full agent steps: [SKILL.md — Generated image QA](../../SKILL.md#generated-image-qa-mandatory).

## Template

```text
{{SUBJECT}}. Style: {{STYLE}}. Composition: {{COMPOSITION}}. Lighting: {{LIGHT}}. Background: {{BG}}. Avoid: {{AVOID}}.
```

## Example

```text
Minimal product hero: matte black earbuds on concrete, soft studio three-point lighting, subtle reflection, no people, no extra props.
```

## curl example

```bash
source .env && curl -sS -X POST \
  -H "Authorization: Key $FAL_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Minimal product hero: matte black earbuds on concrete, soft studio three-point lighting, subtle reflection, no people, no extra props.",
    "aspect_ratio": "1:1",
    "resolution": "2K",
    "output_format": "png"
  }' \
  "https://queue.fal.run/fal-ai/nano-banana-2"
# → poll the returned status_url, then GET response_url for images[0].url
```

Or, with polling and download handled:

```bash
python3 skills/fal-external-api/scripts/fal_api.py run fal-ai/nano-banana-2 --out outputs/2026-12-10-hero \
  --input '{"prompt": "Minimal product hero: …", "aspect_ratio": "1:1", "resolution": "2K"}'
```
