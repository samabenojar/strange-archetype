"""Render the Experiment 003 patch lifetime distributions and fixed examples."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter
import numpy as np

GROUP_LABELS = {"multi_site": "Multi-site", "singleton": "Singleton"}
FAMILY_LABELS = {"bernoulli": "Bernoulli", "fixed_count": "Fixed count"}


def write_examples(path, sampling, examples, example_frames):
    figure = Figure(figsize=(10, 10), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots(4, 4)
    cmap = ListedColormap(["white", "#bcbcbc", "#146a79", "#d9832e"])
    figure.suptitle("Consecutive frames in the lowest-seed run of each start\n"
                    "Teal = selected track · orange = overlapping successors · gray = other activity")
    for family_index, (family, (seed, labels, choices)) in enumerate(examples.items()):
        anchor, following = (labels[index] for index in example_frames[1:3])
        for case_index, (kind, patch) in enumerate(choices.items()):
            row = axes[2 * family_index + case_index]
            for ax, index in zip(row, example_frames, strict=True):
                field = labels[index]
                marks = (field > 0).astype(np.uint8)
                if patch is not None:
                    marks[field == patch] = 2
                    if kind == "Ends" and index == example_frames[2]:
                        successors = np.unique(following[(anchor == patch) & (following > 0)])
                        marks[np.isin(field, successors)] = 3
                time = sampling["burn_in"] + index * sampling["cadence"]
                ax.imshow(marks, cmap=cmap, vmin=0, vmax=3, interpolation="nearest")
                ax.set(xticks=[], yticks=[], title=f"Frame {index} · t = {time:g}")
            case = kind if patch is not None else f"{kind} (no example)"
            row[0].set_ylabel(f"{FAMILY_LABELS[family]} · {seed}\n{case}")
    figure.savefig(path, dpi=160)


def write_survival(path, sampling, summaries):
    figure = Figure(figsize=(9, 4), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots(1, 2, sharey=True)
    cadence = sampling["cadence"]
    for ax, (group, title) in zip(
        axes, (("multi_site", "Born with at least two sites"), ("singleton", "Born as a singleton")),
        strict=True,
    ):
        styles = (("#146a79", "-", "o"), ("#b25422", "--", "s"))
        for (family, groups), (color, linestyle, marker) in zip(
            summaries.items(), styles, strict=True,
        ):
            curve = groups[group]["survival"]
            frames = [row["frames_at_least"] for row in curve if row["frames_at_least"] <= 8]
            values = [row["probability"] for row in curve[:len(frames)]]
            intervals = [row["ci95"] for row in curve[:len(frames)]]
            lower, upper = zip(*intervals, strict=True)
            ax.step(frames, values, where="post", marker=marker, ms=4, color=color,
                    linestyle=linestyle, markerfacecolor="white",
                    label=FAMILY_LABELS[family])
            ax.fill_between(frames, lower, upper, step="post", color=color, alpha=0.22)
        ax.set(title=title, xticks=range(1, 9), ylim=(-0.025, 1.04),
               xlabel="Consecutive frames")
        ax.grid(axis="y", color="0.90")
        span = ax.secondary_xaxis(
            "top", functions=(lambda frames: (frames - 1) * cadence,
                              lambda time: time / cadence + 1),
        )
        span.set_xlabel("Observed span (simulation-time units)")
        span.set_xticks(np.arange(8) * cadence)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[0].set_ylabel("Tracks seen for at least this long")
    axes[1].legend(frameon=False)
    figure.savefig(path, dpi=160)


def format_percent(probability):
    if 0 < probability < 0.001:
        return f"{100 * probability:.3g}%"
    return f"{probability:.2%}"


def write_report(out, sampling, runs, summaries, examples, example_frames, follow_up):
    write_examples(out / "examples.png", sampling, examples, example_frames)
    write_survival(out / "survival.png", sampling, summaries)
    cadence = sampling["cadence"]
    lines = [
        "# Experiment 003 patch lifetime findings", "",
        "This retrospective analysis uses the original full-model confirmation cohort.",
        "The records and all 64 field hashes passed verification. Each run contains 1,024",
        "consecutive frames, one simulation-time unit apart, from time 1024 to 2047.", "",
        "A track continues when its side-connected patch shares at least one active site",
        "with exactly one patch in the next frame and that patch overlaps only this parent.",
        "Splits and mergers end the involved tracks. The primary estimates cover patches",
        "first seen after frame 0 with at least two sites at their first appearance.", "",
        "![Run-weighted lifetime distributions with pointwise 95% bootstrap intervals](survival.png)",
        "",
        "Each cell gives the run-weighted survival percentage and its pointwise 95%",
        "bootstrap interval. The 32 runs in each family receive equal weight.", "",
        "| At least this many frames | Observed span | Bernoulli, multi-site | Fixed count, multi-site | Bernoulli, singleton | Fixed count, singleton |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for length in follow_up:
        cells = []
        for group in ("multi_site", "singleton"):
            for groups in summaries.values():
                curve = groups[group]["survival"]
                if len(curve) < length:
                    cells.append("Unsupported")
                    continue
                row = curve[length - 1]
                lo, hi = row["ci95"]
                estimate = format_percent(row["probability"])
                cells.append(f"{estimate} [{format_percent(lo)}, {format_percent(hi)}]")
        lines.append(f"| {length} | {(length - 1) * cadence:g} | " + " | ".join(cells) + " |")
    lines += [
        "", "| Start | First patch | Median | 90th percentile | 99th percentile | Longest seen |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for family, groups in summaries.items():
        for group, stats in groups.items():
            lengths = [*stats["quantiles_frames"].values(), stats["largest_observed_frames"]]
            cells = ["Unsupported" if n is None else f"{n} ({(n - 1) * cadence:g})"
                     for n in lengths]
            lines.append(f"| {FAMILY_LABELS[family]} | {GROUP_LABELS[group]} | "
                         + " | ".join(cells) + " |")
    lines += [
        "", "Lengths are given in frames, with the observed simulation-time span in parentheses.",
        "", "| Start | First patch | Ends without overlap | Ends at ambiguous overlap | Right-censored | Excluded at frame 0 | Present throughout |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for family, groups in summaries.items():
        for group, stats in groups.items():
            initial = [run["initial_frame_excluded"][group] for run in runs
                       if run["family"] == family]
            throughout = sum(count["still_present_at_end"] for count in initial)
            initial_count = sum(count["ended"] for count in initial) + throughout
            values = [stats["counts"].get(end, 0)
                      for end in ("no overlap", "ambiguous overlap", "window")]
            cells = " | ".join(f"{count:,}" for count in [*values, initial_count, throughout])
            lines.append(f"| {FAMILY_LABELS[family]} | {GROUP_LABELS[group]} | {cells} |")
    lines += [
        "", "![Selected consecutive patch examples, aligned on frame 32](examples.png)", "",
        "Each row follows the patch selected at frame 32 by the frozen size and tie rule.",
        "Teal follows its track ID. Orange in frame 33 marks any new patches that share",
        "sites with a selected patch whose track ended. Gray shows the other active sites.",
        "", "A track that ends after one frame has no unambiguous continuation into the next",
        "recorded frame. Tracks still present in the final frame have an unknown end.",
        "Events within a one-unit interval are unresolved.",
        "Fast transport with no shared site and a nearby replacement receive the same",
        "treatment. A one-to-one overlap can also hide a replacement, a site turning",
        "off and on, or a split followed by a reunion between observations. The estimate",
        "describes identifiable patch tracks in these fields under the frozen rule.",
        "", "[Frozen protocol](../protocol.md) · [Per-run counts and full survival curves](measurements.json)",
        "",
    ]
    (out / "findings.md").write_text("\n".join(lines), encoding="utf-8")
