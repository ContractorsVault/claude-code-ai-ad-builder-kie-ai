# fal.ai Video + Image — Agent Skill Pack

Create AI marketing videos and images through [fal.ai](https://fal.ai), driven by AI agents in **Claude Code** or **Cursor**. Covers **Seedance 2.5** (flagship video, plus Flash), **Veo 3.1** (text, image, first/last-frame and reference modes, plus Fast and Lite), **Kling 3.0**, **Nano Banana 2 / Pro / 3**, and **GPT Image 2.6** ("ChatGPT Image"). It also ships a 37-template static Meta image-ad library and pipelines for **Pixar-style** and **claymation** animated ads.

> This repo ran on KIE.ai until 2026-12-10. Everything now goes through fal. Docs under `shared/` are synced from upstream and still describe KIE endpoints; the agent translates them using *Shared skills on fal* in `skills/fal-external-api/SKILL.md`.

**Key fal characteristics to know upfront:**
- **Queue-based.** Each request goes to `https://queue.fal.run/{endpoint_id}` and returns a `request_id` plus status and result URLs. The scripts wait for you. Webhooks are optional (`--webhook-url`).
- **Local files just work.** Reference images (and videos or audio) on disk are uploaded to fal's CDN automatically, so there's nothing to host. Uploaded files can be opened by anyone who has the link.
- **Two ways to call it.** Use the **fal MCP connector** if it's connected in your Claude session, or the **repo scripts** with `FAL_KEY` in `.env`.

## Prerequisites

The agent and the basic workflows (image generation, video generation) need only **Python 3.10+** and a fal API key. Some multi-step pipelines need a few extra CLI tools:

| Tool | Required for | Install (macOS) |
|---|---|---|
| **Python 3.10+** | Everything (the generators are stdlib-only — no pip install) | preinstalled or `brew install python@3.12` |
| **`ffmpeg`** | Pixar-style ad, claymation ad, caption-video, clone-ad (stitching, frame extraction) | `brew install ffmpeg` |
| **`jq`** | Some shared bash helpers | `brew install jq` |
| **Node.js + `npx hyperframes`** | Caption burn-in workflow | `brew install node` |
| **`whisper`** Python package | Caption transcription, video analysis | `pip install openai-whisper` |
| **`meta-ad-builder` deps** | Publishing to the Meta Marketing API | `pip install -r shared/skills/meta-ad-builder/scripts/requirements.txt` |

Linux users: `apt install ffmpeg jq nodejs python3`. Windows users: WSL2 is recommended, because the shell scripts assume bash.

## Get started (5 minutes)

### 1. Clone this repo

```bash
git clone https://github.com/krusemediallc/claude-code-ai-ad-builder-kie-ai.git
cd claude-code-ai-ad-builder-kie-ai
```

### 2. Run setup

```bash
./scripts/setup.sh
```

This will:
- Ask for your **fal API key** (create one at [fal.ai/dashboard/keys](https://fal.ai/dashboard/keys) with the "API" scope)
- Save it in `.env` (never committed to git)
- Verify your connection to fal (`./scripts/check-fal-env.sh`)
- Create your personal `MASTER_CONTEXT.md` workspace file
- Sync skills to `.claude/skills/` and `.cursor/skills/`

If the fal MCP connector is connected in Claude, the agent can use it without a key. The key is still needed for the batch scripts.

### 3. Open in your AI editor

**Claude Code:** Open the folder. A `SessionStart` hook prints an orientation banner. (The banner comes from upstream and only knows to look for the old KIE key, so it may say no API key is set. Run `./scripts/check-fal-env.sh` to check the real setup.)

**Cursor:** Open the folder. Skills are exposed at `.cursor/skills/`.

### 4. Start creating

The agent handles API calls, waiting for results, prompt engineering, file organization, and cost confirmation. Workflows are grouped by what you want to make.

---

### 🎬 Seedance 2.5 videos (the flagship — start here)

Seedance 2.5 makes 4–30s clips with native audio. It works from text, from an image (`image-to-video`), or from several references (`reference-to-video` with images, video and audio, cited as `@Image1`, `@Video1`, `@Audio1`). Five prompt formulas ship with the skill. The templates target 15s clips by default:

| Shape | Example ask | Formula |
|---|---|---|
| UGC selfie-style product review | "Make a 12-second Seedance UGC video — woman in a kitchen, holding the product" | `skills/fal-external-api/prompting/prompt-library/seedance-2-ugc.md` |
| Premium product reveal (no person) | "Premium reveal of [product] — dark void, text narrative" | `.../seedance-2-premium-reveal.md` |
| Product hero with elemental effects | "Seedance product hero — water splash, mist, slow rotation" | `.../seedance-2-product-hero.md` |
| Studio lookbook with voiceover | "Studio lookbook of [product] — multi-look, with voiceover script" | `.../seedance-2-studio-lookbook.md` |
| Feature walkthrough demo | "Seedance feature walkthrough — fast-paced, show off [features]" | `.../seedance-2-feature-walkthrough.md` |

**Endpoints:** `bytedance/seedance-2.5/us/{text-to-video,image-to-video,reference-to-video}`. A cheaper Flash tier is listed in `skills/fal-external-api/reference.md`.

---

### 🎬 Other video models

#### Veo 3.1

> "Animate this Nano Banana still into a Veo video with dialogue"
> "Transition from this still to this still"
> "Generate a pure Veo video of [scene]"

| Mode | Endpoint | Inputs |
|---|---|---|
| Text-to-video | `fal-ai/veo3.1` | `prompt` |
| Image-to-video | `fal-ai/veo3.1/image-to-video` | `image_url` |
| First + last frame | `fal-ai/veo3.1/first-last-frame-to-video` | `first_frame_url`, `last_frame_url` |
| Reference (subject consistency) | `fal-ai/veo3.1/reference-to-video` | `image_urls` |

Every mode also has `/fast` and `/lite` variants. Durations are 4s, 6s or 8s, and the aspect ratio is `16:9` or `9:16`. The agent confirms dialogue separately before generating (the mandatory dialogue gate).

#### Kling 3.0 (b-roll / scene)

> "Make a 5-second Kling b-roll clip of [scene]"

The endpoints are `fal-ai/kling-video/v3/pro/{text-to-video,image-to-video}`, with a `standard` tier too. Clips run 3–15s. Image-to-video takes `start_image_url` and, optionally, `end_image_url`.

#### Sora 2 — retired on fal

Sora 2 is no longer available on fal. Ask for Seedance 2.5, which runs up to 30s, or Veo 3.1 instead. The Sora prompt guide stays in the library because its prompting advice still applies to the other models.

---

### 🖼️ Image generation (Nano Banana + GPT Image)

#### Create a new AI influencer (10-image character sheet)

> "Create a new AI influencer — 22-year-old college student with freckles, golden-hour kitchen lighting"

This runs in two passes:
1. Nano Banana generates a front-facing hero portrait, and you approve it.
2. Nine more angles are generated with the hero as the reference.

All 10 images are saved to `references/influencers/`. A GPT Image variant lives in `character-sheet-gpt-image-2.md`.

#### UGC product selfie still

> "Generate a UGC selfie of Sofia holding [product] in her bedroom"

This combines your character's hero image, a product photo and style references from `references/aesthetics/ugc-selfie/` into an authentic-looking iPhone selfie frame through Nano Banana 2.

#### Product showcase still → video

> "AI person holding [product] talking about [feature]"

Nano Banana 2 generates a still of the person with your product. Once you approve it, the still goes into Veo 3.1 (`image-to-video` or `reference-to-video`) or Seedance 2.5 `image-to-video`.

#### Recreate an influencer from a reference photo

> "Recreate this influencer's look from this reference photo"

Nano Banana 2 generates a still from the reference. Once you approve it, Veo 3.1 or Seedance 2.5 turns it into video.

#### Nano Banana model choice

| Model | Endpoint | Use |
|---|---|---|
| **Nano Banana 2** (default) | `fal-ai/nano-banana-2` (+ `/edit` with references) | Standard; 0.5K–4K |
| **Nano Banana Pro** | `fal-ai/nano-banana-pro` (+ `/edit`) | Premium quality; locks character identity more tightly |
| **Nano Banana 3** | `google/nano-banana-3` (+ `/edit`) | Newest; up to 8K |

References (up to 14) go to the `/edit` endpoint in `image_urls`. The scripts choose `/edit` automatically when you pass references.

---

### 📸 Static Meta image ad creative (37-template library)

> "Make me an Apple Notes-style ad for my product" / "Generate a Forbes editorial ad" / "Clone this comparison-table ad as a template"

A family of skills for static Meta image ads, built on a shared library of **37 validated prompt templates**. Examples include Apple Notes lists, editorial heroes, fake Google searches, comparison tables, sticky-note flatlays, Slack threads, ChatGPT conversations, iMessage screenshots and magazine covers.

- **`chatgpt-image-ad`** handles typography-heavy and UI-mimicry creatives on GPT Image 2.6 (`openai/gpt-image-2.6/flare/text-to-image`, or `/flare/edit` with up to 16 references). It supports any aspect ratio, including `4:5` and `9:16`.
- **`nano-banana-image-ad`** handles photoreal, lifestyle and multi-reference creatives on Nano Banana 2, Pro or 3, across the full Meta set of aspect ratios.
- **`image-ad-clone`** reverse-engineers an existing ad (from a file or URL) into a new library entry. It works with either generator: you pick one at Phase 1, and can cross-check against the other at Phase 8.

The output is image files. Pair them with the `meta-ad-builder` skill to publish them as paused Meta ads. **Read `shared/skills/image-ad-prompting/OVERVIEW.md` first.**

---

### 🎞️ Multi-step animated ad pipelines

#### Pixar-style 3D animated ad / Claymation ad

> "Make a Pixar-style ad for [product] — anthropomorphized mascot, 8-beat story arc"
> "Make a claymation ad — sculpted plasticine characters, narrator-driven"

These pipelines run in four steps:
1. Lock the cast sheet.
2. Make GPT Image storyboard stills one at a time, using the previous frame as a reference to keep characters consistent.
3. Turn each beat into video with Seedance 2.5 `image-to-video`.
4. Stitch with ffmpeg and burn in captions.

The recipes are in `shared/skills/pixar-style-ad/` and `shared/skills/claymation-ad/`. Their bash helpers still call KIE, so the agent runs each beat through `fal_api.py run` (or the connector) instead.

#### YouTube thumbnails (5 CTR formulas)

> "Generate 10 thumbnail variants for this video about prompt engineering"

The `generate-youtube-thumbnail` skill covers five formulas: peace-sign branding, real-vs-AI comparison, terminal flow, reaction shock, and before/after split. It keeps your likeness consistent with 5+ face references (local files are fine) and fires batches in parallel on Nano Banana 2. See `skills/generate-youtube-thumbnail/`.

#### Burn captions onto a finished video

> "Add captions to this MP4"

This is a local post-production step with no API call. Whisper transcribes the audio, HyperFrames renders captions over a chroma key, and ffmpeg overlays them. See `shared/skills/caption-video/prompting/guide.md`.

---

### 🔄 Reverse-engineer existing creative

- **Analyze a reference video into a Seedance template:** `skills/fal-external-api/prompting/analyze-video/`
- **Clone an existing video ad for a different product:** `skills/fal-external-api/prompting/clone-ad/` (analyze → adapt → generate on Seedance 2.5)
- **Clone a static image ad into the prompt library:** the `image-ad-clone` skill

---

### 📤 Publish creatives as paused Meta ads

> "Publish this approved creative as a paused Meta ad in my account"

The `meta-ad-builder` skill (in `shared/skills/`) uploads a finished creative through the Meta Marketing API. Every ad it creates is PAUSED, so nothing goes live until you launch it yourself. It can also pull your top ads and competitor ads for research. It authenticates with the `META_*` keys in `.env`.

## What's in the box

| Path | What it does |
|------|-------------|
| `skills/fal-external-api/` | **The core skill.** fal model map, queue and upload reference, generic runner (`scripts/fal_api.py`), per-model prompt libraries, and the analyze-video and clone-ad sub-workflows. |
| `skills/generate-youtube-thumbnail/` | YouTube thumbnail formulas with parallel batch generation on Nano Banana 2. |
| `skills/chatgpt-image-ad/` | Static Meta image ads on GPT Image 2.6 (typography / UI mimicry). |
| `skills/nano-banana-image-ad/` | Static Meta image ads on Nano Banana 2 / Pro / 3 (photoreal / lifestyle). |
| `skills/image-ad-clone/` | Reverse-engineer an existing ad into a reusable library entry, on either backend. |
| `shared/skills/…` | Upstream-synced shared recipes (image-ad library, Pixar, claymation, captions, meta-ad-builder). Don't edit them here. |
| `MASTER_CONTEXT.template.md` | Template for your workspace context (USD model costs, brand voice, learnings). |
| `.env` | Your API keys (created by setup, never committed). |
| `scripts/setup.sh` | One-time setup. |
| `scripts/check-fal-env.sh` | Tests fal connectivity with your key. |
| `scripts/sync-skill.sh` | Copies skill edits to `.claude/` and `.cursor/`. |
| `logs/fal-api.jsonl` | Append-only log of every generation: endpoint, request ID, status, settings, and output count. No keys or full prompts are stored. See `logs/README.md`. `logs/kie-api.jsonl` holds the pre-migration history. |
| `references/` | Drop reference images here (influencers, products, aesthetics). |
| `outputs/` | Per-session download folders. |

## Your API key

`FAL_KEY` lives in `.env` and is sent as `Authorization: Key $FAL_KEY`. You paste it once during setup and never need to paste it into chat. Create keys at **[fal.ai/dashboard/keys](https://fal.ai/dashboard/keys)**.

For Meta-ad publishing you'll also need `META_ACCESS_TOKEN` and `META_AD_ACCOUNT_ID` in `.env`. `.env.example` has placeholder lines for them.

## Costs

Before every generation the agent shows a **USD estimate** and waits for you to confirm. Estimates come from the connector's `estimate_cost` or the *Model costs* table in `MASTER_CONTEXT.md`. Approximate list prices as of 2026-12-10:

| Model | Price |
|---|---|
| Nano Banana 2 | ~$0.08 / image |
| Nano Banana Pro | ~$0.15 / image |
| Veo 3.1 / Veo 3.1 Fast | ~$0.40 / s, ~$0.15 / s |
| Kling 3.0 Pro | ~$0.14 / s |
| Seedance 2.5 / Flash | ~$0.0214 / ~$0.014 per 1K video tokens |
| Nano Banana 3, GPT Image 2.6 | Variable; use `estimate_cost` |

Prices change, so check [fal.ai/pricing](https://fal.ai/pricing). Exact charges appear at [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing).

## Project memory

`MASTER_CONTEXT.md` is your workspace's living memory. The agent reads it at the start of every session and writes learnings back. It holds model costs, confirmed endpoints, default model choices, brand voice, fal API learnings, and a changelog.

## Editing skills

Each skill's canonical source lives in `skills/<name>/`. After editing a file there, run:

```bash
./scripts/sync-skill.sh
```

This copies your changes to `.claude/skills/` and `.cursor/skills/`.

## Staying current

- At the start of every Claude Code session, the `check-context.sh` hook runs `git fetch` and tells you if upstream has new commits.
- To pull updates: run `git pull origin main`. If you have local changes, use `git stash && git pull && git stash pop`.
- Your `.env`, `MASTER_CONTEXT.md`, `references/` and `outputs/` survive updates.

## Security

- `.env` and `MASTER_CONTEXT.md` are gitignored, so they are never committed.
- Logs never store keys, headers or full prompt text.
- Files uploaded as references go to fal's CDN, where anyone with the link can open them. Don't upload anything private without thinking about that.
- Never paste API keys in GitHub issues or public chats.
- Every Meta ad created through `meta-ad-builder` starts **PAUSED**.

## Vendor prompting guides

| Model | Guide |
|-------|--------|
| Seedance 2.5 | Summarized in `skills/fal-external-api/prompting/prompt-library/seedance-2.md` |
| Veo 3.1 | [Google Cloud — Veo 3.1](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1) |
| Kling 3.0 | [Kling — user guide](https://kling.ai/quickstart/klingai-video-3-model-user-guide) |
| Nano Banana | [Google Cloud — Nano Banana](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana) |
| GPT Image | Summarized in `shared/skills/chatgpt-image-ad/prompting/guide.md` |

## API docs

- **fal docs:** [docs.fal.ai](https://docs.fal.ai)
- **Models:** [fal.ai/models](https://fal.ai/models)
- **Pricing:** [fal.ai/pricing](https://fal.ai/pricing)
- **Usage and billing:** [fal.ai/dashboard/usage-billing](https://fal.ai/dashboard/usage-billing)

## Other AI assistants (Manus, Copilot, etc.)

Point your assistant at [AGENTS.md](AGENTS.md), `MASTER_CONTEXT.md` and the skill paths in `skills/` and `shared/skills/`.
