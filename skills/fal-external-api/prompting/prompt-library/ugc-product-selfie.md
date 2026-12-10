# UGC product selfie — character + product + style reference workflow

**Use when:** The user wants to generate a UGC-style selfie image of one of their AI influencers holding/using a product. Combines a character sheet, a product photo, and style reference images into a single Nano Banana generation.

## Required inputs

| Input | Source | Role in `image_urls` |
|-------|--------|-----------------------------|
| **Character hero** | `references/influencers/{name}/01-hero-front.jpg` | Identity — face, hair, build, skin |
| **Product photo** | `references/products/{product}.png` | What they're holding/using |
| **Style references** (2-4) | `references/aesthetics/{style}/` | Visual vibe — lighting, framing, quality |

Local files are fine: upload them to fal's CDN (`fal_api.py upload`, `"@path"` in `fal_api.py run --input`, or the image-ad scripts' `--image-url <path>`) and pass the URLs in `image_urls`.

## Reference image order

```
image_urls = [
  "<character_hero_url>",   # position 1: identity anchor
  "<product_url>",          # position 2: product context
  "<style_ref_1_url>",      # position 3+: style/vibe
  "<style_ref_2_url>",
  "<style_ref_3_url>",      # 3 style refs is the sweet spot
]
```

Nano Banana supports up to 14 entries in `image_urls`. The character hero should always be first (strongest identity signal). 3 style references is the sweet spot — enough to establish the vibe without diluting the character identity.

## Prompt formula

The prompt must fight the model's tendency toward polished, studio-quality output. UGC works because it feels raw and real.

### Structure

```
[Camera hardware] + [Framing] + [Character description] + [Action with product] + [Expression] + [Outfit] + [Setting/background] + [Imperfection block] + [Negative cues]
```

### The imperfection block (CRITICAL)

This is what separates convincing UGC from "AI influencer photo." Always include at least 4-5 of these:

- `slight motion blur on hair strands`
- `slightly overexposed highlights on forehead and nose`
- `visible image grain and noise`
- `iPhone front camera wide-angle lens distortion on the extended arm`
- `slightly off-center framing, tilted a few degrees`
- `washed out flat color grading`
- `soft focus — nothing is tack sharp`
- `uneven ambient indoor lighting with one side of face slightly in shadow`
- `caught mid-blink or mid-word, not a perfect expression`

### Skin realism block (CRITICAL — always include)

AI models default to airbrushed, flawless skin which instantly reads as fake. Always describe **subtle, natural skin** in the character description. Pick 3-4 of these cues based on the character:

- `natural skin with visible pores`
- `slight unevenness in skin tone`
- `minor undereye shadows`
- `a hint of shine on the nose and forehead from natural oils`
- `slight pinkness on cheeks and nose` (works well for fair skin)
- `minor skin texture variation`
- `faint undereye shadows`
- `the kind of skin you see on a real person's unfiltered front camera`

**Do NOT use:** acne, pimples, breakouts, blemishes, redness, or anything that sounds like a skin condition. The goal is "real person, not retouched" — not "person with skin problems."

Place these cues **inline with the character description**, not in the imperfection block. Example: `"...warm tan skin with visible pores, slight unevenness in skin tone, minor undereye shadows, a hint of shine on the nose and forehead from natural oils..."`

### Negative cues (always include)

```
No retouching, no beauty filter, no studio lighting, not a professional photo, not overly polished, not perfectly composed, not tack sharp. No airbrushed skin, no flawless complexion.
```

### Example prompt (tested and approved)

```
Raw iPhone front-camera selfie video frame grab. A 25-year-old mixed race
woman with voluminous curly honey-brown hair, warm tan skin with visible
pores, slight unevenness in skin tone, minor undereye shadows, a hint of
shine on the nose and forehead from natural oils — beauty mark on right
cheek, green eyes. She is on her couch holding up a tall purple and gold
soda can, talking mid-sentence to camera with a candid unposed expression
— mouth slightly open, caught between words, not smiling perfectly.

Casual oversized beige hoodie. Cozy messy apartment background —
houseplants, throw pillows, warm lamp glow — slightly out of focus.

CRITICAL STYLE: This must look like an unedited frame pulled from a real
iPhone selfie video, NOT a professional photo. Include these imperfections:
slight motion blur on hair strands, slightly overexposed highlights on
forehead and nose, visible image grain and noise, iPhone front camera
wide-angle lens distortion on the arm holding the phone, slightly
off-center framing tilted a few degrees, washed out flat color grading,
soft focus — nothing is tack sharp, uneven ambient indoor lighting with
one side of face slightly in shadow. No retouching, no beauty filter,
no studio lighting, no airbrushed skin, no flawless complexion. The image
should feel raw, unpolished, and authentically amateur.
```

