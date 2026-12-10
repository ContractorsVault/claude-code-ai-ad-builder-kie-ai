#!/usr/bin/env python3
"""
Minimal stdlib client for the fal.ai queue API, plus a generic CLI.

Used as a library by the image-ad generators (chatgpt-image-ad,
nano-banana-image-ad) and the thumbnail batch script, and runnable on its
own for any fal model (video, image, audio):

  # any endpoint, JSON input, wait for the result, download outputs
  python3 skills/fal-external-api/scripts/fal_api.py run fal-ai/veo3.1 \
      --input '{"prompt": "...", "aspect_ratio": "9:16", "duration": "8s"}' \
      --out outputs/2026-12-10-ugc

  # local files are uploaded to fal's CDN automatically: put @path in the JSON
  python3 skills/fal-external-api/scripts/fal_api.py run bytedance/seedance-2.5/us/image-to-video \
      --input '{"prompt": "...", "image_url": "@references/products/bottle.png"}'

  # upload a file and print its CDN URL
  python3 skills/fal-external-api/scripts/fal_api.py upload references/products/bottle.png

  # check that FAL_KEY works (no generation, no charge)
  python3 skills/fal-external-api/scripts/fal_api.py check

Auth: FAL_KEY from .env or the shell, sent as `Authorization: Key $FAL_KEY`.

Queue protocol (https://fal.ai/docs/documentation/model-apis/inference/queue):
  POST https://queue.fal.run/{endpoint_id}           -> request_id, status_url, response_url
  GET  {status_url}                                   -> IN_QUEUE / IN_PROGRESS / COMPLETED
  GET  {response_url}                                 -> model output (or error)

Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

QUEUE_BASE = "https://queue.fal.run"
REST_BASE = "https://rest.fal.ai"
UPLOAD_INITIATE = f"{REST_BASE}/storage/upload/initiate?storage_type=fal-cdn-v3"

LOG_PATH_DEFAULT = Path("logs/fal-api.jsonl")


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


# ── env / auth ────────────────────────────────────────────────────────────────

def load_env(env_path: Path | None) -> dict:
    out: dict[str, str] = {}
    if env_path and env_path.exists():
        for raw in env_path.read_text().splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def get_key(env: dict | None = None) -> str:
    env = env or {}
    key = env.get("FAL_KEY") or os.environ.get("FAL_KEY")
    if not key or key in {"your_key_here", "your_api_key_here"}:
        raise SystemExit(
            "error: FAL_KEY not set. Add it to .env (FAL_KEY=...) or export it. "
            "Create a key at https://fal.ai/dashboard/keys"
        )
    return key


def auth_headers(key: str) -> dict:
    return {
        "Authorization": f"Key {key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


# ── HTTP ──────────────────────────────────────────────────────────────────────

def _request(method: str, url: str, headers: dict, body: bytes | None = None,
             timeout: int = 60, retries: int = 4) -> tuple[int, dict]:
    """JSON request with jittered backoff on 429 / 5xx. Returns (status, json)."""
    attempt = 0
    while True:
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8") or "{}"
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                delay = (2 ** attempt) + random.uniform(0, 1)
                log(f"  HTTP {e.code} on {url.split('?')[0]} — retrying in {delay:.1f}s")
                time.sleep(delay)
                attempt += 1
                continue
            raise RuntimeError(f"HTTP {e.code} on {url}: {err_body}") from e


def http_download(url: str, dest: Path, timeout: int = 300) -> None:
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "fal-api-client/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, dest.open("wb") as out:
        while chunk := resp.read(64 * 1024):
            out.write(chunk)


def http_head_url(url: str, timeout: int = 10) -> int:
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return 0


# ── uploads ───────────────────────────────────────────────────────────────────

def upload_file(path: Path, key: str) -> str:
    """Upload a local file to fal's CDN and return its public URL."""
    path = Path(path).expanduser()
    if not path.is_file():
        raise SystemExit(f"error: file not found: {path}")
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    body = json.dumps({"file_name": path.name, "content_type": content_type}).encode()
    _, resp = _request("POST", UPLOAD_INITIATE, auth_headers(key), body)
    upload_url = resp.get("upload_url")
    file_url = resp.get("file_url")
    if not upload_url or not file_url:
        raise RuntimeError(f"upload initiate returned no upload_url/file_url: {resp}")
    put = urllib.request.Request(
        upload_url, data=path.read_bytes(), method="PUT",
        headers={"Content-Type": content_type},
    )
    with urllib.request.urlopen(put, timeout=300) as r:
        if r.status >= 300:
            raise RuntimeError(f"upload PUT failed: HTTP {r.status}")
    log(f"  uploaded {path.name} -> {file_url}")
    return file_url


