#!/usr/bin/env bash
# Renders every launch-campaign deliverable from source/campaign.html.
# Needs Google Chrome (or set CHROME=/path/to/chrome).
# Usage: ./build.sh            all deliverables
#        ./build.sh slide-3    one view, written to proofs/
set -euo pipefail

cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
SRC="file://$(pwd)/source/campaign.html"

png() { # <out> <view> <width> <height>
  mkdir -p "$(dirname "$1")"
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --no-first-run \
    --no-default-browser-check --user-data-dir="$(mktemp -d)" \
    --run-all-compositor-stages-before-draw --virtual-time-budget=8000 \
    --force-device-scale-factor=1 --window-size="$3,$4" \
    --screenshot="$1" "$SRC?view=$2" 2>/dev/null
}

if [[ $# -gt 0 ]]; then
  case "$1" in
    story-3*|highlight) png "proofs/$1.png" "$1" 1080 1920 ;;
    highlight-square)   png "proofs/$1.png" "$1" 1080 1080 ;;
    preview)            png "proofs/$1.png" "$1" 2400 1960 ;;
    grid-check)         png "proofs/$1.png" "$1" 2400 1200 ;;
    *)                  png "proofs/$1.png" "$1" 1080 1350 ;;
  esac
  echo "proofs/$1.png"
  exit 0
fi

for n in 1 2 3 4 5 6; do
  png "carousel/slide-0$n.png" "slide-$n" 1080 1350
done
png "story/story-3-free-session.png"            story-3          1080 1920
png "story/story-3-sticker-guide.png"           story-3-guide    1080 1920
png "highlight/6-week-program-cover.png"        highlight        1080 1920
png "highlight/6-week-program-cover-square.png" highlight-square 1080 1080
png "preview/carousel-preview.png"              preview          2400 1960
png "preview/slide-1-grid-crop-check.png"       grid-check       2400 1200

# Instagram recompresses uploads; high-quality JPEG copies upload faster with no visible loss.
for f in carousel/*.png story/story-3-free-session.png highlight/6-week-program-cover.png; do
  sips -s format jpeg -s formatOptions 95 "$f" --out "${f%.png}.jpg" >/dev/null
done

ls -lh carousel story highlight preview
