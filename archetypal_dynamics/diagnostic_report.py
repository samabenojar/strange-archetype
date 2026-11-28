"""Milestone 1B diagnostic report: criteria, benchmark medians, sensitivity audit and mechanism figures.

``publish`` writes ``report.md``, ``benchmarks.png``, ``sensitivity.png``, ``mechanism.png`` and the
logo copy into one output directory. Tables and figures read the frozen summary and the per-pair
arrays; nothing is recomputed here.

Array contract (float arrays):
    benchmarks[group] = {"x": A, "shuffle": A, "phase": A}, each with axes (pair, member, time).
    mechanism[cell] = {"x": A, "h": A, "linear_x": A (optional), "impulses": A}. x, h and linear_x
        have axes (pair, member, time). impulses have axes (amplitude, time), amplitudes in
        cfg["impulse_amplitudes"] order.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from matplotlib import colormaps

from .analysis import INCONCLUSIVE, SUPPORTED, wilson_interval
from .diagnostic_core import BENCHMARKS
from .presentation import (
    LOGO_SVG,
    _copy_logo_svg,
    _interval,
    _logo_pixels,
    _new_figure,
    _num,
    _stamp_logo,
    _write_figure,
)

REPORT = "report.md"
FIGURES = {
    "benchmarks": "benchmarks.png",
    "sensitivity": "sensitivity.png",
    "mechanism": "mechanism.png",
}
GROUPS = BENCHMARKS
GROUP_LABELS = {
    "iid": "IID noise",
    "ar1": "AR(1)",
    "sine": "Sine",
    "logistic_cycle": "Period-four logistic",
    "logistic_chaotic": "Chaotic logistic",
}
CRITERIA = (
    "recurrence_periodic",
    "recurrence_nonlinear",
    "acf_repetition",
    "prediction_nonlinear",
    "mechanism",
)
MEASUREMENT = CRITERIA[:4]
CRITERION_TITLES = {
    "recurrence_periodic": "Periodic recurrence",
    "recurrence_nonlinear": "Nonlinear recurrence",
    "acf_repetition": "Autocorrelation repetition",
    "prediction_nonlinear": "Nonlinear prediction gain",
    "mechanism": "Mechanism (baseline)",
}
NOT_INTERPRETED = "not interpreted"
PHASE_TOLERANCE = 1e-10
DIVERGING = "RdBu_r"
SEQUENTIAL = "YlGnBu"
BAD_COLOUR = "0.85"
FULL_COLOUR = "#1f4e79"
LINEAR_COLOUR = "#b5651d"
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")

LIMITS = (
    "Imposed rules: the benchmark generators and the feedback equations are fixed by the protocol. "
    "The detectors see trajectories, not stories. A positive result describes trajectory organisation "
    "under those rules, not spontaneous discovery of the rules.",
    "Chaos: the logistic r = 4 benchmark is a known chaotic generator, but no chaos diagnostic is run "
    "here. Nothing in this report infers strange attractors, basins, metastability, scale invariance "
    "or order parameters.",
    "Divergence under different forcing is not deterministic sensitivity. The sensitivity sweep is "
    "descriptive, and no cell carries an inferential test.",
    "Surrogates: a low IAAFT error is an approximate circular-spectrum match, not proof of a general "
    "linear null. A win over shuffle alone is compatible with ordinary serial dependence.",
    "Prediction: the one-step gain uses a cubic ridge model on one holdout half. It measures "
    "predictability within that model class, not the full structure of the process.",
    "Human claims: Campbell's narrative categories, predictive processing, embodiment and human "
    "inheritance versus transmission are not measured. Testing human claims would need external "
    "held-out data and competing genre, contact and ancestry explanations.",
)
CONTEXT = (
    "Cross-recurrence and surrogate methods: the recurrence score follows the cross-recurrence framing "
    "in [arXiv:physics/0201061](https://arxiv.org/abs/physics/0201061). The surrogate construction "
    "follows the surrogate-data framing in [arXiv:chao-dyn/9909041](https://arxiv.org/abs/chao-dyn/9909041). "
    "Neither validates these operational thresholds.",
    "Developmental constraints: [empirical developmental constraints](https://www.sciencedirect.com/science/article/pii/S0163638384800077) "
    "form an empirical literature in their own right. Mapping them onto trajectory constraints is an "
    "analogy, and this report does not test that mapping.",
    "Jung: [CW 9i, §§153 to 155](https://jungiancenter.org/wp-content/uploads/2023/09/vol-9-part-1-four-archetypes-the-collected-works-of-c-g-jung.pdf) "
    "bears on form versus representation. The benchmarks bear on representational regularity in "
    "trajectories. They do not supply empirical proof of archetypes.",
    "Human claims: testing them would need external held-out data and competing genre, contact and "
    "ancestry explanations.",
)


# --- value helpers -----------------------------------------------------------------------------


def _spell(count):
    """Spell out counts zero to nine for prose; numerals otherwise."""
    return WORDS[count] if 0 <= count <= 9 else str(count)


def _finite(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _or_nan(value):
    number = _finite(value)
    return np.nan if number is None else number


def _median(values):
    finite = [number for number in map(_finite, values) if number is not None]
    return float(np.median(finite)) if finite else None


def _key(value):
    return round(float(value), 12)


def _sub(mapping, key):
    return (mapping or {}).get(key) or {}


def _ordered(names):
    unique = list(dict.fromkeys(names))
    return [group for group in GROUPS if group in unique] + [
        group for group in unique if group not in GROUPS
    ]


def _describe(value):
    """Render a scalar, list or mapping from the summary as plain text."""
    if isinstance(value, dict):
        return "; ".join(f"{key}={_describe(item)}" for key, item in value.items())
    if isinstance(value, (list, tuple)):
        return ", ".join(_describe(item) for item in value) if value else "none"
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return _num(value, ".3g")
    return str(value)


def _cell_text(value):
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines.extend("| " + " | ".join(_cell_text(cell) for cell in row) + " |" for row in rows)
    return "\n".join(lines)


def _cell(cells, name):
    return next(cell for cell in cells if cell["cell"] == name)


def _metric(cell, mode, key):
    return _sub(cell.get("metrics"), mode).get(key)


def _metric_text(cell, mode, key, spec=".3f"):
    if mode == "linear" and cell.get("linear_missing"):
        return "missing"
    return _num(_metric(cell, mode, key), spec)


def _param(cell, key):
    return _num(_sub(cell, "parameters").get(key), ".3g")


def _audit_lookup(summary):
    return {
        (row.get("group"), row.get("mode"), _key(row["length"]), _key(row["epsilon"])): row
        for row in summary["audit"]
    }


# --- criteria ----------------------------------------------------------------------------------


def _status(criteria, name):
    return _sub(criteria, name).get("status", INCONCLUSIVE)


def _mechanism_status(status):
    if status["prediction_nonlinear"] != SUPPORTED:
        return NOT_INTERPRETED
    return status["mechanism"]


def _mechanism_text(mechanism):
    if mechanism == NOT_INTERPRETED:
        return "not interpreted because prediction_nonlinear is not supported"
    return mechanism


def _measurement_phrase(status):
    supported = sum(status[name] == SUPPORTED for name in MEASUREMENT)
    return f"{_spell(supported)} of four benchmark criteria supported"


def _recommendation(status):
    failing = [name for name in MEASUREMENT if status[name] != SUPPORTED]
    mechanism = _mechanism_status(status)
    if failing:
        limits = "; ".join(f"{CRITERION_TITLES[name]} is {status[name]}" for name in failing)
        return (f"Recommend against agent-based Milestone 2. Measurement: {limits}. "
                f"Tested mechanism: {_mechanism_text(mechanism)}.")
    if mechanism == SUPPORTED:
        return (
            "Run independent confirmation with higher-order criteria before any scope expansion. "
            "Do not start agent-based Milestone 2 on this evidence."
        )
    text = "Recommend against agent-based Milestone 2."
    if mechanism == "unsupported":
        return (
            text + " All four benchmark criteria pass and the tested mechanism is not supported, "
            "so the tested mechanism is the more likely bottleneck."
        )
    if mechanism == INCONCLUSIVE:
        return text + " The mechanism result is inconclusive, so no bottleneck is attributed."
    return (
        text + " The mechanism is not interpreted because prediction_nonlinear is not supported, "
        "so no bottleneck is attributed."
    )


def _rules(cfg):
    need, few = cfg["min_successes"], _spell(cfg["max_false_positives"])
    peak = f"{cfg['periodicity_threshold']:g}"
    margin = f"{cfg['prediction_gain_threshold']:g}"
    return {
        "recurrence_periodic": (
            "Sustained recurrence S for sine and for cycle each exceed S for IID, paired by pair."
        ),
        "recurrence_nonlinear": (
            f"S for chaotic exceeds its phase surrogate in at least {need} pairs. IID and AR(1) each "
            f"fall short of {need} against their own phase null."
        ),
        "acf_repetition": (
            f"Peak ACF above {peak} for sine and for cycle, each in at least {need} pairs. IID and "
            f"AR(1) each show at most {few} pairs above {peak}."
        ),
        "prediction_nonlinear": (
            f"Chaotic G above {margin} and G minus phase G above {margin} in the same {need} or more "
            f"pairs. False positives (G above {margin}) for IID, AR(1) and sine at most {few} each. "
            "The sine floor is an expected non-detection and is reported separately."
        ),
        "mechanism": (
            f"Baseline G(full) above {margin} and G(full) minus G(control) above {margin} in at least "
            f"{need} pairs, against linear, ablated (b = 0) and IAAFT controls. Interpreted only if "
            "prediction_nonlinear is supported."
        ),
    }


def _counts(check):
    successes, pairs = check.get("successes"), check.get("pairs")
    if successes is None or pairs is None:
        return "n/a"
    return f"{successes}/{pairs}"


def _check_interval(check):
    interval = check.get("interval")
    if interval is None and check.get("successes") is not None and check.get("pairs"):
        interval = wilson_interval(check["successes"], check["pairs"])
    return _interval(interval)


def _check_table(checks):
    rows = [
        (
            label,
            _counts(check),
            _check_interval(check),
            _num(check.get("median"), ".3f"),
            _describe(check.get("reason")),
        )
        for label, check in checks.items()
    ]
    return _table(("Check", "Successes", "Wilson 95%", "Median", "Reason"), rows)


def _criteria_section(cfg, criteria, status):
    rules = _rules(cfg)
    rows = [(CRITERION_TITLES[name], status[name], rules[name]) for name in CRITERIA]
    blocks = [
        "## Frozen criteria",
        (
            f"Positive checks require at least {cfg['min_successes']} successes out of {cfg['pairs']} pairs. "
            f"For absolute false-positive checks, at most {_spell(cfg['max_false_positives'])} "
            "are allowed. Wilson 95% intervals describe the success counts and are descriptive only."
        ),
        _table(("Criterion", "Status", "Frozen rule"), rows),
    ]
    for name in CRITERIA:
        entry = _sub(criteria, name)
        blocks.append(f"### {CRITERION_TITLES[name]}")
        blocks.append(_check_table(entry.get("checks") or {}))
        reasons = entry.get("reasons") or []
        if reasons:
            blocks.append("Reasons: " + "; ".join(_describe(reason) for reason in reasons) + ".")
    return blocks


def _negative_section(criteria, status):
    lines = []
    for name in CRITERIA:
        if status[name] == SUPPORTED:
            continue
        reasons = _sub(criteria, name).get("reasons") or []
        detail = ""
        if reasons:
            detail = " Reasons: " + "; ".join(_describe(reason) for reason in reasons) + "."
        if name == "mechanism" and _mechanism_status(status) == NOT_INTERPRETED:
            detail += " Not interpreted because prediction_nonlinear is not supported."
        lines.append(f"- {CRITERION_TITLES[name]}: {status[name]}.{detail}")
    if not lines:
        lines = ["- All five criteria are supported."]
    return [
        "## Negative findings",
        "Checks that fell short of the minimum successes appear in the criteria tables above.",
        "\n".join(lines),
    ]


# --- benchmarks --------------------------------------------------------------------------------


def _pair_text(entry):
    return f"{_num(entry.get('S'), '.4g')} ({_num(entry.get('sd'), '.3g')})"


def _phase_text(error):
    value = _finite(error)
    if value is None:
        return "Phase spectrum error missing."
    verdict = "within" if value <= PHASE_TOLERANCE else "above"
    return (
        f"Phase spectrum error maximum {value:.2e}, {verdict} the "
        f"{PHASE_TOLERANCE:.0e} tolerance."
    )


def _benchmark_section(summary):
    bench = summary["benchmark"]
    groups = _ordered(bench)
    rows = []
    notes = []
    differences = []
    for group in groups:
        entry = bench[group]
        original = _sub(entry, "original")
        rows.append(
            (
                GROUP_LABELS.get(group, group),
                _pair_text(original),
                _pair_text(_sub(entry, "shuffle")),
                _pair_text(_sub(entry, "phase")),
                _num(original.get("lag1"), ".3f"),
                _num(original.get("peak"), ".3f"),
                _num(original.get("gain"), ".3f"),
            )
        )
        notes.append(
            f"- {GROUP_LABELS.get(group, group)}: {len(_sub(entry, 'generator').get('failures', []))} "
            f"generator-check failures. {_phase_text(entry.get('phase_error_max'))} "
            f"Invalid phase spectra: {entry['phase_missing']}. Prediction-floor members: "
            f"{_describe(entry.get('floor'))}. Counts with original S higher: "
            f"{_describe(entry.get('recurrence_comparisons'))}."
        )
        differences.append(
            (
                GROUP_LABELS.get(group, group),
                _num(entry["recurrence_difference"]["shuffle"], "+.4g"),
                _num(entry["recurrence_difference"]["phase"], "+.4g"),
            )
        )
    return [
        "## Benchmarks: recurrence, prediction and generator checks",
        (
            "Values are medians over pairs. Parentheses show the median within-trace SD of x, "
            "not uncertainty in S. Prediction gain G is relative to linear prediction on holdout targets."
        ),
        _table(
            (
                "Group",
                "S original (sd)",
                "S shuffle (sd)",
                "S phase (sd)",
                "Lag-1 ACF",
                "Peak ACF",
                "Prediction gain G",
            ),
            rows,
        ),
        "Medians of paired original-minus-control S:",
        _table(
            ("Group", "Original minus shuffle", "Original minus phase"),
            differences,
        ),
        "Generator and surrogate checks:\n" + "\n".join(notes),
    ]


# --- baseline surrogates -----------------------------------------------------------------------


def _baseline_section(cfg, summary):
    entries = _sub(summary, "iaaft").get("errors") or []
    finite = [error for error in map(lambda row: _finite(row.get("error")), entries) if error is not None]
    missing = len(entries) - len(finite)
    above = sum(error > cfg["iaaft_max_error"] for error in finite)
    gate_passed = bool(entries) and missing == 0 and above == 0
    median = float(np.median(finite)) if finite else None
    maximum = max(finite) if finite else None
    iterations = _median([row.get("iterations") for row in entries])
    lead = (
        f"Surrogate gate {'passed' if gate_passed else 'failed'}: {_spell(len(finite))} finite errors "
        f"of {_spell(len(entries))} baseline surrogates. Median error {_num(median, '.3g')} and maximum "
        f"{_num(maximum, '.3g')}, both over the finite errors. Median iterations "
        f"{_num(iterations, '.0f')}. Errors above {cfg['iaaft_max_error']:g}: {_spell(above)}. Missing or "
        f"nonfinite: {_spell(missing)}."
    )
    rows = [
        (
            row.get("pair"),
            row.get("member"),
            _num(row.get("error"), ".3g"),
            _describe(row.get("iterations")),
            row.get("reason") or "none",
        )
        for row in entries
    ]
    return [
        "## Baseline surrogates and the IAAFT gate",
        lead,
        (
            "A failed gate makes the mechanism criterion inconclusive, whatever the contrasts show. "
            "Each baseline surrogate error appears below, indexed by pair and member."
        ),
        _table(("Pair", "Member", "Relative error", "Iterations", "Reason"), rows),
    ]


# --- mechanism ---------------------------------------------------------------------------------


def _impulse_text(impulse):
    return (
        f"radius {_num(impulse.get('radius'), '.3f')}, complex {_describe(impulse.get('complex'))}, "
        f"sign changes {_describe(impulse.get('sign_changes'))}"
    )


def _mechanism_section(cfg, summary, status):
    cells = summary["cells"]
    base = _cell(cells, "baseline")
    rows = [
        (
            label,
            _metric_text(base, mode, "S"),
            _metric_text(base, mode, "peak"),
            _metric_text(base, mode, "gain"),
        )
        for label, mode in (("Full model", "full"), ("Linear control", "linear"),
                            ("Memory ablation", "ablated"), ("IAAFT", "iaaft"))
    ]
    sweep = [
        (
            cell["cell"],
            _param(cell, "g"),
            _param(cell, "b"),
            _param(cell, "alpha"),
            _param(cell, "sigma"),
            _metric_text(cell, "full", "sd"),
            _metric_text(cell, "full", "lag1"),
            _metric_text(cell, "full", "gain"),
            _metric_text(cell, "full", "S"),
            _metric_text(cell, "linear", "S"),
            _metric_text(cell, "full", "peak"),
            _metric_text(cell, "linear", "peak"),
            _num(_sub(cell, "impulse").get("radius"), ".3f"),
        )
        for cell in cells
    ]
    impulses = [
        (
            cell["cell"],
            _describe(_sub(cell, "impulse").get("complex")),
            _describe(_sub(cell, "impulse").get("early_rms")),
            _describe(_sub(cell, "impulse").get("late_rms")),
            _describe(_sub(cell, "impulse").get("sign_changes")),
            _num(_sub(cell, "impulse").get("normalized_difference"), ".3g"),
        )
        for cell in cells
    ]
    interpreted = "yes" if _mechanism_status(status) != NOT_INTERPRETED else "no"
    return [
        "## Mechanism: baseline, sweep and impulse responses",
        "Tested equations (baseline parameters from the configuration):",
        (
            "```\n"
            f"x[t+1] = tanh(g * x[t] - b * h[t] + sigma * z[t])    (linear control: no tanh)\n"
            f"h[t+1] = (1 - alpha) * h[t] + alpha * x[t]\n"
            "baseline: " + ", ".join(f"{key} = {cfg['baseline'][key]:g}"
                                     for key in ("g", "b", "alpha", "sigma")) + "\n"
            "```"
        ),
        f"Mechanism criterion: {status['mechanism']}. Interpreted: {interpreted}.",
        "Baseline cell:",
        _table(("Model", "S", "Peak ACF", "Prediction gain G"), rows),
        f"Baseline impulse response: {_impulse_text(_sub(base, 'impulse'))}.",
        (
            "Sweep, one parameter at a time from the baseline. The linear control runs only where the "
            "origin Jacobian spectral radius is below one; missing linear entries are labelled."
        ),
        _table(
            ("Cell", "g", "b", "alpha", "sigma", "x SD", "Lag-1 ACF", "G full",
             "S full", "S linear", "Peak full", "Peak linear", "Radius"),
            sweep,
        ),
        "Impulse responses from x = h = 0 for every cell:",
        _table(
            ("Cell", "Complex", "Early RMS", "Late RMS", "Sign changes", "Normalised difference"),
            impulses,
        ),
    ]


# --- sensitivity audit -------------------------------------------------------------------------


def _audit_section(summary):
    rows = [
        (
            GROUP_LABELS.get(row.get("group"), row.get("group")),
            row.get("mode"),
            row.get("length"),
            _num(row.get("epsilon"), ".3g"),
            _num(row.get("median_s"), ".4g"),
            _describe(row.get("missing")),
        )
        for row in summary["audit"]
    ]
    return [
        "## Sensitivity audit of sustained recurrence",
        (
            "Median S by group, scoring mode, window length and epsilon. Rank mode scores midrank "
            "quantiles; raw mode scores unmapped values. Missing cells stay missing; none is "
            "substituted."
        ),
        _table(("Group", "Mode", "Length", "Epsilon", "Median S", "Missing"), rows),
    ]


# --- negative findings, limits, interpretation, context, figures -------------------------------


def _limits_section():
    return ["## Limits", "\n".join(f"- {line}" for line in LIMITS)]


def _interpretation_section():
    return [
        "## Interpretation",
        (
            "A supported mechanism criterion means the tested update rules add one-step prediction "
            "gain beyond the linear, ablated and IAAFT controls in the frozen number of baseline "
            "pairs. It concerns trajectory organisation under imposed rules. It does not show that "
            "the rules were discovered, that archetypes emerge, or that human populations share "
            "these dynamics."
        ),
        (
            "A win over shuffle alone is compatible with ordinary serial dependence. A tie with linear "
            "or IAAFT is no detected added value against that control on this metric. Failing the "
            "joint prediction does not falsify emergence or establish equivalence."
        ),
        "Divergence under different forcing is not deterministic sensitivity. The logistic "
        "derivative check applies only to the known benchmark, not the forced mechanism.",
    ]


def _context_section():
    return ["## Context and links", "\n".join(f"- {line}" for line in CONTEXT)]


def _figures_section():
    return [
        "## Figures",
        f"![Benchmark medians]({FIGURES['benchmarks']})",
        (
            "Figure 1. Median paired sustained recurrence differences versus shuffle and phase "
            "surrogates. Labels give unscaled differences."
        ),
        f"![Sensitivity audit]({FIGURES['sensitivity']})",
        (
            "Figure 2. Median S by group, scoring mode, length and epsilon on a shared 0 to 1 "
            "scale. Small nonzero scores are shown in scientific notation."
        ),
        f"![Mechanism]({FIGURES['mechanism']})",
        (
            "Figure 3. Sweep of S and peak autocorrelation for full and linear models, baseline impulse "
            "responses, and input-normalised impulse responses for every cell."
        ),
    ]


def _run_line(cfg):
    return (
        f"Run: {cfg['pairs']} pairs of two members per group, burn-in {cfg['burn']}, "
        f"{cfg['samples']} retained samples, seed {cfg['seed']}. Protocol, measurement audit and "
        "configuration are archived beside this report: [protocol.md](protocol.md), "
        "[measurement-audit.md](measurement-audit.md) and [config.json](config.json)."
    )


def build_report(cfg, summary):
    """Return the Markdown report text from the frozen configuration and summary."""
    criteria = summary.get("criteria") or {}
    status = {name: _status(criteria, name) for name in CRITERIA}
    blocks = [
        f"![J4RVIS logo]({Path(LOGO_SVG).name})",
        "# Milestone 1B diagnostics",
        f"**Recommendation.** {_recommendation(status)}",
        (
            f"**Measurement.** {_measurement_phrase(status)}. "
            f"**Mechanism.** {_mechanism_text(_mechanism_status(status))}."
        ),
        _run_line(cfg),
        *_criteria_section(cfg, criteria, status),
        *_benchmark_section(summary),
        *_baseline_section(cfg, summary),
        *_mechanism_section(cfg, summary, status),
        *_audit_section(summary),
        *_negative_section(criteria, status),
        *_limits_section(),
        *_interpretation_section(),
        *_context_section(),
        *_figures_section(),
    ]
    return "\n\n".join(blocks) + "\n"


# --- figures -----------------------------------------------------------------------------------


def _plot_benchmarks(summary, logo, path):
    bench = summary["benchmark"]
    groups = _ordered(bench)
    controls = (("Original minus shuffle", "shuffle"), ("Original minus phase", "phase"))
    values = np.full((len(groups), len(controls)), np.nan)
    for i, group in enumerate(groups):
        for j, (_, control) in enumerate(controls):
            values[i, j] = _or_nan(bench[group]["recurrence_difference"][control])
    finite = np.abs(values[np.isfinite(values)])
    limit = max(float(finite.max()), 1e-6) if finite.size else 1.0

    cmap = colormaps[DIVERGING].copy()
    cmap.set_bad(BAD_COLOUR)
    fig = _new_figure(8.0, 1.6 + 0.7 * len(groups))
    fig.subplots_adjust(left=.25, right=.93, top=.83, bottom=.12)
    ax = fig.add_subplot(111)
    image = ax.imshow(np.ma.masked_invalid(values), cmap=cmap, vmin=-limit, vmax=limit, aspect="auto")
    ax.set_xticks(list(range(len(controls))), [label for label, _ in controls])
    ax.set_yticks(list(range(len(groups))), [GROUP_LABELS.get(group, group) for group in groups])
    for i in range(len(groups)):
        for j in range(len(controls)):
            value = values[i, j]
            text = "n/a" if np.isnan(value) else f"{value:+.3g}"
            color = "white" if abs(value) > limit * .67 else "black"
            ax.text(j, i, text, ha="center", va="center", fontsize=9, color=color)
    fig.colorbar(image, ax=ax, label="Median paired difference")
    ax.set_title("Sustained recurrence S: original minus control", fontsize=10)
    _stamp_logo(fig, logo)
    _write_figure(fig, path)


def _plot_sensitivity(cfg, summary, logo, path):
    rows = _audit_lookup(summary)
    groups = _ordered(row.get("group") for row in summary["audit"])
    modes = ("rank", "raw")
    lengths, epsilons = cfg["lengths"], cfg["epsilons"]
    cmap = colormaps[SEQUENTIAL].copy()
    cmap.set_bad(BAD_COLOUR)

    fig = _new_figure(9.0, 2.0 * len(groups) + 1.4)
    axes = fig.subplots(len(groups), len(modes), squeeze=False)
    fig.subplots_adjust(left=.11, right=.91, top=.91, bottom=.07, hspace=.52)
    image = None
    for i, group in enumerate(groups):
        for j, mode in enumerate(modes):
            grid = np.full((len(lengths), len(epsilons)), np.nan)
            for a, length in enumerate(lengths):
                for b, epsilon in enumerate(epsilons):
                    row = rows.get((group, mode, _key(length), _key(epsilon)))
                    if row is not None:
                        grid[a, b] = _or_nan(row.get("median_s"))
            ax = axes[i][j]
            image = ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=0, vmax=1, aspect="auto")
            ax.set_xticks(list(range(len(epsilons))), [f"{epsilon:g}" for epsilon in epsilons])
            ax.set_yticks(list(range(len(lengths))), [str(length) for length in lengths])
            for a in range(len(lengths)):
                for b in range(len(epsilons)):
                    value = grid[a, b]
                    text = "missing" if np.isnan(value) else f"{value:.3g}"
                    color = "white" if value > .65 else "black"
                    ax.text(b, a, text, ha="center", va="center", fontsize=8, color=color)
            ax.set_title(f"{GROUP_LABELS.get(group, group)}, {mode}", fontsize=9)
            if i == len(groups) - 1:
                ax.set_xlabel("epsilon", fontsize=8)
            else:
                ax.tick_params(axis="x", labelbottom=False)
            ax.set_ylabel("length", fontsize=8)
    fig.colorbar(image, ax=axes.ravel().tolist(), label="Median sustained recurrence S")
    _stamp_logo(fig, logo)
    _write_figure(fig, path)


def _sweep_panel(ax, cells, key, title, ylabel, ylim=None):
    xs = np.arange(len(cells))
    for mode, colour, height in (("full", FULL_COLOUR, 0.02), ("linear", LINEAR_COLOUR, 0.2)):
        ys = np.array([_or_nan(_metric(cell, mode, key)) for cell in cells])
        ax.plot(xs, ys, marker="o", color=colour, label=mode)
        for x, y, cell in zip(xs, ys, cells):
            if np.isnan(y) or (mode == "linear" and cell.get("linear_missing")):
                ax.text(
                    x, height, "missing", transform=ax.get_xaxis_transform(), rotation=90,
                    ha="center", va="bottom", color=colour, fontsize=7,
                )
    ax.set_xticks(list(xs), [cell["cell"] for cell in cells])
    ax.tick_params(axis="x", labelrotation=45, labelsize=8)
    ax.set_title(title, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=9)
    if ylim is not None:
        ax.set_ylim(*ylim)
    ax.legend(fontsize=8)


def _plot_mechanism(cfg, summary, mechanism, logo, path):
    cells = summary["cells"]
    names = [cell["cell"] for cell in cells]
    amps = cfg["impulse_amplitudes"]
    fig = _new_figure(11.0, 9.0)
    grid = fig.add_gridspec(2, 2, hspace=0.55, wspace=0.3)

    _sweep_panel(
        fig.add_subplot(grid[0, 0]), cells, "S", "Sustained recurrence S by cell",
        "median S",
    )
    _sweep_panel(
        fig.add_subplot(grid[0, 1]), cells, "peak",
        f"Peak ACF over lags {cfg['peak_lag_min']} to {cfg['peak_lag_max']} by cell",
        "peak ACF",
    )

    ax_base = fig.add_subplot(grid[1, 0])
    base = np.asarray(mechanism["baseline"]["impulses"], dtype=float)
    steps = np.arange(base.shape[1])
    for amp, row in zip(amps, base):
        ax_base.plot(steps, row, label=f"input {amp:g}")
    ax_base.set_title("Baseline impulse response, x", fontsize=10)
    ax_base.set_xlabel("step", fontsize=9)
    ax_base.set_ylabel("x", fontsize=9)
    ax_base.legend(fontsize=8)

    ax_norm = fig.add_subplot(grid[1, 1])
    colours = colormaps["viridis"]
    for index, name in enumerate(names):
        impulses = np.asarray(mechanism[name]["impulses"], dtype=float)
        colour = colours(index / max(len(names) - 1, 1))
        for k, amp in enumerate(amps):
            ax_norm.plot(
                np.arange(impulses.shape[1]), impulses[k] / amp, color=colour,
                linestyle="-" if k == 0 else "--", linewidth=1,
                label=name if k == 0 else None,
            )
    ax_norm.set_title("Input-normalised impulse responses, all cells", fontsize=10)
    ax_norm.set_xlabel("step (solid: first amplitude, dashed: second)", fontsize=9)
    ax_norm.set_ylabel("x per unit input", fontsize=9)
    ax_norm.legend(fontsize=7, ncol=2)

    _stamp_logo(fig, logo)
    _write_figure(fig, path)


# --- validation and publication ----------------------------------------------------------------


def _validate(cfg, summary, benchmarks, mechanism):
    pairs, samples = cfg["pairs"], cfg["samples"]
    if not summary.get("benchmark") or not summary.get("audit") or not summary.get("cells"):
        raise ValueError("summary needs benchmark, audit and cells")
    for group in summary["benchmark"]:
        if group not in benchmarks:
            raise ValueError(f"benchmark arrays missing for group {group}")
    for group, arrays in benchmarks.items():
        for kind in ("x", "shuffle", "phase"):
            shape = np.shape(arrays[kind])
            if shape != (pairs, 2, samples):
                raise ValueError(
                    f"benchmark {group} {kind} has shape {shape}, expected {(pairs, 2, samples)}"
                )
    amps = cfg["impulse_amplitudes"]
    if not amps or any(amp <= 0 for amp in amps):
        raise ValueError("impulse_amplitudes must be positive")
    names = [cell["cell"] for cell in summary["cells"]]
    if "baseline" not in names:
        raise ValueError("baseline cell absent from summary cells")
    for name in names:
        if name not in mechanism:
            raise ValueError(f"mechanism arrays missing for cell {name}")
        entry = mechanism[name]
        keys = ("x", "h") + (("linear_x",) if "linear_x" in entry else ())
        for key in keys:
            shape = np.shape(entry[key])
            if len(shape) != 3 or shape[:2] != (pairs, 2):
                raise ValueError(f"cell {name} {key} has shape {shape}, expected (pairs, 2, time)")
        shape = np.shape(entry["impulses"])
        if len(shape) != 2 or shape[0] != len(amps):
            raise ValueError(
                f"cell {name} impulses have shape {shape}, expected ({len(amps)}, time)"
            )


def publish(out, cfg, summary, benchmarks, mechanism):
    """Write report.md, the three figures and the logo copy into ``out``; return the report path."""
    _validate(cfg, summary, benchmarks, mechanism)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    logo = _logo_pixels()
    _plot_benchmarks(summary, logo, out / FIGURES["benchmarks"])
    _plot_sensitivity(cfg, summary, logo, out / FIGURES["sensitivity"])
    _plot_mechanism(cfg, summary, mechanism, logo, out / FIGURES["mechanism"])
    _copy_logo_svg(out)
    report = out / REPORT
    report.write_text(build_report(cfg, summary), encoding="utf-8")
    return report
