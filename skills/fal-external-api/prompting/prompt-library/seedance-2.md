# Seedance — model guide (Seedance 2.5 on fal.ai)

These formulas were written for Seedance 2.0; they carry over to **Seedance 2.5**, which is what fal serves.

| Input | Endpoint |
|---|---|
| Prompt only | `bytedance/seedance-2.5/us/text-to-video` |
| Start frame (+ optional end frame) | `bytedance/seedance-2.5/us/image-to-video` (`image_url`, `end_image_url`) |
| Product / character / style references (images, videos, audio) | `bytedance/seedance-2.5/us/reference-to-video` (`image_urls`, `video_urls`, `audio_urls`) |
| Cheaper, faster drafts (480p/720p) | `bytedance/seedance-2.5/flash/{text,image,reference}-to-video` |

**Auth:** `Authorization: Key $FAL_KEY` (or the fal MCP connector).
**Queue:** submit → `request_id` → poll `status_url` until `COMPLETED` → `GET response_url` → `video.url`.
**Easiest call:** `python3 skills/fal-external-api/scripts/fal_api.py run <endpoint> --input '{...}' --out <dir>` (local files as `"@path"`).

## Request body (reference-to-video example)

```json
{
  "prompt": "<your prompt, referencing @Image1 / @Image2>",
  "image_urls": ["@references/products/product.jpg", "https://cdn.example.com/style.jpg"],
  "aspect_ratio": "9:16",
  "duration": "15",
  "resolution": "720p",
  "generate_audio": true
}
```

(`"@path"` strings are uploaded by `fal_api.py`; with the connector, upload first and use the returned URL.)

## API parameters

