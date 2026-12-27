"""Reproduce and verify all headline numbers of Experiment 5 from counts.json.
Standard library only (Python 3.10+). Run: python -I reproduce.py
"""
from collections import Counter
import hashlib
import json
import math
import random
import sys
from pathlib import Path

EXPECTED_SHA256 = "5331a52545cd416ecb00971737f945f8d9f10a1b7aceabc1200c6ccca8866a40"
TQ7 = 2.3646
TQ15 = 2.1314
B_DRAWS = 2000


def require(cond, msg):
    if not cond:
        sys.exit(f"FAIL: {msg}")


def load_counts(path):
    raw = path.read_bytes()
    digest = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    require(digest == EXPECTED_SHA256, f"counts.json checksum mismatch ({digest})")
    data = json.loads(raw.decode("utf-8"))
    pairs = data["pairs"]
    batches = data["batches"]
    all_docs = sorted(batches["A"] + batches["B"], key=int)
    require(len(pairs) == 8, f"expected 8 pairs, got {len(pairs)}")
    require(len(batches["A"]) == 10 and len(batches["B"]) == 9 and len(set(all_docs)) == 19, "invalid batches")
    rows = data["rows"]
    by = {}
    tok_by_person = {}
    for r in rows:
        key = (r["lang"], r["who"], r["doc"])
        require(key not in by, f"duplicate row {key}")
        by[key] = r
        tok_by_person[(r["lang"], r["who"])] = tok_by_person.get((r["lang"], r["who"]), 0) + r["n_tok"]
        require(r["n_tok"] > 0, f"non-positive n_tok in {key}")
        require(r["chg"]["raw"] == 0.0, f"non-zero raw change in {key}")
        for c in data["conditions"]:
            ed = r["ed"][c]
            chg = r["chg"][c]
            require(ed >= 0.0 and chg >= 0.0, f"negative count in {key} {c}")
            if c != "own_single_mean":
                require(abs(ed - r["ed"]["raw"]) <= chg + 1e-9, f"triangle inequality violated in {key} {c}")
    require(len(rows) == 16 * 19 == 304, f"expected 304 rows, got {len(rows)}")
    for lang, a, b in pairs:
        want_tok = 3000 if lang == "ita" else 2797
        for who in (a, b):
            require(tok_by_person.get((lang, who)) == want_tok, f"token total mismatch for {lang}/{who}")
            for d in all_docs:
                require((lang, who, d) in by, f"missing doc {d} for {lang}/{who}")
    aud = data["audit_blind_40_segments"]
    require(aud["n_per_language"] == 20, "unexpected audit n_per_language")
    cm, sn, bo = aud["codex_mid"], aud["sonnet"], aud["both_agreed_severe"]
    require(cm["ita_severe"] + cm["nld_severe"] == cm["total_severe"], "codex_mid audit sum")
    require(sn["ita_severe"] + sn["nld_severe"] == sn["total_severe"], "sonnet audit sum")
    require(bo["ita"] + bo["nld"] == bo["total"], "both_agreed audit sum")
    require(bo["ita"] <= min(cm["ita_severe"], sn["ita_severe"]), "both_agreed ita bound")
    require(bo["nld"] <= min(cm["nld_severe"], sn["nld_severe"]), "both_agreed nld bound")
    return data, pairs, batches, all_docs, by


def tint(vals, q):
    n = len(vals)
    m = sum(vals) / n
    s = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1) / n)
    return m, m - q * s, m + q * s


def parse_readme_tables(path):
    text = path.read_text(encoding="utf-8-sig")
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip().replace("**", "").replace("\u2212", "-") for c in s[1:-1].split("|")]
            rows.append(cells)
    return rows


