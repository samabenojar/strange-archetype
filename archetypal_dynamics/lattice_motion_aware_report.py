"""Summarize paired development scores and plot the precision diagnostics."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import matplotlib

from archetypal_dynamics import lattice_motion_aware_study as study
from archetypal_dynamics import lattice_motion_transfer as transfer
from archetypal_dynamics.lattice_feasibility import write_result


def comparison(rows, thresholds):
    cases, cells = defaultdict(list), {}
    for key, case, samples in study.labelled_cells(rows, study.DEVELOPMENT_RUNS):
        cells["/".join(key)] = comparison_rates(samples, thresholds) | {"primary": case.primary}
        cases[key[0]].extend(samples)
    return {
        "cells": cells,
        "cases": {name: comparison_rates(samples, thresholds) for name, samples in cases.items()},
    }


def comparison_rates(rows, thresholds):
    original = [row["baseline_calls"] for row in rows]
    candidate = [study.candidate_calls(row, thresholds) for row in rows]
    return {
        "baseline": transfer.rates([{"calls": calls} for calls in original]),
        "candidate": transfer.rates([{"calls": calls} for calls in candidate]),
        "paired_discordance": {
            metric: {
                "baseline_only": sum(a[metric] and not b[metric] for a, b in zip(original, candidate, strict=True)),
                "candidate_only": sum(b[metric] and not a[metric] for a, b in zip(original, candidate, strict=True)),
            }
            for metric in transfer.METRICS
        },
    }


def plot(development, out):
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    figure, axes = plt.subplots(1, 2, figsize=(8.5, 3.6), layout="constrained")
    colors = {"lattice": "#0a6877", "movers": "#a75820"}
    for axis, metric, title in zip(axes, ("gap", "identity"), ("Gap power", "Endpoint identity"), strict=True):
        for name, color in colors.items():
            margins = development["precision"][name][metric]
            frames = sorted(map(int, margins))
            axis.plot(frames, [1e3 * margins[str(n)]["margin"] for n in frames],
                      color=color, lw=1.8, marker="o", label=name)
        axis.axhline(0, color="#50575b", lw=1, ls="--")
        axis.set(title=f"{title} separation", xlabel="Frames per window",
                 ylabel="Worst-cell quantile margin (×10⁻³)", xticks=frames)
        axis.legend(frameon=False)
    figure.savefig(out, dpi=170)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, required=True)
    parser.add_argument("--plot", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, required=True)
    args = parser.parse_args()
    if args.plot.exists() or args.comparison.exists():
        parser.error("--plot and --comparison must be fresh paths")
    report = json.loads((args.development / "summary.json").read_text())
    rows = study.read_rows(args.development / "runs.jsonl.gz")
    if report != study.development(rows):
        raise ValueError("Development scores differ from the recorded summary")
    write_result(args.comparison, comparison(rows, report["thresholds"]))
    plot(report, args.plot)


if __name__ == "__main__":
    main()
