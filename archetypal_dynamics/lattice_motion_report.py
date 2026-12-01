"""Plot the frozen calls and analytical diagnostics from an existing holdout."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
import numpy as np

from archetypal_dynamics.lattice_motion_transfer import wilson

GAP_BINS = (0, 0.01, 0.08, 0.18, 0.35, 0.60, 1.0, np.inf)
ENDPOINT_BINS = (0, 0.01, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0, np.inf)


def grouped(rows, excursion, edges):
    values = [[] for _ in edges[1:]]
    for row in rows:
        index = np.searchsorted(edges, excursion(row), side="right") - 1
        values[index].append(row)
    return values


def draw_rates(axis, bins, metric, label, color, offset=0):
    x, rate, low, high = [], [], [], []
    for index, rows in enumerate(bins):
        if rows:
            count = sum(row["calls"][metric] for row in rows)
            fraction = count / len(rows)
            lower, upper = wilson(count, len(rows))
            x.append(index + offset)
            rate.append(fraction)
            low.append(max(0, fraction - lower))
            high.append(max(0, upper - fraction))
    axis.errorbar(x, rate, yerr=(low, high), marker="o", capsize=3, color=color, label=label)


def phase_labels(axis, edges):
    labels = [
        f"{lo:g}–{hi:g}" if np.isfinite(hi) else f"≥{lo:g}"
        for lo, hi in zip(edges[:-1], edges[1:], strict=True)
    ]
    axis.set_xticks(range(len(labels)), labels, rotation=35, ha="right")


def plot(rows, absence_ceiling, out):
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    figure, (power_axis, absence_axis, identity_axis) = plt.subplots(
        1, 3, figsize=(13.5, 4.1), layout="constrained",
    )

    # A first-fundamental phase is sufficient to describe transport of the
    # one-dimensional plants. The full tables retain the two-dimensional cells.
    waves = [row for row in rows if row["geometry"] in ("axial", "diagonal")]
    persistent = [row for row in waves if row["case"].startswith("persistent/")]
    for regime, color in (("translation", "#0f677a"), ("phase_drift", "#be5f23")):
        samples = [row for row in persistent if f"/{regime}/" in row["case"]]
        turns = [abs(row["gap_phase_turns"]) for row in samples]
        power_axis.scatter(turns, [row["scores"]["cross_frame"] for row in samples],
                           s=8, alpha=0.22, color=color, edgecolors="none", label=regime.replace("_", " "))
    power_axis.scatter(
        [abs(row["gap_phase_turns"]) for row in persistent],
        [row["scores"]["within_frame"] for row in persistent],
        s=5, alpha=0.11, color="#414a50", edgecolors="none", label="within-frame power",
    )
    power_axis.axhline(absence_ceiling, ls="--", color="#414a50", lw=1, label="frozen gap ceiling")
    power_axis.set(title="Power in a physically occupied gap", xlabel="Gap phase excursion (cycles)",
                   ylabel="Fourier power")
    power_axis.legend(loc="upper right", frameon=False, fontsize=8, markerscale=2)

    for regime, color, offset in (("translation", "#0f677a", -0.12), ("phase_drift", "#be5f23", 0.12)):
        samples = [row for row in persistent if f"/{regime}/" in row["case"]]
        bins = grouped(samples, lambda row: abs(row["gap_phase_turns"]), GAP_BINS)
        draw_rates(absence_axis, bins, "absence", regime.replace("_", " "), color, offset)
    phase_labels(absence_axis, GAP_BINS)
    absence_axis.axhline(3 / 32, ls="--", color="#414a50", lw=1)
    absence_axis.set(title="False absence on persistent waves", xlabel="Gap phase excursion (cycles)",
                     ylabel="Fraction called absent", ylim=(-0.04, 1.04))
    absence_axis.legend(loc="upper left", frameon=False, fontsize=8)

    for path, label, color, offset in (
        ("return", "genuine return", "#0f677a", -0.12),
        ("phase90", "90° replacement", "#a23e5c", 0.12),
    ):
        samples = [row for row in waves if row["case"].startswith(f"{path}/")]
        bins = grouped(
            samples, lambda row: abs(row["early_phase_radians_per_frame"]) * 191 / (2 * np.pi),
            ENDPOINT_BINS,
        )
        draw_rates(identity_axis, bins, "identity", label, color, offset)
    phase_labels(identity_axis, ENDPOINT_BINS)
    identity_axis.set(title="Endpoint identity under motion", xlabel="Within-endpoint phase excursion (cycles)",
                      ylabel="Fraction called same identity", ylim=(-0.04, 1.04))
    identity_axis.legend(loc="center left", frameon=False, fontsize=8)

    figure.savefig(out, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a fresh path")
    with gzip.open(args.runs, "rt") as stream:
        rows = [json.loads(line) for line in stream]
    ceiling = json.loads(args.freeze.read_text())["detector"]["limits"]["absence"]["threshold"]
    plot(rows, ceiling, args.out)


if __name__ == "__main__":
    main()
