#!/usr/bin/env bash
# try.sh: build, compare on the generated sessions, and one quick round on ten recordings
export PATH=/home/user/blood:$PATH BLOOD_CC=clang-19
blood build --opt 3 "$@" replay.main -o ~/workspace/bin/blood-replay 2>&1 | grep -v "^ok" && exit 1
./cmp.sh /tmp/s/*.bin | grep -v ' same '
ONLY=${ONLY:-qiu,ran12x21,n7-3,enlight8,mc7,noswot,lectsched-4-obj,blend2,g200x740,aflow40b} python3 time.py /tmp/q.json 1 ~/workspace/bin/cpp-replay ~/workspace/bin/blood-replay
