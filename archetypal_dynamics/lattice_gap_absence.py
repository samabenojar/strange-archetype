"""Compare two 64-frame gap-power measurements on paired synthetic blocks."""

import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_endpoint_windows as pilot
from archetypal_dynamics import lattice_support as support
from archetypal_dynamics.lattice_feasibility import write_result

STUDY = Path("experiments/independent-excitable-lattice")
PILOT_DECISION = STUDY / "endpoint-window-decision.json"
PROTOCOL = STUDY / "gap-absence-protocol.md"
DESIGNS = ("within_frame", "cross_frame")
MIN_LAG = 8
HOLDOUT_SEED = 28201902
GAP_START, GAP_END = pilot.GAP_START, pilot.GAP_END
ENDPOINT = max(pilot.WINDOWS)
FRAME_PAIRS = np.triu_indices(GAP_END - GAP_START, k=MIN_LAG)


def cross_frame_power(points):
    phases = (-2 * np.pi / support.SIDE) * (points @ support.POWER_MODES.T)
    coefficients = np.exp(1j * phases).mean(axis=1)
    left, right = FRAME_PAIRS
    return float((coefficients[left] * coefficients[right].conjugate()).real.sum(axis=1).mean())


def score_block(job):
    records = {}
    previous_frames = support.FRAMES
    support.FRAMES = GAP_END + ENDPOINT
    try:
        for name, traces in support.point_records(*job, pilot.field_law):
            summaries = {}
            for label, points in traces.items():
                power = support.scores(points)[:, 0]
                summaries[label] = {
                    "early_power": float(power[:GAP_START].mean()),
                    "late_power": float(power[GAP_END:].mean()),
                    "early_shape": identity.endpoint_profile(points[:GAP_START]),
                    "late_shape": identity.endpoint_profile(points[GAP_END:]),
                    "within_frame": float(power[GAP_START:GAP_END].mean()),
                    "cross_frame": cross_frame_power(points[GAP_START:GAP_END]),
                }
            records[name] = {
                path: {
                    "early_power": summaries[a]["early_power"],
                    "late_power": summaries[c]["late_power"],
                    "shape_distance": identity.shape_distance(
                        summaries[a]["early_shape"], summaries[c]["late_shape"]
                    ),
                    **{design: summaries[b][design] for design in DESIGNS},
                }
                for path, (a, b, c) in support.PATHS.items()
            }
    finally:
        support.FRAMES = previous_frames
    return records


def score_path(records, design, floor, ceiling, shape_ceiling):
    presence = np.array([min(row["early_power"], row["late_power"]) >= floor for row in records])
    absence = np.array([row[design] <= ceiling for row in records])
    shape = np.array([row["shape_distance"] <= shape_ceiling for row in records])
    power = presence & absence
    joint = shape & power
    return {
        "shape_accepts": int(shape.sum()),
        "presence_misses": int((~presence).sum()),
        "absence_misses": int((~absence).sum()),
        "power_accepts": int(power.sum()),
        "joint_accepts": int(joint.sum()),
        "shape_only_misses": int((~shape & power).sum()),
        "power_only_misses": int((shape & ~power).sum()),
        "both_misses": int((~shape & ~power).sum()),
        "joint_misses": int((~joint).sum()),
    }


def assess(cells, design, limits):
    def assess_paths(rows, name):
        results = {}
        for path in support.PATHS:
            counts = score_path(
                [row[name][path] for row in rows], design,
                limits["presence"]["threshold"], limits["absence"]["threshold"],
                limits["end_shape"][name]["threshold"],
            )
            target = identity.MIN_MATCH if path == "A0A" else identity.MAX_NONMATCH
            qualifies = (lambda count: count >= target) if path == "A0A" else (lambda count: count <= target)
            counts["joint_passed"] = qualifies(counts["joint_accepts"])
            if path in ("A0A", "A0B", "A0C"):
                counts["endpoint_passed"] = qualifies(counts["shape_accepts"])
            results[path] = counts
        return results

    summary = {
        cell: {name: assess_paths(rows, name) for name in identity.SUPPORTS}
        for cell, rows in cells.items()
    }
    paths = [row for cell in summary.values() for name in cell.values() for row in name.values()]
    return {
        "endpoint_passed": all(row.get("endpoint_passed", True) for row in paths),
        "combined_passed": all(row["joint_passed"] for row in paths),
        "summary": summary,
    }


