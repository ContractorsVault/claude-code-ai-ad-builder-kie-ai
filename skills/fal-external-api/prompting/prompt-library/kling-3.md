# Kling 3.0 — prompts for fal.ai

**Vendor guide:** [Kling — video model user guide](https://kling.ai/quickstart/klingai-video-3-model-user-guide)

## fal endpoints

- Text → video: `fal-ai/kling-video/v3/pro/text-to-video` (cheaper: `.../v3/standard/text-to-video`)
- Image → video: `fal-ai/kling-video/v3/pro/image-to-video` — `start_image_url` (required), optional `end_image_url`, and `elements` (characters/objects cited as `@Element1`).

Local images can be uploaded first (`fal_api.py upload`, or `"@path"` inside `fal_api.py run --input`).

## Checklist (from Kling guide habits)

- [ ] Subject, environment, and **motion path** described clearly.
- [ ] Separate **style** vs **content** when the guide recommends it.
- [ ] If using a reference or starting frame, say how the motion should treat it.

## Template

```text
{{SUBJECT}}. {{ACTION_MOTION}}. Environment: {{ENV}}. Camera: {{CAM}}. Mood: {{MOOD}}. Avoid: {{NEGATIVE}}.
```

## Example

```text
Coffee pours in slow motion into a ceramic mug on a wooden counter, steam rising. Soft window light, shallow depth of field, calm ASMR pacing. No text overlays.
```

## Typical fal body (image → video)

```json
{
  "prompt": "...",
  "start_image_url": "https://v3b.fal.media/files/…/start-frame.jpg",
  "duration": "10",
  "generate_audio": true,
  "negative_prompt": "blur, distort, and low quality"
}
```

- `duration`: `"3"`…`"15"` seconds. `aspect_ratio` (`16:9`/`9:16`/`1:1`) applies to text-to-video; image-to-video follows the start image.
- `multi_prompt`: list of `{prompt, duration}` shots for multi-shot clips (instead of `prompt`).
- Native audio is on by default (English/Chinese speech).

Output: `video.url`. See [reference.md](../../reference.md) for the full field list.
