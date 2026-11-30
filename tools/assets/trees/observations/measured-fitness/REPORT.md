# Measured traits and eight blind pairs — November 30

**Update:** Caleb's answers are decoded in [TEACHER.md](TEACHER.md).
The reply box is repaired, with editable text and no-preference choices.
The original scoring/publication receipts below remain historical evidence.

[Phone sheet](https://blade.tailc29f0.ts.net/shelf/pl1328-tree-pairs-v1/).
Answer in one issue comment: `1A 2B 3A …`. Read the score table **after** choosing.

All 18 retained input-v4 candidates and three Workshop anchors were measured
at close and gameplay distance: 42 archived native frames, no new trees,
game slot, generation calls or optimiser. `trait-scores.csv` contains all
21 trees' per-view shape/gap/colour sub-scores and equal-weight totals.
`provenance.json` binds source/mask hashes, derived measurements, target
summaries, camera presets and the published image hashes. No Workshop meshes
or reference-photo pixels are redistributed here.

## One reweightable function

`measured_fitness.score_traits(features, targets, weights)` returns three
0–100 sub-scores and their weighted arithmetic mean. Defaults are 1:1:1;
Caleb's answers can reweight the retained sub-scores without re-segmenting.

- **Shape:** log crown height:width plus 16 left/right silhouette bins.
  Aspect and aggregate outline each contribute half the shape distance.
- **Gap:** visible-background fraction inside the convex crown envelope.
- **Colour:** CIELAB foliage median and interquartile range, six dimensions.

Each dimension is centred on its qualified iNat subset's median and scaled
by 1.4826 MAD, with fixed measurement floors: log-aspect .15, outline .08,
gap .05, Lab median 10/6/6 and Lab spread 6/6/6. Squared standardised errors
are capped at 16; each trait is `100 * exp(-distance/2)`. No weights or
parameters were fitted to candidate preferences or blind answers.

Reproduce on blade with the retained private mask receipts:

```sh
uv run --frozen --project tools/assets/trees/environment/measured-fitness \
  python tools/assets/trees/measure_trait_run.py \
  "$RUN/native-masks" "$RUN/reference-masks" "$RUN/new-scored"
uv run --frozen --project tools/assets/trees/environment/measured-fitness \
  python tools/assets/trees/trait_blind_pairs.py \
  "$RUN/new-scored/measurements.json" "$RUN/new-phone" "$RUN/private/new-key.json"
```

`RUN` is the owner-held `PL-1328-measured-fitness` experiment holding.
Neither command overwrites an existing result directory/key. Python 3.14.4
and the frozen uv environment were used. Cabinet cohort helpers run in its
installed control environment, not this small measurement environment.

## Reference qualification

Cabinet snapshot 20261027, training split only, CC0/CC-BY/CC-BY-SA. The
original 84-photo pilot did not qualify as a crown target set: most photos
were diagnostic parts. Expanded whole-tree retrieval nominated photos for
full-size Gemini framing/ROI review, then existing served SAM masks were
checked visually. Five qualified honey-locust crowns came from CPU framing
retrieval over 8,137 training photos, not from the held-out judge photos.
Reference IDs, byte hashes, licences and allowed roles are frozen in the
provenance file; observers are distinct within each genus's final subset.

| Genus | Shape photos | Gap photos/regions | Colour photos |
|---|---:|---:|---:|
| Gleditsia | 5 | 7 | 7 |
| Tilia | 2 | 2 | 4 |
| Ulmus | 3 | 2 | 3 |

Two initial gap-region masks were excluded: one selected woody structure,
the other almost no foliage. Synthetic known-hole and blue-cast/shaded-leaf
fixtures caught sky-matting errors; corrected measurements are `scored-final`.
Earlier private score/pack drafts were not published.

## Blind pack

Exactly four within-genus gameplay disagreements between equal-weight total
and the predeclared **colour-only** alternative; two best 15 m candidates
against the matching American Elm/Bigleaf Linden anchors; two smallest
remaining within-genus variant differences, from different genera. Pairs
are unique. Order and A/B sides are randomised. All images are unrescaled
220×240 native-pixel crops from retained gameplay captures, with no paint-over.

The 19-file published tree contains only HTML/CSS/JS and 16 anonymous PNGs.
No decoder, model identity, scores or scientific genus labels are served.
The actual decoder is a mode-0600 file in the private experiment holding,
outside the served folder and Git. Its SHA-256 and pack ID bind the release.
Answers stay in the phone's local storage until copied into a comment;
storage is keyed by the pack fingerprint, not shared with future packs.

## Limits and next gate

These are provisional appearance scores, **not botanical grades**. Small
curated targets do not estimate a genus's population distribution. Gap is a
background-gap proxy: game crowns are ground-backed, whereas photo gap
regions are sky-backed; concave silhouette edges also count. Colour is not
illumination-corrected reflectance. SAM/box uncertainty remains.

Both archived fixtures use the same camera presets, but the candidate paired
fixture and anchor single-tree fixture have a small aim/pose offset. The
Workshop elm's sparse native crown is shown exactly as retained, not repaired.
This increment cannot claim a perfectly pose-controlled ceiling comparison.

Phone verification passed at 320×844 and 390×844: eight questions, 16 loaded
images, no overflow, 44-pixel option labels, answer changes, persistence,
copy/fallback and no browser errors. Live HTTPS files were checked against
the frozen release. No browser/container/service was left running.

At initial publication Caleb's choices were pending; the later teacher
agreement audit is in `TEACHER.md`, not a pipeline acceptance. No CMA-ES.
B/C native acceptance and full
cost/yield gates remain open. `usage.json` records QA tokens, not an invented
dollar figure; unreceipted failed-call usage and agent/review allocation are
explicitly unknown.
