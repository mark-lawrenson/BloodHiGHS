#!/usr/bin/env bash
# audit.sh: what the compiler lets pass. A function can provide itself a permit, and std.perf reads the clock without a
# capability. Lists every place in the kernel that does, and fails if there is one that isn't expected.
cd "$(dirname "$0")/.."
found=$(grep -nE 'provide \{|std\.perf\.|BLOOD_|@overflow' kernel/*.blood | grep -v '_tests.blood' | sed -E 's/:[0-9]+: */: /')
expected='kernel/kernel.blood: provide { std.mem.Arena } {
kernel/kernel.blood: let end = provide { Limits.NoCutoff } {
kernel/primal.blood: provide { Limits.Sharp(tolerance) } {'
[ "$found" = "$expected" ] && echo "audit: ok" || { diff <(echo "$expected") <(echo "$found"); exit 1; }
