# Edit-Level Consensus Voting on Personalized Post-Editing (19 Unseen `qe4pe` Docs)

Can applying **only edits agreed on by 5 of 6 LLM runs** (3 providers × 2 runs, conditioned on the translator's own 20-document edit record) reduce rework below leaving the machine translation untouched — and without breaking sentences?

**Short answer: Do not auto-apply consensus edit spans.**
On 19 held-out documents from [`gsarti/qe4pe`](https://huggingface.co/datasets/gsarti/qe4pe) (Apache-2.0; [Sarti et al., 2025](https://arxiv.org/abs/2503.03044); 16 professional translators in 8 pairs across Italian and Dutch; 344 tool-free LLM runs, 0 missing segments, 0 tool calls, 0 voting conflicts), 5/6 edit-span voting reduced token-level Levenshtein rework by only **−8.13 edits per 1,000 MT tokens** (from **282.33** to **274.20**; ~2.9%). The 8-pair 95% $t$-interval crosses zero (**[−16.34, +0.09]**; 19-doc stratified bootstrap **[−14.08, −3.49]**), far short of the pre-registered −20 practical threshold.

More importantly, a blind quality audit of 40 edited segments by two independent AI evaluators found **17.5%–22.5% newly introduced severe grammatical or meaning defects** (**7/40 = 17.5%** agreed by both, including **5/20 = 25.0%** in Dutch; `codex-mid` 7/40 = 17.5%, `sonnet` 9/40 = 22.5%), exceeding the <5% practical gate. A failure we saw was **split-move / split-paraphrase failure**. Five or six runs agreed on removing words at the original location. No replacement at a single location reached five votes. In two of the seven jointly flagged cases, even the most popular rejected edit had only two votes. The combined text matched none of the six candidates in all seven cases. In four of those cases the distance to the saved post-edit still **improved by 1–4 edits**.

At the same time, the controls show two differences on this sample:
1. **The translator's own record helps consistently** over a same-setting partner's record (**−7.42** [−11.71, −3.13], 8/8 pairs, 14/16 translators) and over no record (**−15.58** [−20.01, −11.14], 8/8 pairs, 16/16 translators). No-record 5/6 voting *increases* rework (**+7.45**).
2. **The three-provider mix beat six Opus runs** (`opus_1x6`, [Goto, Sakai, & Watanabe, BEA 2026](https://arxiv.org/abs/2605.13624) style): **−14.81** [−29.18, −0.44] (19-doc CI [−19.36, −9.76], 6/8 pairs). The six-run Opus vote changed more text (162.99 changed tokens/1,000 vs 51.38 across 3 providers; **+6.68** vs untouched).

## Reproduce

Copy only the three files (`README.md`, `reproduce.py`, `counts.json`) into an empty directory and run:

```bash
python -I reproduce.py
```

Standard library only (Python 3.10+, no network or third-party packages). The script verifies the `counts.json` SHA-256 checksum and row invariants, recomputes all conditions and intervals, checks every number in the three tables below against `README.md`, prints `Auto-apply gate ... : FAIL` (the research decision), and exits 0 only if all integrity checks pass. A changed count or a mismatch in a checked data row causes a non-zero exit.

`counts.json` contains only per-translator, per-document token edit counts and the 40-segment blind audit summary (no source text, translations, model outputs, or private scripts).

## Headline numbers

| Condition (19 unseen docs, 8 pairs) | Rework / 1,000 MT tokens | Changed vs MT | Diff vs raw | 8-pair 95% CI | 19-doc 95% CI | Pairs < 0 |
|---|---:|---:|---:|---:|---:|---:|
| `raw` (untouched MT) | 282.33 | 0.00 | 0.00 | — | — | — |
| `own_3x2` (own record, 3 providers × 2, ≥5/6) | 274.20 | 51.38 | −8.13 | [−16.34, +0.09] | [−14.08, −3.49] | 5/8 |
| `partner_3x2` (same-setting partner's record, ≥5/6) | 281.62 | 51.38 | −0.71 | [−9.34, +7.92] | [−6.36, +3.57] | 4/8 |
| `none_3x2` (no record, 3 providers × 2, ≥5/6) | 289.78 | 42.71 | +7.45 | [−2.84, +17.73] | [+2.43, +11.92] | 2/8 |
| `opus_1x6` (own record, Opus × 6, ≥5/6) | 289.01 | 162.99 | +6.68 | [−15.36, +28.72] | [−1.95, +13.97] | 4/8 |
| `own_3x2_k6` (secondary: 6/6 unanimous) | 275.76 | 31.15 | −6.57 | [−11.66, −1.47] | [−10.97, −3.03] | 6/8 |
| `own_single_mean` (full rewrite, mean of 6 runs) | 319.21 | 263.33 | +36.89 | [+17.63, +56.14] | [+20.61, +50.59] | 1/8 |
| `col11_k6` (human colleagues: ≥6 of 11) | 277.00 | 14.79 | −5.33 | [−9.94, −0.71] | [−8.06, −2.13] | 6/8 |

### Pre-registered key comparisons

| Comparison (negative = first has less rework) | Mean diff | 8-pair 95% CI | 19-doc 95% CI | Pairs < 0 | Translators < 0 |
|---|---:|---:|---:|---:|---:|
| `own_3x2 − raw` | −8.13 | [−16.34, +0.09] | [−14.08, −3.49] | 5/8 | 12/16 |
| `own_3x2 − partner_3x2` | −7.42 | [−11.71, −3.13] | [−10.36, −4.91] | 8/8 | 14/16 |
| `own_3x2 − none_3x2` | −15.58 | [−20.01, −11.14] | [−20.32, −11.47] | 8/8 | 16/16 |
| `own_3x2 − opus_1x6` | −14.81 | [−29.18, −0.44] | [−19.36, −9.76] | 6/8 | 11/16 |

### Blind quality audit (40 edited segments under `own_3x2`)

| Evaluator (blind to condition and edit distance) | Italian (20 segs) | Dutch (20 segs) | Total (40 segs) | Severe defect rate |
|---|---:|---:|---:|---:|
| `codex-mid` (GPT 6.2 Sol medium) | 2/20 | 5/20 | 7/40 | 17.5% |
| `sonnet` (Claude Sonnet 5.6) | 4/20 | 5/20 | 9/40 | 22.5% |
| Both evaluators agreed | 2/20 | 5/20 | 7/40 | 17.5% |

## Study design and scope

- **Data & split**: 19 unseen `qe4pe` documents (`batchA`: 10 docs, `batchB`: 9 docs; disjoint from the 20-doc edit-history examples and prior 12-doc exploration set), 8 within-language translator pairs (16 professionals). One Dutch segment (`doc 28 seg 1`) had a mismatched MT across highlight conditions and was excluded pre-scoring across all conditions, leaving 122 Italian segments (3,000 MT tokens/translator) and 121 Dutch segments (2,797 MT tokens/translator).
- **Models & voting**: 2 runs each of Claude Opus 5.6 (high), Gemini 4 Neon High, and GPT 6.2 Sol (medium), executed tool-free in isolated empty directories (344 batch runs, 0 missing, 0 tool calls). The run log counts 200 Opus + 72 Gemini + 72 GPT responses. The six Opus runs include the two used in the cross-provider vote. Tokens use `re.findall(r"\w+|[^\s\w]", s)`. Non-equal edit spans against MT are extracted with `difflib.SequenceMatcher(..., autojunk=False)` and applied only when at least 5 of 6 runs produce the exact same span (0 voting conflicts). Rework is token Levenshtein distance to the translator's saved post-edit, summed per translator, divided by total MT tokens × 1,000, averaged within each pair, and weighted equally across the 8 pairs.
- **Intervals**: 8-pair 95% $t$-intervals use df = 7 ($t = 2.3646$); 19-doc 95% intervals resample 10 `batchA` and 9 `batchB` doc IDs with replacement, shared across translators, languages, and conditions (Python `Random(20261225)`, 2,000 draws, indices 50 and 1950). The two intervals quantify separate sources of variation and are not a joint simultaneous CI.
- **Related work**: Single-model edit-level majority voting was proposed for GEC by [Goto, Sakai, & Watanabe (BEA 2026, arXiv:2605.13624)](https://arxiv.org/abs/2605.13624), and partial-application breakage under multi-LLM edit voting was also noted for Chinese GEC by [Qiu et al. (2026, arXiv:2612.08502)](https://arxiv.org/abs/2612.08502). Here we test personalized translation post-editing against untouched MT, partner-record, no-record, and single-model controls on held-out documents.

## Caveats

- **Rework vs acceptable paraphrases**: Token Levenshtein distance penalizes valid paraphrases that differ from the translator's recorded wording; actual human rework could be lower if translators accept alternative phrasings. However, the 17.5%–22.5% severe defect rate from split-move / split-paraphrase edits is independent of paraphrase preference and blocks automatic partial patching.
- **`partner_3x2`**: Pairs share the same `qe4pe` highlight condition and closest edit volume, but differ in speed tier, so `own_3x2 − partner_3x2` reflects swapping to that specific partner's record (speed differences remain bundled).
- **`none_3x2`**: One 6-run no-record set per language is shared across all 4 pairs in that language; the 8-pair $t$-interval does not include generation variance of the no-record runs.
- **`opus_1x6`**: Single-model comparison is restricted to Opus 5.6 (high) × 6 vs the 3-provider ensemble; repeating other individual models 6 times was not tested.
- **Independent verification & boundaries**: All 8 headline conditions and 10 pairwise comparisons were independently recomputed from raw model answers and `qe4pe` by a separate clean-room script (`max_abs_err < 1e-12`). The run counts, missing-output and tool checks come from the private logs. The public audit table lets you recompute rates from the two language totals (Dutch agreement is 5 ÷ 20 = 25.0%). It does not include individual votes, the 40 texts or the edit traces behind the failure analysis. Reproduction here starts from `counts.json` and does not regenerate LLM answers, reconstruct texts, or re-judge segment quality.
