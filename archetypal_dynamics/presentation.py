"""Report, figures and logo for the 001-memory run.

This module renders outputs only. The joint decision, contrasts and quality
gate arrive in ``summary`` from the runner and are not recomputed here, except
for the exact pair-level success flags shown beside the score tables.

Array contract for ``baseline``:
    z, e                       (pair, member, burn + samples) transitions
    full_x, full_h,
    linear_x, linear_h,
    ablated_x, ablated_h       (pair, member, burn + samples + 1) states
    shuffle_x, iaaft_x         (pair, member, samples) retained x only
Arriving states are indices burn + 1 .. burn + samples inclusive.
"""

from __future__ import annotations

import math
import shutil
from collections.abc import Mapping, Sequence
from fractions import Fraction
from importlib import resources
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.image as mpimg
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import ListedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from .analysis import margin_exceeded, recurrence_matrices

CONDITIONS = ("full", "linear", "ablated", "shuffle", "iaaft")
CONTROLS = ("linear", "ablated", "shuffle", "iaaft")
STOCHASTIC = ("shuffle", "iaaft")
LABELS = {
    "full": "Full model",
    "linear": "Linear",
    "ablated": "Ablated (b = 0)",
    "shuffle": "Shuffle",
    "iaaft": "IAAFT",
}
DECISION_TEXT = {
    "supported": (
        "All four one-sided tails are at or below the test level, and K exceeds the exact "
        "count for every full-model baseline pair. The full model shows more sustained "
        "cross-run recurrence than each control by more than the margin in a majority of "
        "pairs. This concerns trajectory organisation under the imposed rules, at this "
        "metric. It does not show that the rules were discovered, that archetypes emerged, "
        "or anything about human populations."
    ),
    "not supported": (
        "The frozen joint prediction fails. At least one contrast has a tail above the test "
        "level, or K does not exceed the exact count for every full-model baseline pair. "
        "Failing the joint prediction does not falsify emergence and does not establish "
        "equivalence with any control."
    ),
    "inconclusive": (
        "The quality gate failed, so the joint decision is inconclusive. Valid contrasts "
        "remain reported as descriptive results, but neither support nor refutation is "
        "claimed from them."
    ),
}
LIMITS = (
    "A win over shuffle alone is compatible with ordinary serial dependence. Shuffling "
    "removes all serial order, so beating it does not separate persistence from other "
    "structure.",
    "A tie with linear or IAAFT is no detected added value against that control on this "
    "metric.",
    "A low IAAFT error is an approximate circular-spectrum match, not proof of a general "
    "linear null.",
    "Failing the joint prediction does not falsify emergence or establish equivalence.",
    "No inference about chaos, strange attractors, basins, metastability, scale invariance "
    "or order parameters is drawn. Divergence under different forcing is not deterministic "
    "sensitivity, and no chaos diagnostic is run in this milestone.",
    "A positive result, if any, concerns trajectory organisation under imposed rules. It "
    "does not show spontaneous discovery of the rules, archetypal emergence or anything "
    "about human populations.",
    "The four-step observable is a close first step that continues through a four-sample "
    "window. Ordinary serial dependence can produce it.",
)
CONTEXT = (
    "Cross-recurrence analysis is described in "
    "[cross-recurrence](https://arxiv.org/abs/physics/0201061). "
    "[Surrogate methods](https://arxiv.org/abs/chao-dyn/9909041) describe the null-model "
    "family. Neither source validates the operational thresholds used here (epsilon, "
    "length, margin and test level).",
    "[Empirical developmental constraints](https://www.sciencedirect.com/science/article/pii/S0163638384800077) "
    "are measured claims in their own literature. This model is an analogy to them, and "
    "this run does not test them.",
    "[Jung, CW 9i, paras 153-155](https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf) "
    "separates form from representation. This run bears only on regularity in trajectory "
    "organisation under imposed rules. It gives no empirical proof of that distinction.",
    "Campbell's narrative categories, predictive processing, embodiment and human "
    "inheritance versus transmission are not measured. The detector sees no story. Testing "
    "human claims needs external held-out data and competing genre, contact and ancestry "
    "explanations.",
)
CONCEPTUAL_MILESTONE = (
    "Separate conceptual milestone, not tested here: whether recurring sequences form "
    "reproducible higher-order structures on held-out runs, against controls that preserve "
    "local persistence. Four-step matches alone do not establish meaningful organisation, "
    "and support here would not justify calling the next stage an archetype model."
)
LOGO_SVG = "j4rvis-logo.svg"
LOGO_PNG = "j4rvis-logo.png"
REPORT = "report.md"
DPI = 150
CODE_CMAP = ListedColormap(["#ffffff", "#dde7e9", "#5fa5bb", "#083645"])


