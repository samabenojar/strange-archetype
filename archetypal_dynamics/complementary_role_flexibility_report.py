"""Plot early production from the recorded flexibility confirmation summary."""

import argparse
import json
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter


def write_figure(summary, path):
    figure = Figure(figsize=(8, 5.4), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots(2, 2, sharex=True, sharey=True)
    styles = {
        "slow": ("Slow", "#165a83", "-"),
        "fast": ("Fast", "#aa4a23", "-"),
        "shuffled": ("Shuffled", "#634783", "--"),
    }
    figure.suptitle("Joint production in the held-out challenge")
    for row, (endpoint, row_label) in enumerate((("matched", "16-round final regime"),
                                                ("natural", "Natural endpoint"))):
        for column, challenge in enumerate(("reversal", "unchanged")):
            ax = axes[row, column]
            ax.axvspan(1, 25, color="#eeeeee", zorder=0)
            for history, (label, color, linestyle) in styles.items():
                production = summary["per_round"][endpoint][history][challenge]["production"]
                ax.plot(range(1, 51), production[:50], label=label, color=color,
                        linestyle=linestyle, linewidth=1.6)
            ax.set_title(f"{row_label} · {challenge}")
            ax.set(xlim=(1, 50), ylim=(0, 1), xticks=[1, 10, 25, 40, 50])
            ax.grid(axis="y", alpha=0.24)
            ax.yaxis.set_major_formatter(PercentFormatter(1))
    axes[0, 0].legend(loc="lower right", frameon=False)
    figure.supxlabel("Challenge round")
    figure.supylabel("Joint production")
    figure.savefig(path, dpi=160)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with args.out.open("xb") as image:
        write_figure(json.loads(args.summary.read_text()), image)


if __name__ == "__main__":
    main()
