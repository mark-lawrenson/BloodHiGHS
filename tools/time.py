#!/usr/bin/env python3
"""time.py OUT ROUNDS BIN_A BIN_B [...]: replays each recording with every build in turn, on one core, and prints the
ratio of times to the first build. Geometric mean over files, bootstrap interval over files."""
import glob, json, math, os, random, subprocess, sys
out, rounds, bins = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
files = sorted(f for f in glob.glob(os.environ.get('RECORDINGS', '/tmp/highs-blood/recordings') + '/*.bin'))
only = os.environ.get('ONLY')
if only: files = [f for f in files if os.path.basename(f)[:-4] in only.split(',')]
t = {}
for r in range(rounds):
    for f in files:
        for b in (bins if r % 2 == 0 else bins[::-1]):
            s = subprocess.run(['taskset', '-c', '2', b, f, '1'], capture_output=True, text=True).stdout.split()
            t.setdefault(f, {}).setdefault(b, []).append((int(s[3]), int(s[5])))
res = {}
for f in files:
    med = {b: sorted(x[0] for x in t[f][b])[rounds // 2] for b in bins}
    res[os.path.basename(f)[:-4]] = {'its': t[f][bins[0]][0][1], **{os.path.basename(b): med[b] / 1e6 for b in bins}}
json.dump(res, open(out, 'w'), indent=1)
base = os.path.basename(bins[0])
use = [k for k in res if res[k][base] >= 5]
for b in bins[1:]:
    n = os.path.basename(b)
    l = [math.log(res[k][n] / res[k][base]) for k in use]
    rnd = random.Random(1)
    bs = sorted(sum(rnd.choices(l, k=len(l))) / len(l) for _ in range(4000))
    tot = sum(res[k][n] for k in use) / sum(res[k][base] for k in use)
    print(f'{n}/{base}: {math.exp(sum(l)/len(l)):.3f} ({math.exp(bs[100]):.3f}-{math.exp(bs[3899]):.3f}) over {len(use)} files, total {tot:.3f}, range {math.exp(min(l)):.2f}-{math.exp(max(l)):.2f}')
