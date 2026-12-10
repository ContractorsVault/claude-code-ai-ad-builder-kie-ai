---
name: clone-ad
description: >
  Clone an existing video ad for a different product or offer. Analyzes the source
  video's style, pacing, camera work, dialogue, and tone, then adapts and generates
  a new Seedance 2.5 video (on fal.ai) customized for the user's product. End-to-end workflow:
  input video → analysis → adapted prompt → generation → delivery. Use when someone
  says "clone this ad", "make this ad but for my product", "recreate this video for
  my brand", or provides a video ad and a product image asking for a similar video.
---

# Clone ad — Seedance 2.5 (fal.ai)

Clone an existing video ad for a different product or offer. The agent analyzes the
source video frame-by-frame, transcribes dialogue, extracts the visual style and
beat structure, then generates a new Seedance 2.5 video (via fal.ai) adapted for the user's product.

**How this differs from analyze-video:**
- **analyze-video** → output is a **reusable markdown template** saved to `prompt-library/`
- **clone-ad** → output is a **generated Seedance 2 video** delivered to the user

## Prerequisites

Before starting, verify:

```bash
which ffmpeg || echo "MISSING — run: brew install ffmpeg"
python3 -c "import whisper; print('whisper OK')" 2>/dev/null || echo "MISSING — run: pip3 install openai-whisper"
```

Both `extract-frames.sh` and whisper depend on ffmpeg. If missing, install via `brew install ffmpeg` before proceeding.

> **Endpoints (verified on fal, 2026-12-10):** `bytedance/seedance-2.5/us/image-to-video`
> (`image_url`, optional `end_image_url`), `bytedance/seedance-2.5/us/reference-to-video`
> (`image_urls` / `video_urls` / `audio_urls`, cited as `@Image1`, `@Video1`, `@Audio1`),
> `bytedance/seedance-2.5/us/text-to-video`. Flash tier is cheaper — see `../../reference.md`.

## Workflow

### Step 0: Gather inputs

Collect from the user:

| Input | Required | Notes |
|-------|----------|-------|
| **Source video** | yes | The video ad to clone. File path to `.mp4`, `.mov`, `.webm` |
| **Product image** | recommended | Local file or URL of the user's product photo. Becomes `image_url` (image-to-video) or `image_urls[0]` / `@Image1` (reference-to-video). Local files are uploaded to fal's CDN automatically. Without an image, Seedance invents its own product design. |
| **Product/offer description** | if no image | Text description of the product, its features, target audience, and key selling points. Used to rewrite dialogue and product references. |
| **Brand voice** | optional | Check `MASTER_CONTEXT.md` for brand blocks. If empty, ask the user for tone/audience preferences. |

If the user only provides a video and says "clone this for my product," ask them for
at least a product image (file or URL) or a text description before proceeding. **Chat-pasted
images only count if they're saved to disk** — the script needs a file path or URL.

### Step 1: Extract frames and audio

Reuse the analyze-video extraction script — do NOT duplicate it.

```bash
bash "skills/fal-external-api/prompting/analyze-video/scripts/extract-frames.sh" \
  "<source_video_path>" "/tmp/clone-ad-analysis" <num_frames>
```

**Frame count by duration:**

| Source duration | Frames |
|-----------------|--------|
| Under 10s | 8 |
| 10–20s | 12 |
| 20–30s | 16 |
| Over 30s | 20 |

**Outputs:**
- `frame_001.jpg` through `frame_NNN.jpg`
- `audio.wav` (16 kHz mono, whisper-ready)
- `metadata.txt` (duration, resolution, fps, frame count)

Read `metadata.txt` to get the source video duration — you'll need it for step 6.

### Step 2: Transcribe audio

Use whisper to get the exact dialogue. This is critical — the dialogue pattern is what
gets adapted for the user's product.

```python
import whisper
model = whisper.load_model("base")
result = model.transcribe("/tmp/clone-ad-analysis/audio.wav")
```

Record:
- Full transcript text
- Per-segment timestamps and text (`result["segments"]`)
- Total word count
- Language detected

If the video is **silent** (no speech detected), note that and skip the dialogue
adaptation in step 7. The clone will be a visual-style clone only.

