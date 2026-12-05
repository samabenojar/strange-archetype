"""Read full natural checkpoints and measure paired susceptibility."""

import math
import struct
import subprocess

import numpy as np

from archetypal_dynamics.lattice_natural_patch_events import (
    A, R, SIDE, SITES, region_labels, regions, snapshots,
)


def measure(binary, config, payload, coupling=6):
    output = subprocess.check_output([
        str(binary), "probe", str(config["pulse"]), str(config["readout"]),
        str(config["boost"]), str(coupling),
    ], input=payload)
    return np.frombuffer(output, dtype="<i4").reshape(-1, 9)


def add_probes(payload, seed, field, labels):
    for target in (0, 1, 3):
        payload.extend(struct.pack("<QB", seed, target))
        payload.extend(field.tobytes())
        payload.extend(labels.tobytes())


def relabel(field, groups, rng):
    shuffled = field.copy()
    for group in groups:
        inactive = group[field[group] != A]
        shuffled[inactive] = rng.permutation(field[inactive])
    return shuffled


def independent_gain(config):
    """Expected extra Q→A counts from each starting state without coupling."""
    def propagate(values, drive, duration):
        cap = max(1, drive)
        generator = np.array([
            [-drive, drive, 0, drive],
            [0, -1, 1, 0],
            [0.2, 0, -0.2, 0],
            [0, 0, 0, 0],
        ])
        step = np.eye(4) + generator / cap
        mean = cap * duration
        weight = math.exp(-mean)
        term = values.copy()
        total = weight * term
        for k in range(1, 48):
            term = term @ step
            weight *= mean / k
            total += weight * term
        return total

    initial = np.eye(4)[:3]
    pulse = propagate(initial, 0.02 + config["boost"], config["pulse"])
    read = propagate(pulse, 0.02, config["readout"] - config["pulse"])
    sham = propagate(initial, 0.02, config["readout"])
    return read[:, -1] - sham[:, -1]


def paired_counts(results, repetitions):
    arms = results.reshape(repetitions, 2, 3, 9)
    sham = arms[:, :, 0]
    targeted = np.concatenate((arms[:, :, 1, :2], arms[:, :, 2, 2:4]), axis=-1)
    return {
        "increment": (targeted - sham[:, :, :4]).sum(axis=0).tolist(),
        "sham_activations": sham[:, :, :4].sum(axis=0).tolist(),
        "sham_end_active": sham[:, :, 4:].sum(axis=0).tolist(),
    }


def analyze_probes(binary, initial, steps, events, config, seed):
    checkpoints = sorted({event["time"] + delay for event in events for delay in config["delays"]})
    state_at = dict(zip(checkpoints, snapshots(initial, steps, checkpoints), strict=True))
    repeats = config["probe_repetitions"]
    rng = np.random.default_rng(np.random.SeedSequence([seed, 1]))
    signs = np.random.default_rng(np.random.SeedSequence([seed, 2])).choice([-1, 1], size=len(events))
    payload = bytearray()
    pending = []
    for event_index, event in enumerate(events):
        event["random_sign"] = int(signs[event_index])
        for kind, match in event["matches"].items():
            if match is None:
                continue
            match["reads"] = []
            former = event["groups"]
            control = match["groups"]
            measured = (*former[:2], *control[:2])
            labels = region_labels(former, control)
            for delay_index, delay in enumerate(config["delays"]):
                checkpoint = event["time"] + delay
                field = state_at[checkpoint]
                start, stop = steps["time"].searchsorted([event["time"], checkpoint], side="right")
                interval = steps[start:stop]
                activated = interval["site"][interval["state"] == A]
                row = {
                    "delay": delay,
                    "states": [np.bincount(field[group], minlength=3).tolist() for group in measured],
                    "unforced_reactivation": [bool(np.isin(activated, group).any()) for group in measured],
                }
                match["reads"].append(row)
                pending.append(row)
                for rep in range(repeats):
                    read_seed = seed * 1_000_000 + event_index * 10_000 + delay_index * 100 + rep
                    add_probes(payload, read_seed, field, labels)
                    add_probes(payload, read_seed, relabel(field, (*former, *control), rng), labels)
    if pending:
        reads = measure(binary, config, payload).reshape(len(pending), repeats * 6, 9)
        for row, result in zip(pending, reads, strict=True):
            row.update(paired_counts(result, repeats))
    for event in events:
        event["groups"] = [group.tolist() for group in event["groups"]]
        for match in event["matches"].values():
            if match is not None:
                match["groups"] = [group.tolist() for group in match["groups"]]