def first_nonidentical_match(
    sustained: np.ndarray, exact_windows: np.ndarray
) -> tuple[int, int] | None:
    """Return the lexicographically first start pair sustained but not raw-exact.

    Returns None when every sustained start pair is raw-exact, or none is sustained.
    """
    candidates = np.argwhere(np.asarray(sustained, dtype=bool) & ~np.asarray(exact_windows, dtype=bool))
    if candidates.size == 0:
        return None
    return int(candidates[0, 0]), int(candidates[0, 1])


def draw_match_panel(
    ax: Any,
    xa: np.ndarray,
    xb: np.ndarray,
    sustained: np.ndarray,
    exact_windows: np.ndarray,
    length: int,
) -> tuple[int, int] | None:
    """Draw raw curves of the first nonidentical matched window, or a 'no match' label.

    Returns the matched start pair (i in xa, j in xb), or None when absent.
    """
    ax.set_title("Raw x: first nonidentical matched full-model window", fontsize=10)
    match = first_nonidentical_match(sustained, exact_windows)
    if match is None:
        ax.set_xticks([])
        ax.set_yticks([])
        ax.text(
            0.5,
            0.5,
            "no match:\nno sustained-close start pair differs in raw x",
            ha="center",
            va="center",
            transform=ax.transAxes,
            fontsize=9,
        )
        return None
    i, j = match
    offsets = np.arange(length)
    ax.plot(offsets, np.asarray(xa)[i : i + length], marker="o", label=f"member 0, start {i}")
    ax.plot(offsets, np.asarray(xb)[j : j + length], marker="s", label=f"member 1, start {j}")
    ax.set_xticks(offsets)
    ax.set_xlabel("offset within window")
    ax.set_ylabel("raw x")
    ax.legend(fontsize=8)
    return match


