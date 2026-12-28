#!/usr/bin/env bash
# DIAGNOSTIC ONLY. BLOOD_CC wrapper that removes trap calls before `unreachable`, so that clang assumes no check fails.
# STRIP: a regex of the traps to drop. Never ship what it builds.
args=()
for a; do case "$a" in *.ll) t=$(mktemp /tmp/irx-XXXXXX.ll); sed -E "/call void @__blood_trap_($STRIP)\(/d" "$a" > "$t"; args+=("$t");; *) args+=("$a");; esac; done
clang-19 "${args[@]}"; s=$?; rm -f $(printf '%s\n' "${args[@]}" | grep '^/tmp/irx-'); exit $s