| Field | Required | Value / Range | Notes |
|-------|----------|---------------|-------|
| `prompt` | yes (text/reference) | string | 100–260 words sweet spot (see below). |
| `image_url` | yes (image-to-video) | URL | Start frame. `end_image_url` optional. Aspect ratio follows the image. |
| `image_urls` / `video_urls` / `audio_urls` | reference-to-video | arrays (≤30 images, ≤10 videos, ≤10 audio) | Cite in the prompt as `@Image1`, `@Video1`, `@Audio1` (1-based, in array order). |
| `aspect_ratio` | no | `auto`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` | Default `9:16` for UGC/social. |
| `duration` | no | `"auto"` or `"4"`…`"30"` (string) | Default to `"15"` for full-length clips; up to 30s now. |
| `resolution` | no | `480p`, `720p`, `1080p`, `4k` | Default `720p`. Higher costs more (priced per video token). |
| `generate_audio` | no | bool (default `true`) | Native dialogue, SFX, ambience. |
| `draft` | no | bool | 480p preview + `draft_id`; finish with `bytedance/seedance-2.5/us/draft/complete`. |
| `return_last_frame` | no | bool | Returns the final frame — use it as the next clip's `image_url` to chain shots. |

### `@(img1)` reference image mapping

The Seedance templates in this library use `@(img1)` / `@(img2)` tokens. On fal's
reference-to-video endpoint, write them as **`@Image1` / `@Image2`** and pass the images in
`image_urls` in the same order (first entry = `@Image1`).

- Local files are fine — upload them (or use `"@path"` with `fal_api.py`).
- If you only have one product image and want it as the opening frame, use
  `image-to-video` with `image_url` instead and describe the product in the prompt.

Record findings from the first real generation in `MASTER_CONTEXT.md` so future sessions
benefit from the empirical confirmation.

## Seedance 2 platform guide

These rules are specific to how Seedance 2 interprets prompts. Apply them on top of
whichever style template you use.

### Prompt length

Keep prompts between **100 and 260 words**. Shorter prompts produce vague results. Longer
ones overwhelm the model and cause it to lose focus on key details.

### Prompt structure

Seedance 2 responds best to this order:

```
Subject + Action + Camera + Style + Constraints
```

- **Subject** — who/what is in the scene. Age, clothing, expression, posture all help.
- **Action** — what happens. Present tense, one primary movement per shot.
- **Camera** — framing (wide, medium, close-up) and movement (dolly-in, pan, handheld).
- **Style** — visual tone: lighting, color grading, atmosphere.
- **Constraints** — reduce artifacts: "maintain face consistency," "steady motion," "no distortion."

### Be explicit about motion

The model can't guess intensity from a still reference. Instead of "she picks up the bottle," write "she slowly picks up the bottle with her right hand, turning it toward the camera." Degree adverbs — **slowly, gently, quickly, casually, deliberately** — make a noticeable difference.

### Timestamps for precise timing

For multi-beat sequences, timestamps give control over pacing:

```
[00:00] A guy sits in his car, holding an electrolyte packet. Medium shot, dashboard light.
[00:05] He pours the packet into his water bottle and shakes it. Close-up on hands.
[00:09] He takes a sip, pauses, nods with raised eyebrows. Back to medium shot.
[00:13] He holds the packet up to the camera, half-smile. "Yeah these are legit."
```

Timestamps work well for:
- Multi-shot sequences with clear choreography
- Controlling pacing (preventing the model from rushing)
- Style or camera transitions within a single clip

Keep each segment focused on **one main action**. Clear timing = cleaner motion.

### Reference image consistency

When using `@(img1)` / `@(img2)` / `@(img3)` reference images, tell the model to keep them consistent:

- "The product from @(img1) must remain visually unchanged in every shot."
- "Maintain product design and label details throughout."
- "Keep outfit unchanged across all cuts."

This prevents visual drift where the product subtly changes between shots.

### Style keywords

Always include at least one style anchor:
- `documentary` — natural, observational feel
- `photorealistic` — grounded in reality, no stylization
- `commercial` — polished but still natural (use sparingly for UGC)
- `handheld` — reinforces the phone-filmed look

**Avoid:** `cinematic`, `anime`, `studio` — these pull away from UGC authenticity. For premium/product-hero styles, use `dramatic` or `premium` instead of `cinematic`.

### Forbidden words

Never use in Seedance 2 prompts: `cinematic`, `professional`, `stunning`, `8k`, `studio`, `perfect`.

### Iteration tips

If a generation is close but not right, adjust **one element at a time**:
1. Action looks good but framing is off → adjust camera description
2. Pacing is rushed → add timestamps or reduce dialogue
3. Product drifts between shots → add consistency constraint
4. Motion is too stiff → add degree adverbs (slowly, casually, deliberately)

## Duration and dialogue

Seedance 2.5 supports **4–30 seconds** (any whole second, or `auto`). Use the script word count to auto-select:

| Script word count | Duration |
|-------------------|----------|
| 1–8 words | 4–5s |
| 9–15 words | 6–8s |
| 16–25 words | 9–12s |
| 26–35 words | 13–15s |
| 36–50 words | 16–20s |
| 51–75 words | 21–30s |
| **76+ words** | **Too long** — offer to split into multiple clips |

The UGC formulas in this library were tuned for 10–15s clips; past 15s, add beats rather than stretching the existing ones.

For no-dialogue styles (product hero, premium reveal), default to **15s** for maximum visual impact.

Embed dialogue in the `prompt` field using natural phrasing (e.g., `She speaks: "text here"` or `He says: "text here"`).

## Style template directory

Pick the template that matches the user's goal, then read its file before composing the prompt:

| User goal | Style template | Key trait |
|-----------|---------------|-----------|
| UGC selfie-style product review / testimonial | [seedance-2-ugc.md](seedance-2-ugc.md) | 9-layer formula: person + setting + jump cuts + technical flaws |
| Dark-background premium product reveal (no person) | [seedance-2-premium-reveal.md](seedance-2-premium-reveal.md) | Void stage + text narrative + dramatic lighting |
| Elemental product hero — splash, mist, effects (no person) | [seedance-2-product-hero.md](seedance-2-product-hero.md) | Product-only with environmental interaction |
| Studio lookbook with voiceover (polished, multi-look) | [seedance-2-studio-lookbook.md](seedance-2-studio-lookbook.md) | Voiceover narration over styled product shots |
| Fast-paced feature walkthrough / demo | [seedance-2-feature-walkthrough.md](seedance-2-feature-walkthrough.md) | Feature-per-beat physical demos with dialogue |
| **Reverse-engineer a reference video** into a reusable template | [../analyze-video/SKILL.md](../analyze-video/SKILL.md) | Extract frames → analyze style → generate new template |
| **Clone a specific video ad** for a different product | [../clone-ad/SKILL.md](../clone-ad/SKILL.md) | Analyze source → adapt for user's product → generate |

If none of the above fit, use the platform guide rules in this file directly and compose a custom prompt following the Subject + Action + Camera + Style + Constraints structure.

### Cross-reference: existing UGC guide

The repo also has [ugc-selfie-style.md](ugc-selfie-style.md) — a cross-model UGC guide for Sora 2 / Veo 3.1. The Seedance-specific [seedance-2-ugc.md](seedance-2-ugc.md) has a richer 9-layer formula optimized for Seedance 2's strengths. Use the Seedance version when generating with Seedance 2.5 on fal.

## Adaptation checklist (all styles)

Before submitting any Seedance 2 prompt, verify:

- [ ] **Word count** — prompt is between 100–260 words
- [ ] **Duration** — set based on dialogue word count (4–30s) or default 15s for no-dialogue
- [ ] **Aspect ratio** — `9:16` (vertical/social) or `16:9` (landscape)
- [ ] **Motion specificity** — actions describe degree/direction, not just "moves"
- [ ] **Consistency anchors** — product/outfit described as unchanged across shots
- [ ] **No forbidden words** — no "cinematic," "professional," "stunning," "8k," "studio," "perfect"
- [ ] **@Image1 included** — if reference images are passed, each is cited in the prompt text
- [ ] **Style anchor** — at least one style keyword (documentary, photorealistic, etc.)
- [ ] **Timestamps** — used for multi-beat sequences to control pacing
- [ ] **References resolvable** — local files exist (they'll be uploaded) or URLs return 200
- [ ] **Endpoint matches input** — text / image / reference-to-video; confirmed ids recorded in `MASTER_CONTEXT.md`