## Step-by-step flow

### Step 1: Gather inputs

1. **Character:** Ask which influencer (by name). Load their `01-hero-front.jpg`.
2. **Product:** Ask which product or check `references/products/`. If multiple, ask user to pick.
3. **Style:** Default to `references/aesthetics/ugc-selfie/` for UGC. If other style folders exist, ask user which vibe. Load 3 images from the chosen style folder (pick the most varied ones if more than 3 exist).
4. **Scene:** Ask for the scene/setting (bedroom, car, kitchen, outdoors, etc.) and outfit. If the user doesn't specify, pick a natural casual setting.

### Step 2: Upload all reference images

Upload every local reference image to fal's CDN (or use existing URLs):
- 1 character hero
- 1 product photo
- 2-4 style references (3 is ideal)

Total: 4-6 URLs, passed in order as `image_urls`.

### Step 3: Compose the prompt

1. Start with `"Raw iPhone front-camera selfie video frame grab."`
2. Describe the character using their key visual traits from the character sheet folder name (hair, eyes, skin, build, distinguishing features).
3. **Add skin realism cues inline** with the character description — pick 3-4 from the skin realism block above (e.g., "visible pores, slight unevenness in skin tone, minor undereye shadows, hint of shine from natural oils"). This is non-negotiable.
4. Describe the action with the product — holding it up, drinking it, showing it to camera, etc.
5. Describe a candid mid-speech expression — NOT a perfect smile.
6. Specify the outfit (casual, contextual to the scene).
7. Describe the background/setting — make it lived-in and slightly messy.
8. **Add the full imperfection block** — this is non-negotiable. Without it, the output will look too polished.
9. End with negative cues.

### Step 4: Generate

Submit to `fal-ai/nano-banana-2/edit` (or `fal-ai/nano-banana-2` with no references; `nano-banana-pro` / `google/nano-banana-3` variants likewise) with:
- endpoint: `fal-ai/nano-banana-2/edit`
- `prompt`: the composed prompt
- `aspect_ratio`: `9:16`
- `image_urls`: array of all reference URLs (character hero first, then product, then style refs)
- `resolution`: `2K`

Default to **3 variations** so the user can compare. Fire all 3 in sequence with a small delay, then wait for each `request_id` to reach `COMPLETED` (the scripts / connector handle polling).

### Step 5: Present and iterate

1. Download all variations from the result `images[].url` into the session outputs folder.
2. **Open them for the user** using `open <path>` (macOS).
3. QA each for anatomy issues (hands holding the product are the most common problem area).
4. Present as a numbered list.
5. Ask user which they prefer, or if they want adjustments.

## Scene suggestions

When the user doesn't specify a scene, rotate through these for variety:

| Scene | Background cues | Outfit suggestion |
|-------|----------------|-------------------|
| **Living room couch** | Throw pillows, houseplants, warm lamp, slightly messy | Oversized hoodie or loungewear |
| **Bedroom** | Bed with rumpled sheets, nightstand, fairy lights | Tank top, casual tee |
| **Car** | Leather seats, sunroof visible, buildings through window | Sweater, jacket |
| **Kitchen** | Counter, coffee mug, morning light through window | Robe, casual tee |
| **Bathroom mirror** | Mirror selfie, bathroom counter, towels | Getting-ready outfit |
| **Outdoor cafe** | Table, coffee cup, street in background | Casual date outfit |
| **Desk/office** | Laptop, notebook, desk lamp | Work-from-home casual |

## Style folder system

Style references live in `references/aesthetics/{style}/`. Each folder should contain 3-5 images that define the visual language.