### Step 3: Compressed analysis

Read **ALL** extracted frames visually. For each frame, note:

**Structure and pacing:**
- How many distinct beats/shots are there?
- What's the narrative arc? (hook → demo → verdict? reveal → detail → CTA?)
- How long does each beat last? (map to segment timestamps)

**Camera and framing:**
- POV style: selfie/handheld, tripod, propped phone, over-the-shoulder?
- Framing per beat: wide, medium, close-up, macro?
- Camera movement: static, pan, dolly, handheld shake?
- Signature framing moves (e.g., "leans into camera," "tilts product toward lens")

**Edit style:**
- Transition type: jump cuts, dissolves, match cuts?
- Visual rhythm: fast cuts vs held shots?
- Any recurring motif (e.g., "every other beat is an extreme close-up")?

**Dialogue and script structure:**
- Hook format: question, statement, exclamation, reaction?
- Speech pattern: casual/formal, filler words, trailing thoughts, mid-sentence cuts?
- How many spoken lines? How many silent beats?
- CTA style: direct ("link in bio"), soft ("you need to try this"), none?

**Tone and energy:**
- Emotion words that describe the speaker/mood
- Energy arc: starts calm → builds excitement? Flat? Burst then settle?
- Speaker's relationship to viewer: friend, expert, skeptic, fan?

**Lighting and technical quality:**
- Light source: natural/artificial, direction, quality
- Camera quality: phone/DSLR/cinema, intentional flaws?
- Audio quality: phone mic, studio, car, outdoor?

**Product references:**
- How is the product physically shown? (held up, worn, applied, on a surface)
- What specific claims or features are called out?
- Brand mentions, labels visible, text overlays?

**What makes this ad distinctive (2–3 defining traits):**
- The unique combination of elements that makes this ad recognizable
- These are the traits that MUST transfer to the clone

Store this analysis internally — it does NOT get saved as a template file.

### Step 4: Present analysis summary

Show the user a structured breakdown before proceeding:

```
Source video analysis

Duration: Xs | Beats: N | Dialogue: Y words | Style: [style name]

Beat map:
  [00:00–00:03]  HOOK — close-up, excited expression, "opening line"
  [00:03–00:07]  SHOW — tilts product to camera, "feature call-out"
  [00:07–00:10]  DEMO — (silent) applies/uses product, close-up on texture
  [00:10–00:15]  VERDICT — back to camera, "closing line + CTA"

Defining traits:
  1. [trait 1]
  2. [trait 2]
  3. [trait 3]

What transfers to your product:
  - Beat structure, pacing, camera angles, edit style, tone, energy
  - Dialogue pattern (adapted for your product)
  - Lighting and technical quality cues

What gets swapped:
  - Product references → your product
  - Specific claims → your product's features
  - Brand mentions → your brand (if provided)

Proceed with adaptation? (yes / adjust)
```

Wait for user confirmation before continuing.

### Step 5: Decide generation mode

Walk through this decision tree:

```
┌─ Source video ≤ 15s?
│   YES → Single-clip generation
│   NO  → Multi-clip split at natural beat boundaries
│         Each clip ≤ 15s (repo default; Seedance 2.5 allows up to 30s if the user prefers one longer clip)
│         Identify best split points from beat map
│         Use the CHAINED MULTI-CLIP PIPELINE below
│
├─ User provided a product IMAGE URL?
│   YES → Image-to-video (`image_url`) or reference-to-video (`image_urls`; @Image1 in prompt)
│         For multi-clip: use the product URL on clip 1; for clips 2+, use the
│         previous clip's output frame or a re-upload (see chaining notes below).
│   NO  → Text-only mode (describe product in prompt text only; image_urls omitted)
│
├─ Source video has person SPEAKING?
│   YES → Include dialogue in prompt text.
│         Dialogue confirmation gate REQUIRED (step 7)
│   NO  → Skip dialogue; visual-only prompt
│         Skip dialogue gate
│
└─ User wants voice clone from source audio?
    → Use reference-to-video with the source audio in `audio_urls` and cite
      it as @Audio1 (voice/tone reference). Confirm the user has the rights to
      the voice before cloning it.
```

