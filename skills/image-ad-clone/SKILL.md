---
name: image-ad-clone
description: Use when the user wants to reverse-engineer an existing image ad into a reusable prompt template. Validates via fal.ai — picks ChatGPT Image (GPT Image 2.6, the gpt-image-2 successor) or Nano Banana at Phase 1. Triggers on "clone this ad as a template", "reverse engineer this ad", "turn this ad into a prompt", "extract a template", "make this ad reusable", "add to my prompt library", "study this ad and make a template". Input is an EXISTING ad image (local file or URL); does NOT trigger for fresh generation (use chatgpt-image-ad or nano-banana-image-ad).
---

# image-ad-clone (fal.ai)

Take an existing image ad and turn it into a reusable, parameterizable prompt template appended to the shared **image-ad library**. The template is validated by round-tripping through one of this repo's fal image-ad generators — **ChatGPT Image** (typography / UI-mimicry templates) or **Nano Banana** (photoreal / lifestyle / multi-reference templates).

It's backend-agnostic: at Phase 1 the agent asks (or auto-detects from the reference) which backend to validate against, then routes through the matching generator script. The shared docs call the ChatGPT backend **gpt-image-2**; on fal that is GPT Image 2.6 and the same notes apply.

## Read order

1. **This file** — fal generator paths, model-choice decision.
2. **[shared/skills/image-ad-clone/prompting/guide.md](../../shared/skills/image-ad-clone/prompting/guide.md)** — the full model-agnostic 10-phase workflow. (Ignore its KIE endpoint / hosting details — see *Shared skills on fal* in [fal-external-api](../fal-external-api/SKILL.md).)
3. **[shared/skills/image-ad-prompting/prompting/template-format.md](../../shared/skills/image-ad-prompting/prompting/template-format.md)** — entry skeleton.
4. **[shared/skills/image-ad-prompting/prompting/prompt-library.md](../../shared/skills/image-ad-prompting/prompting/prompt-library.md)** — destination for the new entry.

## Hard rules

Inherits all hard rules from the shared guide. Plus per-repo:

7. **Backend is ChatGPT Image (`openai/gpt-image-2.6/*`) OR Nano Banana (`fal-ai/nano-banana-*`, `google/nano-banana-3*`) on fal.** Never uni-1.

## Picking the right backend in Phase 1

**Use `chatgpt-image-ad` when the reference is:**
- Typography-heavy / UI mimicry (Apple Notes lists, fake Google search, fake Slack threads, ChatGPT-conversation ads, iMessage screenshots, comparison tables, AirDrop dialogs, Hinge-style cards, calendar / weather UI, magazine masthead)
- Brutalist / editorial typography heroes
- Dense small text inside UI elements

**Use `nano-banana-image-ad` when the reference is:**
- Photoreal handheld objects (whiteboards, napkins, sticky notes, letter boards, scratch-off tickets)
- Aspirational lifestyle photography (sunset, kitchen at golden hour, OOH / transit)
- Multi-image reference blending (logo + product + style + character)
- Clay / claymation / Pixar-adjacent textures

**If the reference straddles both**, clone twice and ship the template with `Model notes` saying which renders cleaner (offered in Phase 8). If the user names a backend, honor it.

## Dependencies

- gpt-image validation: `skills/chatgpt-image-ad/scripts/generate_image.py`
- Nano Banana validation: `skills/nano-banana-image-ad/scripts/generate_image.py`
- Shared helpers: `skills/fal-external-api/scripts/` (both generators import from it)
- `FAL_KEY` in `.env` (or use the fal MCP connector with the same endpoints)
- Python 3.10+

Fail Phase 1 with a fix-it message if the generators are missing.

## Reference images

The reference ad can be a **local file or a URL** — pass it straight to `--image-url`; local files are uploaded to fal's CDN automatically. Same for the Phase 7 test-brand product photo. (Uploaded files are reachable by link on `*.fal.media`; mention that if the reference is confidential.)

## Aspect ratio mapping

Both backends on fal accept the full Meta ratio set: `1:1`, `4:5`, `5:4`, `2:3`, `3:2`, `9:16`, `16:9`, `3:4`, `4:3`, `21:9`. Match the reference ad's native ratio directly — no fallback mapping needed. (`1.91:1` link ads → use `16:9` or `21:9` and note the choice in the `Aspect ratio:` field.)

When the shared guide or older library entries say gpt-image-2 "only supports 1:1 / 3:2 / 2:3", that was a KIE endpoint limit; it doesn't apply on fal.

## Workflow phases (see shared guide for full detail)

1. **Preflight + model choice.** `FAL_KEY` set (`./scripts/check-fal-env.sh`); both generators present; reference file/URL readable. **Ask which backend to validate against** (or auto-detect).
2. **Visual analysis.** Aspect ratio, format, layout, typography, palette, photography style, every text string verbatim, decorative elements, chrome to strip.
3. **Draft v1 prompt** (brand specifics intact).
4. **Generate with reference** using the matching generator: `--image-url <reference>` and the matched aspect ratio.
5. **Compare and iterate.** Cap 4 iterations.
6. **Generalize into placeholders.**
7. **Test the generalized template** against a DIFFERENT brand.
8. **Cross-model validation (recommended)** through the other backend. Document deltas in `Model notes`.
9. **Document the template** using `template-format.md`.
10. **Save and confirm** — append to `shared/skills/image-ad-prompting/prompting/prompt-library.md`. (That file is upstream-managed: tell the user the new entry must also go upstream or it will be overwritten on the next sync.)

Show a cost estimate before Phase 4 covering the expected iterations (each iteration is one request per variant).

## Iteration directory layout

```
<cwd>/iterations/clone-2026-12-10/
  T40-lifestyle-hero/
    prompt.txt
    v1.png, v2.png, …                # against the source ref (chosen backend)
    test-fill-v1.png, …              # Phase 7 generalization test
    cross-{other-backend}/v1.png     # Phase 8 cross-model validation
    notes.md
```

## See also

- **[shared/skills/image-ad-clone/prompting/guide.md](../../shared/skills/image-ad-clone/prompting/guide.md)** — full 10-phase workflow
- **[shared/skills/image-ad-prompting/OVERVIEW.md](../../shared/skills/image-ad-prompting/OVERVIEW.md)** — ecosystem context
- **[chatgpt-image-ad](../chatgpt-image-ad/SKILL.md)** — GPT Image generator
- **[nano-banana-image-ad](../nano-banana-image-ad/SKILL.md)** — Nano Banana generator
- **[fal-external-api](../fal-external-api/SKILL.md)** — fal conventions
