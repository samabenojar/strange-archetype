"""Calibrate a detector for opening in response to meaningful help opportunities."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, social_calibration, social_roles
from .social_calibration import POPULATIONS, write_json
from .social_roles import CONDITIONS, NEGATIVES, Encounters, generate

PROTOCOL = Path(__file__).resolve().parents[1] / "experiments/002b-social-response/protocol.md"
SEEDS = {"develop": 27121, "holdout": 27122}
ENCOUNTER_SHAPE = (2, 8, 2, 2, 32)


def scores(events: Encounters) -> np.ndarray | None:
    """Return each actor's smaller window score, or None for an unscorable population."""
    arrays = (events.opened, events.effective, events.peers, events.present)
    if any(array.shape != ENCOUNTER_SHAPE for array in arrays) or not events.present.all():
        return None

    effective = events.effective[:, :, 1, 0]
    if not np.all(events.effective == effective[:, :, None, None, :]):
        return None
    effective_count = effective.sum(axis=-1)
    ineffective_count = ENCOUNTER_SHAPE[-1] - effective_count
    if np.any((effective_count == 0) | (ineffective_count == 0)):
        return None

    opened = events.opened.astype(int)
    novice_preference = opened[:, :, :, 0] - opened[:, :, :, 1]
    interaction = novice_preference[:, :, 1] - novice_preference[:, :, 0]
    effective_sum = np.where(effective, interaction, 0).sum(axis=-1)
    ineffective_sum = interaction.sum(axis=-1) - effective_sum
    response = (effective_sum * ineffective_count - ineffective_sum * effective_count) / (
        effective_count * ineffective_count
    )

    effective_help = events.opened[:, :, 1, 0] & effective
    novice_peers = events.peers[:, :, 1, 0]
    for window, actor in np.ndindex(response.shape):
        if np.unique(novice_peers[window, actor, effective_help[window, actor]]).size < 2:
            response[window, actor] = -np.inf
    return response.min(axis=0)


def settings():
    source_paths = [
        PROTOCOL, Path(__file__), Path(social_roles.__file__), Path(analysis.__file__),
        Path(social_calibration.__file__),
    ]
    return {
        "seeds": SEEDS,
        "populations": POPULATIONS,
        "numpy": np.__version__,
        "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths},
    }


def evaluate(stage, out):
    out.mkdir(exist_ok=True, parents=True)
    dest = out / stage
    if dest.exists():
        raise FileExistsError(dest)
    config = settings()
    if stage == "holdout":
        lock = json.loads((out / "develop/freeze.json").read_text())
        if lock["settings"] != config or lock["cutoff"] is None:
            raise ValueError("development freeze unavailable or incompatible")
        cutoff = lock["cutoff"]

    conditions = NEGATIVES if stage == "develop" else CONDITIONS
    results, truths = {}, {}
    for index, condition in enumerate(conditions):
        results[condition], truths[condition] = [], []
        for replicate in range(POPULATIONS):
            events, truth = generate([SEEDS[stage], index, replicate], condition)
            results[condition].append(scores(events))
            truths[condition].append(truth)

    def errors(condition, threshold):
        return sum(
            values is None or np.flatnonzero(values > threshold).tolist() != truth
            for values, truth in zip(results[condition], truths[condition], strict=True)
        )

    if stage == "develop":
        cutoff = next(
            (step / 100 for step in range(401)
             if all(errors(condition, step / 100) <= 5 for condition in NEGATIVES)),
            None,
        )

    passed = cutoff is not None
    lines = [
        f"# Meaningful-help response calibration — {stage}", "", f"Cutoff: {cutoff}", "",
        "| Condition | Count / 100 | 95% Wilson interval | Criterion |",
        "|---|---:|---:|---|",
    ]
    if cutoff is not None:
        for condition in conditions:
            misses = errors(condition, cutoff)
            negative = condition in NEGATIVES
            count = misses if negative else POPULATIONS - misses
            low, high = analysis.wilson_interval(count, POPULATIONS)
            passed &= misses <= (5 if negative else 10)
            criterion = "≤5 false or unscorable" if negative else "≥90 exact identifications"
            lines.append(f"| {condition} | {count} | {low:.3f}–{high:.3f} | {criterion} |")
    lines += ["", "Decision: " + ("passed" if passed else "failed")]

    with TemporaryDirectory(dir=out) as tmp:
        archive = Path(tmp) / stage
        archive.mkdir()
        write_json(archive / "truth.json", truths)
        # A null actor score marks failure of the distinct-peer requirement.
        encoded = {
            condition: [
                None if row is None else [float(value) if np.isfinite(value) else None for value in row]
                for row in rows
            ]
            for condition, rows in results.items()
        }
        write_json(archive / "scores.json", encoded)
        if stage == "develop":
            write_json(archive / "freeze.json", {"cutoff": cutoff, "settings": config})
        (archive / "report.md").write_text("\n".join(lines) + "\n")
        archive.rename(dest)
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=SEEDS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if evaluate(args.stage, args.out) else 2)