def build_report(cfg: Mapping[str, Any], summary: Mapping[str, Any], baseline_scores: Mapping[Any, Any]) -> str:
    """Render report.md text from the runner's summary and baseline scores."""
    pairs = int(cfg["pairs"])
    margin = Fraction(cfg["effect_margin"])
    quality = summary["quality"]
    decision = summary["decision"]
    lines: list[str] = []

    def add(*items: str) -> None:
        lines.extend(items)
        lines.append("")

    safeguard_ok = sum(
        1
        for pair in range(pairs)
        if baseline_scores[(pair, "full")].valid
        and baseline_scores[(pair, "full")].K > baseline_scores[(pair, "full")].exact
    )
    add(f"![J4RVIS]({LOGO_SVG})")
    add(f"# Experiment {cfg['experiment_id']}: excess sustained cross-run recurrence")
    add(
        f"**Joint decision: {decision}.** Quality gate: "
        f"{'passed' if quality['gate_passed'] else 'failed'}. "
        f"K > exact holds for {safeguard_ok} of {pairs} full-model baseline pairs."
    )
    add(DECISION_TEXT[decision])
    missing_match = summary["full_pairs_without_nonidentical_match"]
    missing_text = ", ".join(str(pair) for pair in missing_match) or "none"
    add(
        "Valid full-model pairs without a nonidentical match (K equals exact): "
        f"{missing_text}. This safeguard is not evidence of nonperiodicity or novelty; "
        "raw equality is already unlikely under continuous independent forcing."
    )

    add("## Headline contrasts")
    add(
        f"Frozen rule: a pair succeeds when S_full minus S_control exceeds the effect margin "
        f"{_num(float(margin), '.4f')} (strict). A contrast supports the joint claim when its "
        f"one-sided exact tail at p = 1/2 is at or below the test level "
        f"{_num(cfg['test_level'], '.3f')}. Wilson intervals are descriptive, not simultaneous, "
        "and not part of the decision."
    )
    lines.extend((
        "| Control | Median paired difference | Successful pairs | One-sided tail | "
        "Success proportion | 95% Wilson interval | Missing pairs |",
        "|---|---|---|---|---|---|---|",
    ))
    for control in CONTROLS:
        c = summary["contrasts"][control]
        lines.append(
            f"| {LABELS[control]} | {_num(c['median_difference'], '+.4f')} | "
            f"{_count(c['k'], c['pairs'])} | {_num(c['tail'], '.4g')} | "
            f"{_num(c['success_proportion'], '.3f')} | {_interval(c['wilson_95'])} | "
            f"{_reasons(c['missing'])} |"
        )
    lines.append("")
    add(
        "Aggregates are null where the set of valid pairs is incomplete. The denominator is "
        "always the configured pair count."
    )

    add("## Quality gate: IAAFT surrogates")
    add(
        f"- Gate passed: {'yes' if quality['gate_passed'] else 'no'}. "
        f"Threshold: {_num(cfg['iaaft_max_error'], '.3f')}.",
        f"- Invalid baseline analyses: {_reasons(quality['invalid_baseline'])}.",
        f"- Finite errors: {quality['finite']} of {quality['total']}; "
        f"{quality['missing']} missing or nonfinite.",
        f"- Median of {quality['finite']} finite errors: {_num(quality['median'], '.5f')}. "
        f"Maximum of {quality['finite']} finite errors: {_num(quality['maximum'], '.5f')}.",
        f"- Errors above threshold: {quality['above_threshold']}.",
        "A low error is an approximate circular-spectrum match, not proof of a general "
        "linear null. The stopping rule is a fixed point or the iteration cap, not spectral "
        "success.",
    )
    add(*_surrogate_table(quality))

    add("## Pair-level results (baseline)")
    lines.extend((
        "| Pair | S full | S linear | S ablated | S shuffle | S IAAFT | K > exact (full) |",
        "|---|---|---|---|---|---|---|",
    ))
    for pair in range(pairs):
        scores = {c: baseline_scores[(pair, c)] for c in CONDITIONS}
        full = scores["full"]
        if not full.valid:
            safeguard = "invalid"
        else:
            safeguard = "yes" if full.K > full.exact else "no"
        cells = " | ".join(_score_cell(scores[c]) for c in CONDITIONS)
        lines.append(f"| {pair} | {cells} | {safeguard} |")
    add(
        "",
        "Pair-level differences, S_full minus S_control, with the frozen rule applied in exact "
        "integer arithmetic:",
    )
    lines.extend((
        "| Pair | Linear | Ablated | Shuffle | IAAFT |",
        "|---|---|---|---|---|",
    ))
    for pair in range(pairs):
        full = baseline_scores[(pair, "full")]
        cells = " | ".join(
            _delta_cell(full, baseline_scores[(pair, c)], margin) for c in CONTROLS
        )
        lines.append(f"| {pair} | {cells} |")
    lines.append("")

    add("## Descriptive sensitivity: full minus linear")
    add(
        "Each cell is the median over the configured pairs. No cell is tested, and no cell "
        "substitutes for the baseline."
    )
    add(*_sensitivity_table(cfg, summary))

    add("## Interpretation")
    add(
        "Generated trajectories come from forcing one update with independent Gaussian "
        "innovations. The update, feedback sign, memory timescale, gain and forcing scale "
        "are imposed rules, not discovered ones. The four controls are the comparisons this "
        "run can speak to."
    )
    add(
        "```text",
        "e[t]   = sigma * z[t]",
        "u[t]   = g*x[t] - b*h[t] + e[t]",
        "x[t+1] = tanh(u[t])  (linear control: u[t])",
        "h[t+1] = (1-alpha)*h[t] + alpha*x[t]",
        "```",
    )
    add(
        f"Baseline: g = {cfg['g']:g}, b = {cfg['b']:g}, alpha = {cfg['alpha']:g}, "
        f"sigma = {cfg['sigma']:g}. Both updates read the old state. The memory weights "
        "decay geometrically; tanh saturates and keeps x bounded, and h is a convex "
        "combination of bounded states in the nonlinear model. Burn-in is not evidence "
        "of stationarity. Linear stability does not preclude oscillatory autocorrelation.",
        "The test targets the proportion of independent pairs exceeding the margin, not "
        "the mean effect. Nonsignificance can be uninformative about modest effects.",
    )
    add("Limits that apply to every decision:")
    add(*(f"- {limit}" for limit in LIMITS))
    add(CONCEPTUAL_MILESTONE)
    add("## Context and references")
    add(*(f"- {item}" for item in CONTEXT))
    add("## Figures")
    add(
        "- [trajectories.png](trajectories.png): both members of baseline pair 0, aligned "
        "arriving e, x, h and x-h path.",
        "- [recurrence.png](recurrence.png): pair 0 start-pair codes for the full model and "
        "four controls on identical axes, with the first nonidentical matched full-model window.",
        "- [sensitivity.png](sensitivity.png): descriptive median difference across all "
        "configured gain and sigma cells.",
    )
    return "\n".join(lines).rstrip() + "\n"


