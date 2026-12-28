#!/usr/bin/env bash
# save.sh MESSAGE: compare on everything, then commit and back up
(./cmp.sh /tmp/s/*.bin; ./cmp.sh /tmp/rec/*.bin) > /tmp/cmpall.txt 2>&1
bad=$(grep -vc ' same ' /tmp/cmpall.txt); echo "files $(wc -l < /tmp/cmpall.txt), differing $bad, requests $(awk '{s+=$3}END{print s}' /tmp/cmpall.txt)"
[ "$bad" = 0 ] || { grep -v ' same ' /tmp/cmpall.txt | head; exit 1; }
git add -A && git commit -qm "$1" && git bundle create -q /home/user/workspace/repo/.amp/in/orb-backup/blood-port/blood-port.bundle --all && git log --oneline | head -1
