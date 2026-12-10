## This repo specifically

- **API:** fal.ai (queue: `https://queue.fal.run/{endpoint_id}`). Migrated from KIE.ai on 2026-12-10; docs under `shared/` still describe KIE endpoints — translate them with *Shared skills on fal* in `skills/fal-external-api/SKILL.md`.
- **Auth:** `Authorization: Key $FAL_KEY` (or the fal MCP connector when connected).
- **Skills:**
  - `fal-external-api` — main API reference (model map, queue, uploads, costs) + `scripts/fal_api.py` generic runner / uploader.
  - `generate-youtube-thumbnail` — YouTube thumbnail batch workflow on Nano Banana 2.
  - **Image-ad ecosystem** (3 skills + shared template library) — see [shared/skills/image-ad-prompting/OVERVIEW.md](shared/skills/image-ad-prompting/OVERVIEW.md):
    - `chatgpt-image-ad` — GPT Image 2.6 on fal (`openai/gpt-image-2.6/flare/*`) for typography / UI-mimicry creatives.
    - `nano-banana-image-ad` — Nano Banana 2 / Pro / 3 on fal for photoreal / lifestyle creatives.
    - `image-ad-clone` — reverse-engineers existing ads into reusable templates (asks which backend at Phase 1; optionally cross-validates at Phase 8).
- **Setup check:** `./scripts/check-fal-env.sh`.
- **Reference images:** local files are uploaded to fal's CDN automatically; URLs also work.
- **Logging:** Every generation is logged to `logs/fal-api.jsonl` (schema in `logs/README.md`).
- **Dashboards:** [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing) · [fal.ai/dashboard/keys](https://fal.ai/dashboard/keys) · [fal.ai/pricing](https://fal.ai/pricing) · [fal.ai/models](https://fal.ai/models).
