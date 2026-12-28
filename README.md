# The node LP kernel in Blood

A port of `HighsNodeLu.h` and `HighsNodeLp.h` of the fork's t53a (`ed9be652504e49a33009903def85848cb95e6ada`) to
Blood 0.0.25. It returns the same bits as the C++ on all 88,484 requests it was compared on, and takes 1.274 times as
long on one core (exploratory: 59 recordings, 3 rounds, 95% interval 1.236 to 1.308). There is no unsafe code.

    export BLOOD_CC=clang-19
    blood check
    blood test kernel
    tools/audit.sh
    blood build --opt 3 replay.main -o blood-replay

## What the compiler holds the kernel to

| Blood feature | Used for | Mistake that it rules out |
| --- | --- | --- |
| Effects (`needs`) | `Work`, `Halt`, `Trace`, `costs.Shift`, `dice.Chance`, `room.Grow` | code that moves the clock or a cost, draws a random number, logs or grows the factor without saying so |
| Scoped services | `Limits`: dual tolerance and cutoff | a tolerance or cutoff that stays changed after an early exit |
| Linear types | work vectors (`desk.Loaded`), bounds of the auxiliary LP (`bounds.Boxed`), the state of a snapshot (`past.Loan`) | something borrowed and not given back, also on a path that fails |
| Affine sealed tickets | `bounds.Logged`, `past.Kept` | bounds changed without a log, or a basis changed before its snapshot has its copy |
| Types of their own | `Var`, `Row`, `Pos`, `Tolerance`, and `Own` for values in the units of the LP | mixed indices, scaled and unscaled values mixed |
| Arenas | scratch of the duals | a reference to scratch memory that outlives it |
| Package capabilities | `kernel` has none | a kernel that reads a file, the system clock or the environment, or prints |
| Task checks | a kernel belongs to one thread, services aren't shared | data races |

Not ruled out by the compiler:

- Wrong maths. The comparison and the tests find that.
- A function that provides itself a permit, or reads `std.perf.now_ns()`, which needs no capability. `tools/audit.sh` finds both.
- A plain `Vec` made in a solve: Blood has no effect for memory. The test "a warm solve takes no memory" finds it.

| File in `kernel/` | Holds |
| --- | --- |
| `index` | `Var`, `Row` and `Pos`, and `Table`, which only its own kind of index reads |
| `effects`, `limits`, `costs`, `dice`, `room` | the services, and the state that each one guards |
| `bounds`, `past` | bounds with their journal, snapshots, and the tickets of both |
| `desk` | work vectors, as linear values that have to be given back |
| `lp`, `rows` | the scaled LP, and its matrix by row |
| `lu`, `factor`, `weights` | factorisation, solves with updates, edge weights |
| `basis`, `kernel`, `primal`, `history` | pricing and ratio test, the dual simplex, the primal clean-up, going back to a snapshot |

`replay/` is the driver that is compared with C++.

## Compare with C++

`tools/env.sh` says which variables to set. Then:

    tools/build.sh                # needs HIGHS and HIGHS_BUILD
    tools/sessions.sh             # generated requests
    tools/record.sh FILE.mps...   # requests of real solves, optional; needs RECORDER
    tools/cmp.sh                  # bit for bit
    tools/time.py OUT.json 3 BIN/cpp-replay BIN/blood-replay
    tools/plant.py                # plants mistakes one by one and says what finds each

`tools/cc-unchecked.sh` is a diagnostic: as `BLOOD_CC` it drops the bounds and overflow traps, to measure what they cost.
The recordings aren't in the repository; they are 1-thread solves of permitted models, 20 seconds each.

Not ported: the certificate and the hook into the search (`HighsNodeLpHook.h`, `HighsLpProof.h`), `InverseRows`, the
frozen copies for trials ahead, `inverseRow`, `correctDuals`, the byte limit on snapshots and the lane prices of the clock.

Never pass a value and a `mut` borrow of the same value in one call: Blood 0.0.25 evaluates `h(p, g(mut p))` in the wrong
order without a word.

MIT, as HiGHS, from which this is derived.
