#!/usr/bin/env bash
# Build the Jekyll site exactly like GitHub Pages does and serve it locally,
# without installing Ruby on the host.
#
# Why this exists: the repo builds via GitHub Actions, so there's no host
# toolchain. This runs the real `jekyll build` inside a throwaway ruby:3.3
# container with the repo mounted READ-ONLY (so your working tree / Gemfile.lock
# are never touched), copies the repo inside, builds, and drops _site into
# ./.preview (git-ignored). Then it serves it so you can eyeball changes before
# pushing — instead of publishing blind.
#
# Usage:
#   tools/preview.sh                 # build + serve on :8888
#   tools/preview.sh --port 9000     # build + serve on :9000
#   tools/preview.sh --build-only    # build to ./.preview, don't serve
#   tools/preview.sh --no-build      # serve the existing ./.preview as-is
#   tools/preview.sh --host          # build with this Mac's Homebrew Ruby 3.x instead
#                                    # (gems in ./vendor/bundle, git-ignored)
#   tools/preview.sh --future        # include posts dated after today (a post due later)
#
# Served as http://blog.localhost:PORT (any *.localhost name reaches this Mac).
# Then screenshot/inspect any path with tools/shot.py, e.g.:
#   python tools/shot.py http://localhost:8888 /posts/some-post/ /attestq/
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$REPO/.preview"
PORT=8888
DO_BUILD=1
DO_SERVE=1
HOST=0
FUTURE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --port) PORT="$2"; shift 2 ;;
    --build-only) DO_SERVE=0; shift ;;
    --no-build) DO_BUILD=0; shift ;;
    --host) HOST=1; shift ;;
    --future) FUTURE="--future"; shift ;;
    -h|--help) sed -n '2,27p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [[ "$DO_BUILD" == 1 && "$HOST" == 1 ]]; then
  # Chirpy 7.x needs Ruby ~> 3.1; Homebrew's default ruby may be newer, so take a 3.x keg.
  RUBY_BIN=""
  for keg in ruby@3.4 ruby@3.3 ruby@3; do
    if [[ -x "/opt/homebrew/opt/$keg/bin/ruby" ]]; then RUBY_BIN="/opt/homebrew/opt/$keg/bin"; break; fi
  done
  [[ -n "$RUBY_BIN" ]] || { echo "no Ruby 3.x found: brew install ruby@3.4" >&2; exit 1; }
  echo ">> building site with $("$RUBY_BIN/ruby" -v | cut -d' ' -f1-2) on this Mac..."
  cd "$REPO"
  PATH="$RUBY_BIN:$PATH" bundle config set --local path vendor/bundle >/dev/null
  PATH="$RUBY_BIN:$PATH" bundle install --quiet
  PATH="$RUBY_BIN:$PATH" JEKYLL_ENV=production bundle exec jekyll build --quiet $FUTURE -d "$OUT"
  echo ">> built -> $OUT"
elif [[ "$DO_BUILD" == 1 ]]; then
  command -v docker >/dev/null || { echo "docker is required" >&2; exit 1; }
  echo ">> building site in ruby:3.3 (repo mounted read-only)..."
  mkdir -p "$OUT"
  docker run --rm -v "$REPO":/src:ro -v "$OUT":/out ruby:3.3 bash -lc "
    cp -r /src /work && cd /work && rm -rf _site .jekyll-cache vendor &&
    bundle install --quiet &&
    JEKYLL_ENV=production bundle exec jekyll build --quiet $FUTURE &&
    rm -rf /out/* && cp -r _site/* /out/ &&
    chown -R $(id -u):$(id -g) /out"
  echo ">> built -> $OUT"
fi

if [[ "$DO_SERVE" == 1 ]]; then
  echo ">> serving $OUT at http://blog.localhost:$PORT  (Ctrl-C to stop)"
  cd "$OUT" && exec python3 -m http.server "$PORT" --bind 127.0.0.1
fi
