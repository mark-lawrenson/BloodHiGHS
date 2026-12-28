#!/usr/bin/env bash
# sessions.sh: generated sessions, 36,800 requests (gen SEED HOOKS STEPS SIZE)
. "$(dirname "$0")/env.sh"
"$BIN/gen" 1 200 40 40 > "$SESSIONS/g1.bin"
for s in {2..13}; do "$BIN/gen" $s 60 40 $(( (s*s*s) % 150 + 8 )) > "$SESSIONS/g$s.bin"; done
