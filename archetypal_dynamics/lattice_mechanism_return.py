"""Score the frozen disappearance-and-return assay on both nominal mechanisms."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_feasibility as feasibility
from archetypal_dynamics import lattice_gap_absence as gap
from archetypal_dynamics import lattice_support as support

FREEZE = gap.STUDY / "gap-absence-results/freeze.json"
PROTOCOL = gap.STUDY / "mechanism-return-protocol.md"
SEED = 28202001
BLOCKS = 4
CADENCE = 128
STEPS = 20
FRAMES = gap.GAP_END + gap.ENDPOINT


def score_clouds(points, limits, mechanism):
    early = points[:gap.GAP_START]
    middle = points[gap.GAP_START:gap.GAP_END]
    late = points[gap.GAP_END:]
    power = support.scores(points)[:, 0]
    early_power = float(power[:gap.GAP_START].mean())
    late_power = float(power[gap.GAP_END:].mean())
    gap_power = gap.cross_frame_power(middle)
    distance = identity.shape_distance(identity.endpoint_profile(early), identity.endpoint_profile(late))
    threshold = limits["presence"]["threshold"]
    power_pass = gap_power <= limits["absence"]["threshold"]
    shape_pass = distance <= limits["end_shape"][mechanism]["threshold"]
    gates = {
        "early_present": early_power >= threshold,
        "late_present": late_power >= threshold,
        "gap_absent": power_pass,
        "shape_matches": shape_pass,
    }
    return {
        "early_power": early_power,
        "late_power": late_power,
        "coherent_gap_power": gap_power,
        "within_frame_gap_power": float(power[gap.GAP_START:gap.GAP_END].mean()),
        "shape_distance": distance,
        "gates": gates,
        "called": all(gates.values()),
    }


def sample_points(frames, priority):
    return np.stack([
        frame[np.argsort(priority[frame[:, 0].astype(int)])[:support.COUNT], 1:]
        for frame in frames
    ])


def uniform_control(counts, mechanism, priority, rng):
    if mechanism == "lattice":
        samples = []
        for count in counts:
            ids = rng.choice(support.SIDE ** 2, size=count, replace=False)
            selected = ids[np.argsort(priority[ids])[:support.COUNT]]
            samples.append(np.column_stack((selected % support.SIDE, selected // support.SIDE)))
        return np.stack(samples)
    return rng.uniform(0, support.SIDE, (len(counts), support.COUNT, 2))


def run_population(job):
    binary, limits, block, family, mechanism, seeds = job
    simulator_seed, priority_seed, redraw_seed = seeds
    data = subprocess.run(
        [str(binary), mechanism, family, str(simulator_seed), str(STEPS),
         str(FRAMES + 1), str(CADENCE)],
        check=True, capture_output=True,
    ).stdout
    frames = feasibility.decode_frames(data, support.SIDE, mechanism, FRAMES + 1)[1:]
    counts = [len(frame) for frame in frames]
    record = {
        "block": block, "start": family, "mechanism": mechanism, "seeds": seeds,
        "counts": counts, "scorable": min(counts) >= support.COUNT,
    }
    if not record["scorable"]:
        return record
    priority = np.random.default_rng(priority_seed).random(support.SIDE ** 2)
    points = sample_points(frames, priority)
    static = np.repeat(points[:1], FRAMES, axis=0)
    transported = static.copy()
    gap_offsets = np.arange(gap.GAP_END - gap.GAP_START)[:, None, None] * np.array([3, 1])
    transported[gap.GAP_START:gap.GAP_END] = (
        transported[gap.GAP_START:gap.GAP_END] + gap_offsets
    ) % support.SIDE
    redraw = uniform_control(counts, mechanism, priority, np.random.default_rng(redraw_seed))
    record["scores"] = {
        name: score_clouds(clouds, limits, mechanism)
        for name, clouds in (("native", points), ("uniform", redraw),
                             ("static", static), ("transport", transported))
    }
    return record


def checked_freeze():
    freeze = json.loads(FREEZE.read_text())
    if (freeze["design"] != "cross_frame" or freeze["endpoint_frames"] != gap.ENDPOINT
            or freeze["gap_frames"] != gap.GAP_END - gap.GAP_START
            or freeze["minimum_frame_lag"] != gap.MIN_LAG):
        raise ValueError("Freeze disagrees with the scorer or schedule")
    for name, expected in freeze["hashes"].items():
        if identity.digest(Path(name)) != expected:
            raise ValueError(f"Frozen input changed: {name}")
    return freeze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulator", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()
    freeze = checked_freeze()
    args.out.mkdir()
    designs = list(product(range(BLOCKS), feasibility.STARTS, feasibility.MECHANISMS))
    streams = np.random.SeedSequence(SEED).spawn(len(designs))
    jobs = [
        (args.simulator.resolve(), freeze["limits"], *design,
         list(map(int, stream.generate_state(3, dtype=np.uint64))))
        for design, stream in zip(designs, streams, strict=True)
    ]
    feasibility.write_result(args.out / "manifest.json", {
        "root_seed": SEED, "blocks": BLOCKS, "frames": FRAMES, "cadence": CADENCE,
        "steps_per_T": STEPS, "freeze_sha256": identity.digest(FREEZE),
        "protocol_sha256": identity.digest(PROTOCOL), "binary_sha256": identity.digest(args.simulator),
        "source_sha256": {name: identity.digest(Path(name)) for name in (
            "archetypal_dynamics/lattice_pilot.cpp", "archetypal_dynamics/lattice_feasibility.py",
            "archetypal_dynamics/lattice_mechanism_return.py",
        )},
    })
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for record in pool.map(run_population, jobs):
            filename = "{block}-{start}-{mechanism}.json".format(**record)
            feasibility.write_result(args.out / filename, record)
            print(f"Scored {filename}", flush=True)


if __name__ == "__main__":
    main()
