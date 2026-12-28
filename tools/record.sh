#!/usr/bin/env bash
# record.sh FILE.mps...: the node LP requests of 1-thread solves, one recording a model. RECORDER is a highs built with
# oracle/hook.patch applied and oracle/record.h copied to highs/mip/NodeLpRecord.h. Pass permitted models only:
# mip-testbench's `permitted` and toolchain/preflight.sh decide which those are.
. "$(dirname "$0")/env.sh"
echo "threads = 1" > "$WORK/options"
for f; do b=$(basename "$f" .mps)
  NODE_LP_BYTES=8000000 NODE_LP_RECORD="$RECORDINGS/$b.bin" timeout 60 "${RECORDER:?}" --options_file "$WORK/options" --time_limit 20 "$f" > "$RECORDINGS/$b.log" 2>&1
done
