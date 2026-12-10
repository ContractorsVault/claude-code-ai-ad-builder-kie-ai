# Sora 2 — prompt craft (Sora 2 is retired on fal.ai)

**Status:** fal no longer serves Sora 2 (`fal-ai/sora-2/*` is deprecated). When a user asks for Sora, say so and offer **Seedance 2.5** (closest feel, up to 30s, native audio — see [seedance-2.md](seedance-2.md)) or **Veo 3.1** ([veo-3-1.md](veo-3-1.md)).
**Vendor guide (still useful for craft):** [OpenAI — Sora 2 prompting guide](https://developers.openai.com/cookbook/examples/sora/sora2_prompting_guide)

The prompt structure below transfers well to Seedance 2.5 and Veo 3.1 — keep using it.

| Sora 2 use case | Use on fal instead |
|-----------------|--------------------|
| Text → video | `bytedance/seedance-2.5/us/text-to-video` (or `fal-ai/veo3.1`) |
| Text → video, Pro tier | `bytedance/seedance-2.5/us/text-to-video` at `1080p` |
| Image → video (starting frame) / "remix" from a frame | `bytedance/seedance-2.5/us/image-to-video` (`image_url`) or `fal-ai/veo3.1/image-to-video` |

## Checklist (after reading the vendor guide)

- [ ] Clear subject and setting; camera behavior described (not just "cinematic").
- [ ] Motion: what moves, what stays stable across the clip.
- [ ] Lighting and style named explicitly if important.
- [ ] If anchoring on an image, describe how the motion should relate to that starting frame.

## Template

```text
{{HOOK_OPEN}}. {{SUBJECT}} in {{SETTING}}. Camera: {{CAMERA_MOVE}}. Lighting: {{LIGHTING}}. Style: {{STYLE}}. Audio mood: {{AUDIO_MOOD}}. End on {{ENDING_IMAGE}}.
```

## Example

```text
A skincare founder holds the bottle to camera in a bright bathroom, morning light through blinds. Slow push-in, shallow depth of field. Warm, trustworthy, no medical claims. Soft upbeat ambient. End on product and smile.
```

## Request body on fal (Seedance 2.5 equivalent)

```json
{
  "prompt": "...",
  "aspect_ratio": "9:16",
  "duration": "12",
  "resolution": "720p"
}
```

POST to `bytedance/seedance-2.5/us/text-to-video`; for a starting frame use `/image-to-video` and add `"image_url"`. Output: `video.url`. See [reference.md](../../reference.md).
