"""Describe connected activity in the archived Experiment 003 confirmation cohort."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from statistics import median
from zipfile import BadZipFile
from zlib import error as ZlibError

import numpy as np

from .lattice_discovery import STUDY, digest, read_json, write_json


FAMILY_LABELS = {"bernoulli": "Bernoulli", "fixed_count": "Fixed count"}


def measure_frame(active):
    """Return the active count and largest four-connected size on a torus."""
    rows, cols = active.shape
    sites = active.ravel()
    occupied = np.flatnonzero(sites)
    visited = np.zeros(sites.size, dtype=bool)
    largest = 0
    for site in occupied:
        if visited[site]:
            continue
        stack = [int(site)]
        visited[site] = True
        size = 0
        while stack:
            row, col = divmod(stack.pop(), cols)
            size += 1
            for neighbor in (
                ((row - 1) % rows) * cols + col,
                ((row + 1) % rows) * cols + col,
                row * cols + (col - 1) % cols,
                row * cols + (col + 1) % cols,
            ):
                if sites[neighbor] and not visited[neighbor]:
                    visited[neighbor] = True
                    stack.append(neighbor)
        largest = max(largest, size)
    return occupied.size, largest


def load_records(source, config):
    manifest = source / "confirmation.json"
    path = source / "confirmation-records.json.gz"
    expected_digest = read_json(manifest)["confirmation_sha256"]
    try:
        data = gzip.decompress(path.read_bytes())
    except (gzip.BadGzipFile, EOFError, ZlibError) as exc:
        raise ValueError(f"{path}: invalid gzip records: {exc}") from exc
    records_digest = hashlib.sha256(data).hexdigest()
    if records_digest != expected_digest:
        raise ValueError(f"{path}: confirmation_sha256 mismatch against {manifest}")

    expected = {
        (family, entry["first_seed"] + i)
        for family, entry in config["families"].items()
        for i in range(config["runs_per_family"])
    }
    by_run = {}
    for record in json.loads(data):
        key = record["family"], record["seed"]
        if record["cohort"] != "confirmation" or key not in expected:
            raise ValueError(f"{path}: unexpected confirmation run {key}")
        if key in by_run:
            raise ValueError(f"{path}: duplicate confirmation run {key}")
        by_run[key] = record
    if missing := expected - by_run.keys():
        raise ValueError(f"{path}: missing confirmation runs {sorted(missing)}")
    return records_digest, by_run


def load_sampled_frames(path, expected_digest, config):
    if digest(path) != expected_digest:
        raise ValueError(f"{path}: active_fields_sha256 mismatch")
    try:
        with np.load(path, allow_pickle=False) as archive:
            packed = archive["active_bits"]
    except (ValueError, KeyError, TypeError, BadZipFile, EOFError) as exc:
        raise ValueError(f"{path}: invalid active_bits archive: {exc}") from exc
    side = config["side"]
    shape = (config["recorded_frames"], side * side // 8)
    if packed.dtype != np.uint8 or packed.shape != shape:
        raise ValueError(f"{path}: expected uint8 active_bits shape {shape}, "
                         f"got {packed.dtype} {packed.shape}")
    return np.unpackbits(packed[config["frame_indices"]], axis=1, bitorder="big").reshape(
        -1, side, side
    )


def measure_run(frames, frame_indices):
    measurements = []
    for index, active in zip(frame_indices, frames, strict=True):
        count, largest = measure_frame(active)
        measurements.append({
            "frame_index": index,
            "active_count": count,
            "largest_size": largest,
            "largest_share": largest / count if count else 0.0,
        })
    return measurements


def summarize(runs, config):
    summaries = {}
    for family in config["families"]:
        members = [run for run in runs if run["family"] == family]
        counts = [run["majority_frames"] for run in members]
        qualifying = sum(count >= config["minimum_majority_frames"] for count in counts)
        summaries[family] = {
            "usual": qualifying >= config["minimum_majority_runs"],
            "qualifying": qualifying,
            "median": median(counts),
            "min": min(counts),
            "max": max(counts),
            "empty_frames": sum(
                frame["active_count"] == 0 for run in members for frame in run["frames"]
            ),
        }
    return summaries


def write_figure(path, runs, examples, config):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import PercentFormatter

    fig = Figure(figsize=(8, 7.5), layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplot_mosaic([["bernoulli", "fixed_count"], ["runs", "runs"]],
                              height_ratios=[1, 1.2])
    fig.suptitle(f"Active sites at sampled frame {config['example_frame_index']}")
    for family, (seed, active) in examples.items():
        ax = axes[family]
        ax.imshow(active, cmap="gray_r", vmin=0, vmax=1, interpolation="nearest")
        ax.set_title(f"{FAMILY_LABELS[family]} · seed {seed}")
        ax.set_xticks([])
        ax.set_yticks([])

    ax = axes["runs"]
    families = list(config["families"])
    n_frames = len(config["frame_indices"])
    spacing = 0.8 / (config["runs_per_family"] - 1)
    for y, family in enumerate(families):
        counts = Counter(run["majority_frames"] for run in runs if run["family"] == family)
        for n, multiplicity in counts.items():
            offsets = (np.arange(multiplicity) - (multiplicity - 1) / 2) * spacing
            ax.scatter(np.full(multiplicity, n / n_frames), y + offsets,
                       color="tab:blue", s=10, linewidths=0, zorder=3)
    minimum_frames = config["minimum_majority_frames"]
    ax.axvline(minimum_frames / n_frames, color="0.45", linestyle="--")
    ax.set_title(f"One dot per run; dashed line marks {minimum_frames} of {n_frames} frames")
    ax.set(yticks=range(len(families)), yticklabels=[FAMILY_LABELS[f] for f in families],
           ylim=(len(families) - 0.3, -0.6), xlim=(-0.035, 1.035),
           xticks=np.linspace(0, 1, 5), xlabel="Sampled frames with a strict majority")
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.grid(axis="x", color="0.9")
    fig.savefig(path, dpi=160)


def write_findings(path, summaries, config):
    lines = [
        "# Experiment 003: cluster morphology findings", "",
        "A run qualifies if one connected patch holds more than half the active sites in at",
        "least 9 of its 16 sampled frames. The outcome is usual in a family if at least 17",
        "of its 32 archived runs qualify.", "",
        "| Start | Usual? | Qualifying runs | Median majority frames | Range | Empty frames |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for family, summary in summaries.items():
        verdict = "Usual" if summary["usual"] else "Not usual"
        lines.append(
            f"| {FAMILY_LABELS[family]} | {verdict} | "
            f"{summary['qualifying']}/{config['runs_per_family']} | {summary['median']:g} | "
            f"{summary['min']}–{summary['max']} | {summary['empty_frames']} |"
        )
    lines += [
        "", "![Fixed example frames and run-level proportions](morphology.png)", "",
        "[Run-level measurements](measurements.json)", "",
        "The readout describes only the archived full-model confirmation cohort at the fixed",
        "zero-based indices `32 + 64*k` (`k = 0,…,15`), one sample per 64 recorded frames.",
        "It does not resolve what happens between those samples. It is not an independent",
        "confirmation or evidence for a particular shape, persistent object identity, or psychology.",
        "",
    ]
    with path.open("x", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def run_study(fields, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"{out}: output already exists")
    config = read_json(STUDY / "cluster-morphology/config.json")
    records_digest, records = load_records(STUDY / "results", config)
    runs = []
    examples = {}
    frame_indices = config["frame_indices"]
    for family, entry in config["families"].items():
        for i in range(config["runs_per_family"]):
            record = records[family, entry["first_seed"] + i]
            frames = load_sampled_frames(fields / record["active_fields"],
                                         record["active_fields_sha256"], config)
            measurements = measure_run(frames, frame_indices)
            runs.append({
                "family": record["family"],
                "seed": record["seed"],
                "frames": measurements,
                "majority_frames": sum(frame["largest_share"] > 0.5 for frame in measurements),
            })
            if i == config["example_run_index"]:
                example = frames[frame_indices.index(config["example_frame_index"])]
                examples[family] = record["seed"], example.copy()

    summaries = summarize(runs, config)
    out.mkdir()
    write_json(out / "measurements.json", {"confirmation_sha256": records_digest, "runs": runs})
    write_figure(out / "morphology.png", runs, examples, config)
    write_findings(out / "findings.md", summaries, config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fields", type=Path, required=True, help="confirmation field archive")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    try:
        run_study(args.fields, args.out)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
