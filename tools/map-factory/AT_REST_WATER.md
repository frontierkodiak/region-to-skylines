# At-rest water — PL-1191

## Primary specification (verbatim)

Source: lead comment `01a229f4-eb3f-7c03-9ef4-f158d15ad634`, November 30, 2026.

1. **Level reaches.** Each authored river is a chain of reaches, each with one flat surface `S_i` that steps down to `S_{i+1} < S_i`. Bed is cut to at least `S_i − 8 m`, deeper where the valley falls; stock bodies are 28–59 m deep at the median. Cut-only. Deeper water inside mapped rivers and lakes is approved.
2. **Closed by construction.** On the final heightmap, each reach's lowest rim, found by priority flood with the map edge counted as rim, is ≥ `S_i + 2 m` (stock freeboard is 2.1–2.6 m). The only exception is one designated weir crest at exactly `S_i` into the next reach. No reach is open to the map edge except through a regulated outlet (rule 4). Choose `S_i` from the terrain, `S_i ≤ min(rim) − 2 m`; never raise banks.
3. **Start at rest.** Initial water in every wet cell = `S_i − ground`. No cell starts above its pour level.
4. **Sources only regulate.** One level-keeper source at each terminal reach: map-edge outlet or lake. Its target is `S`, and its output capacity is ≥ total inflow above it. At most one inflow source per river, at the head reach, sized so the weir spill head stays under 1 m. No mid-network sources with output caps.
5. **Size floor.** Author water only where a reach is ≥ 128 m wide (8 cells) and ≥ 8 m deep at its shallowest. Narrower mapped streams become carved dry valleys, not water. Stock maps have under 1% of water narrower than that.
6. **Gate before export.** Rules 1–4 are checked offline on the final heightmap. The check emits the list of water bodies the map gets, with surface, depth and outlet for each. A body that fails is dropped or merged, never shipped hoping the game fixes it.

## Implementation choices before development outcomes

- Quantized 1/64 m terrain/depth; native cell spacing16 m. Check the FINAL serialized heightmap, including transport grading. No bank raising by water authoring.
- No head inflow in this increment (at most one permits zero). One terminal level keeper; fixed encoded128 input/output settings, target equal to the terminal surface. No mid-network regulators. This is not a calibrated flux unit.
- Carve mapped lakes/river areas and widen captured major river axes to an authored9×9-cell (144 m) corridor. This is the approved gameplay-water compromise, not surveyed channel width. The final width test is complete support by an8×8 cell square. Narrow mapped streams outside broad water remain explicit dry-valley decisions.
- Deterministic flat reach proposals use512 m geodesic bands. A weir is a dry crest exactly at its upstream surface leading to one lower reach. Invalid connected proposals may merge into one flat reach; otherwise water is dropped, with its source geometry and reason retained.
- Terminal closed reaches are regulated storage basins. No unregulated map-edge water is admitted. No claim that offline rest proves native retention, game boundary physics or geographic fidelity.
- Bed cuts aim at32 m depth (inside the quoted stock median range28–59 m); the enforced shallowest floor is8 m. Existing deeper ground is retained. No rate/depth sweep.
- The eight fixed development inputs remain unchanged. Freeze the complete candidate after offline development, before fetching the one holdout. Historical definitions/scores stay unchanged; original mapped-point coverage remains separately measured, even when a narrow stream is deliberately dry.

The first development-only proposal required original polygon width and left major rivers dry. Version2 corrects that proposal restriction before holdout access; the gate,32 m design depth and keeper setting are unchanged. All version1 results remain retained.

## Lead's November30 amendments (verbatim)

Source: comment `01a22a6f-b645-7883-8aba-8281eb0dfe95`.

1. **Sea is exempt.** Open sea sits at sea level and is already at rest. Keep the existing sea construction, and apply rules 1–5 only to inland water. Hong Kong 33%, Rio 55% and Charleston 76% should recover; report the new numbers.
2. **Cap the cut.** No reach may need more than 80 m of cut (stock p90 depth is 41–111 m). Where a merged reach would exceed it, split it into stepped reaches with weirs. Yosemite's 542 m merged reach is the case to fix.
3. **Get the build and the archived-binding tests green.** A red build can't go to review. If a binding is obsolete under the new construction, re-bind it with the reason; don't delete it.

The revision retains the existing mapped-ocean40m/192m tapered cut and captured sea level. Only that source-derived sea mask is exempt; inland depth/width/rims remain checked. A sea-level coastal terminal may meet that receiving sea without pretending its seabed is a dry pour level. Inland proposals begin with4,096m geodesic bands, recursively split relief exceeding the derived46m budget (80m cut minus32m desired depth minus2m freeboard), down to512m bands. The minimum keeps a diagonal reach wide enough for the8×8 support test after a two-cell dry weir. Branches may share a receiving reach. Stages propagate downhill with the fixed2m bank clearance; a higher map-edge bank is left untouched instead of unnecessarily carving it into the outlet crest. The32m design depth is clipped to the80m cut budget, never below8m wet depth. Over-budget merged proposals are refused. The final gate reads a separately retained original transformed heightmap to verify the cut limit after transport grading and again before packing.

These offline development changes do not rebuild, retune or replace the previously frozen Andean package024bd28a. It remains the sole native holdout candidate for its original frozen construction, not a test of this amended version.

The complete final-heightmap gate follows each dry crest on the FULL grid, never treating a body crop as a boundary. Equal-stage branches sharing a crest remain explicit peers, not extra lower receiving reaches. Synthetic long-weir and shared-branch fixtures cover both cases. The existing binding manifest is revised with the lead's reason; its original bytes and the old packer remain archived and checked. This rebinding is source conformance, not new native qualification.

Shared-crest branches use one stage variable. Each variable has the full bank ceiling and cut/depth lower bound. A new upper reach may lower already admitted ancestors only while all their bounds remain satisfied; an impossible upper reach is refused without poisoning a feasible terminal. Its exact local/shared bounds stay in the refusal list. No rate, depth or margin sweep is used.

Developer checks: `uv run --locked --project tools/map-factory python -m unittest discover -s tools/map-factory -p test_at_rest_gate.py`; `node --test test/at-rest-gate.test.mjs` checks the same behaviors in the shipped browser factory; `npm test`; `npm run test:fixtures` reproduces only the archived constructor, not current water; `node build.mjs`.
