# Veo 3.1 — prompts for fal.ai

**fal endpoints:** `fal-ai/veo3.1` (text) · `fal-ai/veo3.1/image-to-video` · `fal-ai/veo3.1/first-last-frame-to-video` · `fal-ai/veo3.1/reference-to-video`; cheaper `fal-ai/veo3.1/fast/...`.
**Vendor guide:** [Google Cloud — Ultimate prompting guide for Veo 3.1](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1)

## Checklist

- [ ] Describe scene, action, and **how the shot evolves** over time (first frame → later beats).
- [ ] Specify **style** (film stock, animation, documentary, etc.) if it matters.
- [ ] If anchoring the generation to reference images, pick the right endpoint (see below) and pass the image URL(s) (local files: upload first).
- [ ] **ALWAYS** end the prompt with `"No subtitles, no captions, no text overlays."` — Veo 3.1 sometimes burns subtitles into the video if not explicitly excluded.

## Template

```text
{{OPENING_BEAT}}. {{ACTION_OVER_TIME}}. Setting: {{SETTING}}. Camera: {{CAMERA}}. Style: {{STYLE}}. Lighting: {{LIGHT}}. Optional dialogue: {{DIALOGUE}}.
```

## Example

```text
Wide shot of a city rooftop at golden hour; runner ties shoes, then jogs toward camera as the camera tracks sideways. Documentary handheld feel, warm natural light, subtle film grain. No logos on clothing. No subtitles, no captions, no text overlays.
```

## Picking the endpoint — how fal anchors on images

Each input mode is its own endpoint on fal:

| Endpoint | Image fields | Effect | Notes |
|----------|--------------|--------|-------|
| `fal-ai/veo3.1` | none | Text-only generation | Default when no image context is needed. |
| `fal-ai/veo3.1/image-to-video` | `image_url` | Animates from one start frame | Image should be ≥720p and 16:9 or 9:16 (otherwise cropped). |
| `fal-ai/veo3.1/reference-to-video` | `image_urls` | Video unfolds around reference subjects | Best for keeping a person/product consistent. |
| `fal-ai/veo3.1/first-last-frame-to-video` | `first_frame_url`, `last_frame_url` | Interpolates from the first frame to the last | Use for scripted opening/closing beats. |

## Input fields (fal)

```json
{
  "prompt": "...",
  "first_frame_url": "https://…/start.jpg",
  "last_frame_url": "https://…/end.jpg",
  "aspect_ratio": "9:16",
  "duration": "8s",
  "resolution": "720p",
  "generate_audio": true
}
```

- `prompt` — required (≤20,000 chars).
- `aspect_ratio` — `16:9` or `9:16` (`auto` on image endpoints follows the image).
- `duration` — `4s`, `6s`, or `8s`.
- `resolution` — `720p`, `1080p`, or `4k`.
- `generate_audio` — default `true` (dialogue, SFX). `negative_prompt`, `seed`, `auto_fix` optional.

Output: `video.url`. Run it with `python3 skills/fal-external-api/scripts/fal_api.py run fal-ai/veo3.1/first-last-frame-to-video --input '{...}' --out <dir>` (local frames as `"@path"`).