def inputs():
    files = [Path(module.__file__) for module in (
        identity, pilot, support, identity.bispectrum, support.previous,
    )]
    files.extend((Path(__file__), PROTOCOL, PILOT_DECISION, identity.HISTORICAL_FREEZE, Path("uv.lock")))
    pilot_limits = json.loads(PILOT_DECISION.read_text())["development"][str(ENDPOINT)]["limits"]
    historical = json.loads(identity.HISTORICAL_FREEZE.read_text())["limits"]
    return {
        "baseline_commit": "5e761d7",
        "hashes": {str(path.resolve().relative_to(Path.cwd())): identity.digest(path) for path in files},
        "development_seed": pilot.DEVELOPMENT_SEED,
        "holdout_seed": HOLDOUT_SEED,
        "holdout_fields": json.loads(json.dumps(pilot.HOLDOUT_FIELDS)),
        "blocks": pilot.BLOCKS,
        "endpoint_frames": ENDPOINT,
        "gap_frames": GAP_END - GAP_START,
        "minimum_frame_lag": MIN_LAG,
        "min_match": identity.MIN_MATCH,
        "max_nonmatch": identity.MAX_NONMATCH,
        "limits": {**historical, "end_shape": pilot_limits},
    }


def assess_designs(cells, limits):
    return {design: assess(cells, design, limits) for design in DESIGNS}


def selected_design(reports):
    return next(
        (design for design in DESIGNS
         if reports[design]["endpoint_passed"] and reports[design]["combined_passed"]),
        None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "freeze", "holdout"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--development", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--workers", default=5, type=int)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a fresh path")
    metadata = inputs()
    limits = metadata["limits"]
    if args.stage == "development":
        cells = support.panel(pilot.DEVELOPMENT_SEED, pilot.BLOCKS, False, args.workers, score_block)
        reports = assess_designs(cells, limits)
        selection = selected_design(reports)
        write_result(args.out, {
            "metadata": metadata, "cells": cells, "reports": reports, "selected_design": selection,
        })
        print(f"Development selection: {selection}", flush=True)
        return
    if args.development is None:
        parser.error("--development is required")
    development = json.loads(args.development.read_text())
    expected_cells = {f"{renderer}/{pattern}"
                      for renderer, pattern in product(identity.SCENARIOS, identity.bispectrum.STRATA)}
    cells = development["cells"]
    if (development.get("metadata") != metadata or cells.keys() != expected_cells
            or any(len(rows) != pilot.BLOCKS for rows in cells.values())):
        parser.error("development scores must match the current study and block counts")
    selection = selected_design(assess_designs(cells, limits))
    if selection is None:
        parser.error("no design qualified in development")
    frozen = {**metadata, "development_sha256": identity.digest(args.development), "design": selection}
    if args.stage == "freeze":
        write_result(args.out, frozen)
        return
    if args.freeze is None or json.loads(args.freeze.read_text()) != frozen:
        parser.error("--freeze must match the qualifying development design")
    cells = support.panel(HOLDOUT_SEED, pilot.BLOCKS, True, args.workers, score_block)
    reports = assess_designs(cells, limits)
    result = reports[selection]
    passed = result["endpoint_passed"] and result["combined_passed"]
    write_result(args.out, {
        "freeze_sha256": identity.digest(args.freeze),
        "design": selection, "cells": cells, "reports": reports, "passed": passed,
    })
    print(f"Holdout passed: {passed}", flush=True)


if __name__ == "__main__":
    main()