def main():
    here = Path(__file__).resolve().parent
    data, pairs, batches, all_docs, by = load_counts(here / "counts.json")

    def person_rate(cond, lang, who, docs, field="ed"):
        num = sum(by[lang, who, d][field][cond] for d in docs)
        den = sum(by[lang, who, d]["n_tok"] for d in docs)
        return 1000.0 * num / den

    def pair_vals(cond, docs, field="ed"):
        return [
            0.5 * (person_rate(cond, lang, a, docs, field) + person_rate(cond, lang, b, docs, field))
            for lang, a, b in pairs
        ]

    def person_vals(cond, docs, field="ed"):
        return [person_rate(cond, lang, who, docs, field) for lang, a, b in pairs for who in (a, b)]

    # Verify per-document MT token denominators are shared across translators within each language
    tok_per_lang = {}
    people_by_lang = {"ita": [], "nld": []}
    for lang, a, b in pairs:
        people_by_lang[lang].extend((a, b))
    for lang, people in people_by_lang.items():
        ref_vec = [by[lang, people[0], d]["n_tok"] for d in all_docs]
        for who in people[1:]:
            require([by[lang, who, d]["n_tok"] for d in all_docs] == ref_vec, f"n_tok mismatch for {lang}/{who}")
        tok_per_lang[lang] = ref_vec

    # Precompute paired document-bootstrap weights (exact algebraic equivalent of per-person ratio average)
    rng = random.Random(20261225)
    weights_lang = {"ita": [], "nld": []}
    for _ in range(B_DRAWS):
        ds = (
            [rng.choice(batches["A"]) for _ in range(len(batches["A"]))]
            + [rng.choice(batches["B"]) for _ in range(len(batches["B"]))]
        )
        cnt = Counter(ds)
        for lang in ("ita", "nld"):
            tvec = tok_per_lang[lang]
            den = sum(cnt[d] * tvec[i] for i, d in enumerate(all_docs))
            weights_lang[lang].append([62.5 * cnt[d] / den for d in all_docs])

    lang_doc_ed = {}
    for c in data["conditions"]:
        for lang, people in people_by_lang.items():
            lang_doc_ed[(c, lang)] = [sum(by[lang, who, d]["ed"][c] for who in people) for d in all_docs]

    def boot_ci_diff(c1, c2):
        d_ita = [x - y for x, y in zip(lang_doc_ed[(c1, "ita")], lang_doc_ed[(c2, "ita")])]
        d_nld = [x - y for x, y in zip(lang_doc_ed[(c1, "nld")], lang_doc_ed[(c2, "nld")])]
        wi, wn = weights_lang["ita"], weights_lang["nld"]
        vals = [
            sum(x * w for x, w in zip(d_ita, wi[b])) + sum(x * w for x, w in zip(d_nld, wn[b]))
            for b in range(B_DRAWS)
        ]
        vals.sort()
        return vals[int(0.025 * B_DRAWS)], vals[int(0.975 * B_DRAWS)]

    print("1. Rework per 1,000 MT tokens (19 unseen qe4pe docs, 8 translator pairs = 16 people)")
    cond_stats = {}
    for c in data["conditions"]:
        m, lo, hi = tint(pair_vals(c, all_docs, "ed"), TQ7)
        cm = sum(pair_vals(c, all_docs, "chg")) / len(pairs)
        cond_stats[c] = (m, cm)
        print(f"  {c:16s}  rework {m:6.2f} [{lo:6.2f}, {hi:6.2f}]  changed vs MT {cm:6.2f}")

    print("\n2. Key comparisons (negative = first condition requires less rework)")
    comps = [
        ("own_3x2", "raw"),
        ("own_3x2", "partner_3x2"),
        ("own_3x2", "none_3x2"),
        ("own_3x2", "opus_1x6"),
        ("partner_3x2", "raw"),
        ("none_3x2", "raw"),
        ("opus_1x6", "raw"),
        ("own_3x2_k6", "raw"),
        ("own_3x2_del5", "raw"),
        ("own_single_mean", "raw"),
        ("col11_k5", "raw"),
        ("col11_k6", "raw"),
        ("col11_k8", "raw"),
    ]
    comp_stats = {}
    for c1, c2 in comps:
        dp = [x - y for x, y in zip(pair_vals(c1, all_docs), pair_vals(c2, all_docs))]
        d16 = [x - y for x, y in zip(person_vals(c1, all_docs), person_vals(c2, all_docs))]
        m, lo_p, hi_p = tint(dp, TQ7)
        _, lo_16, hi_16 = tint(d16, TQ15)
        lo_d, hi_d = boot_ci_diff(c1, c2)
        lt8 = sum(x < 0 for x in dp)
        lt16 = sum(x < 0 for x in d16)
        comp_stats[(c1, c2)] = (m, lo_p, hi_p, lo_d, hi_d, lt8, lt16)
        print(
            f"  {c1:15s} - {c2:11s}  {m:+7.2f}  pairs [{lo_p:+7.2f}, {hi_p:+7.2f}]"
            f"  docs [{lo_d:+7.2f}, {hi_d:+7.2f}]  <0: {lt8}/8 ({lt16}/16)"
        )

    print("\n3. Blind quality audit of 40 edited segments (20 Italian, 20 Dutch; own_3x2)")
    aud = data["audit_blind_40_segments"]
    n_tot = 2 * aud["n_per_language"]
    cm = aud["codex_mid"]
    sn = aud["sonnet"]
    bo = aud["both_agreed_severe"]
    print(f"  codex-mid severe defects : ita {cm['ita_severe']}/20, nld {cm['nld_severe']}/20, total {cm['total_severe']}/{n_tot} ({100*cm['total_severe']/n_tot:.1f}%)")
    print(f"  sonnet severe defects    : ita {sn['ita_severe']}/20, nld {sn['nld_severe']}/20, total {sn['total_severe']}/{n_tot} ({100*sn['total_severe']/n_tot:.1f}%)")
    print(f"  both agreed severe       : ita {bo['ita']}/20, nld {bo['nld']}/20, total {bo['total']}/{n_tot} ({100*bo['total']/n_tot:.1f}%)")

    _, _, hi_p_own, _, hi_d_own, _, _ = comp_stats[("own_3x2", "raw")]
    severe_rate = bo["total"] / n_tot
    gate_pass = (hi_p_own < -20.0) and (hi_d_own < -20.0) and (severe_rate < 0.05)
    print(f"\n4. Auto-apply gate (both upper bounds < -20 AND agreed severe defects < 5%): {'PASS' if gate_pass else 'FAIL'}")

    # Verify every cell of the three README.md tables against recomputed values
    readme_rows = parse_readme_tables(here / "README.md")
    mismatches = []

    def check_table_row(tag, expected_cells):
        if readme_rows.count(expected_cells) != 1:
            mismatches.append(f"{tag}: expected {expected_cells}")

    def fmt_ci(lo, hi):
        return f"[{lo:+.2f}, {hi:+.2f}]"

    headline_specs = [
        ("raw", "`raw` (untouched MT)"),
        ("own_3x2", "`own_3x2` (own record, 3 providers \u00d7 2, \u22655/6)"),
        ("partner_3x2", "`partner_3x2` (same-setting partner's record, \u22655/6)"),
        ("none_3x2", "`none_3x2` (no record, 3 providers \u00d7 2, \u22655/6)"),
        ("opus_1x6", "`opus_1x6` (own record, Opus \u00d7 6, \u22655/6)"),
        ("own_3x2_k6", "`own_3x2_k6` (secondary: 6/6 unanimous)"),
        ("own_single_mean", "`own_single_mean` (full rewrite, mean of 6 runs)"),
        ("col11_k6", "`col11_k6` (human colleagues: \u22656 of 11)"),
    ]
    for cond, label in headline_specs:
        rework, chg = cond_stats[cond]
        if cond == "raw":
            row = [label, f"{rework:.2f}", f"{chg:.2f}", "0.00", "\u2014", "\u2014", "\u2014"]
        else:
            m, lo_p, hi_p, lo_d, hi_d, lt8, _ = comp_stats[(cond, "raw")]
            row = [label, f"{rework:.2f}", f"{chg:.2f}", f"{m:+.2f}", fmt_ci(lo_p, hi_p), fmt_ci(lo_d, hi_d), f"{lt8}/8"]
        check_table_row(f"headline/{cond}", row)

    key_comp_specs = [
        ("own_3x2", "raw", "`own_3x2 - raw`"),
        ("own_3x2", "partner_3x2", "`own_3x2 - partner_3x2`"),
        ("own_3x2", "none_3x2", "`own_3x2 - none_3x2`"),
        ("own_3x2", "opus_1x6", "`own_3x2 - opus_1x6`"),
    ]
    for c1, c2, label in key_comp_specs:
        m, lo_p, hi_p, lo_d, hi_d, lt8, lt16 = comp_stats[(c1, c2)]
        check_table_row(
            f"comparison/{c1}-{c2}",
            [label, f"{m:+.2f}", fmt_ci(lo_p, hi_p), fmt_ci(lo_d, hi_d), f"{lt8}/8", f"{lt16}/16"],
        )

    audit_specs = [
        ("codex-mid", "`codex-mid` (GPT 6.2 Sol medium)", cm["ita_severe"], cm["nld_severe"], cm["total_severe"]),
        ("sonnet", "`sonnet` (Claude Sonnet 5.6)", sn["ita_severe"], sn["nld_severe"], sn["total_severe"]),
        ("both", "Both evaluators agreed", bo["ita"], bo["nld"], bo["total"]),
    ]
    for tag, label, ita_v, nld_v, tot_v in audit_specs:
        check_table_row(
            f"audit/{tag}",
            [label, f"{ita_v}/20", f"{nld_v}/20", f"{tot_v}/{n_tot}", f"{100*tot_v/n_tot:.1f}%"],
        )

    if mismatches:
        sys.exit("FAIL: README.md table mismatch:\n  " + "\n  ".join(mismatches))

    print("5. Integrity checks: checksum OK, 304 rows OK, README tables verified (8 conditions, 4 key comparisons, 3 audit rows).")
    print("PASS: all headline figures verified from counts.json (auto-apply gate = FAIL).")


if __name__ == "__main__":
    main()
