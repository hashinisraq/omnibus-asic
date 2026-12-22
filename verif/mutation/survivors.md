# Surviving mutants (final run)

Final mutation run of the frozen R1c-g RTL: `python3 verif/mutation/mutate.py -j 4 --results
results_final.json` on commit `5a9a017` (WSL, simulation stages), resumed on `3f52833` for the
formal check of the survivors (`verif/baseline/run_mutation_resume.sh`; the RTL is the same in
both commits). Results: [results_final.json](results_final.json); logs and summaries:
[docs/evidence/final/](../../docs/evidence/final/). 200 mutants, fixed sampling seed 2026.

| File | Mutants | Killed | Survived | Invalid |
|---|---|---|---|---|
| pe_engine.v | 150 | 136 | 13 | 1 |
| pe_core.v | 25 | 22 | 2 | 1 |
| pe_host_spi.v | 25 | 25 | 0 | 0 |
| **total** | 200 | 183 | 15 | 2 |

Kill rate over the 198 valid mutants: **92.4 %**. Of the 183 killed, 165 failed stage 1 (fast
subset, 6 random seeds; one of them a simulation hang), 12 failed stage 2 (whole lockstep
suite, 40 random seeds) and 6 host-port mutants passed every simulation and were caught by the
formal proof of `pe_host_spi`.

Invalid: `pe_core.v:88:17` (`<` to `<=` in the generate loop that creates the engines, does not
compile) and `pe_engine.v:722:33` (`gw + 1` to `gw - 1` in the generate loop of the instruction
rows, never finishes elaborating).

Every survivor passes the whole lockstep suite with 40 random seeds **and** every formal proof
(the formal suite is run on each mutated RTL; `compat_equiv` is not counted because it fails on
the unmutated R1c-g design too, the Gate A qualification). Each was then checked by hand: none
changes anything visible outside its module.

| Mutant | Change | Why it has no visible effect |
|---|---|---|
| pe_core.v:207:39 | `glb_rd` uses `!=` | `glb_rd` is not used anywhere (a leftover wire, kept for lint) |
| pe_core.v:305:19 | IRQ loop `iq < N` to `iq <= N` | the extra iteration writes bit N of an N-bit vector, which does not exist and is ignored |
| pe_engine.v:200:54 | CRC width clamp `> 16` to `>= 16` | width 16 maps to 16 either way |
| pe_engine.v:313:47 | `ed_base` default 0 to 1 | the default is used only while `ed_valid` is 0, when `ed_base` is never read |
| pe_engine.v:318:13 | `lc_act` default 0 to 1 | every path that reads `lc_act` (OUT, IN) assigns it first |
| pe_engine.v:319:11 | `lc_l` default 0 to 1 | assigned before every read |
| pe_engine.v:420:83, 487:83 | run counter (STUFF_ANY, IN / OUT): at 15 it drops to 14 instead of staying at 15 | the value after 15 is never used: STUFF_N is at most 15, and at STUFF_N the next bit is a stuff bit that resets the counter (formal stuffing property); with stuffing off the counter is not read |
| pe_engine.v:421:61 | run counter (ones only) `(run == 15) ? 15` to `(run == 14) ? 15`: no saturation, 15 wraps to 0 | differs only once the counter reaches 15, which it never does while stuffing is on (as for 420:83) |
| pe_engine.v:421:70 | run counter (ones only): at 15 it drops to 14 | as for 420:83 |
| pe_engine.v:487:74 | the same as 421:61 for STUFF_ANY on OUT | as for 420:83 |
| pe_engine.v:480:26 | Manchester first half on OUT with autopull: `lc_hold = 0` | a dead store: `lc_hold` is read only before this point in the same block |
| pe_engine.v:654:46 | RX FIFO read pointer reset to 1 | a circular FIFO: the pointers are relative; order and count are proved formally |
| pe_engine.v:677:19 | the `_unused` lint wire | not connected to anything |
| pe_engine.v:722:19 | instruction-row loop `gw < 32` to `gw <= 32` | creates a 33rd row whose write enable compares a 5-bit address with 32, never true, and which is never read |

## Gaps this run found, now closed

Two mutants first survived and were not equivalent: they changed behaviour that no test
exercised. In both cases the RTL is correct (it agrees with the model and with an independent
reference); the tests were missing. Two directed lockstep tests were added and now kill them:

| Mutant | What it changed | New test |
|---|---|---|
| pe_engine.v:453:74 | run count after a hardware stuff bit with STUFF_ANY on the OUT path: 2 instead of 1, so the next stuff bit came one bit early | `test_linecode_can_tx_stuff`: CAN-style stuffing done by the line coder on TX (3 frames, long runs of both values) against the reference stuffer `protocols.can_stuff`, lockstep every clock. The CAN TX programs stuff in software, so this hardware path was not driven before |
| pe_engine.v:71:11 | pin index modulo 20: `v >= 60` to `v > 60`, so IN_BASE + index = 60 selected a pin that does not exist | `test_pin_index_wraps_mod20`: IN_BASE 31 with `wait 1 pin 9` (40) and `wait 1 pin 29` (60), both must wait on pin 0 |

## Method fixes in `mutate.py` made during this run

- Stage 2 ran `test_random_pins` at SEEDS=40 CYCLES=2000, where its cross-coverage closure
  assertion fails on the unmutated design too; every stage-2 mutant was therefore reported
  killed. Stage 2 now runs that test at its default seeds and cycles (as the baseline lockstep
  run does) and the rest of the suite at 40 seeds.
- A stage-1 timeout (150 s) counted as a hang; on a slower machine a correct mutant timed out.
  A timeout is now retried with a longer limit, and a mutant whose simulation build never
  finishes is reported invalid.
- The formal check counted any failing proof as a kill, including `compat_equiv`, which fails
  on the unmutated design. It is now excluded; the check runs in parallel, and a proof run over
  its time limit is recorded as inconclusive instead of stopping the run (none was).

The earlier run on the pre-R1c-g RTL (196 mutants, 92.8 %) is kept in
[survivors_pre_r1cg.md](survivors_pre_r1cg.md) and `results.json`.
