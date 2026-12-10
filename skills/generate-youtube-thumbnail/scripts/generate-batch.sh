#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Reusable YouTube thumbnail batch generator (Nano Banana 2 via fal.ai)
#
# This is a TEMPLATE. Copy to scripts/generate-thumbnails-vN.sh and customize:
#   1. Fill COMMON_REFS with reference images — local file paths OR public URLs.
#      Local files are uploaded to fal's CDN once, up front.
#   2. Replace PROMPTS array with your composed prompts.
#   3. Run: bash scripts/generate-thumbnails-vN.sh > output/run.log 2>&1 &
#   4. Monitor: tail -F output/run.log | grep -E "DONE|FAILED|request_id"
#
# Each prompt is handed to skills/nano-banana-image-ad/scripts/generate_image.py,
# which submits to fal's queue (fal-ai/nano-banana-2/edit when refs are given),
# polls, downloads, and appends to logs/fal-api.jsonl.
#   - MODEL=nano-banana-pro (or nano-banana-3) bash ...   for hero shots
#   - RESOLUTION=4K bash ...                               for max detail (costs more)
#
# Requires: .env with FAL_KEY, Python 3 (stdlib only), bash 3.2+.
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail
cd "$(dirname "$0")/.."

# ─── CONFIG ─────────────────────────────────────────────────────────────────
GEN="skills/nano-banana-image-ad/scripts/generate_image.py"
FAL="skills/fal-external-api/scripts/fal_api.py"
MODEL="${MODEL:-nano-banana-2}"
RESOLUTION="${RESOLUTION:-2K}"
ASPECT="16:9"
STAGGER="${STAGGER:-0.3}"         # seconds between fires; raise if you see 429s
OUTPUT_DIR="${OUTPUT_BASE:-output}/thumbnails-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$OUTPUT_DIR"

# ─── REFERENCE IMAGES ───────────────────────────────────────────────────────
# Local paths or https URLs. Aim for 5+ face references for good likeness.
# Up to 14 total.
declare -a COMMON_REFS=(
  "references/influencers/me/headshot.jpg"
  "references/influencers/me/three-quarter.jpg"
  "references/influencers/me/close-up.jpg"
  "references/influencers/me/smile.jpg"
  "references/influencers/me/neutral.jpg"
  "references/logos/brand-1.png"
  "references/logos/brand-2.png"
  # Add product photos, comparison material, etc. as needed (max 14 total)
)

# Resolve every reference to a URL once (upload local files; check URLs are reachable).
# Stop the whole batch on any failure — one bad reference ruins a whole variation.
declare -a REF_ARGS=()
for ref in "${COMMON_REFS[@]}"; do
  if [[ "$ref" == http://* || "$ref" == https://* ]]; then
    code=$(curl -sS -I -o /dev/null -w "%{http_code}" "$ref" || echo "000")
    if [[ "$code" != 2* && "$code" != 3* ]]; then
      echo "UNREACHABLE ($code): $ref" >&2
      exit 1
    fi
    url="$ref"
  else
    [[ -f "$ref" ]] || { echo "MISSING FILE: $ref" >&2; exit 1; }
    url=$(python3 "$FAL" upload "$ref")
  fi
  REF_ARGS+=(--image-url "$url")
done

# ─── HELPERS ────────────────────────────────────────────────────────────────
generate_one() {
  local idx=$1 prompt=$2
  echo "[#$idx] Submitting (model=$MODEL, res=$RESOLUTION)..."
  if python3 "$GEN" --prompt "$prompt" --aspect-ratio "$ASPECT" --model "$MODEL" \
       --resolution "$RESOLUTION" --allow-chrome --skip-url-check \
       --out "$OUTPUT_DIR/$idx" "${REF_ARGS[@]}" > "$OUTPUT_DIR/${idx}_result.jsonl"; then
    echo "[#$idx] DONE -> $OUTPUT_DIR/$idx/"
    return 0
  fi
  echo "[#$idx] FAILED (see log above)"
  return 1
}

# Try once, then retry once after 15s.
run_with_retry() {
  generate_one "$1" "$2" || {
    echo "[#$1] Retrying after 15s..."
    sleep 15
    generate_one "$1" "$2" || { echo "[#$1] Failed twice — giving up"; touch "$OUTPUT_DIR/${1}_failed"; }
  }
}

# ─── PROMPTS ────────────────────────────────────────────────────────────────
# Define your prompts here. Each entry generates one thumbnail.
# See ../prompting/guide.md and ../prompting/formulas.md for templates.

declare -a PROMPTS=(

# Example 1 — Peace-sign / branding formula
"YouTube thumbnail, 16:9 landscape. CRITICAL CHARACTER LIKENESS: The subject is the exact same person shown in ALL the face reference photos. Match his face EXACTLY: [DESCRIBE FEATURES]. Maintain the exact same facial proportions, eye shape, beard style, and skin tone as the reference photos. Do not generalize — this is a specific real person and his exact likeness must be preserved. He is wearing [CLOTHING]. The shot is a tight head-and-shoulders crop with his face large and prominent, filling the central 50 percent of the frame. NO HANDS VISIBLE. Just head and upper shoulders, facing camera. Expression: wide excited open-mouth smile showing teeth, eyebrows raised in genuine excitement, eyes wide. To his LEFT side at chest level is a large rounded-square app icon containing [LOGO 1 DESCRIPTION] — use the [LOGO 1] reference exactly. To his RIGHT side at chest level is a large rounded-square app icon containing [LOGO 2 DESCRIPTION] — use the [LOGO 2] reference exactly. Across the very top of the frame in massive bold yellow block letters with a thick black outline reads [TITLE]. Background: dark navy gradient with subtle blue glow. Style: clean high-impact YouTube thumbnail. Avoid: distorted face, hands visible, peace signs, generic face, blurry logos, illegible text."

# Add more prompts here, one per array entry
)

# ─── EXECUTION ──────────────────────────────────────────────────────────────

echo "═══════════════════════════════════════"
echo "Generating ${#PROMPTS[@]} thumbnails in parallel..."
echo "Model: $MODEL ($RESOLUTION)  Refs: ${#COMMON_REFS[@]}"
echo "Output: $OUTPUT_DIR"
echo "═══════════════════════════════════════"

for i in "${!PROMPTS[@]}"; do
  idx=$((i + 1))
  run_with_retry "$idx" "${PROMPTS[$i]}" &
  sleep "$STAGGER"
done

wait

echo "═══════════════════════════════════════"
echo "DONE. Results in: $OUTPUT_DIR"
DOWNLOADED=$(find "$OUTPUT_DIR" -mindepth 2 -type f \( -name "*.png" -o -name "*.jpg" -o -name "*.jpeg" -o -name "*.webp" \) | wc -l | tr -d ' ')
ERRORS=$(ls "$OUTPUT_DIR"/*_failed 2>/dev/null | wc -l | tr -d ' ')
echo "$DOWNLOADED downloaded, $ERRORS failed"
echo "Exact charges: https://fal.ai/dashboard/usage-billing"
echo "═══════════════════════════════════════"
open "$OUTPUT_DIR" 2>/dev/null || true
