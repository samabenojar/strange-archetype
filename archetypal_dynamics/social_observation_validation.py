"""Select and independently validate an exposure design for regular helpers."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, social_calibration, social_identifiability, social_roles
from .analysis import wilson_interval
from .social_calibration import write_json
from .social_identifiability import ACTORS, observe
from .social_roles import CONDITIONS, NEGATIVES, POSITIVES

PROTOCOL = Path(__file__).resolve().parents[1] / "experiments/002e-social-observation-validation/protocol.md"
SEEDS = {"calibration": 27421, "selection": 27422, "holdout": 27423}
POPULATIONS = 2500
BATCH_SIZE = 100
NATURAL = "natural"
ENRICHED = "eligible"
EXPOSURES = {
    NATURAL: (128, 160, 176, 192, 208, 224, 256, 320, 352, 384, 416, 448, 480, 512),
    ENRICHED: (64, 80, 88, 96, 104, 112, 128, 160, 176, 192, 208, 224, 240, 256, 288),
}
FOCUS = {NATURAL: 192, ENRICHED: 96}
MATCHED = "matched_pooled"
TWO = "two_contrasts"
IDEAL_RANDOM = "ideal_random"
IDEAL_ALL = "ideal_all_controls"
PRACTICAL = (MATCHED, TWO)
RULES = PRACTICAL + (IDEAL_RANDOM, IDEAL_ALL)
CALIBRATION_FALSE_LIMIT = .035
FALSE_LIMIT = .05
SENSITIVITY_TARGET = .90
FIELDS = (
    "design", "total_probes", "rule", "cutoff", "condition", "count", "fraction",
    "ci_low", "ci_high", "median_total_eligible", "score_p95",
)


def observation_scores(eligible, openings, peer_bits):
    """Same populations supply the matched scores and the known-rate likelihood."""
    probes = eligible.sum(axis=1)
    counts = openings.sum(axis=1)
    base, unfamiliar_novice, familiar_experienced, target = np.moveaxis(counts, -1, 0)
    novice_gap = target - unfamiliar_novice
    experience_gap = target - familiar_experienced
    matched = (novice_gap - familiar_experienced + base) / np.maximum(probes, 1)
    two_contrasts = np.minimum(novice_gap, experience_gap) / np.maximum(probes, 1)
    peer_gate = ((peer_bits & (peer_bits - 1)) != 0).all(axis=1)
    ideal = target * np.log(8 / 3) + probes * np.log(.75)
    return np.stack((np.where(peer_gate, matched, -np.inf),
                     np.where(peer_gate, two_contrasts, -np.inf), ideal))


def simulate(seed, design, totals, condition):
    rng = np.random.default_rng([seed, tuple(EXPOSURES).index(design), CONDITIONS.index(condition)])
    scores = np.empty((len(totals), 3, POPULATIONS, ACTORS))
    focal = np.empty(POPULATIONS, dtype=int)
    opportunities = np.empty((len(totals), POPULATIONS), dtype=int)
    for start in range(0, POPULATIONS, BATCH_SIZE):
        rows = slice(start, min(start + BATCH_SIZE, POPULATIONS))
        size = rows.stop - start
        actor = focal[rows] = rng.integers(ACTORS, size=size)
        eligible = np.zeros((size, 2, ACTORS), dtype=int)
        openings = np.zeros((size, 2, ACTORS, 4), dtype=int)
        peer_bits = np.zeros((size, 2, ACTORS), dtype=np.uint8)
        previous = 0
        for index, total in enumerate(totals):
            length = total // 2
            count, opened, peers = observe(rng, condition, actor, length - previous, design == ENRICHED)
            eligible += count
            openings += opened
            peer_bits |= peers
            scores[index, :, rows] = observation_scores(eligible, openings, peer_bits)
            opportunities[index, rows] = eligible[np.arange(size), :, actor].sum(axis=1)
            previous = length
    return scores, focal, opportunities


def score_index(rule):
    return PRACTICAL.index(rule) if rule in PRACTICAL else len(PRACTICAL)


def fit_cutoffs(design, totals):
    negative_maxima = {
        condition: simulate(SEEDS["calibration"], design, totals, condition)[0].max(axis=-1)
        for condition in NEGATIVES
    }
    cutoffs = {}
    for index, total in enumerate(totals):
        by_rule = {}
        for rule in RULES:
            conditions = ("random",) if rule == IDEAL_RANDOM else NEGATIVES
            limit = FALSE_LIMIT if rule == IDEAL_RANDOM else CALIBRATION_FALSE_LIMIT
            rank = POPULATIONS - int(limit * POPULATIONS) - 1
            by_rule[rule] = float(max(
                np.sort(negative_maxima[condition][index, score_index(rule)])[rank]
                for condition in conditions
            ))
        cutoffs[total] = by_rule
    return cutoffs


def assess(seed, design, totals, cutoffs):
    records = []
    for condition in CONDITIONS:
        scores, focal, opportunities = simulate(seed, design, totals, condition)
        negative = condition in NEGATIVES
        for index, total in enumerate(totals):
            for rule, cutoff in cutoffs[total].items():
                sample = scores[index, score_index(rule)]
                maxima = sample.max(axis=-1)
                planted = sample[np.arange(POPULATIONS), focal]
                if negative:
                    successes = maxima > cutoff
                    distribution = maxima
                else:
                    if rule in PRACTICAL:
                        labelled = sample > cutoff
                        successes = (planted > cutoff) & (labelled.sum(axis=-1) == 1)
                    else:
                        # Argmax assigns a deterministic actor-ID tie break before comparing truth.
                        successes = (maxima > cutoff) & (sample.argmax(axis=-1) == focal)
                    distribution = planted
                count = int(successes.sum())
                low, high = wilson_interval(count, POPULATIONS)
                p95 = float(np.quantile(distribution, .95, method="inverted_cdf"))
                records.append(dict(zip(FIELDS, (
                    design, total, rule, cutoff, condition, count, count / POPULATIONS, low, high,
                    float(np.median(opportunities[index])), p95,
                ), strict=True)))
    return records


def group_records(records):
    grouped = {}
    for row in records:
        key = (row["design"], row["total_probes"], row["rule"])
        grouped.setdefault(key, {})[row["condition"]] = row
    return grouped


def valid(conditions):
    return (all(conditions[name]["ci_high"] <= FALSE_LIMIT for name in NEGATIVES)
            and all(conditions[name]["ci_low"] >= SENSITIVITY_TARGET for name in POSITIVES))


def cost(design, total):
    return total if design == NATURAL else total / social_identifiability.ELIGIBLE_FRACTION


def select(grouped):
    candidates = [
        key for key, conditions in grouped.items() if key[2] in PRACTICAL and valid(conditions)
    ]
    return min(candidates, key=lambda key: (cost(*key[:2]), key[0] != NATURAL,
                                          -grouped[key]["helper"]["ci_low"], key[2]), default=None)


def settings():
    paths = [PROTOCOL, Path(__file__)]
    paths.extend(Path(module.__file__) for module in (analysis, social_calibration, social_identifiability, social_roles))
    return {
        "seeds": SEEDS, "populations_per_condition": POPULATIONS, "numpy": np.__version__,
        "calibration_false_limit": CALIBRATION_FALSE_LIMIT,
        "false_limit": FALSE_LIMIT, "sensitivity_target": SENSITIVITY_TARGET,
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
    }


def percentage(row):
    return f"{row['fraction']:.1%} [{row['ci_low']:.1%}–{row['ci_high']:.1%}]"


def report(stage, grouped, selected):
    lines = [
        f"# Observation design — {stage}", "",
        f"{POPULATIONS:,} populations per condition. Probe counts are per actor across both windows. "
        "Intervals are two-sided 95% Wilson intervals.", "",
    ]
    if selected is None:
        lines.extend(["No practical candidate cleared the selection criteria.", ""])
    else:
        design, total, rule = selected
        winner = grouped[selected]
        lines.extend([
            f"Selected design: {design}, {total} probes, {rule}, cutoff {winner['helper']['cutoff']:.9g}.",
            f"Meets all seven interval criteria in this split: {'yes' if valid(winner) else 'no'}.", "",
        ])
    lines.extend([
        "| Design | Total | Rule | Regular exact ID | Stronger exact ID | Random | Habitual | Bottleneck | Personal | Novice |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for key, conditions in sorted(grouped.items()):
        design, total, rule = key
        if stage == "develop" and total != FOCUS[design] and key != selected:
            if rule not in PRACTICAL or not valid(conditions):
                continue
        rates = [percentage(conditions[name]) for name in POSITIVES + NEGATIVES]
        lines.append("| " + " | ".join([design, str(total), rule, *rates]) + " |")
    return "\n".join(lines) + "\n"


def evaluate(stage, output):
    output.mkdir(parents=True, exist_ok=True)
    destination = output / stage
    if destination.exists():
        raise FileExistsError(destination)
    config = settings()
    if stage == "develop":
        records = []
        cutoffs = {}
        for design, totals in EXPOSURES.items():
            cutoffs[design] = fit_cutoffs(design, totals)
            records.extend(assess(SEEDS["selection"], design, totals, cutoffs[design]))
        grouped = group_records(records)
        selected = select(grouped)
        lock = {"settings": config, "selected": selected, "cutoffs": None}
        if selected is not None:
            design, total, _ = selected
            lock["cutoffs"] = cutoffs[design][total]
        passed = selected is not None
    else:
        lock = json.loads((output / "develop/freeze.json").read_text())
        if lock["settings"] != config or lock["selected"] is None:
            raise ValueError("valid development freeze required before holdout")
        selected = tuple(lock["selected"])
        design, total, rule = selected
        if design not in EXPOSURES or total not in EXPOSURES[design] or rule not in PRACTICAL:
            raise ValueError("invalid observation design in freeze")
        if set(lock["cutoffs"]) != set(RULES) or not all(np.isfinite(list(lock["cutoffs"].values()))):
            raise ValueError("invalid cutoffs in freeze")
        records = assess(SEEDS["holdout"], design, (total,), {total: lock["cutoffs"]})
        grouped = group_records(records)
        passed = valid(grouped[selected])

    with TemporaryDirectory(dir=output) as tmp:
        archive = Path(tmp) / stage
        archive.mkdir()
        with (archive / "assessment.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(records)
        (archive / "report.md").write_text(report(stage, grouped, selected))
        if stage == "develop":
            write_json(archive / "freeze.json", lock)
        archive.rename(destination)
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("develop", "holdout"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if evaluate(args.stage, args.out) else 2)
