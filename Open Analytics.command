#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
# Finder often starts without the shell's nvm PATH.
for bin in "$HOME"/.nvm/versions/node/*/bin(N/om); do
  if [[ -x "$bin/vercel" && -x "$bin/node" ]]; then
    export PATH="$bin:$PATH"
    break
  fi
done
if [[ "${1:-}" == "--summary" ]]; then
  exec node scripts/analytics.mjs --summary
fi
exec node scripts/analytics.mjs
