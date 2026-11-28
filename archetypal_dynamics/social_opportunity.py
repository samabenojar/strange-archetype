"""Compare and freeze detectors for helping when effective help is possible."""
import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, social_calibration, social_response, social_roles
from .social_calibration import POPULATIONS, write_json
from .social_response import ENCOUNTER_SHAPE
from .social_roles import CONDITIONS, NEGATIVES, POSITIVES, Encounters, generate

PROTOCOL = Path(__file__).resolve().parents[1] / "experiments/002c-social-opportunity/protocol.md"
SEEDS = {"develop": 27221, "holdout": 27222}
CURRENT = "current"
PUBLISHED_CURRENT_CUTOFF = .44
PER_WINDOW = "eligible_per_window"
POOLED = "eligible_pooled"
METHODS = (CURRENT, PER_WINDOW, POOLED)


@dataclass
class OpportunityScores:
    scores: dict[str, np.ndarray]
    window_scores: dict[str, np.ndarray]
    peer_gate: np.ndarray
    eligible_counts: np.ndarray


def score_opportunities(events: Encounters) -> OpportunityScores | None:
    """Compute blinded actor scores while retaining the two window measurements."""
    arrays = (events.opened, events.effective, events.peers, events.present)
    if any(array.shape != ENCOUNTER_SHAPE for array in arrays) or not events.present.all():
        return None
    eligible = events.effective[:, :, 1, 0]
    if not np.all(events.effective == eligible[:, :, None, None, :]):
        return None
    counts = eligible.sum(axis=-1)
    if np.any(counts == 0):
        return None

    opened = events.opened.astype(int)
    novice_preference = opened[:, :, :, 0] - opened[:, :, :, 1]
    interaction = novice_preference[:, :, 1] - novice_preference[:, :, 0]
    eligible_sum = np.where(eligible, interaction, 0).sum(axis=-1)
    eligible_rate = eligible_sum / counts
    ineligible_count = ENCOUNTER_SHAPE[-1] - counts
    current_window = None
    if np.all(ineligible_count > 0):
        ineligible_sum = interaction.sum(axis=-1) - eligible_sum
        current_window = (eligible_sum * ineligible_count - ineligible_sum * counts) / (
            counts * ineligible_count
        )

    helped = events.opened[:, :, 1, 0] & eligible
    peers = events.peers[:, :, 1, 0]
    peer_gate = np.empty(counts.shape, dtype=bool)
    for window, actor in np.ndindex(peer_gate.shape):
        peer_gate[window, actor] = np.unique(peers[window, actor, helped[window, actor]]).size >= 2
    eligible_both = peer_gate.all(axis=0)
    pooled = eligible_sum.sum(axis=0) / counts.sum(axis=0)
    window_scores = {PER_WINDOW: eligible_rate}
    scores = {
        PER_WINDOW: np.where(eligible_both, eligible_rate.min(axis=0), -np.inf),
        POOLED: np.where(eligible_both, pooled, -np.inf),
    }
    if current_window is not None:
        window_scores[CURRENT] = current_window
        scores[CURRENT] = np.where(eligible_both, current_window.min(axis=0), -np.inf)
    return OpportunityScores(scores, window_scores, peer_gate, counts)


def collect(seed):
    results, truths = {}, {}
    for index, condition in enumerate(CONDITIONS):
        results[condition], truths[condition] = [], []
        for replicate in range(POPULATIONS):
            events, truth = generate([seed, index, replicate], condition)
            observation = score_opportunities(events)
            current = None if observation is None else observation.scores.get(CURRENT)
            archived = social_response.scores(events)
            if (current is None) != (archived is None) or (
                current is not None and not np.array_equal(current, archived)
            ):
                raise ValueError("current score disagrees with experiment 2b")
            results[condition].append(observation)
            truths[condition].append(truth)
    return results, truths


def actor_scores(observation, method):
    return None if observation is None else observation.scores.get(method)


def errors(scores, truths, cutoff):
    return sum(
        values is None or np.flatnonzero(values > cutoff).tolist() != truth
        for values, truth in zip(scores, truths, strict=True)
    )


def settings():
    paths = [PROTOCOL, Path(__file__)]
    paths.extend(Path(module.__file__) for module in (
        analysis, social_calibration, social_response, social_roles
    ))
    return {
        "seeds": SEEDS, "populations": POPULATIONS, "numpy": np.__version__,
        "detector": POOLED, "benchmarks": [CURRENT, PER_WINDOW],
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
    }


def summary_values(rows, truths, condition):
    return np.array([
        np.max(row) if condition in NEGATIVES else row[truth[0]]
        for row, truth in zip(rows, truths, strict=True) if row is not None
    ])


def quantiles(values):
    if not values.size:
        return "—"
    return " / ".join(f"{value:.3f}" for value in
                      np.quantile(values, [.1, .5, .9], method="inverted_cdf"))


def discrimination(positive, negative):
    if not positive.size or not negative.size:
        return "—"
    left, right = positive[:, None], negative[None, :]
    return f"{((left > right).mean() + .5 * (left == right).mean()):.3f}"


