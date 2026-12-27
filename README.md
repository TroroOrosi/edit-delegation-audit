# Edit Delegation Audit

Self-contained, standard-library-only tools and count-only reproducibility packages for writers, translation teams, editors, and AI editing system designers evaluating whether showing past edits to an AI actually reduces final rework before delegating manuscripts.

No manuscript text, model responses, private drafts, third-party packages, or network access are required to replay the numbers or run the local check tool.

## Packages

| Folder | Question & Key Result | Command |
|---|---|---|
| [`任せる前に/`](任せる前に/はじめに.md) | 自分の原稿（変更履歴つきWord `.docx` または前後の組6組以上）で、直しの記録を見せたAIに任せると手直しが増えるか減るかを任せる前に手元で確かめる道具。標準ライブラリのみ・送信なし。合計と組別の手直し回数（レーベンシュタイン距離）および残した語の削除箇所を表示。 | `任せる前に.py` を原稿のフォルダへ写し、そこで `python 任せる前に.py 作る .` → AIへ貼付 → `python 任せる前に.py 数える .`（Macは `python3`） |
| [`順序検算/`](順序検算/README.md) | 翻訳者16人（qe4pe）×AI 3社（168回答、欠落0）で、本人の直し記録を見せたAIは同僚の平均（0.382）より本人に近い所を消す（0.507、最良の同僚1人 0.503 とは互角）が、本人の仕上がりまでの手直しは機械訳のまま（222）より増える（275；Gemini 241・Opus 255・GPT 330）。直した順序の追加は +0.93［−1.85, +3.71］で事前基準（千語あたり5語）に届かず打ち切り。 | `cd 順序検算 && python -I reproduce.py`（Macは `python3`） |
| [`consensus-editing/`](consensus-editing/README.md) | 6回中5回以上が一致した箇所だけ直すと、手直しは機械訳1,000トークンあたり8.13回減り、目標の20回に届きませんでした。変更833件から抽出した40件のうち7件で、評価したAI 2社がともに重大な欠陥を指摘しました。 | `cd consensus-editing && python -I reproduce.py` |
| [`whole-answer-selection/`](whole-answer-selection/README.md) | 同じ回答から一案を丸ごと選ぶか、機械訳を残すと、手直しは1,000トークンあたり3.92回減りました。この方式で改善する案だけを選べた場合も上限は10.99回です。人の作業時間は未測定です。 | `cd whole-answer-selection && python -I reproduce.py` |
| [`reason-labels/`](reason-labels/README.md) | Does adding LAMP's 7 short reason labels to highlighted edit examples make models follow the target editor more closely? On 49 paragraphs, editor-swap contrast **C = +0.0192 [−0.0215, +0.0600]** (below +0.10 target). On 47 exact-source paragraphs (exploratory), labels increased matched removals by **+10.55** and removals of editor-retained words by **+19.63** per 1,000 source words. Includes a guide to measuring both counts on your own drafts before delegating edits. | `cd reason-labels && python -I reproduce.py` (add `--all` for all 18 + 30 rows) |
| [`candidate-selection/`](candidate-selection/README.md) | 3社のAI候補3本から1本を選ぶ2つの規則（削除量合わせ・6語種の重み）は、本人と同じ削除を減らさずに残した語の削除だけを減らせるか。一様選択（原文千語あたり同じ削除 167.75、残した語の削除 176.49）に対し、両規則とも残した語の削除（−26.57 / −30.94）と同時に本人と同じ削除（−18.64 / −20.95）も減り、採用リストは空（不採用）。 | `cd candidate-selection && python -I reproduce.py` |

## Requirements

- Python 3.10+ (standard library only; `python -I` writes no `.pyc` or output files).
- Each audit subfolder is independently verifiable: copy only that subfolder to an empty directory and run `python -I reproduce.py`.
- `任せる前に/` runs locally on your own `.docx` (tracked changes) or `_前`/`_後` file pairs without sending data anywhere from the script (note: pasting the generated prompt files into your AI chat sends those prompt texts to your AI provider).

## Source Data Reference

- Chakrabarty, T., Laban, P., & Wu, C.-S. (2025). *Can AI writing be salvaged? Mitigating Idiosyncrasies and Improving Human-AI Alignment in the Writing Process through Edits* (LAMP). [arXiv:2409.14509v5](https://arxiv.org/html/2409.14509v5), [Writing_Alignment](https://github.com/salesforce/creativity_eval/tree/main/Writing_Alignment).
- Sarti, G., et al. (2025). *QE4PE: Word-level Quality Estimation for Human Post-Editing*. [arXiv:2503.03044](https://arxiv.org/abs/2503.03044), [gsarti/qe4pe](https://huggingface.co/datasets/gsarti/qe4pe) (Apache-2.0).
