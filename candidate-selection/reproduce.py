"""Recount the locked post-generation choice from count rows only.

Standard library only. This file does not read source text, model answers,
or the twenty shown pairs. Leave-one-out and the gold-informed ceiling stay
recorded numbers: they are not recomputed here, and they are not adoption rules.
"""
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CRIT = 2.968686684153546
ARMS = ("uniform", "volume", "selector")


def cross_value(cells):
    vals = [[0.0] * 3 for _ in range(3)]
    for sys_i in range(3):
        for gold_i in range(3):
            num, den = cells[sys_i][gold_i]
            vals[sys_i][gold_i] = num / den if den > 0 else 0.0
    total = 0.0
    for left, right in ((0, 1), (0, 2), (1, 2)):
        total += (vals[left][left] - vals[left][right]) - (vals[right][left] - vals[right][right])
    return total / 3.0


def rate_1000(same, tokens):
    if tokens <= 0:
        return 0.0
    return 1000 * same / tokens


def arm_totals(rows, arm, writers=range(3), skip_abstain=False):
    same = kept = tokens = 0.0
    cells = [[[0.0, 0.0] for _ in range(3)] for _ in range(3)]
    for row in rows:
        block = row[arm]
        active = [w for w in writers if not (skip_abstain and block["abstain"][w])]
        if not active:
            continue
        for w in active:
            same += block["same"][w]
            kept += block["kept"][w]
            tokens += row["tokens"]
            for gold_i in range(3):
                num, den = block["pos"][w][gold_i]
                cells[w][gold_i][0] += num
                cells[w][gold_i][1] += den
    return same, kept, tokens, cells


def jackknife(groups, statistic):
    full = statistic([row for group in groups for row in group])
    left_out = []
    for hold in range(len(groups)):
        rows = [row for i, group in enumerate(groups) if i != hold for row in group]
        left_out.append(statistic(rows))
    center = sum(left_out) / len(left_out)
    spread = sum((value - center) ** 2 for value in left_out)
    se = math.sqrt((len(groups) - 1) / len(groups) * spread)
    return full, se


def interval(full, se):
    return full - CRIT * se, full + CRIT * se


def metric_pair(rows, arm):
    same, kept, tokens, cells = arm_totals(rows, arm)
    return rate_1000(same, tokens), rate_1000(kept, tokens), cross_value(cells)


def writer_rate(rows, arm, writer_i):
    same, _, tokens, _ = arm_totals(rows, arm, writers=(writer_i,))
    return rate_1000(same, tokens)


def subset_kept(rows, arm):
    _, kept, tokens, _ = arm_totals(rows, arm, skip_abstain=True)
    kept_u = tokens_u = 0.0
    for row in rows:
        for w in range(3):
            if row[arm]["abstain"][w]:
                continue
            kept_u += row["uniform"]["kept"][w]
            tokens_u += row["tokens"]
    if tokens <= 0:
        return 0.0
    return rate_1000(kept, tokens) - rate_1000(kept_u, tokens_u)


def diff_se(groups, arm, metric):
    def statistic(rows):
        return metric(rows, arm) - metric(rows, "uniform")

    return jackknife(groups, statistic)


def percentile(values):
    ordered = sorted(values)
    return ordered[50], ordered[1950]


def bootstrap_diff(groups, arm, metric):
    rng = random.Random(2026)
    draws = []
    for _ in range(2000):
        rows = [row for group in rng.choices(groups, k=len(groups)) for row in group]
        draws.append(metric(rows, arm) - metric(rows, "uniform"))
    return percentile(draws)


def subset_ok(groups, arm):
    for group in groups:
        if not any(not row[arm]["abstain"][w] for row in group for w in range(3)):
            return False
    return True


def levels(rows):
    out = {}
    for arm in ARMS:
        same, kept, tokens, _ = arm_totals(rows, arm)
        out[arm] = {"same_per_1000": rate_1000(same, tokens), "kept_per_1000": rate_1000(kept, tokens)}
    return out


def arm_report(groups, arm):
    same_full, same_se = diff_se(groups, arm, lambda rows, name: metric_pair(rows, name)[0])
    kept_full, kept_se = diff_se(groups, arm, lambda rows, name: metric_pair(rows, name)[1])
    pos_full, pos_se = diff_se(groups, arm, lambda rows, name: metric_pair(rows, name)[2])
    abstain = sum(sum(row[arm]["abstain"]) for group in groups for row in group)
    cells = 3 * sum(len(group) for group in groups)
    writer_points = []
    writers_positive = 0
    for writer_i in range(3):
        point, _ = diff_se(groups, arm, lambda rows, name, writer_i=writer_i: writer_rate(rows, name, writer_i))
        writer_points.append(point)
        if point > 0:
            writers_positive += 1
    subset_pass = False
    subset_ci = None
    if subset_ok(groups, arm):
        sub_full, sub_se = diff_se(groups, arm, lambda rows, name: subset_kept(rows, name))
        subset_ci = interval(sub_full, sub_se)
        subset_pass = subset_ci[1] <= 0
    rate = abstain / cells
    gates = {
        "same_lower": interval(same_full, same_se)[0] > 0,
        "kept_upper": interval(kept_full, kept_se)[1] <= 0,
        "subset_kept": subset_pass,
        "abstain": rate <= 0.5,
        "pos_point": pos_full > 0,
        "writers": writers_positive >= 2,
    }
    return {
        "same": {"point": same_full, "se": same_se, "ci": list(interval(same_full, same_se)),
                 "bootstrap": list(bootstrap_diff(groups, arm, lambda rows, name: metric_pair(rows, name)[0]))},
        "kept": {"point": kept_full, "se": kept_se, "ci": list(interval(kept_full, kept_se)),
                 "bootstrap": list(bootstrap_diff(groups, arm, lambda rows, name: metric_pair(rows, name)[1]))},
        "pos": {"point": pos_full, "se": pos_se, "ci": list(interval(pos_full, pos_se)),
                "bootstrap": list(bootstrap_diff(groups, arm, lambda rows, name: metric_pair(rows, name)[2]))},
        "abstain_rate": rate,
        "writer_same": writer_points,
        "subset_kept_ci": list(subset_ci) if subset_ci is not None else None,
        "gates": gates,
        "adopt_vs_uniform": all(gates.values()),
    }


