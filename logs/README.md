# Generation logs

This directory contains **append-only logs** of every generation request the agent makes. They power cost estimates over time and give you a locally searchable history independent of the [fal dashboard](https://fal.ai/dashboard/usage-billing).

## Files

- **`fal-api.jsonl`** — current log (fal.ai). One JSON object per line, appended when a request finishes (completed or error). The repo scripts (`fal_api.py`, the image-ad generators, the thumbnail batch) write it automatically. For runs made through the fal MCP connector, the agent appends the entry itself.
- **`kie-api.jsonl`** — history from before the 2026-12-10 move to fal (KIE.ai). Read-only.

## Entry schema (`fal-api.jsonl`)

```json
{
  "timestamp": "2026-12-10T19:18:24.611+00:00",
  "endpoint": "fal-ai/nano-banana-2/edit",
  "requestId": "764cabcf-…",
  "request": {
    "promptWordCount": 142,
    "aspect_ratio": "4:5",
    "resolution": "2K",
    "num_images": 1,
    "output_format": "png",
    "image_urlsCount": 3
  },
  "response": {
    "status": "completed",
    "resultCount": 1,
    "width": 1632,
    "height": 2048,
    "generationTimeSec": 14.2,
    "folderName": "outputs/2026-12-10-ugc-batch",
    "costUsd": null
  }
}
```

Notes:

- `endpoint` is the full fal endpoint id — the key for grouping cost history.
- `requestId` cross-references the request in the fal dashboard.
- `request` holds config only: prompts as a word count, reference URLs as counts (`<field>Count`), single URLs as `"<url>"`.
- `costUsd` is optional; fill it in from `estimate_cost` or the dashboard when known.
- Failed requests have `"status": "error"` and an `error` message.

## How the agent uses this file

- **Before a new generation:** look for entries with the same `endpoint` and similar config and use real recorded costs for the estimate.
- **When pricing patterns emerge:** record them in `MASTER_CONTEXT.md` → *Model costs*.

## What NOT to log

Logs are **not gitignored** — cost history is useful across sessions. To keep them safe to share:

- **Never log API keys** or `Authorization` headers.
- **Never log full prompt text** (store a word count).
- **Never log private reference URLs or result URLs** (store a count) — this repo is public, and result links would expose unreleased creatives.