### Available styles (add more by creating new folders with reference images)

| Folder | Vibe | When to use |
|--------|------|-------------|
| `ugc-selfie/` | iPhone selfie, casual, authentic, imperfect | Product reviews, "OMG you guys" moments, talking to camera |
| `cinematic/` | Moody lighting, shallow DOF, film grain | Brand storytelling, premium product launches |
| `lifestyle/` | Outdoor, natural light, aspirational but real | Wellness, fitness, food & drink brands |
| `editorial/` | High contrast, fashion magazine, posed | Fashion, beauty, luxury brands |

To add a new style: create the folder, drop in 3-5 reference images, and the agent will automatically use them when you ask for that style.

## Cost estimate

```
3 variations × Nano Banana 2 (2K) ≈ 3 × $0.08 = ~$0.24 (estimate)
```

Plus any retries for QA issues. Show cost and get confirmation before generating.

## Common issues and fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| Image looks too polished/professional | Missing imperfection block | Add ALL imperfection cues — don't skip any |
| Character face doesn't match | Too many style references diluting identity | Reduce style refs to 2, keep character hero first |
| Product is unrecognizable | Text on product garbled (common AI limitation) | Describe the product visually in the prompt (color, shape, size) rather than relying on text |
| Hands look wrong | AI hand generation is imperfect | Add "naturally gripping the can/bottle, anatomically correct hand with five fingers" to prompt; regenerate if needed |
| Background too clean | Default AI behavior | Explicitly describe mess: "cluttered coffee table, stacked books, charging cable visible" |

## Combining with video

Once the user approves a UGC still, feed its URL (fal result URLs work directly) into a video model.

### Veo 3.1 (RECOMMENDED for UGC stills → video)

Veo 3.1's image-anchored endpoints preserve the starting frame, so the approved face / pose / scene / product placement carry into the video.

1. Use the approved still's URL (the fal result URL, or upload the local file).
2. Submit to one of:
   - `fal-ai/veo3.1/image-to-video` with `image_url: "<still_url>"` (the still is the first frame), or
   - `fal-ai/veo3.1/reference-to-video` with `image_urls: ["<still_url>"]` (subject consistency), or
   - `fal-ai/veo3.1/first-last-frame-to-video` with `first_frame_url` + `last_frame_url` for an explicit end frame.
   - `/fast` variants (e.g. `fal-ai/veo3.1/fast/image-to-video`) cost less per second.
   - `prompt`: dialogue + motion cues
   - `aspect_ratio`: `9:16`
   - `resolution`: default `720p` — 4K and 1080p show no visible quality difference for UGC-style content and produce 3-8x larger files. Use `1080p` only if the user specifically requests higher resolution.
3. **Human motion cues (CRITICAL):** Always include at least 3-4 natural movement cues in the prompt. Without these, the video will look like a frozen mannequin staring at camera. Pick from:
   - Eye behavior: "briefly breaks eye contact, glances down at the product, then looks back at camera"
   - Head/face: "slight head tilts while talking, nods along with own words, raises eyebrows for emphasis"
   - Body: "shifts weight, leans toward camera for emphasis, adjusts grip on the product"
   - Scene motion: "takes a small step, turns the product to show another angle"
4. **ALWAYS end prompt with:** `"No subtitles, no captions, no text overlays."`
5. Wait for `COMPLETED`; the video is `video.url` in the result.
6. See [ugc-selfie-style.md](ugc-selfie-style.md) for full UGC video prompting formula and cue library.

### Seedance 2.5 (longer UGC clips; replaces Sora 2, which is retired on fal)

`bytedance/seedance-2.5/us/image-to-video` treats the image as the starting frame, but has more motion freedom than Veo's reference mode, so the face and scene can drift a bit more.

**Use Seedance 2.5 when:**
- You need longer duration (up to 30s) and can tolerate some drift from the still
- You want multi-reference control (`/reference-to-video` with `image_urls`, cited as `@Image1`, `@Image2`)

Route: `bytedance/seedance-2.5/us/image-to-video` with `image_url: "<still_url>"` (optional `end_image_url`), `duration` `"auto"` or `"4"`–`"30"`.
