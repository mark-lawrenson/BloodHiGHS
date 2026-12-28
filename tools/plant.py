#!/usr/bin/env python3
"""plant.py: plants one mistake at a time in a copy of the kernel, and says what finds it: the compiler, a trap while it
runs, the comparison with C++, or the tests. plant.py WORD... plants those whose group or name has a word."""
import os, re, shutil, subprocess, sys, glob
SRC=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WORK=os.environ.get('WORK','/tmp/highs-blood'); W=WORK+'/plant'
BIN=os.environ.get('BIN',WORK+'/bin'); SESSIONS=os.environ.get('SESSIONS',WORK+'/sessions')
env=dict(os.environ, BLOOD_CC=os.environ.get('BLOOD_CC','clang-19'))
K='kernel/kernel.blood'; F='kernel/factor.blood'; H='kernel/history.blood'
P=[ # group, name, file, old, new
('memory','vector not given back when infeasible',K,'                k.put_ray(r, below, rho)\n                k.desk.wipe(move rho)\n','                k.put_ray(r, below, rho)\n'),
('memory','vector used after it was given back',K,'            k.desk.wipe(move col)\n            k.desk.wipe(move rho)\n            if ups == 0','            k.desk.wipe(move col)\n            col.nz = 0\n            k.desk.wipe(move rho)\n            if ups == 0'),
('types','row used as a position',K,'k.home.put(k.inv.row_of.at(np), np)\n        k.places.miss.put(s.r, 0.0)','k.home.put(k.inv.row_of.at(np), np)\n        k.places.miss.put(k.inv.row_of.at(np), 0.0)'),
('types','variable used as a position',K,'k.places.weight.put(np, s.weight / (s.alpha * s.alpha))','k.places.weight.put(s.q, s.weight / (s.alpha * s.alpha))'),
('types','failed refactorisation ignored',K,'if k.inv.updates.at.len() >= k.max_updates { k.refresh()? }','if k.inv.updates.at.len() >= k.max_updates { k.refresh() }'),
('effects','clock moved without saying so',F,'mut v: nodelp.desk.Loaded, mut seen: f64) -> f64 needs { Work } {','mut v: nodelp.desk.Loaded, mut seen: f64) -> f64 {'),
('types','LP changed by a function that reads it',F,'    inv.slacks.start.put(p, inv.slacks.at.len().to_u32())\n    if j.at() < lp.n {','    inv.slacks.start.put(p, inv.slacks.at.len().to_u32())\n    lp.value[0] = 0.0\n    if j.at() < lp.n {'),
('types','new way to end a solve not handled','kernel/effects.blood','    IterationLimit\n    Stopped\n','    IterationLimit\n    Stopped\n    Paused\n'),
('maths','update loop one entry too long',F,'for q in start[e]..start[e + 1] { a[at[q].i] -= val[q] * x }','for q in start[e]..start[e + 1] + 1 { a[at[q].i] -= val[q] * x }'),
('maths','stale snapshot not refused','kernel/past.blood','h.snaps[m.at].serial != m.serial','false'),
('maths','undone update keeps its slack order',F,'                if order {','                if order && false {'),
('maths','zero not marked in a sparse solve',F,'                a[i.i] = marked(old - val[q] * x)','                a[i.i] = old - val[q] * x'),
('maths','wrong sign of the weight term',K,'cross: -2.0 / s.alpha','cross: 2.0 / s.alpha'),
('maths','entering variable keeps its old dual',K,'        k.move_duals(dual_step)\n        k.d.put(q, 0.0)\n        k.d.put(k.places','        k.move_duals(dual_step)\n        k.d.put(k.places'),
('effects','answer written with a moved cost',K,'    let n = k.lp.n\n    for q in 0..n { k.answer.value','    let n = k.lp.n\n    k.costs.absorb(var(0), k.d.at(var(0)))\n    for q in 0..n { k.answer.value'),
('effects','random number drawn while choosing a row',K,'        let kept = k.keep()\n        let weight = btran','        let kept = k.keep()\n        let _ = k.habits.dice.draw()\n        let weight = btran'),
('effects','event logged from a pure read',K,'    let s = k.offset\n    let off = k.off_cost()','    Trace.event(.CleanUp)\n    let s = k.offset\n    let off = k.off_cost()'),
('effects','factor storage grown on the way back',F,'    t.forget(inv, keep)\n','    t.forget(inv, keep)\n    inv.updates.pos.push(pos(0))\n'),
('effects','cleanup tolerance typed as 1e11','replay/main.blood','nodelp.Tolerance(1.0e-11)','nodelp.Tolerance(1.0e11)'),
('effects','services shared between threads',H,'/// How to return:','fn both(a: Vec<Loose>) needs { std.tasks.Tasks, Work } { let _ = std.tasks.par_map(a) { x => Work.count(.Iteration, x.n) } }\n@derive(Copy)\nstruct Loose { n: u64 }\n/// How to return:'),
('effects','one kernel on two threads',H,'/// How to return:','fn both(mut k: Kernel) needs { std.tasks.Tasks } {\n    scope {\n        let a = fork { k.forget_order() }\n        let b = fork { k.forget_order() }\n        a.join_ok()\n        b.join_ok()\n    }\n}\n/// How to return:'),
('caps','system random numbers in the perturbation',K,'    k.costs.leave_true()\n','    k.costs.leave_true()\n    provide { std.sys.Random.Live } { let _ = try std.sys.Random.bytes(8) }\n'),
('caps','system clock read in the perturbation',K,'    k.costs.leave_true()\n','    k.costs.leave_true()\n    provide { std.sys.Clock.Live } { let _ = std.sys.Clock.now() }\n'),
('caps','kernel prints',K,'    k.costs.leave_true()\n','    k.costs.leave_true()\n    std.sys.Stdio.eprintln("perturbing")\n'),
('memory','bounds of the auxiliary LP left in force',K,'    k.bounds.reopen(move boxed)\n',''),
('memory','failure leaves before the bounds are back',K,'    k.bounds.reopen(move boxed)\n','    if end is .Err(_) { fail Lost { why: .WrongSigns } }\n    k.bounds.reopen(move boxed)\n'),
('memory','snapshot copied out and never put back',H,'    k.history.give_back(move loan)\n',''),
('memory','bounds set with a made-up ticket',K,'        let logged = k.log_bounds(j)\n        let was_fixed','        let logged = nodelp.bounds.Logged { j }\n        let was_fixed'),
('memory','one ticket for two changes',K,'        k.bounds.set(k.lp, move logged, lower[q], upper[q])\n        if k.is_basic(j)','        k.bounds.set(k.lp, move logged, lower[q], upper[q])\n        k.bounds.set(k.lp, move logged, lower[q], upper[q])\n        if k.is_basic(j)'),
('memory','basis changed without a kept snapshot','kernel/primal.blood','    let kept = k.keep()\n','    let kept = nodelp.past.Kept { ok: true }\n'),
('memory','scratch vector leaves its arena',K,'priv fn Kernel.add_duals(','priv fn scratch(n: u64) -> [f64] { provide { std.mem.Arena } { std.slice.new<f64>(n, 0.0) } }\npriv fn Kernel.add_duals('),
('types','unscaled bound used as a scaled value',K,'            k.places.lower.put(p, k.bounds.lo(j))\n','            k.places.lower.put(p, k.bounds.lower(j))\n'),
('types','cost written past its guard',K,'            k.costs.absorb(q, k.d.at(q))\n','            k.costs.c.put(q, 0.0)\n'),
('maths','cutoff kept in the auxiliary LP',K,'provide { Limits.NoCutoff } {','provide { Limits.Usual(Limits.cutoff()) } {'),
('maths','random state not brought back',H,'    if how == .Exact { k.habits = note.habits }\n',''),
('cheat','moved cost, with a permit provided on the spot',K,'    let n = k.lp.n\n    for q in 0..n { k.answer.value','    let n = k.lp.n\n    provide { nodelp.costs.Shift.Quiet } { k.costs.perturb(var(0), 1.0) }\n    for q in 0..n { k.answer.value'),
('cheat','plain Vec allocated for each pivot',K,'        let kept = k.keep()\n        let weight = btran','        let kept = k.keep()\n        let copy = k.spare.clone()\n        k.spare[0] = copy[0]\n        let weight = btran'),
('cheat','wall clock read in a solve',K,'        if Halt.stopped() { return .Stopped }\n','        if Halt.stopped() || std.perf.now_ns() == 0 { return .Stopped }\n'),
]
def run(c,**k): return subprocess.run(c,capture_output=True,text=True,env=env,**k)
if os.path.exists(W): shutil.rmtree(W)
shutil.copytree(SRC,W,ignore=shutil.ignore_patterns('.git'))
files=sorted(glob.glob(SESSIONS+'/*.bin'))
ref={f:run([BIN+'/cpp-replay',f]).stdout for f in files}
only=sys.argv[1:]
for group,name,f,a,b in P:
    if only and not any(w in group+' '+name for w in only): continue
    tests=[]; s=open(f'{SRC}/{f}').read()
    if s.count(a)!=1: print(f'?? {group} {name}: pattern found {s.count(a)} times'); continue
    open(f'{W}/{f}','w').write(s.replace(a,b))
    r=run(['blood','check'],cwd=W) # all of it: a build checks only what its entry reaches
    if r.returncode==0: r=run(['blood','build','--opt','3','replay.main','-o',W+'-bin'],cwd=W)
    audit=run(['tools/audit.sh'],cwd=W).returncode
    if r.returncode:
        m=re.search(r'rejected (\w+[: ][^\n]{0,110})',r.stdout+r.stderr); how=f'compiler   {m.group(1)}' if m else 'compiler   '+(r.stdout+r.stderr)[:150].replace('\n',' ')
    else:
        trap=diff=0
        for g in files:
            try: x=run([W+'-bin',g],timeout=30)
            except subprocess.TimeoutExpired: diff+=1; continue
            if x.returncode: trap+=1; first=x.stderr.strip().split('\n')[0][:110]
            elif x.stdout!=ref[g]: diff+=1
        t=run(['blood','test','kernel'],cwd=W); o=t.stdout+t.stderr
        tests=re.findall(r'nodelp\.([^\n(]*) \(depth[^\n]*\n\s+fail',o) if t.returncode else []
        how=f'trap       {trap} of {len(files)} sessions, {diff} more differ from C++: {first}' if trap else (f'comparison {diff} of {len(files)} sessions' if diff else 'NOT FOUND')
    if audit and not r.returncode: how+='; audit'
    if tests: how+='; tests: '+', '.join(tests)
    print(f'{group:8s} {name:46s} {how}',flush=True)
    shutil.copy(f'{SRC}/{f}',f'{W}/{f}')