def publish(
    out: str | Path,
    cfg: Mapping[str, Any],
    summary: Mapping[str, Any],
    baseline: Mapping[str, np.ndarray],
    baseline_scores: Mapping[Any, Any],
) -> None:
    """Write report.md, the logo and three figures into ``out``."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    _copy_logo_svg(out)
    logo = _logo_pixels()
    (out / REPORT).write_text(build_report(cfg, summary, baseline_scores), encoding="utf-8")
    _write_figure(_plot_trajectories(baseline, cfg, logo), out / "trajectories.png")
    _write_figure(_plot_recurrence(baseline, baseline_scores, cfg, logo), out / "recurrence.png")
    _write_figure(_plot_sensitivity(cfg, summary, logo), out / "sensitivity.png")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _plot_trajectories(baseline: Mapping[str, np.ndarray], cfg: Mapping[str, Any], logo: np.ndarray) -> Figure:
    burn, samples, _, _ = _geometry(cfg)
    arrivals = np.arange(1, samples + 1)
    fig = _new_figure(12, 11)
    axes = fig.subplots(4, 2)
    for member in range(2):
        e = _slice(baseline["e"], burn, samples, "e")[0, member]
        x = _slice(baseline["full_x"], burn + 1, samples, "full_x")[0, member]
        h = _slice(baseline["full_h"], burn + 1, samples, "full_h")[0, member]
        column = axes[:, member]
        column[0].plot(arrivals, e, lw=0.8, color="#6b7b80")
        column[1].plot(arrivals, x, lw=0.8, color="#083645")
        column[2].plot(arrivals, h, lw=0.8, color="#2a7f62")
        column[3].plot(x, h, lw=0.6, color="#083645", alpha=0.8)
        column[3].scatter([x[0]], [h[0]], s=18, color="#2a7f62", zorder=3, label="first arrival")
        column[3].scatter([x[-1]], [h[-1]], s=18, color="#b5523b", zorder=3, label="last arrival")
        column[3].legend(fontsize=8, loc="upper left")
        column[0].set_title(f"member {member}", fontsize=11)
        for ax in column[:3]:
            ax.set_xlim(1, samples)
        column[3].set_xlim(-1.05, 1.05)
        column[3].set_ylim(-1.05, 1.05)
        column[3].set_xlabel("x")
        column[3].set_ylabel("h")
        column[2].set_xlabel("arriving step after burn-in")
    axes[0, 0].set_ylabel("e = sigma z (input)")
    axes[1, 0].set_ylabel("x (state)")
    axes[2, 0].set_ylabel("h (memory)")
    axes[3, 0].set_ylabel("h versus x")
    fig.suptitle(
        f"Pair 0 trajectories, arriving states {burn + 1} to {burn + samples}",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_recurrence(
    baseline: Mapping[str, np.ndarray],
    baseline_scores: Mapping[Any, Any],
    cfg: Mapping[str, Any],
    logo: np.ndarray,
) -> Figure:
    burn, samples, length, epsilon = _geometry(cfg)
    windows = samples - length + 1
    fig = _new_figure(15, 9.5)
    axes = fig.subplots(2, 3).ravel()
    full_score = baseline_scores[(0, "full")]
    full_masks: tuple[np.ndarray, np.ndarray] | None = None
    full_series: tuple[np.ndarray, np.ndarray] | None = None
    for ax, condition in zip(axes[:5], CONDITIONS):
        score = baseline_scores[(0, condition)]
        ax.set_title(f"{LABELS[condition]}\n{_score_line(score)}", fontsize=10)
        if score.valid:
            xa, xb = _retained_x(baseline, condition, burn, samples)[0]
            close, sustained, exact = recurrence_matrices(xa, xb, length=length, epsilon=epsilon)
            codes = close.astype(np.int8) + sustained + exact
            ax.imshow(
                codes,
                cmap=CODE_CMAP,
                vmin=-0.5,
                vmax=3.5,
                interpolation="nearest",
                extent=(-0.5, windows - 0.5, windows - 0.5, -0.5),
            )
            if condition == "full":
                full_masks = (sustained, exact)
                full_series = (xa, xb)
        else:
            ax.set_facecolor("0.88")
            ax.text(
                0.5,
                0.5,
                "invalid\n" + "\n".join(_wrap(str(score.reason), 28)),
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=9,
            )
        _limit_window_axes(ax, windows)
        ax.set_xlabel("start j (member 1)")
        ax.set_ylabel("start i (member 0)")
    match_ax = axes[5]
    if full_masks is not None and full_series is not None:
        draw_match_panel(match_ax, full_series[0], full_series[1], full_masks[0], full_masks[1], length)
    else:
        match_ax.set_title("Raw x: first nonidentical matched full-model window", fontsize=10)
        match_ax.set_xticks([])
        match_ax.set_yticks([])
        match_ax.set_facecolor("0.88")
        match_ax.text(
            0.5,
            0.5,
            "full-model analysis invalid:\n" + "\n".join(_wrap(str(full_score.reason), 28)),
            ha="center",
            va="center",
            transform=match_ax.transAxes,
            fontsize=9,
        )
    fig.suptitle(
        f"Pair 0 start-pair recurrence (epsilon = {epsilon:g}, length = {length})",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=13,
    )
    fig.text(
        0.02,
        0.015,
        "Codes: white, not close; grey, close at start only (not sustained); blue, sustained "
        "with raw values differing; dark blue, sustained and raw-exact. Shared axes and epsilon.",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_sensitivity(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: np.ndarray) -> Figure:
    import matplotlib as mpl  # local: keeps the colormap lookup next to its only use

    g_grid = [float(v) for v in cfg["g_grid"]]
    sigma_grid = [float(v) for v in cfg["sigma_grid"]]
    lookup = _sensitivity_lookup(summary)
    values = np.full((len(sigma_grid), len(g_grid)), np.nan)
    labels: list[list[str]] = []
    for r, sigma in enumerate(sigma_grid):
        row_labels = []
        for c, g in enumerate(g_grid):
            entry = lookup.get((g, sigma))
            if entry is None:
                text = "not reported"
            elif entry["median_difference"] is None:
                text = "missing\n" + "\n".join(_wrap(_reasons(entry["missing"]), 26))
            else:
                values[r, c] = float(entry["median_difference"])
                text = f"{values[r, c]:+.4f}"
            if g == float(cfg["g"]) and sigma == float(cfg["sigma"]):
                text += "\n(baseline)"
            row_labels.append(text)
        labels.append(row_labels)

    finite = values[np.isfinite(values)]
    limit = float(np.max(np.abs(finite))) if finite.size else 0.0
    if limit == 0.0:
        limit = 1.0  # all zero or no valid cell: centre the scale so the heatmap is neutral
    cmap = mpl.colormaps["RdBu_r"].copy()
    cmap.set_bad("0.85")

    fig = _new_figure(9.5, 8)
    ax = fig.subplots(1, 1)
    image = ax.imshow(np.ma.masked_invalid(values), cmap=cmap, vmin=-limit, vmax=limit)
    fig.colorbar(image, ax=ax, label="median paired difference, S_full minus S_linear")
    for r in range(len(sigma_grid)):
        for c in range(len(g_grid)):
            ax.text(c, r, labels[r][c], ha="center", va="center", fontsize=9)
            if g_grid[c] == float(cfg["g"]) and sigma_grid[r] == float(cfg["sigma"]):
                ax.add_patch(Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, lw=2.5, ec="black"))
    ax.set_xticks(range(len(g_grid)), labels=[f"{g:g}" for g in g_grid])
    ax.set_yticks(range(len(sigma_grid)), labels=[f"{s:g}" for s in sigma_grid])
    ax.set_xlabel("g (gain)")
    ax.set_ylabel("sigma (forcing scale)")
    ax.set_title("Descriptive sensitivity, not tested. Missing cells state the reason.", fontsize=11)
    fig.suptitle("Sensitivity: median paired difference by gain and forcing", x=0.02, ha="left", y=0.97, fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


# ---------------------------------------------------------------------------
# Report helpers
# ---------------------------------------------------------------------------


def _score_line(score: Any) -> str:
    if not score.valid:
        return "invalid"
    return f"S = {float(score.S):.3f}, K = {int(score.K)}, D = {int(score.D)}"


def _score_cell(score: Any) -> str:
    if not score.valid:
        return "invalid"
    return _num(score.S, ".4f")


def _delta_cell(full: Any, control: Any, margin: Fraction) -> str:
    if not (full.valid and control.valid):
        return "invalid"
    difference = float(full.S) - float(control.S)
    verdict = "pass" if margin_exceeded(full.K, full.D, control.K, control.D, margin) else "fail"
    return f"{difference:+.4f} ({verdict})"


def _surrogate_table(quality: Mapping[str, Any]) -> list[str]:
    entries = sorted(quality["surrogate_errors"], key=lambda e: (e["pair"], e["member"]))
    rows = [
        "| Pair | Member | IAAFT error | Iterations | Reason |",
        "|---|---|---|---|---|",
    ]
    for entry in entries:
        iterations = "n/a" if entry["iterations"] is None else str(int(entry["iterations"]))
        reason = entry["reason"] or "none"
        rows.append(
            f"| {entry['pair']} | {entry['member']} | {_num(entry['error'], '.5f')} | "
            f"{iterations} | {reason} |"
        )
    return rows


def _sensitivity_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> list[str]:
    g_grid = [float(v) for v in cfg["g_grid"]]
    sigma_grid = [float(v) for v in cfg["sigma_grid"]]
    lookup = _sensitivity_lookup(summary)
    rows = [
        "| sigma \\ g | " + " | ".join(f"{g:g}" for g in g_grid) + " |",
        "|---|" + "---|" * len(g_grid),
    ]
    for sigma in sigma_grid:
        cells = []
        for g in g_grid:
            entry = lookup.get((g, sigma))
            if entry is None:
                text = "not reported"
            elif entry["median_difference"] is None:
                text = f"missing: {_reasons(entry['missing'])}"
            else:
                text = f"{float(entry['median_difference']):+.4f}"
            if g == float(cfg["g"]) and sigma == float(cfg["sigma"]):
                text += " (baseline)"
            cells.append(text)
        rows.append(f"| {sigma:g} | " + " | ".join(cells) + " |")
    return rows


def _sensitivity_lookup(summary: Mapping[str, Any]) -> dict[tuple[float, float], Mapping[str, Any]]:
    return {(float(entry["g"]), float(entry["sigma"])): entry for entry in summary["sensitivity"]}


def _num(value: Any, spec: str) -> str:
    if value is None:
        return "n/a"
    value = float(value)
    if not math.isfinite(value):
        return "n/a"
    return format(value, spec)


def _count(k: int | None, total: int) -> str:
    return f"{k} of {total}" if k is not None else f"n/a of {total}"


def _interval(value: Sequence[float] | None) -> str:
    if value is None:
        return "n/a"
    lower, upper = value
    return f"[{_num(lower, '.3f')}, {_num(upper, '.3f')}]"


def _describe(item: Any) -> str:
    if isinstance(item, Mapping):
        return ", ".join(f"{key}={value}" for key, value in item.items())
    return str(item)


def _reasons(items: Sequence[Any] | None) -> str:
    if not items:
        return "none"
    return "; ".join(_describe(item) for item in items)


def _wrap(text: str, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


# ---------------------------------------------------------------------------
# Data and figure plumbing
# ---------------------------------------------------------------------------


def _geometry(cfg: Mapping[str, Any]) -> tuple[int, int, int, float]:
    return int(cfg["burn"]), int(cfg["samples"]), int(cfg["length"]), float(cfg["epsilon"])


def _slice(array: Any, start: int, samples: int, name: str) -> np.ndarray:
    values = np.asarray(array)
    window = values[..., start : start + samples]
    if window.shape[-1] != samples:
        raise ValueError(
            f"{name}: need {start + samples} entries along the last axis, found {values.shape[-1]}"
        )
    return window


def _retained_x(baseline: Mapping[str, np.ndarray], condition: str, burn: int, samples: int) -> np.ndarray:
    """Arriving x for a condition: full trajectories are sliced, stochastic arrays are retained."""
    start = 0 if condition in STOCHASTIC else burn + 1
    return _slice(baseline[f"{condition}_x"], start, samples, f"{condition}_x")


def _limit_window_axes(ax: Any, windows: int) -> None:
    ax.set_xlim(-0.5, windows - 0.5)
    ax.set_ylim(windows - 0.5, -0.5)


def _new_figure(width: float, height: float) -> Figure:
    fig = Figure(figsize=(width, height))
    FigureCanvasAgg(fig)
    return fig


def _write_figure(fig: Figure, path: Path) -> None:
    fig.savefig(path, dpi=DPI)


def _logo_pixels() -> np.ndarray:
    source = resources.files("archetypal_dynamics").joinpath("assets", LOGO_PNG)
    with resources.as_file(source) as path:
        return mpimg.imread(path)


def _copy_logo_svg(out: Path) -> None:
    source = resources.files("archetypal_dynamics").joinpath("assets", LOGO_SVG)
    with resources.as_file(source) as path:
        shutil.copyfile(path, out / LOGO_SVG)


def _stamp_logo(fig: Figure, logo: np.ndarray, width: float = 0.16, margin: float = 0.012) -> None:
    """Place the J4RVIS logo in the top-right corner, preserving its aspect ratio."""
    fig_w, fig_h = fig.get_size_inches()
    rows, cols = logo.shape[:2]
    height = width * fig_w * rows / (cols * fig_h)
    ax = fig.add_axes((1 - margin - width, 1 - margin - height, width, height))
    ax.imshow(logo)
    ax.set_axis_off()
