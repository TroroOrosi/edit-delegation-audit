# Before delegating an edit, count what the AI removes

A model can match more of your cuts simply by cutting more. On 47 English paragraphs where three professional writers edited the same source, adding short reason labels to examples of their edits produced both of these changes per 1,000 source words:

| Compared with showing the same edits without labels | Change | Paired 95% interval |
|---|---:|---:|
| Words removed by both the model and the target editor | **+10.55** | +5.76 to +15.64 |
| Words removed by the model that the editor left in place | **+19.63** | +14.94 to +24.59 |

These counts are exploratory. We calculated them after seeing the primary result. The intervals resample only seven batches, so their endpoints are imprecise. The deletion table pools three models and three editors. It cannot tell you the change for any one model or editor.

A replacement counts as removing the original word. A disagreement may be a good alternative edit. We did not ask the writers which changes they would accept.

Did the labels make the model follow **that editor** more closely than the other two? On the full set of 49 paragraphs, the change in our position-adjusted editor-swap score was **C = +0.0192 [−0.0215, +0.0600]**. The interval includes zero and falls below our pre-specified +0.10 target. That target is in score units. It sets no safety threshold for accepting edits.

**Recalculate from the six files.** Run `python -I reproduce.py` in this folder with Python 3.10 or later. Add `--all` for all 48 results. No installation, network connection or manuscript is needed beyond Python and these files.

## Two numbers to measure on your own drafts

1. Set aside drafts you already edited. Give the model examples from other drafts and only the original of each test draft. Compare your current method and the proposed change on the same drafts. Keep the edits as suggestions.
2. Mark positions in each original that you deleted or replaced (H), and those the model deleted or replaced (A). Count positions, even when a word occurs twice. A replacement at the same position counts as a match even if the new wording differs.
3. Pool the counts over the drafts. Divide each by the total number of **original** words and multiply by 1,000:
   - **Matched removals** (`match_per_1000`): positions in both A and H.
   - **Removals of retained words** (`outside_target_per_1000`): positions in A but absent from H.

For example, in a 500-word draft you remove positions 8 and 42. The model removes 8, 19 and 42. The rates are 4 matches and 2 disagreements per 1,000. If it removes just 8, the rates are 2 and 0. Fewer disagreements can come at the cost of fewer matches. For a tool meant to imitate your cuts, look for more matches without more disagreements. Review the changed passages before adopting it. If two editors worked on the same drafts, also swap whose examples you supply to test whether matches are specific to one editor.

### Check the arithmetic by hand

Sum the four columns of each arm in `deletion_counts.json`. The denominator is 9,839 source words × 3 models × 3 editors = 88,551 word positions per condition. The counts below are pooled across those nine comparisons. In the JSON, each row holds the first three counts followed by nine times the source length.

| Condition | Both removed | Only the model removed relative to this editor | Of those, all three editors kept |
|---|---:|---:|---:|
| Highlighted edits (`diff_only`) | 15,742 | 16,599 | 6,371 |
| Same edits with labels (`with_reason`) | 16,676 | 18,337 | 7,090 |

The two changes are (16,676 − 15,742) × 1,000 / 88,551 = **+10.55** and (18,337 − 16,599) × 1,000 / 88,551 = **+19.63**. The last column contributes **+8.12** of the second change. These are net changes across conditions. The counts do not track which individual removals were added or reversed.

The baseline matters. Showing 20 before/after examples without highlights (`raw_20`) versus no examples (`none`) changed matches by **+2.83 [−8.83, +18.33]** and removals of retained words by **−36.93 [−56.65, −15.28]**. Comparing labels directly with no examples gives **−6.34 [−23.24, +12.77]** for the latter. Only the comparison with the *same highlighted edits* tests adding the label instruction and tags together.

## What This Adds Beyond LAMP §6 and §7.2

