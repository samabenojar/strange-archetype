"""Compare nested endpoint budgets on paired planted-field blocks."""

import argparse
import hashlib
import json
from pathlib import Path

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_support as support
from archetypal_dynamics.lattice_bispectrum import Law
from archetypal_dynamics.lattice_feasibility import write_result


WINDOWS = (96, 192)
GAP_START = 192
GAP_END = 256
BLOCKS = 32
DEVELOPMENT_SEED = 28201801
HOLDOUT_SEED = 28201802
HOLDOUT_FIELDS = {
    "axial": ((0.492, 0.172), None),
    "diagonal": ((0.488, 0.174), None),
    "two_dimensional": ((0.36, 0.38, 0.165, 0.055), -0.61),
}


def field_law(stratum, label, fresh):
    law = identity.field_law(stratum, label, False)
    if not fresh or label == "0":
        return law
    amplitudes, nuisance = HOLDOUT_FIELDS[stratum]
    modes, phases = law.modes, law.phases
    if nuisance is not None:
        modes = (*modes[:-1], (1, 4))
        phases = (*phases[:-1], nuisance)
    if label == "W":
        amplitudes = tuple(amplitude / 2 for amplitude in amplitudes)
    return Law(modes, amplitudes, phases, law.velocity)


def score_block(job):
    support.FRAMES = GAP_END + max(WINDOWS)
    results = {str(window): {} for window in WINDOWS}
    for name, traces in support.point_records(*job, field_law):
        scores = {label: support.scores(points) for label, points in traces.items()}
        gap = {label: series[GAP_START:GAP_END].mean(axis=0)
               for label, series in scores.items()}
        for window in WINDOWS:
            start = slice(GAP_START - window, GAP_START)
            stop = slice(GAP_END, GAP_END + window)
            early = {label: identity.endpoint_profile(points[start]) for label, points in traces.items()}
            late = {label: identity.endpoint_profile(points[stop]) for label, points in traces.items()}
            early_scores = {label: series[start].mean(axis=0) for label, series in scores.items()}
            late_scores = {label: series[stop].mean(axis=0) for label, series in scores.items()}
            results[str(window)][name] = {
                path: {
                    "early_power": float(early_scores[a][0]),
                    "gap_power": float(gap[b][0]),
                    "late_power": float(late_scores[c][0]),
                    "shape_distance": identity.shape_distance(early[a], late[c]),
                    "baseline_distance": support.vector_distance(early_scores[a][1:], late_scores[c][1:]),
                }
                for path, (a, b, c) in support.PATHS.items()
            }
    return results


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def returns(report):
    rows = {}
    for cell, supports in report["summary"].items():
        rows[cell] = {}
        for name, paths in supports.items():
            a = paths["A0A"]
            rows[cell][name] = {key: a[key] for key in ("end_shape", "power_gates", "accepted")}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    args.out.mkdir()
    study = Path("experiments/independent-excitable-lattice")
    historical_path = identity.HISTORICAL_FREEZE
    historical = json.loads(historical_path.read_text())["limits"]
    provenance = {
        "base": "73acc51",
        "files": {str(path): digest(path) for path in (
            Path(__file__), study / "endpoint-window-protocol.md", historical_path,
            *(Path("archetypal_dynamics").glob("lattice_*.py")), Path("uv.lock"),
        )},
        "development_seed": DEVELOPMENT_SEED, "holdout_seed": HOLDOUT_SEED,
        "holdout_fields": HOLDOUT_FIELDS, "blocks": BLOCKS,
    }
    development_path = args.out / "development.json"
    print("Lattice paired development started", flush=True)
    records = support.panel(DEVELOPMENT_SEED, BLOCKS, False, args.workers, score_block)
    summaries = {}
    for window in WINDOWS:
        name = str(window)
        cells = {cell: [row[name] for row in rows] for cell, rows in records.items()}
        limits = identity.calibrate(cells)
        report = identity.assess(cells, limits, historical)
        eligible = (all(limit["gap"] > 0 for limit in limits.values())
                    and report["endpoint_passed"] and report["combined_passed"])
        summaries[name] = {"limits": limits, "eligible": eligible, "returns": returns(report),
                           "endpoint_passed": report["endpoint_passed"],
                           "combined_passed": report["combined_passed"]}
    write_result(development_path, {"provenance": provenance, "cells": records, "windows": summaries})
    qualified = [window for window in WINDOWS if summaries[str(window)]["eligible"]]
    decision = {"development": summaries, "selected_window": min(qualified, default=None)}
    window = decision["selected_window"]
    print(f"Lattice development complete, selected endpoint length: {window}", flush=True)
    if window is not None:
        freeze_path = args.out / "freeze.json"
        freeze = dict(provenance, development_sha256=digest(development_path), window=window,
                      limits=summaries[str(window)]["limits"])
        write_result(freeze_path, freeze)
        records = support.panel(HOLDOUT_SEED, BLOCKS, True, args.workers, score_block)
        cells = {cell: [row[str(window)] for row in rows] for cell, rows in records.items()}
        report = identity.assess(cells, freeze["limits"], historical)
        write_result(args.out / "holdout.json", {
            "freeze_sha256": digest(freeze_path), "cells": cells, **report,
        })
        decision.update(endpoint_passed=report["endpoint_passed"],
                        combined_passed=report["combined_passed"], holdout_returns=returns(report))
    write_result(args.out / "decision.json", decision)
    print("Lattice phase complete", flush=True)


if __name__ == "__main__":
    main()
