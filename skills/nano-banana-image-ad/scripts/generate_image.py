#!/usr/bin/env python3
"""
Generate one or more standalone Meta ad creatives with the Nano Banana family
(Google Gemini image models) on fal.ai.

  --model nano-banana-2    (default)  fal-ai/nano-banana-2        | fal-ai/nano-banana-2/edit
  --model nano-banana-pro             fal-ai/nano-banana-pro      | fal-ai/nano-banana-pro/edit
  --model nano-banana-3               google/nano-banana-3        | google/nano-banana-3/edit

The text-to-image endpoint is used when there are no reference images; the
/edit endpoint is used whenever references or a source image are given.

Brand contract: this script refuses any model outside the Nano Banana family.
The sibling `chatgpt-image-ad/scripts/generate_image.py` handles ChatGPT Image.

References: pass public URLs OR local file paths to --image-url / --source-url.
Local files are uploaded to fal's CDN automatically.

Modes:
  --mode image       (default) text-to-image, optionally with --image-url
                     references for style/subject/character grounding (max 14).
  --mode image_edit  edits --source-url (required) using --prompt;
                     --image-url adds further references.

Output contract:
  stdout: one JSON object per successfully generated variant, one per line
  stderr: human-readable progress + errors
  exit:   0 if at least one variant succeeded; 1 if all failed; 2 on bad args.

Every request is appended to logs/fal-api.jsonl. Stdlib only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fal-external-api" / "scripts"))
import fal_api  # noqa: E402
from image_ad_common import apply_suffixes, finish, log, run_variants  # noqa: E402

ALLOWED_RATIOS = {"1:1", "4:5", "5:4", "2:3", "3:2", "9:16", "16:9", "3:4", "4:3", "21:9"}
ALLOWED_MODES = {"image", "image_edit"}
MODELS = {
    "nano-banana-2": ("fal-ai/nano-banana-2", "fal-ai/nano-banana-2/edit", {"0.5K", "1K", "2K", "4K"}),
    "nano-banana-pro": ("fal-ai/nano-banana-pro", "fal-ai/nano-banana-pro/edit", {"1K", "2K", "4K"}),
    "nano-banana-3": ("google/nano-banana-3", "google/nano-banana-3/edit", {"1K", "2K", "4K", "8K"}),
}
DEFAULT_MODEL = "nano-banana-2"
DEFAULT_RESOLUTION = "2K"  # 1K at 4:5 / 9:16 lands below the 1024px floor on the short side
MAX_REFS = 14


def main() -> int:
    p = argparse.ArgumentParser(
        description="Generate Nano Banana image(s) via fal.ai. Defaults to nano-banana-2.",
    )
    p.add_argument("--prompt", required=True, help="Image prompt (post-rewrite).")
    p.add_argument("--mode", default="image", choices=sorted(ALLOWED_MODES),
                   help="image (default) or image_edit (edit --source-url).")
    p.add_argument("--aspect-ratio", choices=sorted(ALLOWED_RATIOS),
                   help="Required for --mode image. Ignored for image_edit (keeps source ratio).")
    p.add_argument("--n", type=int, default=1, help="Variant count, 1-5.")
    p.add_argument("--out", type=Path, default=Path("./generated"), help="Output directory.")
    p.add_argument("--image-url", "--image", action="append", default=[], metavar="URL_OR_PATH",
                   help=f"Reference image: public URL or local file (uploaded). Repeatable, max {MAX_REFS}.")
    p.add_argument("--source-url", "--source", metavar="URL_OR_PATH",
                   help="Source image to edit (URL or local file). Required for --mode image_edit.")
    p.add_argument("--model", default=DEFAULT_MODEL, choices=sorted(MODELS),
                   help=f"Nano Banana variant. Default {DEFAULT_MODEL}.")
    p.add_argument("--resolution", default=DEFAULT_RESOLUTION,
                   help=f"Output resolution tier (default {DEFAULT_RESOLUTION}). Higher costs more.")
    p.add_argument("--output-format", default="png", choices=["png", "jpeg", "webp"])
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--env-file", type=Path, default=Path(".env"), help="Path to .env (default ./.env).")
    p.add_argument("--webhook-url", "--callback-url", default=None,
                   help="Optional: fal POSTs the result here too. Polling still runs.")
    p.add_argument("--allow-chrome", action="store_true")
    p.add_argument("--no-safe-zone", action="store_true")
    p.add_argument("--skip-url-check", action="store_true",
                   help="Skip the HEAD probe on reference URLs (for hosts that block HEAD).")
    args = p.parse_args()

    t2i, edit, resolutions = MODELS[args.model]
    if args.resolution not in resolutions:
        log(f"error: --resolution for {args.model} must be one of {sorted(resolutions)}")
        return 2
    if not (1 <= args.n <= 5):
        log(f"error: --n must be 1..5 (got {args.n})")
        return 2
    if len(args.image_url) > MAX_REFS:
        log(f"error: too many --image-url ({len(args.image_url)}); Nano Banana cap is {MAX_REFS}")
        return 2
    if args.mode == "image":
        if args.source_url:
            log("error: --source-url is not allowed with --mode image. "
                "Use --image-url for guidance, or switch to --mode image_edit.")
            return 2
        if not args.aspect_ratio:
            log(f"error: --aspect-ratio is required for --mode image. Choose one of {sorted(ALLOWED_RATIOS)}.")
            return 2
    elif not args.source_url:
        log("error: --source-url is required for --mode image_edit.")
        return 2

    key = fal_api.get_key(fal_api.load_env(args.env_file))
    check = not args.skip_url_check
    refs = [fal_api.resolve_ref(r, key, check) for r in args.image_url]
    if args.source_url:
        refs = [fal_api.resolve_ref(args.source_url, key, check)] + refs

    payload: dict = {
        "prompt": apply_suffixes(args.prompt, args.allow_chrome, args.no_safe_zone),
        "num_images": 1,
        "resolution": args.resolution,
        "output_format": args.output_format,
    }
    if args.seed is not None:
        payload["seed"] = args.seed
    if args.mode == "image":
        payload["aspect_ratio"] = args.aspect_ratio
    elif args.aspect_ratio:
        payload["aspect_ratio"] = args.aspect_ratio
    endpoint = edit if refs else t2i
    if refs:
        payload["image_urls"] = refs

    log(f"generating {args.n} variant(s) model={args.model} endpoint={endpoint} mode={args.mode} "
        f"aspect={args.aspect_ratio or 'from-source'} res={args.resolution} "
        f"chrome={'allowed' if args.allow_chrome else 'stripped'} refs={len(refs)} -> {args.out}/")

    results, errors = run_variants(
        args.n, endpoint, payload, key, args.out, args.prompt,
        meta={"model": args.model, "mode": args.mode, "aspect_ratio": args.aspect_ratio,
              "resolution": args.resolution},
        webhook_url=args.webhook_url,
    )
    return finish(results, errors, args.n)


if __name__ == "__main__":
    sys.exit(main())
