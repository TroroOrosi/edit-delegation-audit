# How much can an editor save by rejecting bad suggestions?

If you plan to let AI apply corrections automatically, keep the original available. On these data, giving the editor a veto over a narrowly filtered suggestion still leaves little room to save work. A broader suggestion offers more potential savings, alongside more opportunities to make things worse.

Run `python -I reproduce.py` with Python 3.10+ in a directory containing these three files. Only the standard library is used. The script checks the data checksum and row identities, rebuilds the tables, and prints **FAIL** for the automatic editing rule. That line is the research decision. A healthy run exits with code 0. A checksum error stops the calculation.

## What is the best a veto could do?

On each editor-segment we counted insertions, deletions and replacements needed to match the same professional's saved final text. The table shows changes in that count per 1,000 original machine translation (MT) tokens. Lower rework is better. Punctuation counts. We neither timed editors nor asked whether they would accept alternative wording.

| Result | Rework | Change vs MT baseline | Pairs 95% interval on change | Documents 95% interval | Changed rows |
|---|---:|---:|---:|---:|---:|
| Untouched MT | 282.33 | 0 | | | 0 |
| Apply agreed fragments, previous experiment | 274.20 | −8.13 | [−16.34, +0.09] | [−14.08, −3.49] | 833 |
| **Whole answer or abstain, primary** | **278.40** | **−3.92** | **[−9.47, +1.62]** | **[−8.07, −0.54]** | **395** |
| Central answer, mbr | 278.94 | −3.39 | [−13.33, +6.56] | [−15.75, +6.54] | 833 |
| Answer closest to MT, near | 273.43 | −8.89 | [−17.08, −0.71] | [−20.02, −0.22] | 801 |
| Leave-one-out, loo | 284.59 | +2.26 | [−13.47, +17.99] | [−12.82, +14.30] | 1,202 |

Differences are calculated before rounding. We required both upper endpoints below −20 for further automatic editing trials, plus no observed serious new defect in the primary sample. The distance rule failed. The secondary methods were never eligible to replace the primary after scoring.

**The deciding calculation.** Of 395 changed rows, 191 moved closer to the saved text, 58 tied and 146 moved further away. The savings were 10.99 edits per 1,000, the losses 7.06. Even a reviewer who could reject every harmful change and keep every useful one could save only **10.99** with these suggestions and this metric. The corresponding upper limits were 26.84 for near and 29.48 for mbr. Even perfect choice among MT and all six candidates where the gate opened would save at most 43.00. These are hindsight ceilings on this sample. They assume no review cost and no rewriting of suggestions. They use the reference, which a real selector cannot see.

For a candidate with distance c and baseline r, gain = max(r − c, 0) and loss = max(c − r, 0). Keeping a fraction u of the total gain and avoiding a fraction v of the total loss saves u × gain − (1 − v) × loss. As an exploratory illustration, at u = v = 80%, mbr saves 18.36. To reach 20 at that u it would take v ≥ 86.27%. These percentages weight the size of changes. An 80% acceptance rate by count gives no such guarantee.

## Did using a whole answer prevent damage?

In an earlier audit of fragment application, two AI raters both flagged 7 of 40 changed rows. In those seven cases this rule kept the original six times and selected one intact answer once. Avoiding an edit can leave the original error in place.

One AI reviewer screened 20 randomly sampled changed rows per language with the English source and MT, plus the seven old failures and the seven new outputs for those cases in shuffled order. The reviewer knew the old failure descriptions. All seven positive controls were flagged. Among the 40 sampled changes there were **0 clear new major defects, 3 unresolved context questions**. The Italian sample contained 15 distinct source segment IDs and the Dutch sample 18. Repeated sources, prior knowledge, a single reviewer and the small sample all limit what this says about safety. The three uncertainties concerned terminology, speaker gender and an inferred referent. Other selection rules received no new safety audit.

## Study design and reproducibility

This is a secondary analysis of the [QE4PE data](https://huggingface.co/datasets/gsarti/qe4pe) ([Sarti et al.](https://arxiv.org/abs/2503.03044)). We set the new rules before scoring them, after inspecting results for fragment application on these same 19 documents. The documents were held out from the 20-document history examples. There is no fresh validation set here. The evidence covers translation post-editing, not original writing.

- Six answers per input came from two runs each of Claude Opus 5.6, Gemini 4 Neon High and GPT-6.2 Sol. The archive includes 344 batch responses across conditions. We used 8 Italian and 8 Dutch professionals in 8 within-language pairs. Excluding one Dutch segment (28-1, mismatched MT) leaves 122 Italian and 121 Dutch segments per person.
- For each answer, extract non-equal blocks against MT with Python SequenceMatcher, autojunk disabled. Group identical MT coordinates and replacement tokens. A gate opens if at least one edit occurs in five or more answers. For whole, add the larger of removed and inserted token counts for each agreed edit in a candidate, subtract that weight for each other edit. Take the highest positive score or keep MT. Ties prefer less MT distance and then fixed run order. No text is spliced.
- On open gates mbr minimizes total token Levenshtein distance to the six answers. Near minimizes distance to MT. Always uses mbr even outside the gate. Loo adapts [Qiu et al.](https://arxiv.org/pdf/2612.08502#page=3) to six runs. Score each answer by edit F1 against edits present in at least three of the other five runs. Ties favor fewer edits. Zero overlap leaves MT unchanged. Runs from the same model are dependent.
- Whole also ran with a paired editor's history (partner), no history (none), six Opus runs (opus6), and eleven other professionals' edits at a six-vote threshold (peer). Whole beat partner by 6.53 and none by 12.76. Partner speed may differ. None shares responses within language. Peer is a human comparison. Intervals omit generation variability.
- Sum distances and MT token counts separately for each person before dividing. Average the two people within each pair and then the eight pairs equally. Pair intervals use t = 2.3646. Document intervals resample ten and nine source IDs within the two batches with replacement, sharing each draw across people, languages and methods (Python seed 20261225, 2,000 draws, zero-based positions 50 and 1950). The intervals address separate kinds of variation. No simultaneous confidence claim is made.
- counts.json contains only numerical rows and schema labels. Person IDs 0–7 are Italian, 8–15 Dutch, adjacent pairs. Each row has a document, segment, MT length n, gate, maximum candidate score top, distances to the final text, a best6 hindsight distance including MT on open gates, and chg_ distances to MT. Audit triples are zero-based row index, sample type (0 new, 1 old positive, 2 corresponding new output), and judgment (0 no clear major problem, 1 severe, 2 uncertain). Reproduction starts at those counts. It cannot regenerate the answers, reconstruct the texts or rejudge their meaning.