def resolve_ref(ref: str, key: str, check_reachable: bool = True) -> str:
    """Return a URL for a reference: http(s)/data URLs pass through, local paths are uploaded."""
    if ref.startswith(("http://", "https://")):
        if check_reachable:
            code = http_head_url(ref)
            if code and code >= 400:
                raise SystemExit(f"error: reference URL not reachable (HTTP {code}): {ref}")
        return ref
    if ref.startswith("data:"):
        return ref
    return upload_file(Path(ref), key)


def resolve_at_paths(obj, key: str):
    """Recursively replace "@local/path" strings in an input payload with uploaded CDN URLs."""
    if isinstance(obj, dict):
        return {k: resolve_at_paths(v, key) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_at_paths(v, key) for v in obj]
    if isinstance(obj, str) and obj.startswith("@") and len(obj) > 1:
        candidate = obj[1:]
        # Prompts may start with Seedance tokens like "@Image1 ..." — only treat
        # whitespace-free strings as file paths.
        if not any(c.isspace() for c in candidate):
            if Path(candidate).is_file():
                return upload_file(Path(candidate), key)
            if "/" in candidate or "." in candidate:
                raise SystemExit(f"File not found for @-reference: {candidate}")
    return obj


# ── queue ─────────────────────────────────────────────────────────────────────

def submit(endpoint_id: str, payload: dict, key: str, webhook_url: str | None = None) -> dict:
    url = f"{QUEUE_BASE}/{endpoint_id.strip('/')}"
    if webhook_url:
        url += "?" + urllib.parse.urlencode({"fal_webhook": webhook_url})
    _, resp = _request("POST", url, auth_headers(key), json.dumps(payload).encode())
    if not resp.get("request_id"):
        raise RuntimeError(f"submit returned no request_id: {resp}")
    return resp


def wait(handle: dict, key: str, endpoint_id: str, poll_s: float = 3.0,
         timeout_s: float = 900.0, label: str = "") -> dict:
    """Poll a submitted request until COMPLETED, then return the model output."""
    rid = handle["request_id"]
    app = "/".join(endpoint_id.strip("/").split("/")[:2])
    status_url = handle.get("status_url") or f"{QUEUE_BASE}/{app}/requests/{rid}/status"
    response_url = handle.get("response_url") or f"{QUEUE_BASE}/{app}/requests/{rid}"
    headers = auth_headers(key)
    deadline = time.monotonic() + timeout_s
    last = None
    tag = label or rid[:8]
    while time.monotonic() < deadline:
        _, st = _request("GET", status_url, headers)
        status = st.get("status")
        if status != last:
            extra = f" (queue position {st['queue_position']})" if status == "IN_QUEUE" and "queue_position" in st else ""
            log(f"  [{tag}] {status}{extra}")
            last = status
        if status == "COMPLETED":
            if st.get("error"):
                raise RuntimeError(f"request failed: {st.get('error_type')}: {st['error']}")
            _, result = _request("GET", response_url, headers)
            if isinstance(result, dict) and result.get("detail") and not (result.get("images") or result.get("video")):
                raise RuntimeError(f"request failed: {result['detail']}")
            return result
        time.sleep(poll_s)
    raise TimeoutError(f"request {rid} did not complete in {timeout_s:.0f}s (keep the id to check later)")


def run(endpoint_id: str, payload: dict, key: str, **kw) -> tuple[dict, dict]:
    handle = submit(endpoint_id, payload, key, webhook_url=kw.pop("webhook_url", None))
    return handle, wait(handle, key, endpoint_id, **kw)


def output_urls(result: dict) -> list[str]:
    """Pull media URLs out of a fal output (images[], image, video, audio, ...)."""
    urls: list[str] = []
    for field in ("images", "videos", "audios"):
        for item in result.get(field) or []:
            u = item.get("url") if isinstance(item, dict) else item
            if u:
                urls.append(u)
    for field in ("image", "video", "audio", "audio_file", "model_mesh"):
        item = result.get(field)
        if isinstance(item, dict) and item.get("url"):
            urls.append(item["url"])
    return urls


