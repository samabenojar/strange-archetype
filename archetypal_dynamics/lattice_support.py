"""Isolate observation support effects and test disappearance followed by shape return."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path

import numpy as np

from archetypal_dynamics import lattice_bispectrum as bispectrum
from archetypal_dynamics import lattice_recurrence as previous
from archetypal_dynamics.lattice_feasibility import write_result


COUNT = previous.COUNT
SIDE = previous.SIDE
SITES = previous.SITES
FRAMES = 256
EPOCHS = (slice(0, 96), slice(96, 160), slice(160, 256))
RETENTION = {"lattice": 0.007982519432459683, "movers": 0.3531725768626837}
RENDERERS = ("continuous", "rounded", "grid_iid", "pps", "distinct")
PATHS = {
    "A0A": ("A", "0", "repeat"),
    "AAA": ("A", "A", "A"),
    "AWA": ("A", "W", "A"),
    "A0B": ("A", "0", "B"),
    "A0C": ("A", "0", "C"),
    "A00": ("A", "0", "0"),
    "000": ("0", "0", "0"),
}
POWER_MODES = np.array(((2, 0), (0, 2), (2, 2), (2, -2)))
DEVELOPMENT_SEED = 28201601
ATTRIBUTION_SEED = 28201602
HOLDOUT_SEED = 28201603


def density_law(stratum, label, fresh):
    if label == "0":
        return previous.field_law(stratum, label, fresh=False)
    phase = {"A": 0, "repeat": 0, "W": 0, "B": np.pi / 2, "C": np.pi}[label]
    if fresh:
        if stratum == "two_dimensional":
            law = bispectrum.Law(
                ((2, 0), (0, 2), (2, 2), (3, 2)), (0.365, 0.385, 0.158, 0.065),
                (0.0, 0.0, phase, -0.43), (0.17, -0.28),
            )
        else:
            modes = bispectrum.panel_law(stratum, holdout=True).modes
            law = bispectrum.Law(modes, (0.505, 0.162), (0.0, phase), (0.17, -0.28))
    else:
        law = previous.field_law(stratum, "A" if label in ("repeat", "W") else label, fresh=True)
    amplitudes = tuple(amplitude / 2 for amplitude in law.amplitudes) if label == "W" else law.amplitudes
    return bispectrum.Law(law.modes, amplitudes, law.phases, law.velocity)


def oriented(law, rng):
    symmetry = bispectrum.SYMMETRIES[rng.integers(len(bispectrum.SYMMETRIES))]
    modes = (2 * np.pi / SIDE) * bispectrum.transform(np.asarray(law.modes), symmetry)
    phase = np.asarray(law.phases) - rng.uniform(0, SIDE, size=2) @ modes.T
    return modes, phase, np.asarray(law.amplitudes)


def draws(modes, phase, amplitudes, rng):
    phases = np.broadcast_to(phase, (FRAMES, len(phase)))
    return bispectrum.continuous_points(modes, phases, amplitudes, SIDE, COUNT, rng)


def weights(modes, phase, amplitudes):
    density = 1 + np.cos(SITES @ modes.T + phase) @ amplitudes
    return density / density.sum()


def distinct_draws(probabilities, rng, retain=0):
    cumulative = np.cumsum(probabilities)
    cumulative[-1] = 1
    ids = previous.lattice_refresh(cumulative, [], COUNT, rng)
    points = np.empty((FRAMES, COUNT, 2))
    points[0] = SITES[ids]
    for frame, update in enumerate(rng.random((FRAMES - 1, COUNT)) >= retain, start=1):
        ids[update] = previous.lattice_refresh(cumulative, ids[~update], int(update.sum()), rng)
        points[frame] = SITES[ids]
    return points


def pps_draws(probabilities, rng):
    frame_probabilities = np.broadcast_to(COUNT * probabilities, (FRAMES, len(SITES)))
    return bispectrum.lattice_points(SITES, frame_probabilities, COUNT, rng)


def retention_indices(retention, rng):
    return np.cumsum(np.r_[False, rng.random(FRAMES - 1) >= retention])


def scores(points):
    phase = (2 * np.pi / SIDE) * (points @ POWER_MODES.T)
    sums = np.exp(1j * phase).sum(axis=1)
    power = np.sum(abs(sums) ** 2 - COUNT, axis=1) / (COUNT * (COUNT - 1))
    return np.column_stack((power, bispectrum.frame_profiles(points, SIDE)))


def iid_profiles(law, oriented_seed, sample_seed):
    modes, phase, amplitudes = oriented(law, np.random.default_rng(oriented_seed))
    continuous_seed, pps_seed, distinct_seed, grid_seed = sample_seed.spawn(4)
    continuous = draws(modes, phase, amplitudes, np.random.default_rng(continuous_seed))
    rounded = np.floor(continuous + 0.5) % SIDE
    probabilities = weights(modes, phase, amplitudes)
    grid = np.random.default_rng(grid_seed).choice(len(SITES), (FRAMES, COUNT), p=probabilities)
    return {
        "continuous": scores(continuous), "rounded": scores(rounded),
        "grid_iid": scores(SITES[grid]),
        "pps": scores(pps_draws(probabilities, np.random.default_rng(pps_seed))),
        "distinct": scores(distinct_draws(probabilities, np.random.default_rng(distinct_seed))),
    }


def vector_distance(a, b):
    return float(np.max(abs(a - b)))


def diagnostic_block(job):
    stratum, seed = job
    law = density_law(stratum, "A", fresh=True)
    # Random orientations and origins are fixed within each independently drawn record.
    left_origin, left_draws, right_origin, right_draws, renewal_seed = seed.spawn(5)
    left = iid_profiles(law, left_origin, left_draws)
    right = iid_profiles(law, right_origin, right_draws)
    left_mover_seed, right_mover_seed, left_lattice_seed = renewal_seed.spawn(3)
    left_mover = retention_indices(RETENTION["movers"], np.random.default_rng(left_mover_seed))
    right_mover = retention_indices(RETENTION["movers"], np.random.default_rng(right_mover_seed))
    left_lattice = retention_indices(RETENTION["lattice"], np.random.default_rng(left_lattice_seed))
    iid_left = {renderer: profile.mean(axis=0) for renderer, profile in left.items()}
    iid_right = {renderer: profile.mean(axis=0) for renderer, profile in right.items()}
    # Report the signed renderer effects as well as unsigned differences between records.
    effects = {}
    for name, render, baseline in (
        ("rounding", "rounded", "continuous"),
        ("grid_minus_continuous", "grid_iid", "continuous"),
        ("pps_minus_grid", "pps", "grid_iid"),
        ("distinct_minus_grid", "distinct", "grid_iid"),
        ("distinct_minus_pps", "distinct", "pps"),
    ):
        effects[name] = ((iid_left[render] - iid_left[baseline]
                          + iid_right[render] - iid_right[baseline]) / 2).tolist()
    comparisons = {}
    mover_iid = iid_right["continuous"][1:]
    mover_retained = right["continuous"][right_mover].mean(axis=0)[1:]
    for renderer in RENDERERS:
        left_iid = iid_left[renderer][1:]
        left_retained = left[renderer][left_mover].mean(axis=0)[1:]
        left_native = (left_retained if renderer == "continuous"
                       else left[renderer][left_lattice].mean(axis=0)[1:])
        comparisons[renderer] = {
            "iid": vector_distance(left_iid, mover_iid),
            "both_persistent": vector_distance(left_retained, mover_retained),
            "asymmetric": vector_distance(left_native, mover_retained),
        }
    return {"effects": effects, "comparisons": comparisons}


def moving_draws(modes, phase, amplitudes, rng):
    points = draws(modes, phase, amplitudes, rng)
    delta = rng.normal(0, 0.5, (FRAMES - 1, COUNT, 2))
    uniforms = rng.random((FRAMES - 1, COUNT))
    retained = rng.random((FRAMES - 1, COUNT)) < RETENTION["movers"]
    density = 1 + np.cos(points[0] @ modes.T + phase) @ amplitudes
    for frame, keep in enumerate(retained, start=1):
        moved = (points[frame - 1] + delta[frame - 1]) % SIDE
        moved_density = 1 + np.cos(moved @ modes.T + phase) @ amplitudes
        accepted = uniforms[frame - 1] * density < moved_density
        points[frame, keep] = np.where(accepted[:, None], moved, points[frame - 1])[keep]
        density = 1 + np.cos(points[frame] @ modes.T + phase) @ amplitudes
    return points


def point_trace(law, support, scenario, seed):
    rng = np.random.default_rng(seed)
    modes, phase, amplitudes = oriented(law, rng)
    if scenario == "partial":
        points = (distinct_draws(weights(modes, phase, amplitudes), rng, RETENTION[support])
                  if support == "lattice" else moving_draws(modes, phase, amplitudes, rng))
        return points
    points = (pps_draws(weights(modes, phase, amplitudes), rng)
              if support == "lattice" else draws(modes, phase, amplitudes, rng))
    return points[retention_indices(RETENTION[support], rng)]


def trace(law, support, scenario, seed):
    return scores(point_trace(law, support, scenario, seed))


def point_records(scenario, stratum, seed, fresh, law_for):
    labels = ("A", "0", "repeat", "W", "B", "C")
    for support, namespace in zip(previous.SUPPORTS, seed.spawn(2), strict=True):
        yield support, {
            label: point_trace(law_for(stratum, label, fresh), support, scenario, stream)
            for label, stream in zip(labels, namespace.spawn(len(labels)), strict=True)
        }


def recurrence_block(job):
    records = {}
    for support, traces in point_records(*job, density_law):
        epochs = {
            label: [series[epoch].mean(axis=0) for epoch in EPOCHS]
            for label, points in traces.items()
            for series in (scores(points),)
        }
        records[support] = {}
        for name, labels_in_epoch in PATHS.items():
            early, gap, late = [epochs[label][index] for index, label in enumerate(labels_in_epoch)]
            records[support][name] = {
                "early_power": float(early[0]), "gap_power": float(gap[0]),
                "late_power": float(late[0]), "shape_distance": vector_distance(early[1:], late[1:]),
            }
    return records


def panel(seed, blocks, fresh, workers, block_runner=recurrence_block):
    designs = list(product(previous.SCENARIOS, bispectrum.STRATA))
    streams = np.random.SeedSequence(seed).spawn(len(designs))
    jobs = [(scenario, stratum, sample, fresh)
            for (scenario, stratum), stream in zip(designs, streams, strict=True)
            for sample in stream.spawn(blocks)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        samples = list(pool.map(block_runner, jobs, chunksize=2))
    return {f"{scenario}/{stratum}": samples[index * blocks:(index + 1) * blocks]
            for index, (scenario, stratum) in enumerate(designs)}


def calibrate(cells):
    pooled = [row[support] for rows in cells.values() for row in rows for support in previous.SUPPORTS]
    presence = previous.boundary(
        [[record["000"][epoch] for record in pooled] for epoch in ("early_power", "late_power")],
        [[min(row[support]["A0A"]["early_power"], row[support]["A0A"]["late_power"])
          for row in rows] for rows in cells.values() for support in previous.SUPPORTS],
    )
    absence = previous.boundary(
        [[record["A0A"]["gap_power"] for record in pooled]],
        [[row[support]["AWA"]["gap_power"] for row in rows]
         for rows in cells.values() for support in previous.SUPPORTS],
    )
    end_shape = {
        support: previous.boundary(
            [[row[support]["A0A"]["shape_distance"] for row in rows] for rows in cells.values()],
            [[row[support][label]["shape_distance"] for row in rows]
             for rows in cells.values() for label in ("A0B", "A0C")],
        ) for support in previous.SUPPORTS
    }
    return {"presence": presence, "absence": absence, "end_shape": end_shape}


def assess(cells, limits, min_match, max_nonmatch, distance_key="shape_distance"):
    report = {}
    for cell, rows in cells.items():
        report[cell] = {}
        for support in previous.SUPPORTS:
            report[cell][support] = {}
            for path in PATHS:
                paths = [row[support][path] for row in rows]
                endpoints_present = [
                    min(record["early_power"], record["late_power"]) >= limits["presence"]["threshold"]
                    for record in paths
                ]
                middle_absent = [record["gap_power"] <= limits["absence"]["threshold"] for record in paths]
                same_shape = [
                    record[distance_key] <= limits["end_shape"][support]["threshold"] for record in paths
                ]
                power_gates = [outer and gap for outer, gap in zip(endpoints_present, middle_absent, strict=True)]
                accepted = sum(power and shape for power, shape in zip(power_gates, same_shape, strict=True))
                report[cell][support][path] = {
                    "endpoints_present": sum(endpoints_present), "middle_absent": sum(middle_absent),
                    "power_gates": sum(power_gates), "end_shape": sum(same_shape), "accepted": accepted,
                    "passed": accepted >= min_match if path == "A0A" else accepted <= max_nonmatch,
                }
    return report


def attribution(out, workers):
    designs = list(bispectrum.STRATA)
    streams = np.random.SeedSequence(ATTRIBUTION_SEED).spawn(len(designs))
    jobs = [(stratum, sample) for stratum, stream in zip(designs, streams, strict=True)
            for sample in stream.spawn(32)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        samples = list(pool.map(diagnostic_block, jobs, chunksize=2))
    write_result(out, {name: samples[index * 32:(index + 1) * 32]
                       for index, name in enumerate(designs)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("attribution", "development", "holdout"))
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.stage == "attribution":
        attribution(args.out, args.workers)
    elif args.stage == "development":
        cells = panel(DEVELOPMENT_SEED, 16, fresh=False, workers=args.workers)
        limits = calibrate(cells)
        write_result(args.out, {"limits": limits, "cells": cells, "summary": assess(cells, limits, 15, 1)})
    else:
        if args.freeze is None:
            parser.error("--freeze is required for holdout")
        freeze = json.loads(args.freeze.read_text())
        cells = panel(freeze["holdout_seed"], 32, fresh=True, workers=args.workers)
        summary = assess(cells, freeze["limits"], freeze["min_match"], freeze["max_nonmatch"])
        passed = all(case["passed"] for cell in summary.values() for support in cell.values()
                     for case in support.values())
        write_result(args.out, {"cells": cells, "summary": summary, "passed": passed})
        print(f"Disappearance-and-return holdout passed: {passed}", flush=True)


if __name__ == "__main__":
    main()
