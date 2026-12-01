"""Develop and hold out a cadence and a departure-and-return assay on the small torus."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_bispectrum as assay
from archetypal_dynamics.lattice_feasibility import write_result


SIDE = 48
COUNT = 92
FRAMES = 256
EPOCHS = ((0, 80), (88, 168), (176, 256))
CADENCES = (16, 32, 64, 128)
DEVELOPMENT_SEED = 28192401
HOLDOUT_SEED = 28192402
SCENARIOS = ("renewal", "partial")
SUPPORTS = ("lattice", "movers")
PAIRINGS = (("lattice", "lattice"), ("movers", "movers"), ("lattice", "movers"))
PATHS = ("ABA", "A0A", "AAA", "ABB", "ABC", "000")
TRUE_RETURNS = ("ABA", "A0A")
MATCH_MIN = 29
NONMATCH_MAX = 3
HOLDOUT_BLOCKS = 32
AXIS = np.arange(SIDE)
SITES = np.stack(np.meshgrid(AXIS, AXIS), axis=-1).reshape(-1, 2)


def field_law(stratum, label, fresh):
    if label == "0":
        return assay.Law(((2, 0),), (0.0,), (0.0,), (0.0, 0.0))
    phase = {"A": 0, "B": np.pi / 2, "C": np.pi}[label]
    development = assay.panel_law(stratum, holdout=True, phase_change=phase)
    if not fresh:
        return development
    if stratum == "two_dimensional":
        return assay.Law(
            ((2, 0), (0, 2), (2, 2), (1, 3)), (0.37, 0.38, 0.155, 0.07),
            (0.0, 0.0, phase, 0.81), (0.29, 0.14),
        )
    return assay.Law(development.modes, (0.50, 0.165), (0.0, phase), (0.29, 0.14))


def renewal_profiles(law, support, retention, rng):
    refresh = rng.random(FRAMES - 1) >= retention
    lookup = np.cumsum(np.r_[False, refresh])
    profiles = assay.observation_profiles(
        law, support == "lattice", SITES, COUNT, SIDE, int(lookup[-1]) + 1, rng
    )
    return profiles[lookup]


def lattice_refresh(cdf, retained, count, rng):
    if count == 0:
        return np.empty(0, dtype=int)
    occupied = np.zeros(len(SITES), dtype=bool)
    occupied[retained] = True
    while True:
        candidates = np.searchsorted(cdf, rng.random((12, count)), side="right")
        ordered = np.sort(candidates, axis=1)
        distinct = np.all(ordered[:, :-1] != ordered[:, 1:], axis=1)
        valid = np.flatnonzero(distinct & ~np.any(occupied[candidates], axis=1))
        if len(valid):
            return candidates[valid[0]]


def partial_lattice_profiles(modes, phase, amplitudes, retention, rng):
    density = 1 + np.cos(SITES @ modes.T + phase) @ amplitudes
    cdf = np.cumsum(density) / density.sum()
    cdf[-1] = 1
    ids = lattice_refresh(cdf, [], COUNT, rng)
    refresh = rng.random((FRAMES - 1, COUNT)) >= retention
    points = np.empty((FRAMES, COUNT, 2))
    points[0] = SITES[ids]
    for index, update in enumerate(refresh, start=1):
        ids[update] = lattice_refresh(cdf, ids[~update], int(update.sum()), rng)
        points[index] = SITES[ids]
    return assay.frame_profiles(points, SIDE)


def partial_mover_profiles(modes, phase, amplitudes, retention, rng):
    proposals = assay.continuous_points(
        modes, np.broadcast_to(phase, (FRAMES, len(phase))), amplitudes, SIDE, COUNT, rng,
    )
    # Symmetric wrapped moves with a Metropolis correction leave the labelled law invariant.
    delta = rng.normal(0, 0.5, (FRAMES - 1, COUNT, 2))
    uniforms = rng.random((FRAMES - 1, COUNT))
    refresh = rng.random((FRAMES - 1, COUNT)) >= retention
    points = proposals.copy()
    density = 1 + np.cos(points[0] @ modes.T + phase) @ amplitudes
    for frame in range(1, FRAMES):
        previous = points[frame - 1]
        moved = (previous + delta[frame - 1]) % SIDE
        moved_density = 1 + np.cos(moved @ modes.T + phase) @ amplitudes
        accepted = uniforms[frame - 1] * density < moved_density
        points[frame] = np.where(accepted[:, None], moved, previous)
        density = np.where(accepted, moved_density, density)
        update = refresh[frame - 1]
        points[frame, update] = proposals[frame, update]
        density[update] = 1 + np.cos(points[frame, update] @ modes.T + phase) @ amplitudes
    return assay.frame_profiles(points, SIDE)


def observe(law, support, scenario, retention, seed):
    rng = np.random.default_rng(seed)
    if scenario == "renewal":
        return renewal_profiles(law, support, retention, rng)
    symmetry = assay.SYMMETRIES[rng.integers(len(assay.SYMMETRIES))]
    modes = (2 * np.pi / SIDE) * assay.transform(np.asarray(law.modes), symmetry)
    phase = np.asarray(law.phases) - rng.uniform(0, SIDE, size=2) @ modes.T
    renderer = partial_lattice_profiles if support == "lattice" else partial_mover_profiles
    return renderer(modes, phase, np.asarray(law.amplitudes), retention, rng)


def distance(left, right):
    return float(np.max(abs(left - right)))


def lag_one(profiles):
    centered = profiles - profiles.mean(axis=0)
    variance = np.sum(centered ** 2, axis=0)
    return np.divide(np.sum(centered[:-1] * centered[1:], axis=0), variance,
                     out=np.zeros_like(variance), where=variance > 1e-24).tolist()


def block_samples(job):
    scenario, stratum, retentions, seed, fresh = job
    designs = list(product(SUPPORTS, ("A", "replicate", "B", "C", "0")))
    records = {
        (support, label): observe(
            field_law(stratum, "A" if label == "replicate" else label, fresh),
            support, scenario, retentions[support], stream,
        )
        for (support, label), stream in zip(designs, seed.spawn(len(designs)), strict=True)
    }
    means = {key: profiles.mean(axis=0) for key, profiles in records.items()}
    epochs = {
        key: [profiles[start:stop].mean(axis=0) for start, stop in EPOCHS]
        for key, profiles in records.items()
    }
    pairs = {
        f"{left}-{right}": {
            label: distance(means[left, "A"], means[right, field])
            for label, field in (("match", "replicate" if left == right else "A"),
                                 ("quadrature", "B"), ("reversal", "C"))
        }
        for left, right in PAIRINGS
    }
    # The off-diagonal negative runs the intervention on both supports in each block.
    for label, field in (("quadrature", "B"), ("reversal", "C")):
        pairs["lattice-movers"][label] = min(
            pairs["lattice-movers"][label], distance(means["lattice", field], means["movers", "A"])
        )
    returns = {}
    for support in SUPPORTS:
        returns[support] = {}
        for path in PATHS:
            first, middle, last = [epochs[support, label][epoch] for epoch, label in enumerate(path)]
            returns[support][path] = {
                "return_distance": distance(first, last),
                "departure_distance": min(distance(first, middle), distance(middle, last)),
            }
    return {
        "pairs": pairs, "returns": returns,
        "lag_one": {support: lag_one(records[support, "A"]) for support in SUPPORTS},
    }


def run_panel(cadence, pilot, seed, blocks, fresh, workers):
    # Preserve the larger of the pilot's empirical tail and the earlier geometric model.
    rates = {"lattice": 1 / 3, "movers": 44 / 46}
    retentions = {
        support: max(rates[support] ** cadence,
                     pilot["summary"][support][str(cadence)]["lag_one_q90"])
        for support in SUPPORTS
    }
    designs = list(product(SCENARIOS, assay.STRATA))
    streams = np.random.SeedSequence([seed, cadence]).spawn(len(designs))
    jobs = [
        (scenario, stratum, retentions, stream, fresh)
        for (scenario, stratum), series in zip(designs, streams, strict=True)
        for stream in series.spawn(blocks)
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        values = list(pool.map(block_samples, jobs, chunksize=2))
    return {
        "cadence": cadence, "retentions": retentions,
        "cells": {f"{scenario}/{stratum}": values[index * blocks:(index + 1) * blocks]
                  for index, (scenario, stratum) in enumerate(designs)},
    }


def boundary(negative_groups, positive_groups):
    lower_q95 = float(np.quantile([x for group in negative_groups for x in group], 0.95))
    upper_q10 = min(float(np.quantile(group, 0.10)) for group in positive_groups)
    return {"threshold": (lower_q95 + upper_q10) / 2,
            "gap": upper_q10 - lower_q95, "lower_q95": lower_q95, "upper_q10": upper_q10}


def pair_boundary(cells, pairings):
    return boundary(
        [[row["pairs"][pair]["match"] for row in rows]
         for rows in cells.values() for pair in pairings],
        [[row["pairs"][pair][case] for row in rows]
         for rows in cells.values() for pair in pairings for case in ("quadrature", "reversal")],
    )


def return_boundary(cells, supports, measure, lower, upper):
    return boundary(
        [[row["returns"][support][case][measure] for row in rows]
         for rows in cells.values() for support in supports for case in lower],
        [[row["returns"][support][case][measure] for row in rows]
         for rows in cells.values() for support in supports for case in upper],
    )


def freeze_thresholds(panel):
    cells = panel["cells"]
    pairings = [f"{left}-{right}" for left, right in PAIRINGS]
    common_pair = pair_boundary(cells, pairings)
    common_return = return_boundary(cells, SUPPORTS, "return_distance", ("ABA", "A0A", "AAA", "000"),
                                    ("ABB", "ABC"))
    common_departure = return_boundary(cells, SUPPORTS, "departure_distance", ("AAA", "ABB", "000"),
                                       ("ABA", "A0A", "ABC"))
    return {
        "pair": {pair: common_pair if common_pair["gap"] > 0 else pair_boundary(cells, (pair,))
                 for pair in pairings},
        "return": {support: common_return if common_return["gap"] > 0 else return_boundary(
            cells, (support,), "return_distance", ("ABA", "A0A", "AAA", "000"), ("ABB", "ABC"))
                   for support in SUPPORTS},
        "departure": {support: common_departure if common_departure["gap"] > 0 else return_boundary(
            cells, (support,), "departure_distance", ("AAA", "ABB", "000"), ("ABA", "A0A", "ABC"))
                      for support in SUPPORTS},
    }


def assess(panel, thresholds, min_match, max_nonmatch):
    summary = {}
    for cell, rows in panel["cells"].items():
        stats = {}
        for pair, bound in thresholds["pair"].items():
            for label in ("match", "quadrature", "reversal"):
                values = [row["pairs"][pair][label] for row in rows]
                stats[f"{pair}/{label}"] = sum(value <= bound["threshold"] for value in values)
        for support in SUPPORTS:
            return_limit = thresholds["return"][support]["threshold"]
            departure_limit = thresholds["departure"][support]["threshold"]
            for label in PATHS:
                values = [row["returns"][support][label] for row in rows]
                stats[f"{support}/{label}"] = sum(
                    value["return_distance"] <= return_limit
                    and value["departure_distance"] > departure_limit for value in values
                )
        summary[cell] = {
            key: {
                "accepted": value,
                "passed": value >= min_match if key.split("/")[-1] in ("match", *TRUE_RETURNS)
                else value <= max_nonmatch,
            }
            for key, value in stats.items()
        }
    return summary


def development(pilot, out, workers):
    out.mkdir()
    candidates = []
    for cadence in CADENCES:
        panel = run_panel(cadence, pilot, DEVELOPMENT_SEED, 12, fresh=False, workers=workers)
        thresholds = freeze_thresholds(panel)
        summary = assess(panel, thresholds, 11, 1)
        failures = sum(not row["passed"] for cell in summary.values() for row in cell.values())
        gaps = [item["gap"] for group in thresholds.values() for item in group.values()]
        candidates.append({
            "cadence": cadence, "thresholds": thresholds, "failures": failures, "min_gap": min(gaps),
            "retentions": panel["retentions"],
        })
        write_result(out / f"cadence-{cadence}.json", panel | {"thresholds": thresholds, "screen": summary})
        print(f"Development cadence {cadence}: {failures} missed cells, minimum gap {min(gaps):.6f}",
              flush=True)
    eligible = [row for row in candidates if row["failures"] == 0 and row["min_gap"] > 0]
    selected = min(eligible, key=lambda row: row["cadence"]) if eligible else min(
        candidates, key=lambda row: (row["failures"], -row["min_gap"], row["cadence"])
    )
    write_result(out / "selection.json", {"selected": selected, "candidates": candidates,
                                         "passed_development": bool(eligible)})


def holdout(pilot, freeze, out, workers):
    panel = run_panel(freeze["cadence"], pilot, freeze["holdout_seed"], freeze["holdout_blocks"],
                      fresh=True, workers=workers)
    if panel["retentions"] != freeze["retentions"]:
        raise ValueError("Pilot parameters differ from the frozen design")
    summary = assess(panel, freeze["thresholds"], freeze["min_match"], freeze["max_nonmatch"])
    passed = all(item["passed"] for cell in summary.values() for item in cell.values())
    write_result(out, panel | {"summary": summary, "passed_holdout": passed,
                               "passed": passed and freeze["passed_development"]})
    print(f"Holdout passed: {passed}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development", "holdout"))
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    pilot = json.loads(args.pilot.read_text())
    if args.stage == "development":
        development(pilot, args.out, args.workers)
    else:
        if args.freeze is None:
            parser.error("--freeze is required for holdout")
        holdout(pilot, json.loads(args.freeze.read_text()), args.out, args.workers)


if __name__ == "__main__":
    main()