### Chained multi-clip pipeline

When the source ad is longer than 15s, use this sequential pipeline for visual continuity:

```
Clip 1: image-to-video mode
  - image_url: "@references/products/product.jpg"  ← establishes brand fidelity
  - Generate → wait → download output

Clip 2+: continuity mode
  - Option A (preferred): pass the final frame of clip N (local file, uploaded
    automatically) as image_url for clip N+1 to inherit hands/surface/lighting/product.
  - Option B: re-use the original product URL and lean on consistency anchors in
    the prompt ("The product from @Image1 must remain visually unchanged").
  - Generate → wait → download output

...continue for clips 3+
```

**Critical rules for chaining:**
1. **Always chain from the most recent clip.** Extract clip N's last frame with
   `ffmpeg -sseof -0.1 -i clipN.mp4 -vframes 1 clipN_last.jpg` and pass it as
   `"@clipN_last.jpg"` for clip N+1 (the script uploads it).
2. **Wait for each clip to reach `COMPLETED`** (without an `error`) before starting the next.
   Clips are sequential for continuity — do not fire in parallel.
3. **Option B for longer single shots:** Seedance 2.5 accepts up to 30s per clip,
   which can replace a 2-clip chain entirely.
4. After all clips are generated, **stitch with ffmpeg**:
   `ffmpeg -f concat -safe 0 -i list.txt -c copy output.mp4`
   (use absolute paths in the list file).

**Why chaining works:** Seedance-style continuity comes from carrying visual
information (product, hands, surface, lighting) from clip N into clip N+1 via a
reference image. The first clip's product URL establishes product identity; each
subsequent clip's "last-frame-as-reference" propagates it through the series.

**Cost note:** Seedance 2.5 is priced per 1K video tokens (see *Model costs* in
`MASTER_CONTEXT.md`); use the fal connector's `estimate_cost` for a USD estimate. Every
job is logged to `logs/fal-api.jsonl` by the script.

**Important constraints to check:**
- Local files are uploaded to fal's CDN (reachable by link — mention that before
  uploading anything private).
- Reference-to-video takes image, video and audio refs (`image_urls`, `video_urls`,
  `audio_urls`); check `get_model_schema` for current limits.
- Content moderation: fal and the model provider run safety checks. If a job fails
  moderation, rewrite the prompt rather than retrying the same payload.

Tell the user which mode you're using and why.

### Step 6: Adapt for user's product

This is the creative core. Using the analysis from step 3:

**Dialogue adaptation (if source has speech):**
- Keep the **same conversational pattern**: if the source uses a question hook, use a question hook. If it uses filler words ("like," "okay so"), keep filler words.
- Keep the **same number of spoken lines** and **same silent beat placement**
- Keep the **same energy arc** (excited → calm, or flat, or building)
- Replace **product-specific references** with the user's product name, features, and claims
- Match the **word count** of each line closely (±3 words per beat) to preserve pacing
- Read the adapted dialogue out loud at natural pace — it must fit the target duration

**Visual adaptation:**
- Keep the analyzed camera work, framing per beat, and edit style
- Replace the product description with the user's product (physical appearance, colors, materials, label details)
- Keep the setting, lighting, and atmosphere
- Keep the person description (or adapt if user specifies a different persona)
- Keep the technical flaw cues (phone quality, mic type, lighting imperfections)

**Prompt composition:**
- Read [seedance-2.md](../prompt-library/seedance-2.md) for platform rules before composing
- Read the closest matching style template (e.g., [seedance-2-ugc.md](../prompt-library/seedance-2-ugc.md) for UGC-style sources) for structural guidance
- Follow the **Subject + Action + Camera + Style + Constraints** order
- Stay within **100–260 words** (Seedance sweet spot)
- Include the `@Image1` token if you're on reference-to-video with a product image
- Add consistency anchors: "The product from @Image1 must remain visually unchanged in every shot"
- Add pacing cues in the tone direction paragraph
- Use timestamps `[00:00]`, `[00:04]`, etc. for multi-beat sequences
- **No forbidden words:** cinematic, professional, stunning, 8k, studio, perfect