The corpus, seven-category taxonomy, and multi-editor subset come from Chakrabarty, Laban, and Wu, [*Can AI writing be salvaged?* (LAMP, arXiv:2409.14509v5)](https://arxiv.org/html/2409.14509v5):

- **What LAMP §5.2, §6, and §7.2 established:**
  - In **§5.2 & §6.1 (Table 9)**, three editors (W3, W12, W16) editing the same 50 paragraphs reached **0.57** span-level General Precision and **0.23** Categorical Precision. Few-shot LLM detectors peaked at **0.46** General and **0.21** Categorical Precision. LAMP used precision to penalize over-prediction of spans.
  - In **§6.2–§6.3 (Table 12)**, a two-step detect-and-rewrite pipeline with 25-shot category prompts was judged by 12 experts across 600 three-way rankings: Writer-edited ranked best (mean **1.50**), LLM-edited second (**1.99** for both automatic and oracle spans), and unedited LLM drafts worst (**2.51**).
  - In **§7.2**, qualitative examples showed that LLMs can imitate local cliché simplification or sentence splitting, while struggling with grounded detail (`Lack of Specificity and Detail`).
- **What the new comparisons test:**
  1. The swap compares matches with the editor whose examples were supplied against matches with the other editors on the same paragraphs. Adjusting within thirds reduces the influence of a shared tendency to cut near paragraph endings. A positive contrast can reflect other differences between example sets, including the material each writer edited. It cannot establish that the model learned the writer’s reasoning.
  2. Span precision and preference rankings do not say how many source words a model removed that a particular editor retained. We count those positions separately, including the subset retained by all three. Testing the consequences for voice, quality or review time requires human assessment.

---

## Results on LAMP

### Experimental setup
The multi-editor subset of the [LAMP release](https://github.com/salesforce/creativity_eval/tree/main/Writing_Alignment) supplies 50 records per editor. Matching the first 160 ASCII letters of each lowercased source yields 49 keys common to all three files. Of these, 47 sources also match after normalizing quotation marks and whitespace. For the two exceptions we compare positions by index on the 49-paragraph analysis and also report a 47-paragraph sensitivity analysis.

We lowercase English text, normalize curly quotes and extract tokens with `[a-z']+`. With the original first and the revision second, Python’s `difflib.SequenceMatcher` (`autojunk=False`) marks the original positions in delete and replace operations. Insertions add no removals. Different alignments can change which repeated words count.

For each editor (W3, W12, W16), we sampled 20 Literary Fiction pairs from `LAMP-train-val-test.json` (split seed 42). We excluded reannotations, the 49 test keys and records sharing a normalized writing instruction with the W3 test set. Each set of 20 contains seven GPT-4o, seven Claude 3.5 Sonnet and six Llama 3 70B drafts. Across the 60 examples, we found no overlap with the 49 test records on those keys, instructions or source URLs. Rechecking the split requires the original data and saved indices.

The 49 test paragraphs were grouped into seven batches of seven. The model keys in the JSON and `--all` output correspond to these settings:

| Key | Model setting |
|---|---|
| `opus` | Claude Opus 5.6 |
| `gemini` | Gemini 4 Neon High |
| `codex-mid` | GPT 6.2 Sol Medium |

After merging the two capitalizations of Fantasy in the `W3` and `W12` metadata, those 49 paragraphs span 40 `Literary Fiction`, 5 `Personal Experience`, 3 `Fantasy`, and 1 `Creative NonFiction` (38 / 5 / 3 / 1 in the 47 exact-source subset). The `W16` metadata lists all 49 as `Literary Fiction`.

We retained one response per model and prompt. We did not measure variation across repeated generations. All 210 saved responses across Experiment 1 (`none`, `raw_20`) and Experiment 2 (`diff_only`, `with_reason`) parsed cleanly.

- `raw_20`: 20 full before/after example pairs (earlier run; reference baseline for E and T).
- `diff_only`: the exact same 20 full pairs plus extracted changed spans (`original -> edited`) from LAMP's `fine_grained_edits` whose non-empty `originalText` matched `preedit` as a normalized substring (406/437 spans included: W3 171/186, W12 106/115, W16 129/136; 31 pure-insertion or unmatched spans excluded from both `diff_only` and `with_reason`).
- `with_reason`: identical to `diff_only` except for one phrase in the instruction and normalized `[Category]` prefixes on each span (21/21 prompt pairs verified identical after removing the added clause and labels; interleaved with `diff_only` in the same run).

### 1. Primary comparison: position-controlled cross-editor deletion contrast (pre-specified)

For each model and format, let $M_{w,h}$ be the 3×3 matrix pairing example editor $w$ with reference editor $h$. Let A and H be model and human removal positions. For a paragraph of length n, the boundaries are 0, floor(n/3), floor(2n/3) and n. Within each paragraph third (beginning, middle, end), we compute observed token-deletion overlap $h_b$ by counting positions removed by both. The band length is $L_b$. We use chance overlap $e_b = |A_b||H_b|/L_b$, and attainable overlap $u_b = \min(|A_b|, |H_b|)$, then sum across all evaluated paragraphs before dividing: $M_{w,h} = \sum(h_b - e_b) / \sum(u_b - e_b)$. The cross-editor contrast is the average of the three 2×2 swap contrasts:

$$\text{Contrast} = \frac{1}{3}\sum_{i<j}\big[(M_{i,i}-M_{i,j})+(M_{j,j}-M_{j,i})\big] = 2\big(\overline{M}_{\text{diag}} - \overline{M}_{\text{off-diag}}\big)$$

averaged with equal weight across the three models. All 95% intervals use 2,000 paired bootstrap draws (fixed seed `2026`) shared across formats and models within each scheme. Sort the 2,000 values and take entries 51 and 1,951 (counting from 1). Compute contrasts before rounding.

| Row (comparison or arm) | 49 paragraphs (primary) | 47 exact-source paragraphs | 7-batch block resample | Per-model point estimates (49 pars: Opus / Gemini / GPT 6.2 Sol) |
|---|---:|---:|---:|---|
| **C: `with_reason − diff_only`** *(interleaved)* | **+0.0192** [−0.0215, +0.0600] | +0.0225 [−0.0179, +0.0655] | +0.0192 [−0.0319, +0.0716] | +0.0364 / +0.0258 / −0.0045 (2/3 pos) |
| E: `diff_only − raw_20` *(reference)* | +0.0101 [−0.0288, +0.0523] | +0.0113 [−0.0286, +0.0536] | +0.0101 [−0.0291, +0.0462] | −0.0416 / +0.0808 / −0.0088 (1/3 pos) |
| T: `with_reason − raw_20` *(reference)* | +0.0294 [−0.0182, +0.0767] | +0.0338 [−0.0112, +0.0803] | +0.0294 [−0.0207, +0.0853] | −0.0052 / +0.1065 / −0.0133 (1/3 pos) |
| `raw_20` (single arm) | +0.0434 [−0.0221, +0.1055] | +0.0398 [−0.0212, +0.0983] | +0.0434 [−0.0040, +0.0887] | +0.0328 / +0.0328 / +0.0645 |
| `diff_only` (single arm) | +0.0535 [+0.0015, +0.1054] | +0.0511 [+0.0027, +0.1036] | +0.0535 [+0.0076, +0.1037] | −0.0087 / +0.1136 / +0.0557 |
| `with_reason` (single arm) | +0.0727 [+0.0148, +0.1355] | +0.0736 [+0.0146, +0.1326] | +0.0727 [+0.0266, +0.1206] | +0.0277 / +0.1394 / +0.0512 |

All three contrasts (C, E, T) cross zero and have upper bounds below the pre-specified practical threshold of **+0.10** across all three resampling schemes (18 rows total in `audit_primary.json`).

### 2. Exploratory deletion counts per 1,000 source word tokens (47 exact-source paragraphs)

Two of the 49 paragraphs (batch 5 item 6 and batch 6 item 2) had 1–2 word differences in `W16`'s source string in the original LAMP files. Excluding those two leaves 47 paragraphs with matching normalized sources (9,839 source word tokens). Pooling the three models and three target editors with equal weight (7-batch paired bootstrap, 2,000 draws, 30 rows total in `audit_deletions.json`):

| Condition or contrast | Target editor also deleted/replaced (`match_per_1000`) | Target editor retained (`outside_target_per_1000`) | All 3 editors retained (`all_keep_per_1000`) |
|---|---:|---:|---:|
| `none` (zero examples) | 164.91 [138.15, 194.74] | 213.41 [191.35, 231.95] | 91.07 [75.56, 105.86] |
| `raw_20` | 167.75 [144.72, 192.54] | 176.49 [167.86, 187.90] | 67.59 [58.86, 76.86] |
| `diff_only` | 177.77 [156.49, 200.69] | 187.45 [175.02, 204.38] | 71.95 [60.02, 83.69] |
| `with_reason` | 188.32 [164.44, 213.23] | 207.08 [193.62, 222.03] | 80.07 [67.37, 92.24] |
| **`with_reason − diff_only`** | **+10.55** [+5.76, +15.64] | **+19.63** [+14.94, +24.59] | **+8.12** [+5.47, +10.94] |
| `raw_20 − none` | +2.83 [−8.83, +18.33] | −36.93 [−56.65, −15.28] | −23.48 [−33.30, −13.50] |
| `diff_only − none` | +12.86 [−0.09, +28.77] | −25.96 [−46.76, −3.02] | −19.12 [−28.73, −9.20] |
| `with_reason − none` | +23.41 [+14.15, +35.19] | −6.34 [−23.24, +12.77] | −11.00 [−18.92, −2.88] |
| `diff_only − raw_20` | +10.03 [+7.71, +12.46] | +10.97 [+5.03, +17.36] | +4.36 [+0.21, +8.82] |
| `with_reason − raw_20` | +20.58 [+16.38, +24.12] | +30.59 [+23.53, +36.41] | +12.48 [+6.58, +18.11] |

*Note:* Token deletions come from word-level sequence alignment and therefore include source tokens replaced during a rewrite (`match_per_1000 + outside_target_per_1000` equals total source tokens removed or replaced per 1,000).

---

## Evidence Boundaries and What Remains Untested

### Statistical and scope limits of these counts
- **Fixed editors and models:** Bootstrap intervals resample the 49/47 paragraphs or 7 batches while treating the 3 editors and 3 models as fixed. They do not quantify generalization error to unseen editors or model families. With only 7 batches, cluster-bootstrap intervals are coarse.
- **Exploratory status and timing:** The deletion-count table is exploratory (computed after inspecting the primary result). The `none` and `raw_20` responses were collected in the same first run (24 December, JST). The second run (25 December, JST) interleaved `diff_only` and `with_reason` for **C**. Comparisons across runs, including **E** and **T**, may reflect timing or run differences as well as prompt changes.
- **Audit scope of this package:** These files verify the aggregation and bootstrap intervals from pre-computed counts alone. Re-verifying the raw token alignments and prompt equivalence requires the original LAMP corpus, prompt files, split file, and saved model responses.

### Untested if you add other prompting or modeling conditions
- **Free-text rationales or editorial notes:** We tested only LAMP’s seven short category names. Prose explanations, style guides and dialogue feedback remain untested.
- **Placebo / shuffled-label controls:** We did not run a shuffled-label control to separate label semantics from prompt length or bracketed tag formatting.
- **Other regimes:** Fewer or more examples (e.g., 5 vs. 70), single-paragraph calls (instead of 7-paragraph batches), post-generation candidate selection / abstention in this experiment, fine-tuning, human-authored source drafts (LAMP sources are LLM-generated creative writing, mostly `Literary Fiction` with only 9/49 paragraphs in `Personal Experience`, `Fantasy`, or `Creative NonFiction`—per-genre generalization, technical/business non-fiction, and non-English manuscripts are all untested here).

### Untested before auto-applying edits to a real manuscript
- **No human quality evaluation of disagreements:** A retained word removed by the model (`outside_target_per_1000`) is a disagreement with one reference edit. It does not prove semantic damage or bad prose. Valid alternative rewrites can produce different token alignments (see [Dahlmeier and Ng, M²](https://aclanthology.org/N12-1067/)).
- **Edits beyond deletion are not scored here:** Word insertions, phrasing quality of replacements, factual fidelity, tone shifts, and human acceptance rate are not captured by these two deletion metrics.
- **No validated auto-apply threshold:** This package does not establish when a model is safe to auto-apply changes without human review, nor does it measure editor review time. Treat these two counts as pre-delegation screening checks in suggestion mode, analogous to separating risk and coverage before abstaining or delegating ([Geifman and El-Yaniv, SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html)).

---

## Replay the Numbers

Copy only this folder to any fresh directory and run with Python 3.10+ (standard library only, no network, no files written):

```bash
python -I reproduce.py
```

Expected output:

```text
PASS: 18 primary rows and 30 deletion rows (2,000 paired draws each)
C=+0.0192 [-0.0215, +0.0600]
E=+0.0101 [-0.0288, +0.0523]
T=+0.0294 [-0.0182, +0.0767]
match_per_1000: +10.55 [+5.76, +15.64]
outside_target_per_1000: +19.63 [+14.94, +24.59]
all_keep_per_1000: +8.12 [+5.47, +10.94]
```

Run `python -I reproduce.py --all` to print all 18 primary rows (with per-model estimates) and all 30 deletion rows.

### Package contents (6 files, counts and code only)

| File | Role |
|---|---|
| `README.md` | Study summary, LAMP comparison, limits, and usage guide |
| `reproduce.py` | Self-contained verification script (recomputes all 48 rows from counts with seed `2026`) |
| `primary_counts.json` | Per-model 3×3 matrices of 49-paragraph `(h−e, u−e)` terms, 7 batch groups, 47 exact-match indices, contrast definitions |
| `deletion_counts.json` | 47 matched-paragraph rows `[match, outside_target, all_keep, 9×source_tokens]` summed across 3 models × 3 editors (for `none`, each model's response is scored against all 3 editors), plus 7 batch groups and 6 paired contrasts |
| `audit_primary.json` | Expected 18 primary rows (6 contrasts/arms × 3 resampling schemes) and verified prompt-pair count (`21`) |
| `audit_deletions.json` | Expected 30 deletion rows (4 arms + 6 paired contrasts × 3 metrics), file counts, excluded indices (`[5,"6"], [6,"2"]`), and total source tokens (`9,839`) |

## References

- Chakrabarty, T., Laban, P., & Wu, C.-S. (2025). *Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits* (LAMP). [arXiv:2409.14509v5](https://arxiv.org/html/2409.14509v5)
- Dahlmeier, D., & Ng, H. T. (2012). *Better Evaluation for Grammatical Error Correction* (M²). [NAACL-HLT 2012](https://aclanthology.org/N12-1067/)
- Geifman, Y., & El-Yaniv, R. (2019). *SelectiveNet: A Deep Neural Network with an Integrated Reject Option*. [ICML 2019](https://proceedings.mlr.press/v97/geifman19a.html)
