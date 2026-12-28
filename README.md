# The node LP kernel in Blood

A port of `HighsNodeLu.h` and `HighsNodeLp.h` of the fork's t53a (`ed9be652504e49a33009903def85848cb95e6ada`) to
Blood 0.0.25. It returns the same bits as the C++ on all 88,484 requests it was compared on, and takes 1.265 times as
long on one core (exploratory: 59 recordings, 3 rounds, 95% interval 1.232 to 1.296). There is no unsafe code.

    export BLOOD_CC=clang-19
    blood check
    blood test kernel_tests.blood
    blood build --opt 3 replay.main -o blood-replay

| File | Holds |
| --- | --- |
| `index` | `Var`, `Row` and `Pos`, and `Table`, which only its own kind of index reads |
| `effects` | the services `Work` (the search clock) and `Halt` (stop, time limit), the failures and the ways a solve ends |
| `desk` | work vectors, as linear values that have to be given back |
| `lp`, `rows` | the scaled LP, and its matrix by row |
| `lu`, `factor`, `weights` | factorisation, solves with updates, edge weights |
| `basis`, `kernel`, `primal`, `history` | pricing and ratio test, the dual simplex, the primal clean-up, snapshots |
| `replay/main` | the driver that is compared with C++ |

Not ported: the certificate and the hook into the search (`HighsNodeLpHook.h`, `HighsLpProof.h`), `InverseRows`, the
frozen copies for trials ahead, `inverseRow`, `correctDuals`, the byte limit on snapshots and the lane prices of the clock.

Never pass a value and a `mut` borrow of the same value in one call: Blood 0.0.25 evaluates `h(p, g(mut p))` in the wrong
order without a word.
