#!/usr/bin/env bash
# cmp.sh [FILE...]: the first requests at which the kernels differ, and a total. Without files, all sessions and recordings
here=$(pwd); args=(); for f; do args+=("$(realpath "$f")"); done
. "$(dirname "$0")/env.sh"; shopt -s nullglob
[ ${#args[@]} = 0 ] && args=("$SESSIONS"/*.bin "$RECORDINGS"/*.bin)
bad=0; n=0
for f in "${args[@]}"; do
  "$BIN/cpp-replay" "$f" > "$WORK/a"; "$BIN/blood-replay" "$f" > "$WORK/b" 2> "$WORK/err"; s=$?
  n=$((n + $(wc -l < "$WORK/a")))
  if ! cmp -s "$WORK/a" "$WORK/b"; then bad=$((bad+1)); echo "$(basename "$f") DIFFERS, exit $s"; head -c 300 "$WORK/err"; diff "$WORK/a" "$WORK/b" | head -3; fi
done
echo "${#args[@]} files, $n requests, $bad files differ"; [ $bad = 0 ] && [ $n -gt 0 ]
