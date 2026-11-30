# Closed-basin sink: controlled native result

**A uniform background loss is confirmed.** Both source-free basins lost exactly 212 depth quanta (3.3125 m) in every cell, despite a 64-fold area difference. Source withdrawal cannot be a necessary cause. Closed geometry alone does not maintain water. This does not identify evaporation as the exclusive code path.

One 15.035556-game-minute blade run, two fixed areas and three predeclared regulator conditions. Every basin began 32 m deep at 100 m, on a 68 m flat bed, behind a full 110 m rim, without an outlet or edge contact. No local source in the unregulated arms. Both regulated arms kept input128 and the same target; only output128 versus65535 differs. These are encoded settings, not calibrated flow units. Rate and footprint change together.

| Cells | Treatment | Mean surface change | Volume change | Lowest observed local change | Volume ±1% | No drop |
|---:|---|---:|---:|---:|---|---|
|4096|none|-3.312500 m|-10.3516%|-3.312500 m|FAIL|FAIL|
|4096|weak128|-3.030560 m|-9.4705%|-4.062500 m|FAIL|FAIL|
|4096|stock65535|-0.125893 m|-0.3934%|-1.171875 m|PASS|FAIL|
|64|none|-3.312500 m|-10.3516%|-3.312500 m|FAIL|FAIL|
|64|weak128|-0.249268 m|-0.7790%|-0.859375 m|PASS|FAIL|
|64|stock65535|+0.000000 m|+0.0000%|+0.000000 m|PASS|PASS|

Checks cover every cell and all 16 recorded checkpoints, not a mean-only pass. All cells remain wet. The large maximum-output basin stays within 0.767% volume throughout and ends at −0.3934%, but its local surface drops reach 1.171875 m. The weak small basin also passes volume alone but fails no-drop. Only the small high-output fixture retains every depth value at every capture. That is not a geographic safe class or a substitute candidate.

## What the experiment rules out

All native basin floors and complete eight-neighbour rims match the proposal at every capture. No off-body water is observed; no snapshot slot is missed. The game changes 4,955 floor cells elsewhere, outside every basin and rim; the full raw grids retain those differences. All four source positions, types, targets and rates remain exact throughout. No local source exists in either uniformly losing arm. This establishes a per-cell background loss under these conditions, rather than a required withdrawal by a source or an observed lateral escape. It does not independently perturb evaporation or prove one exclusive remover. The stronger regulator can replace that loss, showing why stable regulated water does not prove absence of a background sink.

**Engineering recommendation:** budget replacement against wet area and source coverage; do not treat a globally fixed encoded128 terminal keeper as a supply guarantee. Volume stability alone is insufficient for the approved no-drop criterion. No rate, target, depth or margin was tuned after this run.

## Provenance and bounded failures

Method62e81e51966df2319c65a6c6003848cf70725cec, committed before the fresh preparation/freeze/native outcome. Runtime19c192325ff95c61d52e4db11c8caa96552ff6c5; own built DLL7110fbe740027e1de93840205899c0cecbe4214fdb9fe0ea805a49b1bb7a66b1. Frozen39 recipe files,82 runtime source files, all prepared bytes, exact build/reference hashes and doctor proof are included. Build/reference/module metadata is not complete loaded-image/JIT identity or runtime-health proof.

The first preparation failed before any CRP/native run because the writer requires its full template node table. Its partial inputs and source are retained; the corrected preparation preserves all original template positions. No question, treatment, geometry, width, depth, target or rate was changed. Two fixture behavior tests and scoped Ruff pass. The result reader replay from the frozen recipe is byte-identical; a separate producer integer-sum/full-floor check covers all 96 body/capture rows. This is producer verification, not independent acceptance.

The normal offline/carbon/FIFO guard was used. The native run exited0 and collected empty game/Steam/unit cleanup. Actual pre-existing power settings were unchanged. No game, queue item or other issue's work was preempted. No holdout byte, geographic source, shipped map, capability score or old measurement changed. No merge, deploy, live page, recording or new review child.

The later Python-only judging fix makes origin-less ground_truth metadata explicitly unverified instead of raising KeyError. Three focused regressions and the exact old Andean metadata check pass. It does not change a water threshold or justify a native rerun. The experiment was run on the earlier frozen runtime, not that later reporting commit.
