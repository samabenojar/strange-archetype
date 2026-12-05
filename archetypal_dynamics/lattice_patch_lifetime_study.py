"""Verify and measure the archived Experiment 003 patch lifetimes."""

import argparse
from collections import Counter
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path

import numpy as np

from .lattice_discovery import STUDY, digest, read_json, write_json
from .lattice_patch_lifetime_report import write_report
from .lattice_patch_lifetimes import survival_curve, track_patches


FOLLOW_UP = (1, 2, 3, 4, 8, 16)
EXAMPLE_FRAMES = (31, 32, 33, 34)
BOOTSTRAP_DRAWS = 20_000
BOOTSTRAP_SEED = 300350000


def verify_archive(fields):
    """Check provenance, cohort membership, and every packed field without tracking."""
    config_path = STUDY / "config.json"
    config = read_json(config_path)
    source = STUDY / "results"
    preflight = read_json(source / "preflight.json")["freeze"]["source_sha256"]
    for path in (config_path, STUDY / "protocol.md", Path(config["simulator"])):
        if digest(path) != preflight[str(path)]:
            raise ValueError(f"{path}: does not match the archived preflight digest")

    data = gzip.decompress((source / "confirmation-records.json.gz").read_bytes())
    records_digest = hashlib.sha256(data).hexdigest()
    if records_digest != read_json(source / "confirmation.json")["confirmation_sha256"]:
        raise ValueError("Confirmation records do not match the archived digest")

    cohort = config["confirmation"]
    expected = {
        (family, cohort["seed_base"] + 1000 * family_index + run_index)
        for family_index, family in enumerate(config["starts"])
        for run_index in range(cohort["runs_per_family"])
    }
    sampling = config["sampling"]
    shape = (sampling["frames"], (config["side"] ** 2 + 7) // 8)
    records = {}
    for record in json.loads(data):
        family, seed = key = record["family"], record["seed"]
        filename = f"{family}-{seed}.npz"
        if (key not in expected or key in records or record["cohort"] != "confirmation"
                or record["active_fields"] != filename):
            raise ValueError(f"Unexpected confirmation record for {key}")
        path = fields / filename
        checksum = record["active_fields_sha256"]
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != checksum:
            raise ValueError(f"{path}: does not match the recorded field digest")
        with np.load(BytesIO(payload), allow_pickle=False) as archive:
            packed = archive["active_bits"]
        if packed.shape != shape or packed.dtype != np.uint8:
            raise ValueError(f"{path}: expected uint8 active_bits with shape {shape}")
        records[key] = (packed, checksum)
    if expected != records.keys():
        raise ValueError(f"Missing confirmation runs: {sorted(expected - records.keys())}")
    return config, records_digest, records


def tally_tracks(tracks):
    """Count observed durations and keep window boundaries explicit."""
    initial = Counter()
    groups = {"multi_site": Counter(), "singleton": Counter()}
    for track in tracks:
        group = "multi_site" if track.initial_size >= 2 else "singleton"
        if track.first == 0:
            initial[group, track.end == "window"] += 1
        else:
            groups[group][track.frames, track.end] += 1
    return {
        "initial_frame_excluded": {
            group: {"ended": initial[group, False], "still_present_at_end": initial[group, True]}
            for group in groups
        },
        "durations": {
            group: [
                {"frames": length, "end": end, "count": count}
                for (length, end), count in sorted(counts.items())
            ]
            for group, counts in groups.items()
        },
    }


def summarize(runs, group, rng):
    lengths = [entry["frames"] for run in runs for entry in run["durations"][group]]
    if not lengths or any(not run["durations"][group] for run in runs):
        raise ValueError(f"Missing incident {group} tracks in one or more runs")
    horizon = max(max(FOLLOW_UP), max(lengths) + 1)
    curves = []
    counts = Counter()
    for run in runs:
        ended = np.zeros(horizon - 1, dtype=int)
        censored = np.zeros_like(ended)
        for entry in run["durations"][group]:
            count, end = entry["count"], entry["end"]
            counts[end] += count
            (censored if end == "window" else ended)[entry["frames"] - 1] += count
        curves.append(survival_curve(ended, censored))

    curves = np.asarray(curves)
    mean = curves.mean(axis=0)
    # Resample complete runs. Multinomial weights are equivalent to sampling run
    # indices with replacement, and avoid copying the curves on every draw.
    n = len(runs)
    weights = rng.multinomial(n, np.full(n, 1 / n), size=BOOTSTRAP_DRAWS)
    supported = np.isfinite(mean)
    bootstrap = weights @ curves[:, supported] / n
    lower, upper = np.percentile(bootstrap, [2.5, 97.5], axis=0)
    distribution = [
        {"frames_at_least": int(index) + 1, "probability": float(mean[index]),
         "ci95": [float(lo), float(hi)],
         "run_range": [float(curves[:, index].min()), float(curves[:, index].max())]}
        for index, lo, hi in zip(np.flatnonzero(supported), lower, upper, strict=True)
    ]
    quantiles = {}
    for percentile in (50, 90, 99):
        reached = np.flatnonzero(mean[1:] <= 1 - percentile / 100)
        quantiles[str(percentile)] = int(reached[0] + 1) if reached.size else None
    return {"counts": dict(counts), "quantiles_frames": quantiles, "survival": distribution,
            "largest_observed_frames": max(lengths)}


def choose_examples(labels):
    anchor, following = (labels[index] for index in EXAMPLE_FRAMES[1:3])
    sizes = np.bincount(anchor.ravel())
    next_ids = set(np.unique(following))
    candidates = sorted(
        (patch for patch in range(1, len(sizes)) if sizes[patch] >= 2),
        key=lambda patch: (-sizes[patch], np.flatnonzero(anchor == patch)[0]),
    )
    return {
        kind: next((patch for patch in candidates if (patch in next_ids) == continues), None)
        for kind, continues in (("Continues", True), ("Ends", False))
    }


def run_study(fields, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"{out}: output already exists")
    config, records_digest, records = verify_archive(fields)
    side = config["side"]
    sampling = config["sampling"]
    runs = []
    examples = {}
    for (family, seed), (packed, checksum) in sorted(records.items()):
        example_indices = EXAMPLE_FRAMES if family not in examples else ()
        frames = np.unpackbits(packed, axis=1, count=side**2).reshape(-1, side, side)
        tracks, labels = track_patches(frames, example_indices)
        if example_indices:
            examples[family] = (seed, labels, choose_examples(labels))
        runs.append({"family": family, "seed": seed, "active_fields_sha256": checksum,
                     **tally_tracks(tracks)})

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    summaries = {}
    for family in config["starts"]:
        members = [run for run in runs if run["family"] == family]
        summaries[family] = {group: summarize(members, group, rng)
                             for group in ("multi_site", "singleton")}

    out.mkdir()
    write_json(out / "measurements.json", {
        "cohort": "retrospective full-model confirmation",
        "confirmation_sha256": records_digest,
        "sampling": sampling,
        "runs": runs,
        "summaries": summaries,
        "examples": {family: {"seed": seed, "frame_indices": EXAMPLE_FRAMES, "track_ids": choices}
                     for family, (seed, _, choices) in examples.items()},
    })
    write_report(out, sampling, runs, summaries, examples, EXAMPLE_FRAMES, FOLLOW_UP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fields", type=Path, required=True, help="confirmation field archive")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true", help="audit archive without tracking")
    mode.add_argument("--out", type=Path, help="fresh output directory for the analysis")
    args = parser.parse_args()
    try:
        if args.verify_only:
            config, checksum, records = verify_archive(args.fields)
            print(json.dumps({"confirmation_sha256": checksum, "verified_runs": len(records),
                              "sampling": config["sampling"],
                              "field_shape": list(next(iter(records.values()))[0].shape)}))
        else:
            run_study(args.fields, args.out)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
