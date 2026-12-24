# Edit Delegation Audit (LAMP Count-Only Reproducibility Packages)

Self-contained, standard-library-only verification packages for editors and AI editing system designers evaluating whether showing edit examples, reason labels, or post-generation selection rules improves alignment without removing words the editor retained.

No manuscript text, model responses, private drafts, third-party packages, or network access are required to replay the numbers.

## Packages

| Folder | Question & Key Result | Replay Command |
|---|---|---|
| [`reason-labels/`](reason-labels/README.md) | Does adding LAMP's 7 short reason labels to highlighted edit examples make models follow the target editor more closely? On 49 paragraphs, editor-swap contrast **C = +0.0192 [−0.0215, +0.0600]** (below +0.10 target). On 47 exact-source paragraphs (exploratory), labels increased matched removals by **+10.55** and removals of editor-retained words by **+19.63** per 1,000 source words. Includes a guide to measuring both counts on your own drafts before delegating edits. | `cd reason-labels && python -I reproduce.py` (add `--all` for all 18 + 30 rows) |
| [`candidate-selection/`](candidate-selection/README.md) | 3社のAI候補3本から1本を選ぶ2つの規則（削除量合わせ・6語種の重み）は、本人と同じ削除を減らさずに残した語の削除だけを減らせるか。一様選択（原文千語あたり同じ削除 167.75、残した語の削除 176.49）に対し、両規則とも残した語の削除（−26.57 / −30.94）と同時に本人と同じ削除（−18.64 / −20.95）も減り、採用リストは空（不採用）。 | `cd candidate-selection && python -I reproduce.py` |

## Requirements

- Python 3.10+ (standard library only; `python -I` writes no `.pyc` or output files).
- Each subfolder is independently verifiable: copy only that subfolder to an empty directory and run `python -I reproduce.py`.

## Source Data Reference

- Chakrabarty, T., Laban, P., & Wu, C.-S. (2025). *Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits* (LAMP). [arXiv:2409.14509v5](https://arxiv.org/html/2409.14509v5), [Writing_Alignment](https://github.com/salesforce/creativity_eval/tree/main/Writing_Alignment).