def planted_assay(binary, config):
    """Plant refractory suppression with the active mask fixed and coupling off."""
    former = np.array([row * SIDE + col for row in range(8) for col in range(8)])
    control = former + 24
    labels = region_labels((former, former + 8), (control, control + 8))
    count = config["synthetic_blocks"]
    repeats = config["probe_repetitions"]
    rng = np.random.default_rng(config["synthetic_seed"])
    payload = bytearray()
    for index in range(count):
        field = np.zeros(SITES, dtype=np.uint8)
        field[rng.choice(former, size=22, replace=False)] = R
        for rep in range(repeats):
            add_probes(payload, config["synthetic_seed"] * 10000 + index * repeats + rep, field, labels)
    arms = measure(binary, config, payload, coupling=0).reshape(count, repeats, 3, 9)
    sham = arms[:, :, 0]
    ring = [arms[:, :, 1, 1] - sham[:, :, 1], arms[:, :, 2, 3] - sham[:, :, 3]]
    contrasts = ((arms[:, :, 1, 0] - sham[:, :, 0])
                 - (arms[:, :, 2, 2] - sham[:, :, 2])).mean(axis=1) / len(former)
    signs = rng.choice([-1, 1], size=count)
    resamples = rng.integers(count, size=(config["bootstrap_resamples"], count))

    def summary(values):
        return {"mean": float(values.mean()), "ci95": np.quantile(values[resamples].mean(axis=1), [0.025, 0.975]).tolist()}

    estimated, randomized = summary(contrasts), summary(contrasts * signs)
    expected = float(22 / len(former) * (independent_gain(config)[R] - independent_gain(config)[0]))
    margin = config["meaningful_effect"]
    ring_zero = not np.any(ring)
    return {
        "known_refractory_footprint": estimated,
        "randomized_location_labels": randomized,
        "expected_independent_footprint_contrast": expected,
        "uncoupled_ring_exactly_zero": ring_zero,
        "passed": bool(ring_zero and estimated["ci95"][1] < -margin
                       and abs(estimated["mean"] - expected) <= config["independent_benchmark_tolerance"]
                       and randomized["ci95"][0] < margin and randomized["ci95"][1] > -margin),
    }


def near_threshold_assay(binary, config):
    """Calibrate detection with field sizes and run budgets close to the natural assay."""
    seed = config["small_plant_seed"]
    rng = np.random.default_rng(seed)
    count = config["development"]["runs"]
    repeats = config["probe_repetitions"]
    sizes = np.repeat([1, 2], 16)
    payload = bytearray()
    labels_by_size = {
        size: region_labels(regions(np.arange(size), config), regions(24 + np.arange(size), config))
        for size in (1, 2)
    }
    for run in range(count):
        planted = set(rng.choice(16, 3, replace=False)) | set(16 + rng.choice(16, 4, replace=False))
        for event, size in enumerate(sizes):
            field = np.zeros(SITES, dtype=np.uint8)
            if event in planted:
                field[int(rng.integers(size))] = R
            for rep in range(repeats):
                read_seed = seed * 1_000_000 + run * 1000 + event * 10 + rep
                add_probes(payload, read_seed, field, labels_by_size[size])
    arms = measure(binary, config, payload, coupling=0).reshape(count, len(sizes), repeats, 3, 9)
    sham = arms[:, :, :, 0]
    own = arms[:, :, :, 1] - sham
    control = arms[:, :, :, 2] - sham
    values = (own[:, :, :, 0] - control[:, :, :, 2]).mean(axis=2) / sizes
    ring_zero = not np.any(own[:, :, :, 1]) and not np.any(control[:, :, :, 3])
    expected = float((3 + 4 / 2) / len(sizes) * (independent_gain(config)[R] - independent_gain(config)[0]))
    samples = rng.integers(count, size=(config["bootstrap_resamples"], count))
    mean = float(values.mean())
    low, high = np.quantile(values.mean(axis=1)[samples].mean(axis=1), [0.025, 0.975])
    return {
        "mean": mean,
        "ci95": [float(low), float(high)],
        "expected": expected,
        "uncoupled_ring_exactly_zero": ring_zero,
        "passed": bool(ring_zero and high < 0 and abs(mean - expected) <= config["independent_benchmark_tolerance"]),
    }
