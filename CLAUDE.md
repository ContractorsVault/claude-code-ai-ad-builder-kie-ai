@shared/CLAUDE.md

# fal.ai-specific session rules

- **API:** fal.ai — every image and video generation in this repo goes through fal. Do not call KIE.ai (the repo used it before 2026-12-10; `shared/` docs still describe KIE endpoints — translate them using *Shared skills on fal* in `skills/fal-external-api/SKILL.md`).
- **How to call it:** the fal MCP connector (`mcp__Fal_MCP__*`) when it's connected, otherwise the repo scripts with `FAL_KEY` (`Authorization: Key $FAL_KEY`). Setup check: `./scripts/check-fal-env.sh`.
- **Skills:**
  - `.claude/skills/fal-external-api/SKILL.md` — main API reference (model map: Seedance 2.5 / Veo 3.1 / Kling 3.0 / Nano Banana 2 / Pro / 3 / GPT Image 2.6; queue, uploads, costs). Generic runner: `skills/fal-external-api/scripts/fal_api.py`.
  - `.claude/skills/generate-youtube-thumbnail/SKILL.md` — YouTube thumbnail batch workflow on Nano Banana 2.
  - **Image-ad ecosystem (Meta image creatives):** read `shared/skills/image-ad-prompting/OVERVIEW.md` FIRST. Three skills (`chatgpt-image-ad`, `nano-banana-image-ad`, `image-ad-clone`) + a shared prompt library. The `image-ad-clone` skill asks which backend to validate against at Phase 1. Output is image files; Meta upload is the separate `meta-ad-builder` skill. "gpt-image-2" in the shared docs means GPT Image 2.6 on fal (`openai/gpt-image-2.6/*`).
  - **Sora 2 is retired on fal** — offer Seedance 2.5 or Veo 3.1 instead.
- **Reference images:** local files are fine — the scripts (and the connector's `upload_file`) upload them to fal's CDN. Uploaded files are reachable by link; say so before uploading anything private.
- **Cost disclosure:** Always present totals in USD as **estimates** (connector `estimate_cost`, or *Model costs* in `MASTER_CONTEXT.md`) and wait for confirmation. Exact charges: [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing).
- **Logging:** Every generation is logged to `logs/fal-api.jsonl` (schema in `logs/README.md`). The scripts do it automatically; append an entry yourself for connector runs. `logs/kie-api.jsonl` is the pre-migration history.
- **Rate limits:** fal queues requests; on 429/5xx back off with jitter. Never resubmit a request to recover it — poll the same `request_id`.
- **First-time setup:** If `.env` is missing, run `./scripts/setup.sh`. If `MASTER_CONTEXT.md` is missing, copy `MASTER_CONTEXT.template.md` to `MASTER_CONTEXT.md`.
