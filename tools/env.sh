# Where the tools find and leave things. Set HIGHS to a checkout of the fork at t53a, and HIGHS_BUILD to a CMake build
# directory of it (HConfig.h). The rest is optional.
export WORK=${WORK:-/tmp/highs-blood} BLOOD_CC=${BLOOD_CC:-clang-19}
export BIN=${BIN:-$WORK/bin} SESSIONS=${SESSIONS:-$WORK/sessions} RECORDINGS=${RECORDINGS:-$WORK/recordings}
mkdir -p "$BIN" "$SESSIONS" "$RECORDINGS"
cd "$(dirname "${BASH_SOURCE[0]}")/.."
