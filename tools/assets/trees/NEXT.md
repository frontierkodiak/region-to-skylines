# Review and remaining acceptance

## Latest result — November 27: stop genus scoring; use measured targets next

Read observations/dino-ranking/REPORT.md. The 15-control identity audit
excludes no asset: creator titles and exact prefab names are all other genera.
Recomputed BioCLIP ranks stay1/12,8/10,13/5 (close/gameplay per anchor).
DINOv3 ViT-L/16 on the same native pool and 12 reserved iNat photos ranks
16/11,6/7,5/1. Both recipes pass only1/6 checks with cutoff4/16.
Neither is admitted as a reliable native genus-fitness signal. No CMA-ES,
new native slot, prompt/crop search or parameter optimisation followed.

The next fitness is measured crown shape, gaps and leaf colour against
qualified iNat targets, checked by Caleb's blind pairs. Whole-crown/mask QA
and that phone pack remain to be built. Stop this run per lead direction;
the issue's overall asset-quality/full-cost work is not complete.

Retained DINO output: ~/experiments/PL-1328-dino-ranking/ on blade/carbon.
The frozen local model ran FP32 on the free blade3090 in7.04 seconds (load
and48 encodings, excluding preflight hashing) and exited. Reference photos
stayed on blade and were re-resolved through Cabinet layout.object_path.
All36 native image hashes,12 reference byte hashes and the scorer identity
were checked. Thirteen tests and Ruff pass. The native-v1 frames are reused,
not a newly acquired game witness. Leave in_progress for the next increment.

## Latest result — native ranking fails, 2026-11-27 UTC

See observations/native-ranking/REPORT.md. One slot produced 39 native
single-tree frames: three anchors at three distances plus 15 frozen near-art
broadleaf controls at close/gameplay. BioCLIP passed only Elm close (rank1).
Elm gameplay ranks12; Kaiserlinde close/gameplay8/10; Bigleaf13/5. Each pool
has16 trees; passing rank is at most4. No distant BioCLIP score was computed.
No CMA-ES, model edits or DINO substitution followed. Stop pending the lead's
next instruction; recommend qualifying DINOv3 on the same native ranking pool.
Gleditsia remains without a native Workshop anchor and is untested here.

Native output on blade/carbon: ~/experiments/PL-1328-native-ranking/.
The 435.54-second slot is released, with no game, Steam or active owned units.
Inference ran afterwards on the free3090 for54.35 seconds and exited.
All39 local frame hashes and the executed scorer hash were verified. Eleven
local tests and Ruff pass. This does not establish shape-target QA, B/C native
quality, snow, a winner performance pass or full accepted-asset cost.

## Latest result — 2026-11-26: stop after failed anchor screen

Read observations/anchor-test/REPORT.md and results.json. Exact accepted
PL-1326 anchors were extracted and rendered offline: both Tilia assets and
American Elm. Gleditsia uses held-out photos only, explicitly authorised by
the November 26 lead direction. BioCLIP got 4/9 Workshop projections and
12/12 reserved photos correct. Both Tilia assets fail at gameplay; Kaiserlinde
also fails close. No CMA-ES, parameter tuning or alternative prompt/crop search
followed. Stop pending lead direction; do not implement around this failure.

Accepted PL-1326 native close captures were reused once per available genus
for a qualitative silhouette/alpha check, not a new game run. Offline colour
and lighting remain darker/different; distant views are main-mesh projections,
not native billboard rendering. This does not establish BioCLIP accuracy on
native screenshots. No slot or model process remains. The obsolete PL-1326
dependency wakeup is disabled now that its result has been consumed.

## Previous preparation (superseded where it conflicts)

Read JUDGES.md. Tripo is shelved, not blocked on credentials. No commercial
calls or key requests should resume. The old preview preferences do not
qualify a fitness model. Before CMA-ES or further program tuning, obtain the
three vetted Workshop anchors and score their nine native single-target
close/gameplay/billboard views with biological_judge.py. Missing anchors
close the gate. Gameplay failure restricts BioCLIP to close; close failure
excludes it from fitness. No optimisation has started.

Cabinet cohort pl1328-tree-judge-ref-pilot-v1 has 96 frozen candidate images;
all byte hashes read back and no identical bytes cross splits. Whole-crown
and mask QA are not done. Train84 and private val6/test6 manifests are separate
on blade under ~/experiments/PL-1328-judges/. Keep the latter out of the
optimiser and use them only for DINO/held-out evaluation. BioCLIP's pinned
weight/config hashes match and its CPU blank-image loader smoke succeeded;
this tests zero anchors, not genus recognition. Do not conflate those checks.

## New bake increment — 2026-11-25

Read BAKE.md before resuming. Original native v8 below remains valid for A,
not for new B/C assets. `~/experiments/PL-1328-bake/` on carbon holds B
`inputs-v2`, C1 `inputs-c1`, C2 `inputs-c2`, both model edit receipts, the
independent preview ranking, real-normal FBX roundtrips and review gallery.
Blade has B staged as `inputs-b`, `comparisons-b.json` and a source mirror at
`~/scratch/2026-11-25-pl1328-bake/`. The queued B native attempt was interrupted
after 791.40 seconds without ever acquiring the slot or starting a game;
`native-b` has no completed import. That output directory is not resumable
as a completed native witness. Use a new output suffix for a retry.

