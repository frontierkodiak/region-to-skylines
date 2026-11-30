# Caleb's first eight pairs — November 30

Source: PL-1328 comment `01a22d40-c47e-7654-885a-0fb83c893367`.
Relayed answers: `1B 2B 3B 4= 5A 6= 7B 8A`.
The frozen decoder and original measurement JSON hashes were verified before
decoding. Actual decoder/seed remain private; `teacher-feedback.json` contains
responses, score deltas and aggregate outcomes, not the identity key.

## Agreement

Only the six decisive gameplay preferences enter the denominator. Ties are
no preference, never half-wins, coin flips or an eighth-pair denominator.

| Score | Agreements |
|---|---:|
| Crown shape | 5/6 |
| Gap | 4/6 |
| Leaf colour | 2/6 |
| Existing equal-weight total | 6/6 |

This is a selected, non-independent pilot, **not validation accuracy**. Four
pairs were deliberately chosen to oppose colour-only rankings. They reuse
just two TRELLIS failures: one appears in pairs 1/8, the other in 2/7. Those
obvious failures wasted teacher attention and are now recorded as human
rejections; unchanged rejected examples should not consume another spot-check.
No new admission threshold or fitted trait weights were introduced.

## Workshop and ties

Our 15 m Sand3D elm beat the retained American Elm anchor. Our 15 m Sand3D
linden lost to Bigleaf Linden: **1–1**, not a general Workshop win. Kaiserlinde
was scored but not paired, and there is no vetted Gleditsia Workshop anchor.
The archived anchor pose/sparse-crown caveats still apply.

Pairs 4 and 6 have absolute total differences of **0.088 and 0.460 / 100**.
The no-preference responses support treating these particular sub-point
ranks as indistinguishable. Pair 4's shape/gap/colour deltas are -5.65/-11.22/
+17.13: individual terms can move substantially and cancel without a human
preference. Pair 6's corresponding deltas are -0.65/+1.69/-2.41. Two ties
cannot calibrate a universal perceptual threshold or justify tuning weights.

Reproduce with the owner-held decoder and answer text:

```sh
python tools/assets/trees/score_teacher_pairs.py \
  "$RUN/private/blind-key-ready.json" "$RUN/teacher-answers.txt" "$RUN/new-feedback.json"
```

## Reply-box repair

The textarea was explicitly `readonly`. Original browser checks exercised
image buttons and generated replies, not manual input; they missed the bug.
The regression check fails on the old deployed page at `isEditable()`.

The same sheet now allows typing/direct text entry, A/B or `=` replies,
and explicit **No preference** buttons. Text entry updates selections without
rewriting text or moving the caret; drafts and ties persist. Duplicate or
incomplete replies cannot be copied as complete. Clipboard-denied fallback
selects the editable reply. Existing per-pack A/B storage remains compatible.

All 16 image bytes, question order and the private identity key are unchanged.
Only HTML/CSS/JS changed; cache-versioned references avoid reusing old controls.
`reply-release.json` binds the repaired publication separately from the
original `provenance.json`/`release-verification.json` receipts.

`check_trait_reply.cjs` was run in the pinned Playwright 1.65.0 Linux
container, Chromium and WebKit, at 320×844 and 390×844, plus storage-disabled
contexts. It checks typing, direct entry, ties, persistence, duplicate rejection,
button/text synchronisation, denied-clipboard fallback, image loading and
overflow. This is not a physical test of Caleb's browser or iOS Safari.

No scores, weights, trees or optimiser settings changed. CMA-ES remains
explicitly waiting for the dispatcher. The issue's full pipeline gates and
existing PR merge conflicts are not resolved by this increment.
