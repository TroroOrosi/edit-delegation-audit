"""Recompute all reported LAMP aggregates and paired 95% intervals from counts only.

Runs with the Python 3.10+ standard library and requires no corpus texts, prompts,
or model responses.
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path
from statistics import mean


ARMS = ("none", "raw_20", "diff_only", "with_reason")
METRICS = ("match_per_1000", "outside_target_per_1000", "all_keep_per_1000")
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 2026


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def summary(point: float, samples: list[float]) -> dict:
    ordered = sorted(samples)
    return {
        "estimate": round(point, 4),
        "ci95": [round(ordered[int(q * len(ordered))], 4) for q in (0.025, 0.975)],
    }


def compare_arms(rows: dict, groups: list[list[int]], paired: list[list[str]]) -> dict:
    full = Counter(i for group in groups for i in group)
    rng = random.Random(BOOTSTRAP_SEED)
    draws = [
        Counter(i for group in rng.choices(groups, k=len(groups)) for i in group)
        for _ in range(BOOTSTRAP_DRAWS)
    ]

    def aggregate(arm: str, weights: Counter) -> tuple[float, float, float]:
        totals = [0, 0, 0, 0]
        for i, weight in weights.items():
            for j, value in enumerate(rows[arm][i]):
                totals[j] += value * weight
        return tuple(1000 * x / totals[3] for x in totals[:3])

    pairs = [(arm, None) for arm in ARMS] + [(t, c) for t, c in paired]
    result = {}
    for treatment, control in pairs:
        def evaluate(weights: Counter) -> tuple[float, float, float]:
            treated = aggregate(treatment, weights)
            if control is None:
                return treated
            return tuple(x - y for x, y in zip(treated, aggregate(control, weights)))

        observed = evaluate(full)
        samples = list(zip(*(evaluate(weights) for weights in draws)))
        label = treatment if control is None else f"{treatment}-{control}"
        result[label] = {
            metric: summary(point, list(distribution))
            for metric, point, distribution in zip(METRICS, observed, samples)
        }
    return result


def primary_table(payload: dict) -> dict:
    groups = payload["groups"]
    full = [idx for group in groups for idx in group]
    tables = {}
    for scheme, population in (
        ("paragraph", [[i] for i in full]),
        ("exact", [[i] for i in payload["exact"]]),
        ("bundle", groups),
    ):
        rng = random.Random(BOOTSTRAP_SEED)
        point_indices = [idx for group in population for idx in group]
        weights = [Counter(point_indices)]
        weights.extend(
            Counter(idx for group in rng.choices(population, k=len(population)) for idx in group)
            for _ in range(BOOTSTRAP_DRAWS)
        )

        def score(matrix: list, selected: Counter) -> float:
            def cell(pair: list[list[float]]) -> float:
                numerators, denominators = pair
                denominator = sum(denominators[i] * mult for i, mult in selected.items())
                return (
                    sum(numerators[i] * mult for i, mult in selected.items()) / denominator
                    if denominator
                    else 0.0
                )

            values = [[cell(pair) for pair in row] for row in matrix]
            return sum(
                values[i][i] - values[i][j] + values[j][j] - values[j][i]
                for i, j in ((0, 1), (0, 2), (1, 2))
            ) / 3

        vectors = {
            arm: {
                engine: [score(matrix, selected) for selected in weights]
                for engine, matrix in data.items()
            }
            for arm, data in payload["matrices"].items()
        }
        for label, treatment, control in payload["contrasts"]:
            effects = vectors[treatment]
            if control:
                effects = {
                    e: [x - y for x, y in zip(cur, vectors[control][e])]
                    for e, cur in effects.items()
                }
            pooled = [mean(draw) for draw in zip(*effects.values())]
            tables.setdefault(label, {})[scheme] = {
                **summary(pooled[0], pooled[1:]),
                "per_engine": {e: round(vec[0], 7) for e, vec in effects.items()},
            }
    return tables


def verify_count_invariants(primary_payload: dict, deletion_payload: dict) -> None:
    n_primary = sum(len(g) for g in primary_payload["groups"])
    if n_primary != 49 or len(primary_payload["exact"]) != 47:
        raise SystemExit(f"Unexpected primary counts shape: {n_primary} total, {len(primary_payload['exact'])} exact")
    n_del = sum(len(g) for g in deletion_payload["groups"])
    if n_del != 47:
        raise SystemExit(f"Unexpected deletion paragraph count: {n_del}")
    for arm in ARMS:
        rows = deletion_payload["arms"][arm]
        if len(rows) != n_del:
            raise SystemExit(f"Row count mismatch for {arm}: {len(rows)}")
        for row in rows:
            match, outside, all_keep, tokens = row
            if not (0 <= all_keep <= outside and match >= 0 and match + outside <= tokens):
                raise SystemExit(f"Invalid deletion count row in {arm}: {row}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--all", action="store_true", help="Print all 18 primary rows and 30 deletion rows.")
    args = parser.parse_args()
    directory = args.directory

    primary_payload = read_json(directory / "primary_counts.json")
    deletion_payload = read_json(directory / "deletion_counts.json")
    verify_count_invariants(primary_payload, deletion_payload)

    primary = primary_table(primary_payload)
    risk = compare_arms(deletion_payload["arms"], deletion_payload["groups"], deletion_payload["paired"])

    expected_primary = read_json(directory / "audit_primary.json")["table"]
    expected_deletions = read_json(directory / "audit_deletions.json")["metrics"]
    if primary != expected_primary:
        raise SystemExit("Primary table did not reproduce")
    if risk != expected_deletions:
        raise SystemExit("Deletion table did not reproduce")

    print(
        f"PASS: {len(primary) * 3} primary rows and {len(risk) * 3} deletion rows "
        f"({BOOTSTRAP_DRAWS:,} paired draws each)"
    )
    if args.all:
        print("\n[Primary: position-controlled cross-editor contrast (18 rows)]")
        for label, schemes in primary.items():
            for scheme, stat in schemes.items():
                engs = ", ".join(f"{k}={v:+.4f}" for k, v in stat["per_engine"].items())
                print(
                    f"  {label:11s} {scheme:9s}: {stat['estimate']:+.4f} "
                    f"[{stat['ci95'][0]:+.4f}, {stat['ci95'][1]:+.4f}]  ({engs})"
                )
        print("\n[Deletions per 1,000 source tokens on 47 exact paragraphs (30 rows)]")
        for label, metrics in risk.items():
            for metric, stat in metrics.items():
                print(
                    f"  {label:21s} {metric:23s}: {stat['estimate']:+.2f} "
                    f"[{stat['ci95'][0]:+.2f}, {stat['ci95'][1]:+.2f}]"
                )
    else:
        for label in ("C", "E", "T"):
            stat = primary[label]["paragraph"]
            print(f"{label}={stat['estimate']:+.4f} [{stat['ci95'][0]:+.4f}, {stat['ci95'][1]:+.4f}]")
        for metric, stat in risk["with_reason-diff_only"].items():
            print(f"{metric}: {stat['estimate']:+.2f} [{stat['ci95'][0]:+.2f}, {stat['ci95'][1]:+.2f}]")


if __name__ == "__main__":
    main()