There is no bake-layer win yet: Hydrogen ties A/B for all three preview
genera and prefers C2/B in all three, consistently under order reversal.
Those are authoring previews, not native evidence or calibrated human taste.
Two C rounds tune six declarative leaf/normal parameters, not branching code.
Basic judge identity/empty controls pass. Calls total $0.1519635 at published
Standard list rates, not a verified invoice or full cost. Full dollars and
human review time remain unknown.

Next: read PL-1326's actual returned ceiling assets, check the free native
slot, import B and C2 against A, capture close/gameplay/billboard and a real
winter `_c` witness, then prepare an anchor-inclusive six-pair teacher pack.
The old blind_pairs.py builds A/B/C comparisons only; do not call it the new
teacher pack. Choose a winner before any new forest benchmark. Tripo D is
shelved and must not resume.
No phone pairs, native snow result or pipeline promotion is claimed.

The outdated producer-terminal peer-review wakeup was disabled. The new
continuation is tied to PL-1326 reaching in_review, not a
sleeping background worker. Read newer steering before resuming.

2026-11-25 steering: keep generation-route selection open pending the separate
bookmarks/current-methods research. The bench now accepts explicit specimen
references and temporary local reference CRPs (see README). Pure selection
tests and retained-v8 gallery replay verify the new plumbing; a real Workshop
pair still needs a reviewed PL-1326 reference and a native run. Do not confuse
the dataset's 70k–300k meshes with our separately authored 518–628-triangle
Sand3D prototypes, or treat those prototypes as quality acceptance.

Native v8 is complete at runtime source 2348a9e2c3456401e55b50594042a813a60d2583.
It loads all 18 input-v4 packages, records 36 common-HUD A/B/A windows,
18 specimen pairs/90 screenshots and exactly two post-pair TreeManager
instances, then tears down with no owned game, Steam or unit remaining.
All five repaired Gleditsia crowns retain visible foliage in the distant view.
No game, model, queue waiter or preview remains for this issue.

## Exact retained evidence

- PR106, branch `PL-1328-tree-system`, `frontierkodiak/region-to-skylines`.
- Carbon/blade outputs: `~/experiments/PL-1328-trees/`.
- Final input set: `inputs-v4/`; final native package/city run: `native-v8/`.
- Blade own mirror: `~/scratch/2026-11-24-pl1328/final-source/`.
- `observations/final-build.json` matches the actual native-v8 DLL bytes.
- `observations/native-v8-summary.json`: runtime source, driver hash and cleanup.
- `observations/distant-crown-witness.json`: five directly inspected repairs.
- `observations/alpha-minification.json`: input-space proxy, not a native pass.
- Historical v7 Gleditsia masks fail distant crown retention. V5 timings also
  have stale distant groups; neither is a final candidate/performance pass.

The gallery uses v8 specimens and v8 recorded-common-UI A/B/A screening:

```sh
python3 tools/assets/trees/summarize.py "$RUN/inputs-v4" "$RUN/native-v8" \
  "$RUN/review" --frames-native "$RUN/native-v8" \
  --trellis "$RUN/trellis/receipt.json"
```

Do not mix old missing-crown Gleditsia timing or v6's post-hoc HUD-visible
B/A2 with final hidden-HUD data. Do not repeat completed native work just
because earlier notes said it was pending. The retained TRELLIS Gleditsia
control uses the original pre-density-fix reference, not an input-matched
reconstruction of the revised mask; this caveat stays explicit.

## Remaining gates

November 30: measured shape/gap/colour scores now cover 21 retained trees
at close/gameplay distance. The eight anonymous phone pairs are published;
see `observations/measured-fitness/REPORT.md`. Caleb's answers are decoded in
`observations/measured-fitness/TEACHER.md`: shape 5/6, gap 4/6, colour 2/6,
existing total 6/6 decisive preferences; two ties excluded. Workshop result
is 1–1. Reply text entry and no-preference controls are fixed on the same
sheet. No reweighting or CMA-ES: wait for the dispatcher, not another Caleb read.

Independent review concerns the tooling and inconclusive experiment, not an
approved regional palette or a <$5 asset claim. Botanical identity, best-supply
comparison, snow/wind and renderer-limited performance remain open. No
Workshop content was redistributed.

Fetch terminal issue usage after this producer run ends; it cannot include
that run before exit. Prior Codex tokens are explicitly uncosted, not $0.
Full dollars need subscription/hardware allocation, review/rework and an
accepted yield. Preserve unknowns; do not substitute API prices for Codex
allowance or count emitted prototypes as quality-accepted trees.

The concurrency guard refused a status change because Driver sessions moved
the issue to `in_progress` during this run. Do not retry in this same run.
A fresh context should read current steering, finish the usage record and
route independent peer review if appropriate. Keep merge auto-completion off:
merging tooling does not accept unfinished quality/full-cost gates. No
self-merge or done claim.