**Duration selection:**
- If source ≤ 15s: match source duration (or round to nearest second in the 4–30 range)
- If source > 15s: split into clips, each ≤ 15s — or one clip up to 30s if the user prefers
- Use dialogue word count to validate (see main SKILL.md duration table: ~2.5 words/sec)

### Step 7: Dialogue confirmation gate

**MANDATORY** for any clone with spoken dialogue. Follow the exact format from the
main SKILL.md:

```
Dialogue script (please confirm before I generate)

  1. [HOOK]    "adapted line matching original pattern"
  2. [SHOW]    "adapted feature call-out for user's product"
  3. [DEMO]    (silent beat — physical demonstration, no dialogue)
  4. [VERDICT] "adapted closing line / CTA"

Total spoken words: ~N  |  Target duration: Xs  |  Fits at natural pace: yes/no

Approve this dialogue? (yes / edit / rewrite)
```

**Rules:**
- This gate is **separate** from the cost confirmation — both must be satisfied
- Never assume approval from earlier confirmations (tone, analysis, cost)
- If user says "edit" or proposes changes, revise and re-present until approved
- Skip ONLY if the source video is entirely silent (no speech detected in step 2)

### Step 8: Audio decision

Seedance 2.5 generates audio with the video; dialogue is driven by what you write in
the prompt (spoken lines embedded in the prompt text). Reference-to-video also accepts
`audio_urls` for a voice/tone reference.

Ask the user:

1. **Include dialogue in prompt?** Default yes if the source has speech. Default no
   if the source is silent.
2. **Voice reference?** If yes, extract the source audio (`extract-frames.sh` already
   writes it), pass it in `audio_urls` on reference-to-video, and cite `@Audio1` in the
   prompt. Only do this when the user has the rights to that voice.

### Step 9: Cost estimation (USD)

Follow the main SKILL.md's mandatory estimation flow:

1. Use the fal connector's `estimate_cost` for the exact endpoint + input
2. Fall back to the *Model costs* table in `MASTER_CONTEXT.md`
3. For multi-clip: show per-clip and total
4. Present with source citation and estimate-only disclosure:

```
Estimated cost:
  Seedance 2.5 (15s i2v, 720p) × 1 clip × 1 variation = ~$X.XX
    (from estimate_cost / MASTER_CONTEXT.md)
  ─────────────────────────────────────
  Estimated total: ~$X.XX

  Estimate only — exact charge at fal.ai/dashboard/usage-billing after the run.
  Proceed? (yes/no)
```

**Do NOT generate until the user confirms.**

### Step 10: Prepare inputs

1. Local product image: pass it as `"@path"` (the script uploads it). URL: confirm it's reachable (curl -I returns 200).
2. If running in multi-clip mode, plan where clip N's last-frame file will be saved.
3. Confirm `FAL_KEY` is set (`./scripts/check-fal-env.sh`) — or use the fal MCP connector.

### Step 11: Generate

1. Compose the input:
   ```json
   {
     "prompt": "<composed prompt>",
     "image_url": "@references/products/product.jpg",
     "aspect_ratio": "9:16",
     "duration": "15",
     "resolution": "720p"
   }
   ```
   - Endpoint: `bytedance/seedance-2.5/us/image-to-video` (or `/reference-to-video` with `image_urls`, or `/text-to-video` with no image)
   - `aspect_ratio`: match source video (`9:16` or `16:9`)
   - `duration`: from step 6, as a string (`"4"`–`"30"` or `"auto"`)
   - `resolution`: `720p` (default)

2. Ask generation count (how many variations? default 1)

3. **Single-clip:** run N variations in parallel:
   ```bash
   python3 skills/fal-external-api/scripts/fal_api.py run bytedance/seedance-2.5/us/image-to-video \
     --input @/tmp/clone-ad-input.json --out outputs/clone-ad-tests/ --name clone-v1
   ```
   **Multi-clip (chained):** run clips **sequentially** per the chaining pipeline in step 5.
   Each clip depends on the previous clip's output — do not fire in parallel.

4. The script submits to the fal queue, waits for `COMPLETED`, downloads `video.url`, and
   **logs to `logs/fal-api.jsonl`** automatically (for connector runs, append an entry
   yourself — schema in `logs/README.md`). If a run times out, poll the same `request_id`
   — never resubmit to recover it.

