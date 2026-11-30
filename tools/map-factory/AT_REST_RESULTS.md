> Development results below are historical. See [the amended offline result](AT_REST_AMENDED_RESULTS.md) for restored sea, the80m cut cap and green tests/build. The original Andean holdout remains frozen.

# At-rest water: offline result and native block

The six lead rules are quoted verbatim in `tools/map-factory/AT_REST_WATER.md` (under `source/` in the packet). Construction source: `4fa80c969f86bcdebfaa02c620720e76c584d14b`, from PR111 base `792d8967538e7c7b6da56e0d00a684866d90d4df`.

## Eight fixed development squares

All eight final-heightmap gates PASS and all eight packages export. Dropped counts below are rejected candidate components after width filtering, not a count of every mapped stream or polygon. Full candidate reasons and emitted body lists are retained per square. River lengths are the declared unique native-grid source-edge proxy.

| Square | Final bodies | Dropped proposals | Major river length wet | All river/stream length wet | Max water cut (m) |
|---|---:|---:|---:|---:|---:|
|asheville|5|0|98.5%|12.5%|133.11|
|innsbruck|4|0|99.3%|10.8%|150.88|
|rio|10|21|54.9%|38.7%|120.64|
|pittsburgh|3|0|99.8%|36.9%|115.78|
|charleston|21|4|75.8%|23.4%|84.44|
|grand-canyon|1|0|99.9%|6.3%|171.48|
|hong-kong|13|3|33.1%|0.7%|87.19|
|yosemite|1|0|99.9%|17.1%|542.36|

The first proposal required pre-existing polygon width, leaving major rivers dry. It was replaced before holdout access by a 144 m engineered major-river corridor; the same gate, 32 m design depth and fixed keeper setting were retained. Version1 results remain unchanged. Narrow streams become dry valleys. Open ocean water is not authored by this bounded constructor. Hong Kong loses most major-river length. Whole-component merging produces very deep cuts, especially Yosemite (542 m); offline containment does not establish acceptable appearance or gameplay. No bank is raised by water authoring. Existing road/rail grading remains separate; final water rims are rechecked after it.

## First fixed holdout

Selection was frozen before implementation: first river row in the existing unopened panel (`stable-mountain-river-south-america`, −32.81783234, −70.20419804), panel SHA181c2fd902b910668f340ef5ca97f2e08788e6fa3b60c41399d0faeca486636c. No replacement or tuning after access. Only this panel square was opened; the other11 remain unopened.

Holdout offline PASS: 5 bodies, 0 rejected candidate components; major-river length wet 99.6%, all river/stream length wet 13.8%; maximum cut 314.08m. Browser/Python terrain, water and full CRP are byte-identical. Hydrology JSON differs only in two length-summary floating-point values (~3e-12 m), not physical bytes. Original browser CRP SHA024bd28abb5836d1667fcdac5488d08d2008472dec73930fba37dcc007ce8c57.

Native attempt1: **BLOCKED before Steam/game launch**, exit75. Normal carbon guard found active Cities PID74376; a separate read-only listing confirmed it. No process was preempted, no guard/config/account/power state changed. The blade FIFO slot was acquired and released; cleanup records no owned game, Steam or active units. No native hour, flood, retention, surface movement or volume result exists. Asheville was staged but not launched against the same account conflict.

Resume the exact frozen package once carbon's game ends normally. Do not tune from the opened holdout, replace it, or label this offline image as native evidence. A fresh attempt must retain attempt1 and bind its own exact runtime/source and observer bytes.

## Verification

Seven focused synthetic valley/low-bank/depth/width/keeper/edge/final-drop tests pass; scoped Ruff and format pass. The clean `node build.mjs` FAILS (`Start/water saved-study scope changed`). An earlier successful build ran while an existing test had rewritten the one capability hash; it is NOT clean-build proof. `npm test`:165 pass,16 fail against archived source/capability bindings (changed crp.py/package.json), not relabelled as accepted. One existing test rewrote a capability hash; its output was preserved and the owned mutation restored, leaving the live ledger byte-identical to the base. An attempted `npm run build` only found no script; the actual clean repository build command above fails its existing binding check.

No native result or whole-map safety/fidelity promise. PR107/110/111 remain draft. No intermediate review child, merge or public deployment.