def near(got, stored, path):
    if isinstance(stored, bool):
        if bool(got) != stored:
            raise SystemExit("mismatch %s: %r != %r" % (path, got, stored))
        return
    if isinstance(stored, (int, float)) and not isinstance(stored, bool):
        if abs(float(got) - float(stored)) > 1e-8:
            raise SystemExit("mismatch %s: %.12g != %.12g" % (path, got, stored))
        return
    if isinstance(stored, list):
        if len(got) != len(stored):
            raise SystemExit("mismatch %s length" % path)
        for i, item in enumerate(stored):
            near(got[i], item, "%s[%d]" % (path, i))
        return
    if isinstance(stored, dict):
        for key, item in stored.items():
            if key not in got:
                raise SystemExit("missing %s.%s" % (path, key))
            near(got[key], item, "%s.%s" % (path, key))
        return
    if got != stored:
        raise SystemExit("mismatch %s" % path)


def reject_text(value, where):
    if isinstance(value, str):
        if len(value) > 40:
            raise SystemExit("long string at %s" % where)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"preedit", "postedit", "prompt", "text", "answer", "raw"}:
                raise SystemExit("source key %s" % key)
            reject_text(item, where + "." + str(key))
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            reject_text(item, "%s[%d]" % (where, i))


def main():
    data = json.loads((ROOT / "select_counts.json").read_text(encoding="utf-8"))
    reject_text(data, "root")
    if abs(data["summary"]["t_crit"] - CRIT) > 1e-12:
        raise SystemExit("critical value moved")
    if not data["use_selector"] or not data["loo"] > 0:
        raise SystemExit("selector flag does not match the locked run")
    groups_by = {}
    for row in data["rows"]:
        groups_by.setdefault(row["bundle"], []).append(row)
    groups = [groups_by[key] for key in sorted(groups_by)]
    rows = [row for group in groups for row in group]
    if len(groups) != 7 or len(rows) != 47:
        raise SystemExit("expected 7 bundles and 47 paragraphs")
    got_levels = levels(rows)
    near(got_levels, data["summary"]["levels"], "levels")
    report = {}
    for arm in ("volume", "selector"):
        report[arm] = arm_report(groups, arm)
    report["selector"]["beats_volume"] = (
        report["selector"]["same"]["point"] >= report["volume"]["same"]["point"]
        and report["selector"]["kept"]["point"] <= report["volume"]["kept"]["point"]
    )
    report["selector"]["adopt"] = report["selector"]["adopt_vs_uniform"] and report["selector"]["beats_volume"]
    report["volume"]["adopt"] = report["volume"]["adopt_vs_uniform"]
    near(report, data["decision"], "decision")
    adopted = [name for name, result in report.items() if result["adopt"]]
    if adopted != data["summary"]["adopted"]:
        raise SystemExit("adoption list differs from recalculated decisions")
    if adopted:
        raise SystemExit("unexpected adoption for these fixed results")
    cells = 47 * 3
    for arm, reason in data["summary"]["reasons"].items():
        abstain = sum(sum(row[arm]["abstain"]) for row in rows)
        if reason["picked"] + reason["tie"] != cells or abstain != reason["tie"]:
            raise SystemExit("abstention does not match %s" % arm)
    ceiling = data["summary"]["ceiling"]
    if ceiling["no_room"] or not (ceiling["same_per_1000"] > ceiling["uniform_per_1000"]):
        raise SystemExit("stored ceiling does not match the locked reading")
    if 3 * ceiling["kept_used"] > ceiling["budget_kept"] * 3 + 1e-6:
        raise SystemExit("stored ceiling exceeds its kept-word budget")
    for name, result in report.items():
        for key in ("same", "kept"):
            stat = result[key]
            print(f"{name} {key}: {stat['point']:+.2f} [{stat['ci'][0]:+.2f}, {stat['ci'][1]:+.2f}]")
        failed = [key for key, passed in result["gates"].items() if not passed]
        if name == "selector" and not result["beats_volume"]:
            failed.append("beats_volume")
        print(f"{name}: adopt={result['adopt']}, failed={', '.join(failed)}")
    uniform = got_levels["uniform"]
    print(
        "PASS: 47 paragraphs, uniform same %.2f kept %.2f per 1000; adopted none"
        % (uniform["same_per_1000"], uniform["kept_per_1000"])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