5. For multi-clip: extract clip N's last frame and pass it as `image_url` for clip N+1.

### Step 12: Present results

1. **Save all videos** to `outputs/clone-ad-tests/` (or a descriptive subfolder)
2. **Open the output folder** on the user's machine so they can immediately review:
   ```bash
   open "outputs/clone-ad-tests/"   # macOS
   ```
3. Present local paths and the `video.url` links.
4. For multiple variations: numbered list for comparison
5. For multi-clip:
   - Present each clip separately
   - Stitch with ffmpeg using **absolute paths**:
     ```bash
     printf "file '%s'\n" "$(pwd)/clip1.mp4" "$(pwd)/clip2.mp4" "$(pwd)/clip3.mp4" > /tmp/stitch-list.txt
     ffmpeg -y -f concat -safe 0 -i /tmp/stitch-list.txt -c copy stitched-output.mp4
     ```
   - Provide both stitched file and individual clips
6. Link to [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) so the
   user can confirm the actual charge for each request.

## Seedance 2.5 constraints (quick reference)

Check [reference.md](../../reference.md) for full details. These are the ones most
likely to bite during clone-ad:

| Constraint | Impact |
|-----------|--------|
| Reference files | Local files upload to fal's CDN automatically; URLs pass through |
| Multiple references | `/reference-to-video` takes `image_urls`, `video_urls`, `audio_urls` |
| Content moderation | Rejections can still cost — rewrite, don't retry |
| Prompt length | 100–260 words (Seedance sweet spot) |
| Duration | `"auto"` or `"4"`–`"30"` (string) |
| Aspect ratio | `9:16` or `16:9` |
| Forbidden words | cinematic, professional, stunning, 8k, studio, perfect |
| Endpoint | `bytedance/seedance-2.5/us/{text-to-video,image-to-video,reference-to-video}` |

## Error recovery

| Error | Recovery |
|-------|----------|
| Content moderation rejects prompt | Do NOT retry same payload. Remove potentially flagged language. Tighten motion descriptions. Check for forbidden words. |
| `COMPLETED` with an `error` | Read `error` / `error_type`. If content-related, rewrite prompt. If server error, wait and retry once. |
| 422 on submit | Validate the input against `get_model_schema`. Common causes: missing field, duration as a number instead of a string, unreachable image URL. |
| Prompt too long (> 260 words) | Trim: cut filler from tone direction, compress setting details, shorten consistency anchors. Prioritize beat structure and dialogue. |
| Source video > 15s | Split into clips at natural beat boundaries (or one clip up to 30s). Offer to stitch. |
| Image URL unreachable | Download it and pass the local file instead (it's uploaded to fal's CDN). |

## Related files

- [analyze-video/SKILL.md](../analyze-video/SKILL.md) — the template-creation cousin (creates reusable `.md` templates instead of generating)
- [analyze-video/scripts/extract-frames.sh](../analyze-video/scripts/extract-frames.sh) — frame + audio extraction (reused by this skill)
- [seedance-2.md](../prompt-library/seedance-2.md) — Seedance 2.5 platform rules (read before composing any prompt)
- [seedance-2-ugc.md](../prompt-library/seedance-2-ugc.md) — 9-layer UGC formula (use as structural reference for UGC-style source videos)
- [seedance-2-premium-reveal.md](../prompt-library/seedance-2-premium-reveal.md) — premium reveal formula (for dark-void product-only source videos)
- [seedance-2-product-hero.md](../prompt-library/seedance-2-product-hero.md) — product hero formula (for elemental/effects product-only source videos)
- [seedance-2-studio-lookbook.md](../prompt-library/seedance-2-studio-lookbook.md) — studio lookbook formula (for polished voiceover-style source videos)
- [seedance-2-feature-walkthrough.md](../prompt-library/seedance-2-feature-walkthrough.md) — feature walkthrough formula (for fast-paced demo source videos)
- [../../reference.md](../../reference.md) — fal endpoints, queue, uploads, prices
- [../../SKILL.md](../../SKILL.md) — main execution checklist (dialogue gate, cost estimation, logging)