# ── logging (logs/fal-api.jsonl) ──────────────────────────────────────────────

def append_log(entry: dict, log_path: Path = LOG_PATH_DEFAULT) -> None:
    """Append one line to the generation log. Never pass keys, full prompts or private URLs."""
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **entry}
        with log_path.open("a") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:  # noqa: BLE001
        log(f"warn: could not write log: {e}")


def summarize_request(payload: dict) -> dict:
    """Loggable summary of an input payload: config only, prompt as word count, URLs as counts."""
    out: dict = {}
    for k, v in payload.items():
        if k in ("prompt", "negative_prompt", "system_prompt"):
            out[f"{k}WordCount"] = len(str(v).split())
        elif isinstance(v, list) and v and all(isinstance(x, str) and x.startswith(("http", "data:")) for x in v):
            out[f"{k}Count"] = len(v)
        elif isinstance(v, str) and v.startswith(("http", "data:")):
            out[k] = "<url>"
        elif isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
    return out


# ── CLI ───────────────────────────────────────────────────────────────────────

def _cli() -> int:
    p = argparse.ArgumentParser(description="fal.ai queue client")
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="Submit to an endpoint, wait, download outputs.")
    r.add_argument("endpoint_id")
    r.add_argument("--input", required=True,
                   help="JSON object, or @file.json. Strings like \"@path/to/file.png\" are uploaded.")
    r.add_argument("--out", type=Path, default=None, help="Download outputs to this folder.")
    r.add_argument("--name", default="output", help="Base filename for downloads.")
    r.add_argument("--timeout", type=float, default=1800.0)
    r.add_argument("--webhook-url", default=None)
    r.add_argument("--no-log", action="store_true")

    u = sub.add_parser("upload", help="Upload local files; print CDN URLs.")
    u.add_argument("paths", nargs="+")

    sub.add_parser("check", help="Verify FAL_KEY (no generation).")

    a = p.parse_args()
    env = load_env(a.env_file)
    key = get_key(env)

    if a.cmd == "check":
        # Ask fal storage for an upload slot: needs a valid key, uploads nothing, bills nothing.
        body = json.dumps({"file_name": "key-check.txt", "content_type": "text/plain"}).encode()
        req = urllib.request.Request(
            UPLOAD_INITIATE, data=body, method="POST",
            headers={**auth_headers(key), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                print(f"POST rest.fal.ai/storage/upload/initiate → HTTP {resp.status}")
        except urllib.error.HTTPError as e:
            print(f"Auth check failed (HTTP {e.code}). Check FAL_KEY in .env.", file=sys.stderr)
            return 1
        print("OK — fal key accepted.")
        return 0

    if a.cmd == "upload":
        for pth in a.paths:
            print(upload_file(Path(pth), key))
        return 0

    raw = a.input
    if raw.startswith("@") and raw.endswith(".json"):
        raw = Path(raw[1:]).read_text()
    payload = resolve_at_paths(json.loads(raw), key)
    started = time.monotonic()
    log(f"submitting to {a.endpoint_id}…")
    handle = submit(a.endpoint_id, payload, key, webhook_url=a.webhook_url)
    log(f"  request_id={handle['request_id']}")
    entry = {"endpoint": a.endpoint_id, "requestId": handle["request_id"],
             "request": summarize_request(payload)}
    try:
        result = wait(handle, key, a.endpoint_id, timeout_s=a.timeout)
    except Exception as e:  # noqa: BLE001
        if not a.no_log:
            append_log({**entry, "response": {"status": "error", "error": str(e)[:500]}})
        raise
    urls = output_urls(result)
    files = []
    if a.out and urls:
        a.out.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        for i, u in enumerate(urls, 1):
            ext = Path(urllib.parse.urlparse(u).path).suffix or ".bin"
            dest = a.out / f"{ts}-{a.name}-{i}{ext}"
            http_download(u, dest)
            files.append(str(dest))
            log(f"  downloaded -> {dest}")
    if not a.no_log:
        append_log({**entry, "response": {
            "status": "completed", "resultCount": len(urls),
            "generationTimeSec": round(time.monotonic() - started, 1),
            "folderName": str(a.out) if a.out else None}})
    print(json.dumps({"request_id": handle["request_id"], "urls": urls, "files": files,
                      "result": result}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
