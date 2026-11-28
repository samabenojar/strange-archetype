"""Milestone 1C confirmation report: stability, trajectories, recurrence and the frozen summary.

``publish`` writes ``report.md``, ``stability.png``, ``trajectories.png``, ``recurrence.png`` and the
logo copy into one output directory. Statuses, counts, medians, IAAFT errors and decisions arrive in
``summary`` from the runner and are rendered, not recomputed. The recurrence panels recompute pair-0
matrices from the saved arrays with the shared analysis helpers; nothing else is derived here.

Array contract:
    nominal: candidate_x, candidate_h, baseline_x, linear_x, ablated_x with axes (pair, member,
        burn + samples + 1); iaaft_x with axes (pair, member, samples), arriving states only.
    zero: the same five names with axes (pair, member, zero_burn + 2 * zero_block + 1).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np

from .analysis import recurrence, recurrence_matrices
from .presentation import (
    CODE_CMAP,
    CONCEPTUAL_MILESTONE,
    CONTEXT,
    LOGO_SVG,
    _copy_logo_svg,
    _count,
    _describe,
    _interval,
    _logo_pixels,
    _new_figure,
    _num,
    _reasons,
    _stamp_logo,
    _wrap,
    _write_figure,
    first_nonidentical_match,
)

REPORT = "report.md"
FIGURES = {
    "stability": "stability.png",
    "trajectories": "trajectories.png",
    "recurrence": "recurrence.png",
}
ARTIFACTS = (
    ("summary.json", "frozen summary: decision, statuses, counts, medians, IAAFT errors"),
    ("config.json", "configuration used for this run"),
    ("protocol.md", "frozen protocol"),
    ("stability.md", "mathematical derivation and archived motivation"),
    ("manifest.json", "SHA-256 of config and protocol, source and dependency versions, stream scheme"),
    ("calibration.csv", "one row per pair, noise cell and calibration strength"),
    ("forced.csv", "one row per pair, noise cell and condition"),
    ("unforced.csv", "one row per member and condition"),
    ("iaaft.csv", "one row per IAAFT surrogate: error, iterations, reason"),
    ("unforced.npz", "unforced states and same-drive perturbations; manifest indexes all forced and calibration arrays"),
)
REPLAY = (
    "uv run --locked python -m archetypal_dynamics.confirmation "
    "--config experiments/001c-mechanism/config.json --out NEW_DIR"
)
ARRAYS = ("candidate_x", "candidate_h", "baseline_x", "linear_x", "ablated_x")
ORDER = ("candidate", "linear", "ablated", "baseline", "iaaft")
COMPARATORS = ("linear", "ablated", "baseline", "iaaft")
COLOURS = {
    "candidate": "#083645",
    "baseline": "#5fa5bb",
    "linear": "#b5651d",
    "ablated": "#2a7f62",
    "iaaft": "#b5523b",
}
DECISION_KIND = {
    "supported": "supported",
    "unsupported": "unsupported",
    "not supported": "unsupported",
    "inconclusive": "inconclusive",
}
DECISION_TEXT = {
    "supported": (
        "All four nominal forced contrasts pass the frozen joint rule, and the unforced repeatability "
        "rule passes. The candidate beats each comparator by more than the margin in a majority of pairs, "
        "with every one-sided tail at or below the test level. This describes repeatable, cross-run "
        "organisation of trajectories under the imposed rules. It does not show that the rules were "
        "discovered, that archetypes emerged, or anything about people."
    ),
    "unsupported": (
        "The frozen joint rule fails: the unforced repeatability criterion, at least one nominal forced "
        "contrast, or both, do not pass. Unforced support alone establishes no forced advantage. It does "
        "not show that the oscillations vanished. Failing the joint prediction does not falsify emergence "
        "and does not establish equivalence with any control."
    ),
    "inconclusive": (
        "The joint decision is inconclusive. Nominal noise calibration failed or was invalid, a required "
        "contrast was invalid or missing, the nominal IAAFT quality gate failed, or the unforced data were "
        "invalid. Descriptive results remain reported, but neither support nor refutation is claimed."
    ),
}
RECOMMENDATION = {
    "supported": (
        "Run an independent higher-order structure test on held-out runs before analysing any agents. "
        "This result does not license an archetype model."
    ),
    "unsupported": "Defer Milestone 2. A retry needs a new frozen protocol, not retuning of this one.",
    "inconclusive": "Defer Milestone 2. A retry needs a new frozen protocol, not retuning of this one.",
}
REGIME = (
    "The two tests answer different questions. The unforced test asks whether the candidate, with no "
    "input, keeps finite-window oscillation across fresh starts: repeatability under the imposed rules. "
    "The forced test asks whether noisy candidate trajectories recur more persistently and are predicted "
    "better than four comparators. A pass on the first does not supply the second, and the archive "
    "reports both whatever the joint decision."
)
LIMITS = (
    "Repeatability is not bifurcation, attractor or chaos. Unforced success counts finite-window "
    "oscillation that recurs across fresh starts. The origin's linear stability change is exact and "
    "local, but the nonlinear regime type is not classified, no invariant set is identified and no chaos "
    "diagnostic is run.",
    "Separation after a small change in x0 is a finite-time comparison under identical forcing. It is "
    "not a Lyapunov estimate, and divergence under different forcing is not deterministic sensitivity.",
    "Calibration members are instruments with a known nonlinear dependence. They show whether the "
    "predictive gain detects that dependence at the stated floors. They are not candidate mechanisms, "
    "and negative medians are estimation cost, not offsets.",
    "IAAFT surrogates keep the sorted amplitudes exactly and match the circular spectrum approximately. "
    "A low error is not proof of a general linear null.",
    "The matched linear resonator is a stable, frequency-matched reference with the same input channel. "
    "It does not match lag, variance or nonlinear response, and it is not the unstable "
    "identity-response control.",
    "Linear and IAAFT comparators keep much of the linear serial structure, so a win against them "
    "concerns nonlinear organisation at this metric only. A tie is no detected added value against that "
    "control. A win is compatible with ordinary serial dependence.",
    "The sigma = 0.1 and sigma = 0.9 cells are descriptive robustness checks. They do not substitute for "
    "the nominal sigma = 0.5 result.",
    "No inference about archetypes, psychology, narrative, human populations or inheritance is drawn. "
    "The detector sees no story.",
)
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
BURN_COLOUR = "0.9"
BLOCK_COLOURS = ("#dde7e9", "#f3e3d3")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _check_arrays(label: str, arrays: Mapping[str, Any], names: tuple[str, ...], expected: tuple[int, ...]) -> None:
    for name in names:
        if name not in arrays:
            raise ValueError(f"{label} arrays lack {name!r}")
        shape = np.shape(arrays[name])
        if shape != expected:
            raise ValueError(f"{label} {name!r} has shape {shape}, expected {expected}")


def _validate(cfg: Mapping[str, Any], summary: Mapping[str, Any], nominal: Mapping[str, Any], zero: Mapping[str, Any]) -> None:
    pairs, burn, samples = int(cfg["pairs"]), int(cfg["burn"]), int(cfg["samples"])
    zero_length = int(cfg["zero_burn"]) + 2 * int(cfg["zero_block"]) + 1
    for key in ("decision", "reasons", "stability", "resonator", "calibration", "forced", "unforced"):
        if key not in summary:
            raise ValueError(f"summary lacks {key!r}")
    if summary["decision"] not in DECISION_KIND:
        raise ValueError(f"unknown decision {summary['decision']!r}")
    _check_arrays("nominal", nominal, ARRAYS, (pairs, 2, burn + samples + 1))
    _check_arrays("nominal", nominal, ("iaaft_x",), (pairs, 2, samples))
    _check_arrays("zero", zero, ARRAYS, (pairs, 2, zero_length))
    stability = summary["stability"]
    if len(stability["radii"]) != len(stability["gains"]):
        raise ValueError("stability radii and gains differ in length")
    if "gain" not in stability["boundary"]:
        raise ValueError("stability boundary lacks 'gain'")
    for name in ("baseline", "candidate", "ablated"):
        if name not in stability["configured"]:
            raise ValueError(f"stability configured lacks {name!r}")
    for key in ("radius", "eigenvalues"):
        if key not in stability["matched"]:
            raise ValueError(f"stability matched lacks {key!r}")
    unknown = set(summary["unforced"]["conditions"]) - set(ORDER)
    if unknown:
        raise ValueError(f"unforced conditions outside the schema: {sorted(unknown)}")


# ---------------------------------------------------------------------------
# Small rendering helpers
# ---------------------------------------------------------------------------


def _ordered(names: Any) -> list[str]:
    names = list(names)
    return [n for n in ORDER if n in names] + [n for n in names if n not in ORDER]


def _label(name: str, cfg: Mapping[str, Any]) -> str:
    candidate_g = float(cfg["candidate_g"])
    baseline_g = float(cfg["baseline_g"])
    return {
        "candidate": f"Candidate (g = {candidate_g:g})",
        "linear": "Matched linear resonator",
        "ablated": f"Feedback ablation (b = 0, g = {candidate_g:g})",
        "baseline": f"Original gain (g = {baseline_g:g})",
        "iaaft": "IAAFT surrogate",
    }.get(name, name)


def _primary(cfg: Mapping[str, Any], sigma: float) -> bool:
    return math.isclose(float(sigma), float(cfg["primary_sigma"]))


def _primary_sigma(cfg: Mapping[str, Any]) -> str:
    return f"{float(cfg['primary_sigma']):g}"


def _spell(count: Any) -> str:
    count = int(count)
    return WORDS[count] if 0 <= count < len(WORDS) else str(count)


def _cell(text: Any) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def _count_short(res: Mapping[str, Any] | None) -> str:
    if res is None:
        return "not reported"
    return _count(res.get("k"), int(res["pairs"]))


def _count_text(res: Mapping[str, Any] | None) -> str:
    if res is None:
        return "not reported"
    return f"{_count_short(res)} (95% Wilson {_interval(res.get('wilson_95'))})"


def _missing_text(value: Any) -> str:
    if isinstance(value, str):
        return value or "none"
    if isinstance(value, Mapping):
        return _reasons([value])
    return _reasons(value)


def _int_text(value: Any) -> str:
    return "n/a" if value is None else str(int(value))


def _separation_order(key: Any) -> tuple[int, int, str]:
    text = str(key)
    if text.isdigit():
        return (0, int(text), "")
    if text == "max":
        return (2, 0, "")
    return (1, 0, text)


def _separation_text(sep: Mapping[str, Any] | None) -> str:
    if not sep:
        return "not reported"
    return "; ".join(f"{key}: {_num(sep[key], '.4f')}" for key in sorted(sep, key=_separation_order))


def _contrast_text(item: Mapping[str, Any] | None) -> str:
    if item is None:
        return "not reported"
    text = (
        f"{_count_short(item)}; tail {_num(item.get('tail'), '.4f')}; "
        f"median diff {_num(item.get('median_difference'), '+.4f')}"
    )
    if item.get("missing"):
        text += f"; missing: {_missing_text(item['missing'])}"
    return _cell(text)


def _radius_at(gains: list[float], radii: list[float], gain: float) -> float | None:
    for g, r in zip(gains, radii):
        if math.isclose(g, gain, abs_tol=1e-12):
            return r
    return None


def _origin_radius(points: list[Mapping[str, Any]]) -> str:
    for p in points:
        if math.isclose(float(p["x"]), 0.0, abs_tol=1e-12):
            return _num(float(p["radius"]), ".4f")
    return "not reported"


def _radius_range(points: list[Mapping[str, Any]]) -> str:
    values = [float(p["radius"]) for p in points]
    if not values:
        return "not reported"
    return f"{_num(min(values), '.4f')} to {_num(max(values), '.4f')}"


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _stability_series(stability: Mapping[str, Any]) -> list[tuple[str, list[Mapping[str, Any]], str]]:
    configured = stability["configured"]
    matched = stability["matched"]
    return [
        (f"baseline (g = {float(configured['baseline']['gain']):g})", configured["baseline"]["fixed_points"], COLOURS["baseline"]),
        (f"candidate (g = {float(configured['candidate']['gain']):g})", configured["candidate"]["fixed_points"], COLOURS["candidate"]),
        ("ablated (b = 0)", configured["ablated"]["fixed_points"], COLOURS["ablated"]),
        ("matched linear", [{"x": 0.0, "radius": matched["radius"], "eigenvalues": matched["eigenvalues"]}], COLOURS["linear"]),
    ]


def _plot_stability(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: Any) -> Any:
    stability = summary["stability"]
    gains = [float(g) for g in stability["gains"]]
    radii = [float(r) for r in stability["radii"]]
    boundary = float(stability["boundary"]["gain"])
    series = _stability_series(stability)

    fig = _new_figure(15, 5.6)
    ax_gain, ax_x, ax_eig = fig.subplots(1, 3)

    ax_gain.plot(gains, radii, marker="o", color=COLOURS["candidate"], label="origin radius")
    ax_gain.axhline(1.0, ls="--", lw=1, color="0.4", label="unit circle")
    ax_gain.axvline(boundary, ls=":", lw=1.4, color=COLOURS["iaaft"], label="boundary g*")
    ax_gain.set_xlabel("gain g (b and alpha fixed)")
    ax_gain.set_ylabel("spectral radius at origin")
    ax_gain.set_title("Origin radius by gain", fontsize=10)
    ax_gain.legend(fontsize=8)

    theta = np.linspace(0.0, 2.0 * np.pi, 400)
    ax_eig.plot(np.cos(theta), np.sin(theta), color="0.6", lw=1)
    all_values: list[complex] = []
    for label, pts, colour in series:
        pts = sorted(pts, key=lambda p: float(p["x"]))
        ax_x.plot(
            [float(p["x"]) for p in pts],
            [float(p["radius"]) for p in pts],
            marker=".",
            lw=1,
            color=colour,
            label=label,
        )
        values = [complex(float(re), float(im)) for p in pts for re, im in p["eigenvalues"]]
        all_values.extend(values)
        ax_eig.scatter(
            [v.real for v in values],
            [v.imag for v in values],
            s=14,
            color=colour,
            alpha=0.8,
            label=label,
        )
    ax_x.axhline(1.0, ls="--", lw=1, color="0.4")
    ax_x.set_xlabel("x (state where the Jacobian is evaluated)")
    ax_x.set_ylabel("spectral radius")
    ax_x.set_title("Radius by evaluation point", fontsize=10)
    ax_x.legend(fontsize=7)

    limit = max([1.1] + [1.05 * abs(v) for v in all_values])
    ax_eig.set_xlim(-limit, limit)
    ax_eig.set_ylim(-limit, limit)
    ax_eig.set_aspect("equal", adjustable="box")
    ax_eig.set_xlabel("real part")
    ax_eig.set_ylabel("imaginary part")
    ax_eig.set_title("Eigenvalues against the unit circle", fontsize=10)
    ax_eig.legend(fontsize=7, loc="upper left")

    fig.suptitle(
        "Stability: linear Jacobian at e = 0 and matched resonator",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_trajectories(cfg: Mapping[str, Any], nominal: Mapping[str, Any], zero: Mapping[str, Any], logo: Any) -> Any:
    burn, samples = int(cfg["burn"]), int(cfg["samples"])
    zb, bl = int(cfg["zero_burn"]), int(cfg["zero_block"])
    shown = min(samples, 192)
    arrivals = np.arange(1, shown + 1)
    forced = slice(burn + 1, burn + shown + 1)
    steps = np.arange(1, zb + 2 * bl + 1)

    fig = _new_figure(12, 14)
    axes = fig.subplots(4, 2)
    for member in range(2):
        col = axes[:, member]
        cand = nominal["candidate_x"][0, member, forced]
        col[0].plot(arrivals, cand, lw=0.9, color=COLOURS["candidate"], label=_label("candidate", cfg))
        col[0].plot(
            arrivals,
            nominal["baseline_x"][0, member, forced],
            lw=0.8,
            color=COLOURS["baseline"],
            label=_label("baseline", cfg),
        )
        col[0].plot(
            arrivals,
            nominal["linear_x"][0, member, forced],
            lw=0.8,
            ls="--",
            color=COLOURS["linear"],
            label=_label("linear", cfg),
        )
        col[0].plot(
            arrivals,
            nominal["ablated_x"][0, member, forced],
            lw=0.8,
            ls=":",
            color=COLOURS["ablated"],
            label=_label("ablated", cfg),
        )
        col[0].legend(fontsize=7, loc="upper right")

        col[1].plot(arrivals, cand, lw=0.9, color=COLOURS["candidate"], label=_label("candidate", cfg))
        col[1].plot(
            arrivals,
            nominal["iaaft_x"][0, member, :shown],
            lw=0.8,
            color=COLOURS["iaaft"],
            label=_label("iaaft", cfg),
        )
        col[1].legend(fontsize=7, loc="upper right")

        col[2].plot(
            arrivals,
            nominal["candidate_h"][0, member, forced],
            lw=0.9,
            color=COLOURS["candidate"],
            label="candidate memory h",
        )
        col[2].legend(fontsize=7, loc="upper right")

        zero_candidate = zero["candidate_x"][0, member, 1:]
        zero_linear = zero["linear_x"][0, member, 1:]
        col[3].axvspan(0.5, zb + 0.5, color=BURN_COLOUR, alpha=0.5, label="burn-in (not analysed)")
        col[3].axvspan(zb + 0.5, zb + bl + 0.5, color=BLOCK_COLOURS[0], label="block 1")
        col[3].axvspan(zb + bl + 0.5, zb + 2 * bl + 0.5, color=BLOCK_COLOURS[1], label="block 2")
        col[3].plot(steps, zero_candidate, lw=0.9, color=COLOURS["candidate"], label="candidate x")
        col[3].plot(steps, zero_linear, lw=0.8, ls="--", color=COLOURS["linear"], label="linear x")
        col[3].set_xlim(0.5, zb + 2 * bl + 0.5)
        col[3].legend(fontsize=6, loc="upper right")

        col[0].set_title(f"member {member}", fontsize=10)
        col[3].set_xlabel("step (zero drive)")
        col[2].set_xlabel("arriving step after burn-in")
        col[1].set_xlabel("arriving step after burn-in")
        col[0].set_xlabel("arriving step after burn-in")

    axes[0, 0].set_ylabel("x: candidate and controls")
    axes[1, 0].set_ylabel("x: candidate and IAAFT")
    axes[2, 0].set_ylabel("h: candidate memory")
    axes[3, 0].set_ylabel("x: zero drive")
    fig.suptitle(
        f"Pair 0, both members. Forced arrivals {burn + 1} to {burn + shown} (excerpt).\n"
        f"Zero drive: burn-in {zb}, blocks of {bl}.",
        x=0.02,
        ha="left",
        y=0.975,
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    _stamp_logo(fig, logo)
    return fig


def _retained_pair(nominal: Mapping[str, Any], name: str, burn: int, retained: int) -> tuple[np.ndarray, np.ndarray]:
    if name == "iaaft":
        block = nominal["iaaft_x"][0, :, :retained]
    else:
        block = nominal[f"{name}_x"][0, :, burn + 1 : burn + 1 + retained]
    return np.asarray(block[0], dtype=float), np.asarray(block[1], dtype=float)


def _draw_match(ax: Any, xa: np.ndarray, xb: np.ndarray, sustained: np.ndarray, exact: np.ndarray, length: int) -> None:
    ax.set_title("Raw x: first nonidentical candidate window", fontsize=10)
    match = first_nonidentical_match(sustained, exact)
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
        return
    i, j = match
    offsets = np.arange(length)
    ax.plot(offsets, xa[i : i + length], marker="o", label=f"member 0, start {i}")
    ax.plot(offsets, xb[j : j + length], marker="s", label=f"member 1, start {j}")
    ax.set_xticks(offsets)
    ax.set_xlabel("offset within window")
    ax.set_ylabel("raw x")
    ax.legend(fontsize=8)


def _plot_recurrence(cfg: Mapping[str, Any], nominal: Mapping[str, Any], logo: Any) -> Any:
    burn = int(cfg["burn"])
    length = int(cfg["recurrence_length"])
    epsilon = float(cfg["recurrence_epsilon"])
    retained = int(cfg["recurrence_samples"])
    windows = retained - length + 1

    fig = _new_figure(15, 9.5)
    axes = fig.subplots(2, 3).ravel()
    candidate_pair: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None
    candidate_reason = ""

    for ax, name in zip(axes[:5], ORDER):
        xa, xb = _retained_pair(nominal, name, burn, retained)
        result = recurrence(xa, xb, length=length, epsilon=epsilon)
        label = _label(name, cfg)
        if result.valid:
            close, sustained, exact = recurrence_matrices(xa, xb, length=length, epsilon=epsilon)
            codes = close.astype(np.int8) + sustained.astype(np.int8) + exact.astype(np.int8)
            ax.imshow(
                codes,
                cmap=CODE_CMAP,
                vmin=-0.5,
                vmax=3.5,
                interpolation="nearest",
                extent=(-0.5, windows - 0.5, windows - 0.5, -0.5),
            )
            ax.set_title(f"{label}\nD = {result.D}, K = {result.K}, S = {result.S:.3f}", fontsize=9)
            if name == "candidate":
                candidate_pair = (xa, xb, sustained, exact)
        else:
            ax.set_facecolor("0.88")
            ax.set_title(f"{label}\ninvalid", fontsize=9)
            ax.text(
                0.5,
                0.5,
                "invalid\n" + "\n".join(_wrap(str(result.reason), 28)),
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=9,
            )
            if name == "candidate":
                candidate_reason = str(result.reason)
        ax.set_xlim(-0.5, windows - 0.5)
        ax.set_ylim(windows - 0.5, -0.5)
        ticks = np.unique([0, (windows - 1) // 2, windows - 1])
        ax.set_xticks(ticks)
        ax.set_yticks(ticks)
        ax.set_xlabel("start in member 1")
        ax.set_ylabel("start in member 0")

    match_ax = axes[5]
    if candidate_pair is None:
        match_ax.set_title("Raw x: candidate match", fontsize=10)
        match_ax.set_xticks([])
        match_ax.set_yticks([])
        match_ax.text(
            0.5,
            0.5,
            f"candidate analysis invalid:\n{candidate_reason}",
            ha="center",
            va="center",
            transform=match_ax.transAxes,
            fontsize=9,
        )
    else:
        xa, xb, sustained, exact = candidate_pair
        _draw_match(match_ax, xa, xb, sustained, exact, length)

    fig.suptitle(
        f"Pair 0 recurrence, first {retained} retained samples (length {length}, epsilon {epsilon:g})",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=11,
    )
    fig.text(.02, .015, "White: not close. Pale grey: close at start only. "
             "Blue: sustained. Dark blue: sustained and raw-exact.", fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, .91))
    _stamp_logo(fig, logo)
    return fig


# ---------------------------------------------------------------------------
# Report sections
# ---------------------------------------------------------------------------


def _headline(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> list[str]:
    kind = DECISION_KIND[summary["decision"]]
    reasons = summary["reasons"]
    reason_lines = "\n".join(f"- {_describe(r)}" for r in reasons) if reasons else "- none"
    return [
        f"**Joint decision: {kind}.** {DECISION_TEXT[kind]}",
        f"**Recommendation.** {RECOMMENDATION[kind]}",
        (
            f"**Statuses.** Noise calibration: {summary['calibration']['status']}. "
            f"Forced confirmation (joint gate, sigma = {_primary_sigma(cfg)}): {summary['forced']['status']}. "
            f"Unforced repeatability: {summary['unforced']['status']}."
        ),
        "**Reasons recorded by the runner:**\n" + reason_lines,
    ]


def _noise_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    calibration: dict[float, list[Mapping[str, Any]]] = {}
    for entry in summary["calibration"]["cells"]:
        calibration.setdefault(float(entry["sigma"]), []).append(entry)
    threshold = float(cfg["iaaft_max_error"])
    rows = []
    for cell in summary["forced"]["cells"]:
        sigma = float(cell["sigma"])
        cal_entries = calibration.get(sigma, [])
        cal = "; ".join(
            f"strength {float(e['strength']):g}: {_count_short(e['positive'])} positive, "
            f"{_count_short(e['false_positives'])} false positive"
            for e in cal_entries
        ) or "not reported"
        contrasts = cell.get("contrasts", {})
        comparator_cells = [_contrast_text(contrasts.get(name)) for name in COMPARATORS]
        iaaft = cell["iaaft"]
        rows.append(
            [
                f"{sigma:g}",
                "confirmation (joint gate)" if _primary(cfg, sigma) else "descriptive",
                cell["status"],
                cal,
                *comparator_cells,
                f"{_num(iaaft.get('maximum'), '.4f')}; {_int_text(iaaft.get('above'))} above {threshold:g}",
            ]
        )
    headers = ["Noise sigma", "Role", "Status", "Calibration", "Linear", "Ablated", "Baseline", "IAAFT", "IAAFT max error"]
    return _table(headers, rows)


def _run_section(cfg: Mapping[str, Any]) -> list[str]:
    return [
        (
            f"**Run.** {int(cfg['pairs'])} pairs of two independent members. Candidate g = "
            f"{float(cfg['candidate_g']):g}, original gain g = {float(cfg['baseline_g']):g}, "
            f"b = {float(cfg['b']):g}, alpha = {float(cfg['alpha']):g}. Seed {int(cfg['seed'])}. "
            f"Each forced noise cell: burn-in {int(cfg['burn'])}, then {int(cfg['samples'])} arriving values. "
            f"Unforced: zero drive, burn-in {int(cfg['zero_burn'])}, then two blocks of "
            f"{int(cfg['zero_block'])} arrivals."
        ),
        "**Archived artifacts.**\n" + "\n".join(f"- [{name}]({name}): {desc}" for name, desc in ARTIFACTS),
        f"**Replay.** `{REPLAY}`, into a new, empty output directory. A populated run directory is never overwritten.",
    ]


def _regime_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> list[str]:
    candidate = summary["unforced"]["conditions"].get("candidate")
    unforced_line = (
        f"Unforced: the candidate meets the sustained-oscillation rule in {_count_text(candidate)} pairs."
        if candidate is not None
        else "Unforced: candidate result not reported."
    )
    return [
        "## Regime distinction",
        REGIME,
        unforced_line,
        f"Forced: {summary['forced']['status']} at sigma = {_primary_sigma(cfg)}.",
    ]


def _stability_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> list[str]:
    stability = summary["stability"]
    resonator = summary["resonator"]
    gains = [float(g) for g in stability["gains"]]
    radii = [float(r) for r in stability["radii"]]
    boundary = stability["boundary"]
    configured = stability["configured"]
    matched = stability["matched"]
    candidate_g = float(cfg["candidate_g"])
    baseline_g = float(cfg["baseline_g"])
    cand_r = _radius_at(gains, radii, candidate_g)
    base_r = _radius_at(gains, radii, baseline_g)
    active = "complex pair" if boundary["active"] == "complex_pair" else "unit real eigenvalue"

    series_rows = []
    for name, label in (("baseline", "Baseline"), ("candidate", "Candidate"), ("ablated", "Feedback ablation (b = 0)")):
        item = configured[name]
        pts = item["fixed_points"]
        series_rows.append(
            [label, f"{float(item['gain']):g}", f"{float(item['b']):g}", len(pts), _origin_radius(pts), _radius_range(pts)]
        )
    series_rows.append(
        ["Matched linear", _num(matched["g"], ".4f"), _num(matched["b"], ".4f"), 1, _num(matched["radius"], ".4f"), _num(matched["radius"], ".4f")]
    )

    return [
        "## Stability and matched resonator",
        (
            f"At e = 0 the origin Jacobian is [[g, -b], [alpha, 1 - alpha]] with b = {float(cfg['b']):g} and "
            f"alpha = {float(cfg['alpha']):g}. The origin is linearly stable below the active boundary, "
            f"g* = {_num(boundary['gain'], '.4f')}, set by the {active}. The complex pair leaves the unit disk at "
            f"g = {_num(boundary['complex_pair_gain'], '.4f')}; a real eigenvalue reaches +1 at "
            f"g = {_num(boundary['unit_real_eigenvalue_gain'], '.4f')}, where nonzero fixed points appear. "
            f"The candidate, g = {candidate_g:g}, has origin radius {_num(cand_r, '.4f')}; the original gain, "
            f"g = {baseline_g:g}, has {_num(base_r, '.4f')}. A radius above one is local growth of small "
            "perturbations. It is not a bifurcation type, an invariant orbit or a chaos test."
        ),
        (
            f"The identity-response control at g = {candidate_g:g} is unstable at the origin and is never scored. "
            "The matched linear resonator keeps the candidate's eigenangle at the origin "
            f"({_num(matched['target_theta'], '.4f')} rad) and the baseline's modulus "
            f"({_num(matched['target_radius'], '.4f')}), with g = {_num(resonator['g'], '.4f')}, "
            f"b = {_num(resonator['b'], '.4f')} and alpha = {float(cfg['alpha']):g}. Its realised origin radius is "
            f"{_num(matched['radius'], '.4f')}. It is a stable, frequency-matched damped reference driven by the "
            "same input channel. It is not an unstable identity control, and it does not match lag, variance or "
            "nonlinear response."
        ),
        "The full gain grid and its spectra are in `summary.json`.",
        (
            "**Configured series at the fixed points.**\n\n"
            + _table(
                ["Series", "Gain", "b", "Fixed points", "Radius at x = 0", "Radius range over fixed points"],
                series_rows,
            )
        ),
        "Figure 1 shows the gain sweep, the fixed-point radii and the eigenvalues.",
    ]


def _calibration_section(cfg: Mapping[str, Any], calibration: Mapping[str, Any]) -> list[str]:
    pairs = int(cfg["pairs"])
    margin = float(cfg["gain_margin"])
    floor = int(cfg["min_successes"])
    cap = int(cfg["max_false_positives"])
    primary_strength = float(cfg["primary_calibration_strength"])
    rows = []
    for entry in calibration["cells"]:
        sigma = float(entry["sigma"])
        strength = float(entry["strength"])
        is_gate = _primary(cfg, sigma) and math.isclose(strength, primary_strength)
        rows.append(
            [
                f"{sigma:g}",
                f"{strength:g}",
                "gate" if is_gate else "descriptive",
                _count_text(entry["positive"]),
                _count_text(entry["false_positives"]),
                _num(entry.get("positive_gain_median"), ".3f"),
                _num(entry.get("negative_gain_median"), ".3f"),
                _num(entry.get("snr_median"), ".3f"),
                _num(entry.get("positive_sd_median"), ".3f"),
            ]
        )
    headers = [
        "Sigma",
        "Strength",
        "Role",
        "Positive pairs",
        "False positives",
        "Positive gain median",
        "Negative gain median",
        "SNR median",
        "Positive SD median",
    ]
    return [
        "## Noise calibration",
        f"**Status: {calibration['status']}.**",
        (
            f"Calibration instruments: positive members follow a known nonlinear conditional mean with additive "
            f"noise, y[t+1] = a tanh(4(y[t]^2 - 0.25)) + sigma z[t]. Strength {primary_strength:g} gates sigma = "
            f"{_primary_sigma(cfg)}; other strengths are descriptive. The negative control is the stable linear "
            "resonator on the same starts and innovations. These are instruments, not candidate mechanisms."
        ),
        (
            f"Gate, nominal sigma: at least {floor} of {pairs} positive pairs with G_pos above {margin:g} and "
            f"G_pos minus G_lin above {margin:g}, and at most {_spell(cap)} of {pairs} negative pairs with G_lin "
            f"above {margin:g}. Missing or nonfinite data, or an undefined gain, fails the gate. These counts are "
            "floors for detection, not offsets: a negative median below zero is estimation cost from extra "
            "regressors and is not subtracted."
        ),
        _table(headers, rows),
    ]


def _iaaft_text(block: Mapping[str, Any], threshold: float) -> str:
    finite, total = int(block["finite"]), int(block["total"])
    return (
        f"**IAAFT quality.** Relative centred-spectrum error: {finite} finite of {total} surrogates. "
        f"Median {_num(block.get('median'), '.4f')} and maximum {_num(block.get('maximum'), '.4f')} are over the "
        f"{finite} finite errors. Above {threshold:g}: {_int_text(block.get('above'))}. "
        f"Missing: {_missing_text(block.get('missing'))}."
    )


def _iaaft_details(sigma: float, block: Mapping[str, Any]) -> str:
    errors = sorted(block.get("errors") or [], key=lambda e: (int(e["pair"]), int(e["member"])))
    rows = [
        [
            int(e["pair"]),
            int(e["member"]),
            _num(e.get("error"), ".4f"),
            _int_text(e.get("iterations")),
            e.get("reason") or "none",
        ]
        for e in errors
    ]
    return "\n".join(
        [
            f"<details><summary>IAAFT errors at sigma = {sigma:g} ({len(rows)} surrogates)</summary>",
            "",
            _table(["Pair", "Member", "Relative error", "Iterations", "Reason"], rows),
            "",
            "</details>",
        ]
    )


def _forced_cell(cfg: Mapping[str, Any], cell: Mapping[str, Any]) -> list[str]:
    sigma = float(cell["sigma"])
    role = (" (nominal confirmation)" if _primary(cfg, sigma) else " (descriptive)") + f", status {cell['status']}"
    metric_rows = []
    for name in _ordered(cell["metrics"]):
        m = cell["metrics"][name]
        metric_rows.append(
            [
                _label(name, cfg),
                _num(m.get("S"), ".3f"),
                _num(m.get("gain"), ".3f"),
                _num(m.get("lag1"), ".3f"),
                _num(m.get("peak"), ".3f"),
                _num(m.get("sd"), ".3f"),
            ]
        )
    contrast_rows = []
    for name in _ordered(cell["contrasts"]):
        item = cell["contrasts"][name]
        contrast_rows.append(
            [
                _label(name, cfg),
                _count_text(item),
                _num(item.get("tail"), ".4f"),
                _num(item.get("median_difference"), "+.4f"),
                _missing_text(item.get("missing")),
            ]
        )
    threshold = float(cfg["iaaft_max_error"])
    return [
        f"### Noise sigma = {sigma:g}{role}",
        "**Medians across pairs.**\n\n"
        + _table(["Series", "S", "Gain G", "Lag-1 ACF", "Peak ACF", "x SD"], metric_rows),
        "**Paired contrasts (full model minus comparator).**\n\n"
        + _table(
            ["Comparator", "Pairs succeeding", "One-sided tail", "Median difference", "Missing"],
            contrast_rows,
        ),
        _iaaft_text(cell["iaaft"], threshold),
        _iaaft_details(sigma, cell["iaaft"]),
        (
            f"**Perturbation separation** (x0 changed by {float(cfg['perturbation']):.0e}, same h0 and drive): "
            f"{_separation_text(cell.get('separation'))}."
        ),
    ]


def _forced_section(cfg: Mapping[str, Any], forced: Mapping[str, Any]) -> list[str]:
    margin = float(cfg["gain_margin"])
    threshold = float(cfg["iaaft_max_error"])
    lines = [
        "## Forced confirmation",
        (
            f"**Status: {forced['status']}.** The joint gate applies at sigma = {_primary_sigma(cfg)} only. "
            "Other noise levels are descriptive: their results are reported and their quality failures are "
            "flagged, but they do not substitute for the nominal result."
        ),
        (
            f"Each comparator is tested pairwise. A success needs G_full above {margin:g} and G_full minus "
            f"G_control above {margin:g}, strictly. Each contrast is judged by the exact one-sided binomial tail "
            "at probability one half, which must be at or below the test level for all four comparators at "
            f"nominal sigma. Any IAAFT error missing, nonfinite or above {threshold:g} among the nominal "
            "surrogates invalidates the joint test. Surrogate errors are approximate spectrum matches and do not "
            "establish a general linear null."
        ),
    ]
    for cell in forced["cells"]:
        lines += _forced_cell(cfg, cell)
    return lines


def _unforced_section(cfg: Mapping[str, Any], unforced: Mapping[str, Any]) -> list[str]:
    pairs = int(cfg["pairs"])
    rows = []
    for name in _ordered(unforced["conditions"]):
        item = unforced["conditions"][name]
        rows.append(
            [
                _label(name, cfg),
                _count_text(item),
                _num(item.get("late_rms_median"), ".3f"),
                _num(item.get("peak_median"), ".3f"),
                _num(item.get("lag_median"), ".1f"),
                _num(item.get("return_residual_median"), ".4f"),
                _missing_text(item.get("missing")),
                _separation_text(item.get("separation")),
            ]
        )
    headers = [
        "Condition",
        "Pairs passing (95% Wilson)",
        "Late RMS median",
        "Peak ACF median",
        "First-best lag median",
        "Return residual median",
        "Missing",
        "Separation (as reported)",
    ]
    return [
        "## Unforced repeatability",
        (
            f"**Status: {unforced['status']}.** Zero drive from random starts. Burn-in "
            f"{int(cfg['zero_burn'])} transitions, then two consecutive {int(cfg['zero_block'])}-arrival blocks. "
            "A member passes only if both blocks have centred RMS above "
            f"{float(cfg['oscillation_rms_min']):g}, at least {int(cfg['oscillation_crossings_min'])} mean "
            f"crossings, and a peak ACF above {float(cfg['oscillation_peak_min']):g} at lags "
            f"{int(cfg['peak_lag_min'])} to {int(cfg['peak_lag_max'])}; late/early RMS must lie within the "
            "configured ratio band. A pair passes only if both members pass. The candidate needs at least "
            f"{int(cfg['min_successes'])} of {pairs} pairs; each control needs at most "
            f"{_spell(cfg['max_false_positives'])} of {pairs}."
        ),
        _table(headers, rows),
    ]


def _limits_section() -> list[str]:
    return ["## Limits and interpretation", "\n".join(f"- {line}" for line in LIMITS)]


def _context_section() -> list[str]:
    links = (*CONTEXT, CONCEPTUAL_MILESTONE)
    return ["## Context and links", "\n".join(f"- {line}" for line in links)]


def _figures_section() -> list[str]:
    return [
        "## Figures",
        f"![Stability]({FIGURES['stability']})",
        (
            "Figure 1. Origin spectral radius by gain with the boundary and unit circle; fixed-point radius by state x; "
            "and eigenvalues against the unit circle for the baseline, candidate, ablated model and matched resonator."
        ),
        f"![Trajectories]({FIGURES['trajectories']})",
        (
            "Figure 2. Pair 0, both members. An excerpt of forced arriving x for candidate and controls; forced x against the "
            "IAAFT surrogate of the candidate; candidate memory h; zero-drive x with burn-in (grey) and the two "
            "arrival blocks (pale blue, then pale orange)."
        ),
        f"![Recurrence]({FIGURES['recurrence']})",
        (
            "Figure 3. Pair 0 start-pair recurrence over the first retained samples, with shared axes and "
            "thresholds. Codes: white not close; pale grey close at start only; mid blue sustained; dark blue "
            "sustained and raw-exact. The last panel shows the first sustained window that differs in raw x, or "
            "a no-match label."
        ),
    ]


def build_report(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    blocks: list[str] = [
        f"![J4RVIS logo]({LOGO_SVG})",
        "# Milestone 1C: independent mechanism confirmation",
        *_headline(cfg, summary),
        "## Results by noise level",
        _noise_table(cfg, summary),
        *_run_section(cfg),
        *_regime_section(cfg, summary),
        *_stability_section(cfg, summary),
        *_calibration_section(cfg, summary["calibration"]),
        *_forced_section(cfg, summary["forced"]),
        *_unforced_section(cfg, summary["unforced"]),
        *_limits_section(),
        *_context_section(),
        *_figures_section(),
    ]
    return "\n\n".join(blocks) + "\n"


def publish(
    out: str | Path,
    cfg: Mapping[str, Any],
    summary: Mapping[str, Any],
    nominal: Mapping[str, Any],
    zero: Mapping[str, Any],
) -> None:
    """Write the 1C report, its three labelled figures and the logo copy into ``out``."""
    _validate(cfg, summary, nominal, zero)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    logo = _logo_pixels()
    _copy_logo_svg(out_dir)
    (out_dir / REPORT).write_text(build_report(cfg, summary), encoding="utf-8")
    _write_figure(_plot_stability(cfg, summary, logo), out_dir / FIGURES["stability"])
    _write_figure(_plot_trajectories(cfg, nominal, zero, logo), out_dir / FIGURES["trajectories"])
    _write_figure(_plot_recurrence(cfg, nominal, logo), out_dir / FIGURES["recurrence"])