def make_report(stage, results, truths, by_method, cutoffs):
    lines = [
        f"# Helping when help is possible — {stage}", "",
        "## Opportunity frequency", "",
        "| Condition | Eligible / matched indices across all actors | Planted actor eligible per window, p10 / median / p90 |",
        "|---|---:|---:|",
    ]
    for condition, observations in results.items():
        counts = [row.eligible_counts for row in observations if row is not None]
        total = sum(count.sum() for count in counts)
        indices = sum(count.size * ENCOUNTER_SHAPE[-1] for count in counts)
        fraction = f"{total:,} / {indices:,} ({total / indices:.1%})" if indices else "—"
        focal = np.array([
            count.eligible_counts[:, truth[0]]
            for count, truth in zip(observations, truths[condition], strict=True)
            if count is not None and truth
        ]).ravel()
        lines.append(f"| {condition} | {fraction} | {quantiles(focal)} |")

    passed = False
    for method, by_condition in by_method.items():
        cutoff = cutoffs[method]
        lines.extend([
            "", f"## {method}", "", f"Cutoff {cutoff}", "",
            "Positive distributions use the planted actor. Negative distributions use the highest actor score per population. "
            "Peer-gate failures retain a score of −∞. Unscorable populations count against validation.", "",
            "| Condition | Score p10 / median / p90 | Exact identifications or false/unscorable / 100 | 95% Wilson interval |",
            "|---|---:|---:|---:|",
        ])
        summaries = {}
        method_passed = cutoff is not None
        for condition, rows in by_condition.items():
            values = summaries[condition] = summary_values(rows, truths[condition], condition)
            if cutoff is None:
                lines.append(f"| {condition} | {quantiles(values)} | — | — |")
                continue
            misses = errors(rows, truths[condition], cutoff)
            negative = condition in NEGATIVES
            count = misses if negative else POPULATIONS - misses
            low, high = analysis.wilson_interval(count, POPULATIONS)
            method_passed &= misses <= (5 if negative else 10)
            lines.append(f"| {condition} | {quantiles(values)} | {count} | {low:.3f}–{high:.3f} |")
        negative_scores = np.concatenate([summaries[condition] for condition in NEGATIVES])
        lines.extend(["", "AUC against pooled negative population maxima (ties count as half): " +
                      ", ".join(f"{condition} {discrimination(summaries[condition], negative_scores)}"
                                for condition in POSITIVES) + "."])
        if method == POOLED:
            passed = method_passed

    lines.extend([
        "", "## Two-window score requirement", "",
        "The cutoff is fixed within each row. Both comparisons retain the requirement for "
        "effective help to two distinct novice peers in each window. Exact labels require the planted actor alone.", "",
        "| Method | Positive | Planted actor qualifies in either window | Planted actor qualifies in both | Exact labels, either / both | False or unscorable range per control, either / both |",
        "|---|---|---:|---:|---:|---:|",
    ])
    comparisons = (
        (CURRENT, cutoffs[CURRENT], "current recalibrated"),
        (CURRENT, PUBLISHED_CURRENT_CUTOFF, "current published"),
        (PER_WINDOW, cutoffs[PER_WINDOW], "eligible per window"),
    )
    for method, cutoff, label in comparisons:
        if cutoff is None:
            continue
        either = {
            condition: [
                None if row is None or method not in row.window_scores else
                np.where(row.peer_gate.all(axis=0), row.window_scores[method].max(axis=0), -np.inf)
                for row in observations
            ]
            for condition, observations in results.items()
        }
        both = by_method[method]
        negative_ranges = []
        for variant in (either, both):
            counts = [errors(variant[condition], truths[condition], cutoff) for condition in NEGATIVES]
            negative_ranges.append(f"{min(counts)}–{max(counts)}")
        for condition in POSITIVES:
            qualified = [
                sum(row is not None and row[truth[0]] > cutoff
                    for row, truth in zip(variant[condition], truths[condition], strict=True))
                for variant in (either, both)
            ]
            exact = [POPULATIONS - errors(variant[condition], truths[condition], cutoff)
                     for variant in (either, both)]
            lines.append(f"| {label} ({cutoff:.2f}) | {condition} | {qualified[0]} | {qualified[1]} | "
                         f"{exact[0]} / {exact[1]} | {' / '.join(negative_ranges)} |")
    lines.extend(["", f"Frozen detector {'passed' if passed else 'failed'} all comparison criteria."
                  if stage == "holdout" else "Development cutoffs use negative controls only."])
    return passed, "\n".join(lines) + "\n"


def evaluate(stage, out):
    out.mkdir(exist_ok=True, parents=True)
    destination = out / stage
    if destination.exists():
        raise FileExistsError(destination)
    config = settings()
    if stage == "holdout":
        lock = json.loads((out / "develop/freeze.json").read_text())
        cutoffs = lock["cutoffs"]
        if lock["settings"] != config or set(cutoffs) != set(METHODS) or cutoffs[POOLED] is None:
            raise ValueError("development freeze unavailable or incompatible")
    results, truths = collect(SEEDS[stage])
    by_method = {
        method: {condition: [actor_scores(row, method) for row in rows]
                 for condition, rows in results.items()}
        for method in METHODS
    }
    if stage == "develop":
        cutoffs = {
            method: next(
                (step / 100 for step in range(401)
                 if all(errors(rows[condition], truths[condition], step / 100) <= 5
                        for condition in NEGATIVES)), None,
            )
            for method, rows in by_method.items()
        }

    passed, report = make_report(stage, results, truths, by_method, cutoffs)
    with TemporaryDirectory(dir=out) as tmp:
        archive = Path(tmp) / stage
        archive.mkdir()
        write_json(archive / "truth.json", truths)
        write_json(archive / "scores.json", {
            method: {condition: [
                None if row is None else [float(x) if np.isfinite(x) else None for x in row]
                for row in rows
            ] for condition, rows in by_condition.items()}
            for method, by_condition in by_method.items()
        })
        if stage == "develop":
            write_json(archive / "freeze.json", {"cutoffs": cutoffs, "settings": config})
        (archive / "report.md").write_text(report)
        archive.rename(destination)
    return cutoffs[POOLED] is not None if stage == "develop" else passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=SEEDS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if evaluate(args.stage, args.out) else 2)
