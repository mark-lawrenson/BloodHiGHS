# BloodHiGHS

**Status: experimental, and parked. This is one part of a solver, not a solver.** It can't read a model file or solve a
mixed-integer program. For a solver, use [TurboHiGHS](https://github.com/mark-lawrenson/TurboHiGHS), our C++ fork of
[HiGHS](https://github.com/ERGO-Code/HiGHS).

A mixed-integer solver spends much of its time on linear programs (LPs), one or more at each node of its search tree.
TurboHiGHS has a small dual simplex solver for them, the node LP kernel. This repository has that kernel in
[Blood](https://github.com/anomalyco/blood), a new language, to see which mistakes its compiler can rule out and what that
costs in speed.

| | |
| --- | --- |
| Works | Factorisation, dual simplex, primal clean-up, edge weights and snapshots, in Blood without unsafe code |
| Correctness | The same bits as the C++ kernel on all 88,484 requests compared: 36,800 generated, 51,684 recorded from real solves. That is evidence, not a proof |
| Speed | 1.274 times the time of C++ (95% interval 1.236 to 1.308). Exploratory: 59 recordings, 3 rounds, one core of one machine |
| Not done | It isn't linked into HiGHS, so no full solve has run with it. See [Not ported](#not-ported) |
| Next | Nothing is planned until Blood is more stable, or the kernel gets within 10% of C++ |

It is a port of `HighsNodeLu.h` and `HighsNodeLp.h` at TurboHiGHS commit
[`ed9be65`](https://github.com/mark-lawrenson/TurboHiGHS/tree/ed9be652504e49a33009903def85848cb95e6ada/highs/mip).

## Build and test

You need Linux on x86-64, Clang 19 and [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25). Blood is
pre-alpha and changes without backward compatibility, so other versions may not build this. No other system was tried.

    git clone https://github.com/mark-lawrenson/BloodHiGHS && cd BloodHiGHS
    export BLOOD_CC=clang-19
    blood check
    blood test kernel
    tools/audit.sh
    blood build --opt 3 replay.main -o blood-replay

`blood-replay FILE` solves the LP requests in a file and prints a digest of each answer. The next section makes such files.

## Compare with C++

This needs g++ and CMake too. It builds the C++ kernel, generates 36,800 requests and compares the answers bit for bit.

    git clone https://github.com/mark-lawrenson/TurboHiGHS ../TurboHiGHS
    git -C ../TurboHiGHS checkout ed9be652504e49a33009903def85848cb95e6ada
    cmake -S ../TurboHiGHS -B ../TurboHiGHS/build
    export HIGHS=$(realpath ../TurboHiGHS) HIGHS_BUILD=$(realpath ../TurboHiGHS/build)
    tools/build.sh
    tools/sessions.sh
    tools/cmp.sh

Programs and requests go to `/tmp/highs-blood`; `tools/env.sh` has the variables that change this. The other tools:

- `tools/plant.py` plants 38 mistakes one by one and says what finds each: the compiler, a trap, the comparison, a test or the audit.
- `tools/record.sh FILE.mps...` records the requests of real solves, with a TurboHiGHS that has `tools/oracle/hook.patch`.
- `tools/time.py OUT.json 3 /tmp/highs-blood/bin/cpp-replay /tmp/highs-blood/bin/blood-replay` times both on recordings.
- `tools/cc-unchecked.sh` is a diagnostic: as `BLOOD_CC` it drops the bounds and overflow traps, to measure their cost.

The recordings aren't here. They are from 1-thread solves, 20 seconds each, of models that
[mip-testbench](https://github.com/mark-lawrenson/mip-testbench) permits for development.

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

## Not ported

- The certificate and the hook into the search (`HighsLpProof.h`, `HighsNodeLpHook.h`)
- `InverseRows`, `inverseRow` and `correctDuals`
- The frozen copies for trials ahead
- The byte limit on snapshots
- The lane prices of the clock

## A trap in Blood 0.0.25

Never pass a value and a `mut` borrow of the same value in one call. Blood 0.0.25 evaluates `h(p, g(mut p))` in the wrong
order without a warning.

## Licence and credits

MIT, see [LICENSE](LICENSE). This is derived from HiGHS, copyright (c) 2026 HiGHS, and the LICENSE file is theirs. The main
authors of HiGHS are Julian Hall, Ivet Galabova, Qi Huangfu, Leona Gottwald and Michael Feldmeier. The factorisation
follows their `HFactor`. This port isn't made or endorsed by the HiGHS project; please don't report its faults there.

Most of the code was written by AI agents in [Amp](https://ampcode.com).
