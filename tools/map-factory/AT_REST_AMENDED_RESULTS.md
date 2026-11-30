# At-rest water: offline amendments

The lead's three amendments are quoted verbatim in `AT_REST_WATER.md`. The eight fixed inputs are unchanged. The frozen Andean package is not rebuilt or replaced.

## Final eight-square result

All eight offline export gates pass; every emitted inland reach has flat initialized surface, full checked rims/one outlet, >=8m depth and128m width, source regulation only at terminals, and no cell above its terrain/sea-boundary pour level. Every final inland terrain cut is <=80m. Water beds and their immediate banks are never raised. Empty/refused source regions are not declared geographically impossible.

| Square | Inland reaches kept | Whole networks dropped | Major-river length wet | All river/stream length wet | Final inland maximum cut (m) | Sea nodes retained |
|---|---:|---:|---:|---:|---:|---:|
|asheville|43|0|90.4%|11.5%|80.00|0|
|innsbruck|22|0|91.2%|9.8%|79.73|0|
|rio|18|20|49.7%|33.4%|70.52|510413|
|pittsburgh|51|0|55.4%|20.1%|80.00|0|
|charleston|24|4|93.9%|27.8%|80.00|212328|
|grand-canyon|10|0|26.7%|1.6%|80.00|0|
|hong-kong|15|2|71.2%|1.6%|80.00|445537|
|yosemite|5|0|43.6%|7.6%|80.00|0|

Kept and dropped columns have explicitly different units: emitted inland reaches versus wholly refused candidate networks. A surviving network can still contain refused upper reaches; their exact bounds/reasons and every source geometry are retained. All sea raster components have separate surface/depth/outlet lists in each `all-water-bodies.json`; they are not claimed unique hydraulic bodies.

Hong Kong improves from33.1% to71.2% major-river coverage; Charleston from75.8% to93.9%. Rio remains49.7%, below its previous54.9%: restoring sea does not override inland outlet/bank/cut refusals. Grand Canyon26.7% and Yosemite43.6% lose most mapped major-river length under this construction. Yosemite now has five stepped reaches, maximum80m cut instead of a542m merged cut. No width, depth, bank or cut threshold was relaxed to improve these figures. Narrow streams remain carved dry valleys.

## Construction and gate corrections

The existing40m/192m tapered captured-ocean construction and sea level are preserved. Only literal captured sea is exempt; the packer verifies its mask/level against captured geometry. Inland bands split from4,096m down to512m using the46m relief budget derived from80m cut minus32m desired depth minus2m freeboard. Depth aims at32m and may be8–32m where needed for the fixed cut cap; existing deeper ground is retained. Shared-weir branches use one bounded stage; a bad upper reach cannot poison an otherwise feasible terminal. Full-grid crest connectivity replaces an incorrect crop, without weakening any bank.

The existing binding manifest now separately hashes current constructors and retains the previous manifest and packer for historical checks. The historical fixture runner uses those exact archived constructors, never the new water writer while claiming old byte identity. No test or historical certificate/label/threshold was deleted or relabelled. Start/Water source models remain unscored.

## Verification and limits

Method source is5ab03bd1da519c556c0482ce4b1370eb456653f3, committed before the final eight-case run. Fourteen focused synthetic behavior tests pass in CPython and the shipped Pyodide factory. The repository's181 tests and clean build pass. All10 archived golden-package checks pass using their exact old constructors. The current Asheville browser/CPython CRP, terrain, depth and original-reference bytes match exactly; hydrology JSON has only nonphysical floating-point metadata differences. Verification receipts retain both source scopes. Three deliberate final-packer mutations (nonflat water, over-budget cut and false sea exemption) were rejected without writing any package.

The earlier short-band, cropped-weir and infeasible-ancestor attempts/results/logs remain retained; the new methods were committed before each fresh complete eight-case output directory. None involved a game, source query or holdout rebuild.

The Andean package024bd28a and all14 prepared files remain byte-identical. No native run was attempted this turn; carbon's game was left alone. Its old frozen construction is NOT this amended version. Flood, retention, surface movement and volume change remain unmeasured. No merge, public deployment or intermediate review child.
