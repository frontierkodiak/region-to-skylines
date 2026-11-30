# Native water test

Source: lead comment `01a22da3-e793-7415-82d1-6ae445a0a3b2`, November 30, 2026.

> **Default sweep:** 15 game-minutes per region. Pass: total water volume within ±1% of the start and no drop in the water surface.
>
> **Full hour:** only for a release candidate's final check, and for regions with low coast, where slow flooding builds (Rio).
>
> Native tests run on blade or worm, not carbon.

`soak.py` defaults to 15 game-minutes. Plan low-coast regions explicitly and
pass `--game-minutes 60` for them and release-candidate final checks. Keep the
normal Steam guard, exclusive slot and foreground collection/teardown. Never
shorten an already frozen or running experiment to fit this new default.

Measure total volume from the complete native depth grid: sum the unsigned
1/64 m depth values and multiply by 256 m² per cell. Compare each saved sweep
checkpoint with the paused start, not just the endpoint. Missing start/endpoint
or zero starting volume cannot produce a pass.

Report signed surface changes and initially wet samples that dry. Compare the
same recorded positions against the start; a dry floor is not a water surface.
A median alone cannot establish “no drop.” Preserve missing data and separate
API surface observations from grid reads; they are not atomic measurements.

This standard does not alter the six exporter rules, archived capability
scores, old frozen run criteria, or the prepared Andean holdout package.
The current Andean run remains a full hour; its 15-minute result is an additive
comparison under the new standard, not a replacement for the hour result.

The earlier-run evidence is in [water controls](https://github.com/polli-labs/knowledge/blob/main/games/cities-skylines-water-controls.md#unstable-water-shows-within-five-game-minutes).
