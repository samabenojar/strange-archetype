"""Develop and then independently validate the experienced-helper detector."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import analysis, social_roles
from .social_roles import CONDITIONS, NEGATIVES, generate, scores

PROTOCOL = Path(__file__).resolve().parents[1] / "experiments/002-social-roles/protocol.md"
SEEDS = {"develop": 27021, "holdout": 27022}
POPULATIONS = 100


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def settings():
    paths = [PROTOCOL, Path(__file__), Path(social_roles.__file__), Path(analysis.__file__)]
    return {"seeds": SEEDS, "populations": POPULATIONS, "numpy": np.__version__,
            "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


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
    results, truths = {}, {}
    conditions = NEGATIVES if stage == "develop" else CONDITIONS
    for index, condition in enumerate(conditions):
        results[condition], truths[condition] = [], []
        for replicate in range(POPULATIONS):
            events, truth = generate([SEEDS[stage], index, replicate], condition)
            values = scores(events)
            results[condition].append(values)
            truths[condition].append(truth)

    def errors(condition, threshold):
        missed = 0
        for values, truth in zip(results[condition], truths[condition], strict=True):
            if values is None or np.flatnonzero(values > threshold).tolist() != truth:
                missed += 1
        return missed

    with TemporaryDirectory(dir=out) as tmp:
        archive = Path(tmp) / stage
        archive.mkdir()
        write_json(archive / "truth.json", truths)
        # Null actor score denotes failure of the repeated-benefit requirement.
        encoded = {k: [None if row is None else [float(x) if np.isfinite(x) else None
                                                  for x in row] for row in rows]
                   for k, rows in results.items()}
        write_json(archive / "scores.json", encoded)
        if stage == "develop":
            cutoff = next((k / 100 for k in range(101)
                           if all(errors(c, k / 100) <= 5 for c in NEGATIVES)), None)
            write_json(archive / "freeze.json", {"cutoff": cutoff, "settings": config})
        passed = cutoff is not None
        lines = [f"# Experienced helper calibration — {stage}", "", f"Cutoff: {cutoff}", "",
                 "| Condition | Count / 100 | 95% Wilson interval | Criterion |",
                 "|---|---:|---:|---|"]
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
        (archive / "report.md").write_text("\n".join(lines) + "\n")
        archive.rename(dest)
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=SEEDS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if evaluate(args.stage, args.out) else 2)
