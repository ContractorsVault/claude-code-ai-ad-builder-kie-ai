#!/usr/bin/env bash
# Quick check that FAL_KEY works (loads .env if present). Does not print secrets
# and does not run a generation.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
exec python3 skills/fal-external-api/scripts/fal_api.py check
