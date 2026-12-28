#!/usr/bin/env bash
# build.sh: the C++ replay driver, the session generator and the Blood replay. build.sh blood: only the last
. "$(dirname "$0")/env.sh"; set -e
if [ "$1" != blood ]; then
  : "${HIGHS:?a checkout of the fork}" "${HIGHS_BUILD:?its build directory}"
  for t in replay gen; do g++ -std=c++17 -O3 -march=x86-64-v3 -ffp-contract=off -I"$HIGHS/highs" -I"$HIGHS_BUILD" tools/oracle/$t.cpp -o "$BIN/$t"; done
  mv "$BIN/replay" "$BIN/cpp-replay"
fi
blood build --opt 3 replay.main -o "$BIN/blood-replay"
