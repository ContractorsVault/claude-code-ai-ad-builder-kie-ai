"""
Shared pieces for the image-ad generators (chatgpt-image-ad, nano-banana-image-ad):
the prompt safety suffixes, a stdlib image-dimension probe, and the generic
generate-N-variants loop. Stdlib only.
"""

from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fal_api  # noqa: E402

MIN_DIMENSION = 1024

NO_CHROME_SUFFIX = (
    "\n\n[NO PLATFORM CHROME] Render only the standalone ad creative (the static image uploaded to Meta), "
    "not a screenshot of how it displays in-feed. Exclude: iOS device chrome (status bar, home indicator); "
    "platform brand-row above the ad (avatar + handle + Sponsored / Saved label); post body / caption text; "
    "link-card footer (URL + headline + button); engagement rows (likes / comments / shares counts, "
    "Followed-by, View comments); action buttons (Like / Comment / Share / Save); comment input boxes; "
    "platform tab/nav bars (Instagram, Facebook, Twitter); Story chrome (progress bars, story header, "
    "swipe-up arrows). Just the standalone image."
)

SAFE_ZONE_SUFFIX = (
    "\n\n[EDGE-SAFE] All text, headlines, CTAs, table headers, sign/board content, product wordmarks, and "
    "key focal subjects must fit within the central 84% of the canvas (~8% padding from every edge). "
    "Backgrounds and divider lines may bleed; text and focal elements may NOT touch or extend off any edge. "
    "If a tall focal subject doesn't fit at the requested aspect ratio, scale it DOWN — never crop a "
    "headline, never let text run off-frame, never cut off the top/bottom of a sign, board, or product."
)

GLYPH_SAFETY_SUFFIX = (
    "\n\n[TEXT FIDELITY] Inside body-text blocks (chat bubbles, message threads, comment text, ChatGPT "
    "responses, dense paragraphs): plain words only — NO emoji, NO unicode glyphs, NO special characters "
    "mid-sentence. Emoji OK in headlines and short large-text positions where the prompt explicitly calls "
    "for them. Render the EXACT count of conversation elements the prompt specifies — do not invent "
    "additional comments, messages, replies, or responses."
)



def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def slugify(text: str, max_len: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len] or "image"


def apply_suffixes(prompt: str, allow_chrome: bool, no_safe_zone: bool) -> str:
    out = prompt
    if not allow_chrome:
        out += NO_CHROME_SUFFIX
    if not no_safe_zone:
        out += SAFE_ZONE_SUFFIX
    return out + GLYPH_SAFETY_SUFFIX


def probe_dimensions(path: Path) -> tuple[int, int]:
    """Return (width, height) for a PNG/JPEG/WebP using stdlib only — cross-platform."""
    try:
        with path.open("rb") as f:
            header = f.read(32)
        if len(header) < 24:
            return 0, 0
        if header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR":
            return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")
        if header[:2] == b"\xff\xd8":
            with path.open("rb") as f:
                data = f.read()
            i = 2
            while i < len(data) - 8:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xD8, 0xD9):
                    i += 2
                    continue
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    h = int.from_bytes(data[i + 5:i + 7], "big")
                    w = int.from_bytes(data[i + 7:i + 9], "big")
                    return w, h
                seg_len = int.from_bytes(data[i + 2:i + 4], "big")
                i += 2 + seg_len
            return 0, 0
        if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
            chunk = header[12:16]
            if chunk == b"VP8X" and len(header) >= 30:
                return int.from_bytes(header[24:27], "little") + 1, int.from_bytes(header[27:30], "little") + 1
            if chunk == b"VP8 ":
                with path.open("rb") as f:
                    data = f.read(40)
                if len(data) >= 30:
                    return (int.from_bytes(data[26:28], "little") & 0x3FFF,
                            int.from_bytes(data[28:30], "little") & 0x3FFF)
            if chunk == b"VP8L":
                with path.open("rb") as f:
                    data = f.read(25)
                if len(data) >= 25 and data[20] == 0x2F:
                    b0, b1, b2, b3 = data[21], data[22], data[23], data[24]
                    w = ((b1 & 0x3F) << 8 | b0) + 1
                    h = ((b3 & 0x0F) << 10 | b2 << 2 | (b1 >> 6)) + 1
                    return w, h
        return 0, 0
    except Exception as e:  # noqa: BLE001
        log(f"warn: could not probe dimensions for {path}: {e}")
        return 0, 0


def run_variants(
    n: int,
    endpoint_id: str,
    payload: dict,
    key: str,
    out_dir: Path,
    prompt: str,
    meta: dict,
    webhook_url: str | None = None,
    timeout_s: float = 600.0,
) -> tuple[list[dict], list[str]]:
    """Fire N identical single-image requests in parallel; download, probe, log each."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = slugify(prompt)

    def one(variant: int) -> dict:
        started = time.monotonic()
        log(f"variant {variant}: submitting to {endpoint_id}…")
        handle = fal_api.submit(endpoint_id, payload, key, webhook_url=webhook_url)
        rid = handle["request_id"]
        log(f"variant {variant}: request_id={rid}")
        entry = {"endpoint": endpoint_id, "requestId": rid,
                 "request": fal_api.summarize_request(payload)}
        try:
            result = fal_api.wait(handle, key, endpoint_id, timeout_s=timeout_s, label=f"v{variant}")
            urls = fal_api.output_urls(result)
            if not urls:
                raise RuntimeError(f"completed but no image URLs in output: {json.dumps(result)[:300]}")
        except Exception as e:  # noqa: BLE001
            fal_api.append_log({**entry, "response": {"status": "error", "error": str(e)[:500]}})
            raise
        ext = Path(urls[0].split("?")[0]).suffix or ".png"
        dest = out_dir / f"{ts}-{slug}-v{variant}{ext}"
        log(f"variant {variant}: downloading -> {dest.name}")
        fal_api.http_download(urls[0], dest)
        w, h = probe_dimensions(dest)
        if w and h and (w < MIN_DIMENSION or h < MIN_DIMENSION):
            log(f"variant {variant}: WARNING image is {w}x{h}, below {MIN_DIMENSION}px floor. "
                "Regenerate at a higher resolution or upscale.")
        fal_api.append_log({**entry, "response": {
            "status": "completed", "resultCount": len(urls[:1]), "width": w, "height": h,
            "generationTimeSec": round(time.monotonic() - started, 1),
            "folderName": str(out_dir)}})
        return {"variant": variant, "path": str(dest), "request_id": rid, "url": urls[0],
                "width": w, "height": h, "prompt": prompt, "endpoint": endpoint_id, **meta}

    results: list[dict] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=n) as ex:
        futs = {ex.submit(one, i): i for i in range(1, n + 1)}
        for fut in as_completed(futs):
            i = futs[fut]
            try:
                results.append(fut.result())
            except Exception as e:  # noqa: BLE001
                errors.append(f"variant {i}: {e}")
                log(f"variant {i}: FAILED — {e}")
    results.sort(key=lambda r: r["variant"])
    return results, errors


def finish(results: list[dict], errors: list[str], n: int) -> int:
    for r in results:
        print(json.dumps(r), flush=True)
    if not results:
        log(f"all {n} variant(s) failed")
        return 1
    log(f"{len(results)}/{n} succeeded" + (f", {len(errors)} failed" if errors else ""))
    return 0
