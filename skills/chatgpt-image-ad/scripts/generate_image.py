#!/usr/bin/env python3
"""
Generate one or more standalone Meta ad creatives with OpenAI's ChatGPT Image
model (GPT Image 2.6) on fal.ai.

  --tier flare     (default)  openai/gpt-image-2.6/flare/text-to-image     | .../flare/edit
  --tier sunburst  (premium)  openai/gpt-image-2.6/sunburst/text-to-image  | .../sunburst/edit

The text-to-image endpoint is used when there are no reference images; the
/edit endpoint is used whenever references, a source image or a mask are given.
Override the whole endpoint with --endpoint if fal ships a newer version.

Brand contract: this skill only targets OpenAI GPT Image endpoints. For Nano
Banana, use the sibling nano-banana-image-ad skill.

References: pass public URLs OR local file paths to --image-url / --source-url /
--mask-url. Local files are uploaded to fal's CDN automatically.

Modes:
  --mode image       (default) text-to-image, optionally with --image-url
                     references (max 16).
  --mode image_edit  edits --source-url (required) using --prompt, with an
                     optional --mask-url (white = edit, black = keep).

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

RATIOS = {
    "1:1": (1, 1), "4:5": (4, 5), "5:4": (5, 4), "2:3": (2, 3), "3:2": (3, 2),
    "9:16": (9, 16), "16:9": (16, 9), "3:4": (3, 4), "4:3": (4, 3), "21:9": (21, 9),
}
ALLOWED_MODES = {"image", "image_edit"}
TIERS = {"flare", "sunburst"}
DEFAULT_TIER = "flare"
MODEL_VERSION = "gpt-image-2.6"
MAX_REFS = 16
DEFAULT_LONG_EDGE = 2048


def image_size(ratio: str, long_edge: int) -> dict:
    """Concrete {width,height}: multiples of 16, long edge <= 3840, total pixels in fal's range."""
    w_r, h_r = RATIOS[ratio]
    long_edge = max(1536, min(3840, long_edge // 16 * 16))  # 1536 floor keeps 9:16 / 21:9 above the pixel minimum
    if w_r >= h_r:
        w, h = long_edge, round(long_edge * h_r / w_r / 16) * 16
    else:
        h, w = long_edge, round(long_edge * w_r / h_r / 16) * 16
    if w * h > 8_294_400:  # fal's per-image pixel cap
        scale = (8_294_400 / (w * h)) ** 0.5
        w, h = int(w * scale) // 16 * 16, int(h * scale) // 16 * 16
    return {"width": w, "height": h}


def main() -> int:
    p = argparse.ArgumentParser(
        description=f"Generate ChatGPT Image ({MODEL_VERSION}) image(s) via fal.ai.",
    )
    p.add_argument("--prompt", required=True, help="Image prompt (post-rewrite).")
    p.add_argument("--mode", default="image", choices=sorted(ALLOWED_MODES),
                   help="image (default) or image_edit (use --source-url + optional --mask-url).")
    p.add_argument("--aspect-ratio", choices=sorted(RATIOS),
                   help="Required for --mode image. Optional for image_edit (default: keep source size).")
    p.add_argument("--long-edge", type=int, default=DEFAULT_LONG_EDGE,
                   help=f"Long-edge pixels (default {DEFAULT_LONG_EDGE}, range 1536-3840).")
    p.add_argument("--n", type=int, default=1,
                   help="Variant count (1-5), fired as N parallel single-image requests.")
    p.add_argument("--out", type=Path, default=Path("./generated"), help="Output directory.")
    p.add_argument("--image-url", "--image", action="append", default=[], metavar="URL_OR_PATH",
                   help=f"Reference image: public URL or local file (uploaded). Repeatable, max {MAX_REFS}.")
    p.add_argument("--source-url", "--source", metavar="URL_OR_PATH",
                   help="Source image to edit (URL or local file). Required for --mode image_edit.")
    p.add_argument("--mask-url", "--mask", metavar="URL_OR_PATH",
                   help="Inpainting mask (image_edit only). White = edit, black = keep.")
    p.add_argument("--tier", default=DEFAULT_TIER, choices=sorted(TIERS),
                   help="flare (default, fast) or sunburst (premium detail, slower, pricier).")
    p.add_argument("--quality", default="high", choices=["auto", "low", "medium", "high", "xhigh", "max"])
    p.add_argument("--endpoint", default=None,
                   help="Override the fal endpoint id entirely (e.g. a newer GPT Image version).")
    p.add_argument("--output-format", default="png", choices=["png", "jpeg", "webp"])
    p.add_argument("--env-file", type=Path, default=Path(".env"), help="Path to .env (default ./.env).")
    p.add_argument("--webhook-url", "--callback-url", default=None,
                   help="Optional: fal POSTs the result here too. Polling still runs.")
    p.add_argument("--allow-chrome", action="store_true")
    p.add_argument("--no-safe-zone", action="store_true")
    p.add_argument("--skip-url-check", action="store_true",
                   help="Skip the HEAD probe on reference URLs (for hosts that block HEAD).")
    args = p.parse_args()

    if not (1 <= args.n <= 5):
        log(f"error: --n must be 1..5 (got {args.n})")
        return 2
    if len(args.image_url) + (1 if args.source_url else 0) > MAX_REFS:
        log(f"error: too many reference images; GPT Image edit cap is {MAX_REFS}")
        return 2
    if args.mode == "image":
        if args.source_url or args.mask_url:
            log("error: --source-url / --mask-url need --mode image_edit.")
            return 2
        if not args.aspect_ratio:
            log(f"error: --aspect-ratio is required for --mode image. Choose one of {sorted(RATIOS)}.")
            return 2
    elif not args.source_url:
        log("error: --source-url is required for --mode image_edit.")
        return 2

    key = fal_api.get_key(fal_api.load_env(args.env_file))
    check = not args.skip_url_check
    refs = [fal_api.resolve_ref(r, key, check) for r in args.image_url]
    if args.source_url:
        refs = [fal_api.resolve_ref(args.source_url, key, check)] + refs
    mask = fal_api.resolve_ref(args.mask_url, key, check) if args.mask_url else None

    base = f"openai/{MODEL_VERSION}/{args.tier}"
    endpoint = args.endpoint or (f"{base}/edit" if refs else f"{base}/text-to-image")

    payload: dict = {
        "prompt": apply_suffixes(args.prompt, args.allow_chrome, args.no_safe_zone),
        "num_images": 1,
        "quality": args.quality,
        "output_format": args.output_format,
        "image_size": image_size(args.aspect_ratio, args.long_edge) if args.aspect_ratio else "auto",
    }
    if refs:
        payload["image_urls"] = refs
    if mask:
        payload["mask_url"] = mask

    log(f"generating {args.n} variant(s) endpoint={endpoint} mode={args.mode} "
        f"size={payload['image_size']} chrome={'allowed' if args.allow_chrome else 'stripped'} "
        f"refs={len(refs)} -> {args.out}/")

    results, errors = run_variants(
        args.n, endpoint, payload, key, args.out, args.prompt,
        meta={"model": f"{MODEL_VERSION}-{args.tier}", "mode": args.mode,
              "aspect_ratio": args.aspect_ratio},
        webhook_url=args.webhook_url,
    )
    return finish(results, errors, args.n)


if __name__ == "__main__":
    sys.exit(main())
