#!/usr/bin/env python3
"""plant.py: plants one mistake at a time in a copy of the kernel, and says what finds it: the compiler, a trap while it
runs, or only the comparison with C++."""
import os, re, shutil, subprocess, sys, glob
SRC=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK=os.environ.get('WORK','/tmp/highs-blood'); W=WORK+'/plant'
BIN=os.environ.get('BIN',WORK+'/bin'); SESSIONS=os.environ.get('SESSIONS',WORK+'/sessions')
env=dict(os.environ, BLOOD_CC=os.environ.get('BLOOD_CC','clang-19'))
P=[ # name, file, old, new, which occurrence
('vector not given back when infeasible','kernel.blood','                k.put_ray(r, below, rho)\n                k.desk.wipe(move rho)\n','                k.put_ray(r, below, rho)\n'),
('vector used after it was given back','kernel.blood','            k.desk.wipe(move col)\n            k.desk.wipe(move rho)\n            if ups == 0','            k.desk.wipe(move col)\n            col.nz = 0\n            k.desk.wipe(move rho)\n            if ups == 0'),
('row used as a position','kernel.blood','k.home.put(k.inv.row_of.at(np), np)\n        k.places.miss.put(s.r, 0.0)','k.home.put(k.inv.row_of.at(np), np)\n        k.places.miss.put(k.inv.row_of.at(np), 0.0)'),
('variable used as a position','kernel.blood','k.places.weight.put(np, s.weight / (s.alpha * s.alpha))','k.places.weight.put(s.q, s.weight / (s.alpha * s.alpha))'),
('failed refactorisation ignored','kernel.blood','if k.inv.updates.at.len() >= k.max_updates { k.refresh()? }','if k.inv.updates.at.len() >= k.max_updates { k.refresh() }'),
('clock moved without saying so','factor.blood','mut v: nodelp.desk.Loaded, mut seen: f64) needs { Work } {\n    let f = inv.factor\n    let k0 = f.size\n    let dense','mut v: nodelp.desk.Loaded, mut seen: f64) {\n    let f = inv.factor\n    let k0 = f.size\n    let dense'),
('LP changed by a function that reads it','factor.blood','    inv.slacks.start.put(p, inv.slacks.at.len().to_u32())\n    if j.at() < lp.n {','    inv.slacks.start.put(p, inv.slacks.at.len().to_u32())\n    lp.value[0] = 0.0\n    if j.at() < lp.n {'),
('new way to end a solve not handled','effects.blood','    IterationLimit\n    Stopped\n','    IterationLimit\n    Stopped\n    Paused\n'),
('update loop one entry too long','factor.blood','for q in start[e]..start[e + 1] { a[at[q].i] -= val[q] * x }','for q in start[e]..start[e + 1] + 1 { a[at[q].i] -= val[q] * x }'),
('stale snapshot not refused','history.blood','k.history.snaps[to.at].serial != to.serial','false'),
('undone update keeps its slack order','factor.blood','                if order {','                if order && false {'),
('zero not marked in a sparse solve','factor.blood','                a[i.i] = marked(old - val[q] * x)','                a[i.i] = old - val[q] * x'),
('wrong sign of the weight term','kernel.blood','cross: -2.0 / s.alpha','cross: 2.0 / s.alpha'),
('entering variable keeps its old dual','kernel.blood','        k.move_duals(dual_step)\n        k.d.put(q, 0.0)\n        k.d.put(k.places','        k.move_duals(dual_step)\n        k.d.put(k.places'),
('miss of a joined row not cleared','kernel.blood','        k.places.miss.put(s.r, 0.0)\n',''),
('bounds changed without a log','kernel.blood','        k.log_bounds(j)\n        let was_fixed','        let was_fixed'),
]
def run(c,**k): return subprocess.run(c,capture_output=True,text=True,env=env,**k)
if os.path.exists(W): shutil.rmtree(W)
shutil.copytree(SRC,W,ignore=shutil.ignore_patterns('.git'))
files=sorted(glob.glob(SESSIONS+'/*.bin'))
ref={f:run([BIN+'/cpp-replay',f]).stdout for f in files}
for name,f,a,b in P:
    s=open(f'{SRC}/{f}').read()
    if s.count(a)!=1: print(f'?? {name}: pattern found {s.count(a)} times'); continue
    open(f'{W}/{f}','w').write(s.replace(a,b))
    r=run(['blood','build','--opt','3','replay.main','-o',W+'-bin'],cwd=W)
    if r.returncode:
        m=re.search(r'rejected (\w+): ([^\n]*)',r.stdout+r.stderr); how=f'compiler   {m.group(1)}' if m else 'compiler   '+(r.stdout+r.stderr)[:150].replace('\n',' ')
    else:
        trap=diff=0
        for g in files:
            try: x=run([W+'-bin',g],timeout=30)
            except subprocess.TimeoutExpired: diff+=1; continue
            if x.returncode: trap+=1; first=x.stderr.strip().split('\n')[0][:110]
            elif x.stdout!=ref[g]: diff+=1
        how=f'trap       {trap} of {len(files)} sessions, {diff} more differ from C++: {first}' if trap else (f'comparison {diff} of {len(files)} sessions' if diff else 'NOT FOUND')
    print(f'{name:42s} {how}',flush=True)
    shutil.copy(f'{SRC}/{f}',f'{W}/{f}')
