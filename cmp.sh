#!/usr/bin/env bash
# cmp.sh FILE...: the first request at which the kernels differ, or "same"
for f; do
  ~/workspace/bin/cpp-replay $f > /tmp/cmp.cpp; ~/workspace/bin/blood-replay $f > /tmp/cmp.blood 2> /tmp/cmp.err; s=$?
  if cmp -s /tmp/cmp.cpp /tmp/cmp.blood; then echo "$(basename $f) same $(wc -l < /tmp/cmp.cpp) requests"
  else echo "$(basename $f) DIFFER exit $s"; head -c 300 /tmp/cmp.err; diff /tmp/cmp.cpp /tmp/cmp.blood | head -${N:-3}; fi
done
