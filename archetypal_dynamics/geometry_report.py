"""Milestone 1D geometry report: candidate, perturbation, rotation, local, eigenvalue and theory sections.

``publish`` writes ``report.md``, six labelled figures and the logo copy into one output directory.
Statuses, counts, reasons, perturbation records, return distances and local cells arrive in ``summary``
and ``arrays`` from the runner and are rendered, not recomputed. The eigenvalue figure evaluates
``eigenvalues`` from ``geometry_math`` on the configured local grid; no other mathematics happens here.

Array contract (zero-based; the time axis includes the initial state at index 0):
    candidate: (start, 1 + candidate_burn + 2 * candidate_block, 2), raw (x, h) coordinates.
        Block 1 is arrivals candidate_burn + 1 to candidate_burn + candidate_block; block 2 follows.
    local: list over local_deltas of (start, 1 + burn + 2 * local_block, 2), raw (x, h).
    local_burns: list over local_deltas of the burn-in length used for each offset.
    perturb_error, perturb_phase: (trial, 1 + recovery_steps). Error is the radial error from the reference
        (reference-set error for a periodic point set); phase is the time-matched difference against the
        unperturbed orbit. Trial order matches summary candidate perturbations.
    returns: (return_horizon,) worst full-state return distance for lag q = 1 to return_horizon.

Summary reference_kind is 'radial graph', 'periodic point set' or null. Radial errors are labelled as
reference-set errors when the reference is a periodic point set.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np

from .geometry_math import eigenvalues, modal_basis, to_modal
from .presentation import (
    LOGO_SVG,
    _copy_logo_svg,
    _describe,
    _interval,
    _logo_pixels,
    _new_figure,
    _num,
    _stamp_logo,
    _wrap,
    _write_figure,
)

REPORT = "report.md"
FIGURES = {
    "candidate_phase": "candidate_phase.png",
    "local_trajectories": "local_trajectories.png",
    "perturbations": "perturbations.png",
    "rotation_returns": "rotation_returns.png",
    "eigenvalues": "eigenvalues.png",
    "amplitude_scaling": "amplitude_scaling.png",
}
RADIAL = "radial graph"
PERIODIC = "periodic point set"
REFERENCE_KINDS = (RADIAL, PERIODIC)
ARTIFACTS = (
    ("summary.json", "frozen summary: theory, candidate, local and precision statuses and numerics"),
    ("config.json", "configuration used for this run"),
    ("protocol.md", "frozen protocol"),
    ("analysis.md", "analytical baseline, written before numerical confirmation"),
    (
        "manifest.json",
        "SHA-256 of config, protocol, analysis and lock; source and dependency versions; RNG addressing; "
        "index of the compressed state arrays",
    ),
    ("starts.csv", "one row per candidate start: block radii, errors, rotations, drift, reason"),
    ("perturbations.csv", "one row per radial or phase perturbation trial"),
    ("returns.csv", "one row per period q: worst full-state return distance"),
    ("local.csv", "one row per signed local offset: burn-in, block radii, ratio, slope contribution"),
)
REPLAY = (
    "uv run --locked python -m archetypal_dynamics.geometry "
    "--config experiments/001d-geometry/config.json --out NEW_DIR"
)
SCOPE = (
    "Autonomous zero forcing only (e = 0). The candidate is one gain, g = 1.2. Nothing here continues the "
    "local grid near g* into that gain.",
    "Candidate statuses are numerical checks on the sampled starts, the reference set and the configured "
    "finite horizons. They are not interval proofs.",
    "The words supported, unsupported and inconclusive carry the frozen meanings from the protocol. "
    "Inconclusive means a required numeric or precision check was invalid. It is not a negative result.",
    "The local analytical conclusion is a local application of the Neimark-Sacker theorem at g*. It is reported "
    "separately from the local numerical agreement. That agreement tests consistency within fixed bands; it does "
    "not prove the theorem or determine its coefficient.",
    "Milestone 1C's forced prediction remains unsupported. This milestone does not change that result.",
)
LIMITS = (
    "Finite horizons and sampled starts only. Block consistency, one-step invariance and recovery are checks on "
    "these samples. They do not prove global attraction or the absence of other sets.",
    "A periodic point set is a finite-sample reference. Its reference-set errors measure consistency with sampled "
    "periodic points. They do not establish an invariant curve.",
    "The attracting-lock screen is numerical evidence for an attracting period-q orbit from sampled starts. Strong "
    "angular coverage with no low-order closure does not demonstrate irrationality. High-order locking, slow "
    "transients and precision effects can remain unresolved.",
    "The local conclusion is local to g*. It does not classify motion on the curve and it is not continuation to "
    "g = 1.2.",
    "Perturbation recovery is a finite test around the reference and the sampled phases. It is not a "
    "synchronisation gate.",
    "Divergence between nearby trajectories is not reported as sensitivity or a Lyapunov estimate. No chaos claim "
    "is made.",
    "A low radius, or an all-origin outcome, does not support oscillatory organisation. Affected starts are "
    "reported, not redrawn.",
    "No inference about archetypes, psychology, narrative, human populations or inheritance is drawn. This run "
    "contains no story and no human data.",
)
CONTEXT = (
    "[Neimark-Sacker bifurcation](http://www.scholarpedia.org/article/Neimark-Sacker_bifurcation): the local theorem "
    "applied at g*. These numerics do not verify the theorem.",
    "[Protocol](protocol.md) and [analytical baseline](analysis.md): frozen before generation; copies are archived "
    "with this run.",
    "Milestone 1C findings (experiments/001c-mechanism/findings.md): zero-drive oscillations at g = 1.2 in 32 of 32 "
    "pairs. Those finite observations did not classify the motion.",
)
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
ILLUSTRATION_STARTS = 4
GRID_POINTS = 201
RESONANCE_ORDERS = (2, 3, 4)
COLOURS = {"candidate": "#083645", "accent": "#5fa5bb", "warn": "#b5523b", "ref": "#b5651d"}
START_COLOURS = ("#083645", "#5fa5bb", "#b5651d", "#2a7f62")
BURN_COLOUR = "0.9"
BLOCK_COLOURS = ("#dde7e9", "#f3e3d3")
LINE_STYLES = ("-", "--", ":")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _check_shape(label: str, array: np.ndarray, expected: tuple[int, ...]) -> None:
    if array.shape != expected:
        raise ValueError(f"{label} has shape {array.shape}, expected {expected}")


def _reference_kind(candidate: Mapping[str, Any]) -> str | None:
    kind = candidate.get("reference_kind")
    if kind is not None and kind not in REFERENCE_KINDS:
        raise ValueError(f"reference_kind {kind!r} is not one of {REFERENCE_KINDS} or null")
    return kind


def _validate(cfg: Mapping[str, Any], summary: Mapping[str, Any], arrays: Mapping[str, Any]) -> None:
    candidate = summary["candidate"]
    _reference_kind(candidate)
    burn, block = int(cfg["candidate_burn"]), int(cfg["candidate_block"])
    _check_shape(
        "candidate",
        np.asarray(arrays["candidate"], dtype=float),
        (int(cfg["starts"]), 1 + burn + 2 * block, 2),
    )
    if len(candidate["starts"]) != int(cfg["starts"]):
        raise ValueError(f"summary lists {len(candidate['starts'])} starts, config has {cfg['starts']}")

    deltas = cfg["local_deltas"]
    local = arrays["local"]
    local_burns = arrays["local_burns"]
    if len(local) != len(deltas) or len(local_burns) != len(deltas):
        raise ValueError("local arrays and local_burns must have one entry per local_deltas value")
    for index, (path, burn_i) in enumerate(zip(local, local_burns)):
        _check_shape(
            f"local[{index}]",
            np.asarray(path, dtype=float),
            (int(cfg["local_starts"]), 1 + int(burn_i) + 2 * int(cfg["local_block"]), 2),
        )
    if len(summary["local"]["cells"]) != len(deltas):
        raise ValueError("summary local cells must have one entry per local_deltas value")

    trials = candidate["perturbations"]
    for name in ("perturb_error", "perturb_phase"):
        _check_shape(name, np.asarray(arrays[name], dtype=float), (len(trials), int(cfg["recovery_steps"]) + 1))
    _check_shape("returns", np.asarray(arrays["returns"], dtype=float), (int(cfg["return_horizon"]),))

    critical = summary["theory"].get("critical_gain")
    if critical is None or not math.isfinite(float(critical)):
        raise ValueError("theory critical_gain must be finite to draw the local and eigenvalue figures")


# ---------------------------------------------------------------------------
# Small rendering helpers
# ---------------------------------------------------------------------------


def _spell(count: Any) -> str:
    count = int(count)
    return WORDS[count] if 0 <= count < len(WORDS) else str(count)


def _show(value: Any, spec: str = ".4g") -> str:
    """Render any summary value: floats by spec, nulls as n/a, lists and mappings recursively."""
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return _num(value, spec)
    if isinstance(value, complex):
        sign = "+" if value.imag >= 0 else "-"
        return f"{_num(value.real, spec)} {sign} {_num(abs(value.imag), spec)} i"
    if isinstance(value, Mapping):
        return ", ".join(f"{key}={_show(item, spec)}" for key, item in value.items())
    if isinstance(value, (list, tuple, np.ndarray)):
        return "[" + ", ".join(_show(item, spec) for item in value) + "]"
    return str(value)


def _cell(text: Any) -> str:
    return str(text).replace("|", "/").replace("\n", " ")


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def _bullets(items: Sequence[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- none"


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, np.ndarray)):
        return list(value)
    return [value]


def _floats(values: Sequence[Any]) -> list[float]:
    return [math.nan if v is None else float(v) for v in values]


def _pair_entry(pair: Any, index: int) -> float:
    items = _as_list(pair)
    if index >= len(items) or items[index] is None:
        return math.nan
    return float(items[index])


def _per_start(radii: Any) -> str:
    entries = _as_list(radii)
    if not entries:
        return "n/a"
    return "; ".join(f"{index}: {_show(pair, '.3e')}" for index, pair in enumerate(entries))


def _positive(values: Any) -> np.ndarray:
    """Values for log axes: nonpositive and nonfinite entries are masked."""
    values = np.asarray(values, dtype=float)
    return np.where(np.isfinite(values) & (values > 0), values, np.nan)


def _radius(points: np.ndarray) -> np.ndarray:
    return np.hypot(points[..., 0], points[..., 1])


def _block_edges(burn: int, block: int) -> tuple[int, int, int]:
    """First arrival, first arrival of block 2 and one past the last arrival."""
    return burn + 1, burn + block + 1, burn + 2 * block + 1


def _error_name(kind: str | None) -> str:
    return "reference-set error" if kind == PERIODIC else "radial error"


def _reference_label(kind: str | None) -> str:
    return kind or "none recorded"


def _reference_text(kind: str | None) -> str:
    if kind == RADIAL:
        return (
            "Reference kind: radial graph. A1 and A2 use radial errors against the fitted radial graph of "
            "reference block 1."
        )
    if kind == PERIODIC:
        return (
            "Reference kind: periodic point set. A1 and A2 use nonnegative reference-set errors: distances from each "
            "sampled modal point to the nearest point of the refined periodic point set found by A3. This is a "
            "finite-sample consistency measure, not a proof of an invariant curve."
        )
    return "Reference kind: none recorded. A1 and A2 carry the runner's statuses without a reference set."


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _plot_candidate_phase(cfg: Mapping[str, Any], arrays: Mapping[str, Any], logo: Any) -> Any:
    burn, block = int(cfg["candidate_burn"]), int(cfg["candidate_block"])
    z = np.asarray(arrays["candidate"], dtype=float)
    first, middle, end = _block_edges(burn, block)
    radii = np.abs(to_modal(z, modal_basis(cfg["candidate_g"], cfg)))
    shown = min(ILLUSTRATION_STARTS, z.shape[0])

    fig = _new_figure(13, 6)
    ax_portrait, ax_radius = fig.subplots(1, 2)
    for i in range(shown):
        colour = START_COLOURS[i % len(START_COLOURS)]
        late = z[i, middle:end]
        ax_portrait.plot(late[:, 0], late[:, 1], lw=0.4, color=colour, label=f"start {i}")
        ax_portrait.plot([late[0, 0]], [late[0, 1]], marker="o", ms=4, color=colour)
        ax_radius.plot(np.arange(z.shape[1]), _positive(radii[i]), lw=0.7, color=colour, label=f"start {i}")
    for edge in (first, middle, end):
        ax_radius.axvline(edge, color="0.6", lw=0.8, ls=":")
    ax_radius.set_yscale("log")

    ax_portrait.set_aspect("equal", adjustable="datalim")
    ax_portrait.set_xlabel("state x")
    ax_portrait.set_ylabel("memory h")
    ax_portrait.set_title(f"Block 2 orbit, starts 0 to {shown - 1}; dot marks the first late point", fontsize=10)
    ax_portrait.legend(fontsize=7)
    ax_radius.set_xlabel("arrival index (0 = initial state)")
    ax_radius.set_ylabel("modal radius |z|")
    ax_radius.set_title("Radius across burn-in and both blocks (dotted: block edges)", fontsize=10)
    ax_radius.legend(fontsize=7)

    fig.suptitle(
        f"Candidate g = {float(cfg['candidate_g']):g}: phase portraits of sampled starts",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_local(cfg: Mapping[str, Any], summary: Mapping[str, Any], arrays: Mapping[str, Any], logo: Any) -> Any:
    deltas = [float(d) for d in cfg["local_deltas"]]
    critical = float(summary["theory"]["critical_gain"])
    block = int(cfg["local_block"])
    cmap = matplotlib.colormaps["viridis"]

    fig = _new_figure(15, 9)
    axes = fig.subplots(math.ceil(len(deltas)/4), 4, squeeze=False).ravel()
    for unused in axes[len(deltas):]:
        unused.set_visible(False)
    for ax, delta, path, burn in zip(axes, deltas, arrays["local"], arrays["local_burns"]):
        z = np.asarray(path, dtype=float)
        radii = np.abs(to_modal(z, modal_basis(critical + delta, cfg)))
        first, middle, end = _block_edges(int(burn), block)
        ax.axvspan(0, first, color=BURN_COLOUR, alpha=0.5, lw=0)
        ax.axvspan(first, middle, color=BLOCK_COLOURS[0], alpha=0.8, lw=0)
        ax.axvspan(middle, end, color=BLOCK_COLOURS[1], alpha=0.8, lw=0)
        starts = z.shape[0]
        for i in range(starts):
            ax.plot(np.arange(z.shape[1]), _positive(radii[i]), lw=0.6, color=cmap(i / max(starts - 1, 1)))
        ax.set_yscale("log")
        ax.set_title(f"offset {delta:+.3g}, g = {critical + delta:.6f}", fontsize=9)
        ax.set_xlabel("arrival index (0 = initial state)", fontsize=8)
        ax.set_ylabel("modal radius |z|", fontsize=8)

    fig.suptitle(
        "Local linear modal radius for each signed offset, all starts. "
        "Burn-in grey; block 1 pale blue; block 2 pale orange.",
        x=0.02,
        ha="left",
        y=0.975,
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    _stamp_logo(fig, logo)
    return fig


def _plot_perturbations(cfg: Mapping[str, Any], summary: Mapping[str, Any], arrays: Mapping[str, Any], logo: Any) -> Any:
    candidate = summary["candidate"]
    trials = candidate["perturbations"]
    error_name = _error_name(_reference_kind(candidate))
    error = np.asarray(arrays["perturb_error"], dtype=float)
    phase = np.asarray(arrays["perturb_phase"], dtype=float)
    steps = np.arange(error.shape[1])
    phases = sorted({float(t["phase"]) for t in trials})
    scales = sorted({float(t["scale"]) for t in trials})
    phase_cmap = matplotlib.colormaps["twilight"]
    limit = float(cfg["recovery_ratio_max"])

    fig = _new_figure(14, 10)
    ax_error, ax_phase, ax_ratio, ax_text = fig.subplots(2, 2).ravel()
    for i, trial in enumerate(trials):
        colour = phase_cmap(phases.index(float(trial["phase"])) / max(len(phases) - 1, 1))
        style = LINE_STYLES[scales.index(float(trial["scale"])) % len(LINE_STYLES)]
        ax_error.plot(steps, _positive(error[i]), color=colour, ls=style, lw=0.8, alpha=0.8)
        ax_phase.plot(steps, phase[i], color=colour, ls=style, lw=0.8, alpha=0.8)
    for index, scale in enumerate(scales):
        ax_error.plot([], [], color="0.3", ls=LINE_STYLES[index % len(LINE_STYLES)], label=f"scale {scale:g}")
    ax_error.set_yscale("log")
    ax_error.set_xlabel("transition")
    ax_error.set_ylabel(error_name.capitalize() + " from reference")
    ax_error.set_title("Recovery of the radial error (colour: target phase; line style: scale)", fontsize=10)
    if scales:
        ax_error.legend(fontsize=8)
    ax_phase.set_xlabel("transition")
    ax_phase.set_ylabel("time-matched phase difference (radians)")
    ax_phase.set_title("Phase difference against the unperturbed orbit", fontsize=10)

    ratios = _floats([t.get("ratio") for t in trials])
    valid = [bool(t.get("valid")) for t in trials]
    passed = [bool(t.get("passed")) for t in trials]
    for i in range(len(trials)):
        if valid[i] and math.isfinite(ratios[i]):
            ax_ratio.bar(i, ratios[i], width=0.8, color=COLOURS["candidate"] if passed[i] else COLOURS["warn"])
        else:
            ax_ratio.plot([i], [0.0], marker="x", color="0.4", ms=5)
    ax_ratio.axhline(limit, ls="--", lw=1, color="0.3", label=f"recovery_ratio_max = {limit:g}")
    ax_ratio.set_xticks(np.arange(len(trials)))
    ax_ratio.set_xticklabels(
        [
            f"{phases.index(float(t['phase']))}/{float(t['scale']):g}/{_show(t.get('direction'))}"
            for t in trials
        ],
        rotation=90,
        fontsize=6,
    )
    ax_ratio.set_xlabel("trial: phase index / scale / direction (grey cross: invalid)")
    ax_ratio.set_ylabel(f"tail / initial {error_name}")
    ax_ratio.set_title("Recovery ratio by trial", fontsize=10)
    ax_ratio.legend(fontsize=8)

    n_valid = sum(valid)
    n_passed = sum(1 for v, p in zip(valid, passed) if v and p)
    invalid = [f"trial {i}: {_show(t.get('reason'))}" for i, t in enumerate(trials) if not valid[i]]
    lines = [
        f"Trials: {len(trials)}. Valid: {n_valid}. Passed among valid: {n_passed}. "
        f"Failed among valid: {n_valid - n_passed}.",
        f"Recovery limit on tail / initial ratio: {limit:g}. Tail limit against the mean reference radius: "
        f"{float(cfg['radial_error_max']):g}.",
        "Invalid trials: " + ("; ".join(invalid) if invalid else "none") + ".",
    ]
    ax_text.axis("off")
    ax_text.text(
        0.0,
        1.0,
        "\n".join(line for text in lines for line in _wrap(text, 90)),
        va="top",
        ha="left",
        fontsize=9,
        transform=ax_text.transAxes,
    )

    fig.suptitle(
        f"Perturbations of the candidate orbit: {error_name} from the reference, time-matched phase, recovery ratio",
        x=0.02,
        ha="left",
        y=0.975,
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    _stamp_logo(fig, logo)
    return fig


def _plot_rotation_returns(cfg: Mapping[str, Any], summary: Mapping[str, Any], arrays: Mapping[str, Any], logo: Any) -> Any:
    candidate = summary["candidate"]
    rotations = [_as_list(s.get("rotations")) for s in candidate["starts"]]
    first = _floats([r[0] if len(r) > 0 else None for r in rotations])
    second = _floats([r[1] if len(r) > 1 else None for r in rotations])
    index = np.arange(len(rotations))
    returns = np.asarray(arrays["returns"], dtype=float)
    lags = np.arange(1, returns.size + 1)

    fig = _new_figure(13, 5.8)
    ax_rot, ax_ret = fig.subplots(1, 2)
    rotation_range = candidate.get("rotation_range")
    if rotation_range:
        ax_rot.axhspan(float(rotation_range[0]), float(rotation_range[1]), color="0.9", label="observed range")
    ax_rot.scatter(index, first, marker="o", color=COLOURS["candidate"], label="block 1")
    ax_rot.scatter(index, second, marker="s", color=COLOURS["accent"], label="block 2")
    ax_rot.set_xlabel("start index")
    ax_rot.set_ylabel("rotation number (turns per transition)")
    ax_rot.set_title("Rotation estimate per start and block", fontsize=10)
    ax_rot.legend(fontsize=8)

    ax_ret.plot(lags, _positive(returns), color=COLOURS["candidate"], lw=1)
    ax_ret.axhline(float(cfg["return_error_max"]), ls="--", lw=1, color="0.3", label="return_error_max")
    best = candidate.get("best_return")
    if best and best.get("lag") is not None and best.get("error") is not None:
        ax_ret.scatter([int(best["lag"])], [float(best["error"])], marker="*", s=120, color=COLOURS["warn"], label="best lag")
    ax_ret.set_yscale("log")
    ax_ret.set_xlabel("period q (lag)")
    ax_ret.set_ylabel("worst full-state return distance")
    ax_ret.set_title("Return distance by period q", fontsize=10)
    ax_ret.legend(fontsize=8)

    fig.suptitle("Rotation estimates and bounded returns for the candidate", x=0.02, ha="left", y=0.97, fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_eigenvalues(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: Any) -> Any:
    critical = float(summary["theory"]["critical_gain"])
    deltas = [float(d) for d in cfg["local_deltas"]]
    gains = critical + np.linspace(min(deltas), max(deltas), GRID_POINTS)
    spectra = np.array(
        [np.asarray(eigenvalues(float(g), cfg), dtype=complex).reshape(-1) for g in gains],
        dtype=complex,
    )
    principal = spectra[np.arange(gains.size), np.argmax(spectra.imag, axis=1)]
    theta = np.where(principal.imag > 0, np.angle(principal), math.nan)
    circle = np.linspace(0.0, 2.0 * math.pi, 400)

    fig = _new_figure(15, 5.6)
    ax_mod, ax_plane, ax_angle = fig.subplots(1, 3)
    ax_mod.plot(gains, np.abs(spectra[:, 0]), color=COLOURS["candidate"], lw=1, label="eigenvalue 1")
    ax_mod.plot(gains, np.abs(spectra[:, 1]), color=COLOURS["accent"], lw=1, ls="--", label="eigenvalue 2")
    ax_mod.axhline(1.0, ls="--", lw=1, color="0.4", label="unit circle")
    ax_mod.axvline(critical, ls=":", lw=1.4, color=COLOURS["warn"], label="g*")
    ax_mod.set_xlabel("gain g (b and alpha fixed)")
    ax_mod.set_ylabel("eigenvalue modulus")
    ax_mod.set_title("Moduli across the crossing", fontsize=10)
    ax_mod.legend(fontsize=8)

    ax_plane.plot(np.cos(circle), np.sin(circle), color="0.6", lw=1)
    scatter = ax_plane.scatter(principal.real, principal.imag, c=gains, s=6, cmap="viridis")
    fig.colorbar(scatter, ax=ax_plane, label="gain g")
    ax_plane.set_aspect("equal", adjustable="box")
    ax_plane.set_xlabel("real part")
    ax_plane.set_ylabel("imaginary part")
    ax_plane.set_title("Positive-imaginary eigenvalue on the complex plane", fontsize=10)

    ax_angle.plot(gains, theta, color=COLOURS["candidate"], lw=1, label="argument of that eigenvalue")
    for order in RESONANCE_ORDERS:
        angle = 2.0 * math.pi / order
        ax_angle.axhline(angle, ls=":", lw=1, color="0.5")
        ax_angle.text(gains[-1], angle, f" k = {order}", fontsize=7, va="bottom", ha="right")
    ax_angle.axvline(critical, ls=":", lw=1.4, color=COLOURS["warn"])
    ax_angle.set_ylim(0.0, math.pi)
    ax_angle.set_xlabel("gain g")
    ax_angle.set_ylabel("theta (radians)")
    ax_angle.set_title("Argument against resonance angles 2 pi / k", fontsize=10)
    ax_angle.legend(fontsize=8, loc="upper left")

    fig.suptitle(
        "Eigenvalue crossing at g*: origin Jacobian over the configured local grid",
        x=0.02,
        ha="left",
        y=0.97,
        fontsize=13,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


def _plot_amplitude(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: Any) -> Any:
    alpha = float(cfg["alpha"])
    band = [float(v) for v in cfg["local_scaling_band"]]
    origin_max = float(cfg["local_origin_max"])
    cells = summary["local"]["cells"]
    positive = sorted((c for c in cells if float(c["delta"]) > 0), key=lambda c: float(c["delta"]))
    negative = sorted((c for c in cells if float(c["delta"]) < 0), key=lambda c: float(c["delta"]))
    slope = summary["local"].get("slope")

    fig = _new_figure(15, 5.6)
    ax_scale, ax_ratio, ax_origin = fig.subplots(1, 3)
    positive_offsets = [float(c["delta"]) for c in positive]
    xs = np.geomspace(min(positive_offsets), max(positive_offsets), 100)
    ax_scale.plot(xs, np.sqrt((1.0 - alpha) * xs), ls="--", color="0.3", lw=1, label="sqrt((1 - alpha) * offset)")
    for cell in positive:
        delta = float(cell["delta"])
        late = [_pair_entry(pair, 1) for pair in _as_list(cell.get("radii"))]
        ax_scale.scatter(np.full(len(late), delta), _positive(late), s=12, color=COLOURS["accent"])
        mean = cell.get("mean_radius")
        if mean is not None and math.isfinite(float(mean)):
            ax_scale.scatter([delta], [float(mean)], marker="D", s=30, color=COLOURS["candidate"])
    ax_scale.set_xscale("log")
    ax_scale.set_yscale("log")
    ax_scale.set_xlabel("offset g - g*")
    ax_scale.set_ylabel("final-block modal radius")
    ax_scale.set_title(f"Log-log scaling; OLS slope {_show(slope, '.4f')}, band {_interval(cfg['local_slope_band'])}", fontsize=10)
    ax_scale.legend(fontsize=8)

    ax_ratio.axhspan(band[0], band[1], color="0.9", label=f"band {_interval(band)}")
    for cell in positive:
        delta = float(cell["delta"])
        late = _floats([_pair_entry(pair, 1) for pair in _as_list(cell.get("radii"))])
        ratios = np.asarray(late) / math.sqrt((1-alpha)*delta)
        ax_ratio.scatter(np.full(len(ratios), delta), ratios, s=12, color=COLOURS["candidate"])
    ax_ratio.set_xscale("log")
    ax_ratio.set_xlabel("offset g - g*")
    ax_ratio.set_ylabel("final-block radius / sqrt((1 - alpha) offset)")
    ax_ratio.set_title("Ratio to the analytical amplitude, per start", fontsize=10)
    ax_ratio.legend(fontsize=8)

    for cell in negative:
        offset = abs(float(cell["delta"]))
        early = [_pair_entry(pair, 0) for pair in _as_list(cell.get("radii"))]
        late = [_pair_entry(pair, 1) for pair in _as_list(cell.get("radii"))]
        ax_origin.scatter(np.full(len(early), offset), _positive(early), s=12, marker="o", color="0.5", label="early block")
        ax_origin.scatter(np.full(len(late), offset), _positive(late), s=12, marker="s", color=COLOURS["accent"], label="late block")
    handles, labels = ax_origin.get_legend_handles_labels()
    unique = dict(zip(labels, handles))
    ax_origin.axhline(origin_max, ls="--", lw=1, color="0.3", label=f"local_origin_max = {origin_max:g}")
    ax_origin.set_xscale("log")
    ax_origin.set_yscale("log")
    ax_origin.set_xlabel("|offset| below g*")
    ax_origin.set_ylabel("block mean modal radius")
    ax_origin.set_title("Below g*: block radii against the origin tolerance", fontsize=10)
    ax_origin.legend(list(unique.values()) + [ax_origin.lines[-1]], list(unique.keys()) + [f"local_origin_max = {origin_max:g}"], fontsize=8)

    fig.suptitle("Amplitude scaling above g* and origin check below g*", x=0.02, ha="left", y=0.97, fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    _stamp_logo(fig, logo)
    return fig


# ---------------------------------------------------------------------------
# Report sections
# ---------------------------------------------------------------------------


def _headline(summary: Mapping[str, Any]) -> list[str]:
    candidate = summary["candidate"]
    local = summary["local"]
    theory = summary["theory"]
    precision = summary["precision"]
    kind = _reference_kind(candidate)
    return [
        (
            f"**Candidate classification: {_show(candidate.get('classification'))}.** "
            f"Attraction: {_show(candidate.get('attraction'))}. "
            f"Transverse stability: {_show(candidate.get('transverse'))}. "
            f"Motion type: {_show(candidate.get('motion'))}. "
            f"Finite attracting-lock screen: {_show(candidate.get('lock_screen'))}."
        ),
        (
            f"**Local bifurcation numerics: {_show(local.get('status'))}.** "
            f"Analytical baseline: {_show(theory.get('status'))} (crossing {_show(theory.get('crossing_status'))}, "
            f"nonresonance {_show(theory.get('nonresonance_status'))}, "
            f"nondegeneracy {_show(theory.get('nondegeneracy_status'))}). "
            "The analytical conclusion is reported separately from the numerical status."
        ),
        (
            f"**Precision gate: candidate {_show(precision.get('candidate'))}; "
            f"local {_show(precision.get('local'))}.**"
        ),
        _reference_text(kind),
        "**Candidate reasons recorded by the runner:**\n"
        + _bullets([_describe(r) for r in candidate.get("reasons") or []]),
        "**Local reasons recorded by the runner:**\n"
        + _bullets([_describe(r) for r in local.get("reasons") or []]),
    ]


def _run_section(cfg: Mapping[str, Any], critical: float) -> str:
    box = float(cfg["candidate_box"])
    low, high = (float(v) for v in cfg["local_initial_radius"])
    scale = float(cfg["local_burn_scale"])
    return "\n\n".join(
        [
            "## Run",
            (
                f"**Candidate.** Gain g = {float(cfg['candidate_g']):g} with b = {float(cfg['b']):g} and "
                f"alpha = {float(cfg['alpha']):g}. Seed {_show(cfg['seed'])}. {_spell(cfg['starts'])} candidate "
                f"starts drawn uniformly from [-{box:g}, {box:g}] squared; the first is the reference sample and the "
                f"rest are held out. Burn-in {_show(cfg['candidate_burn'])} arrivals, then two blocks of "
                f"{_show(cfg['candidate_block'])}."
            ),
            (
                f"**Local.** {_spell(len(cfg['local_deltas']))} signed offsets from g* = {critical:.6f}. "
                f"{_spell(cfg['local_starts'])} starts per offset, with uniform angle and initial modal radius in "
                f"[{low:g}, {high:g}]. Burn-in is ceil({scale:g} / |offset|), then two blocks of "
                f"{_show(cfg['local_block'])} arrivals."
            ),
            (
                f"**Precision.** The first {_spell(cfg['precision_starts'])} candidate starts and the first local start "
                "per offset are rerun in NumPy longdouble."
            ),
            f"**Replay.** `{REPLAY}`, into a new, empty output directory. A populated directory is refused.",
            "**Archived artifacts.**\n" + "\n".join(f"- [{name}]({name}): {desc}" for name, desc in ARTIFACTS),
        ]
    )


def _theory_section(theory: Mapping[str, Any]) -> str:
    rows = [
        ["Critical gain g*", _show(theory.get("critical_gain"), ".10g")],
        ["Crossing angle theta", _show(theory.get("theta"), ".10g")],
        ["Transversality d|λ|/dg", _show(theory.get("transversality"), ".6g")],
        ["First Lyapunov coefficient ℓ", _show(theory.get("lyapunov"), ".10g")],
        ["Resonant cubic C (real, imaginary)", _show(theory.get("cubic"))],
        ["Crossing status", _show(theory.get("crossing_status"))],
        ["Nonresonance status", _show(theory.get("nonresonance_status"))],
        ["Nondegeneracy status", _show(theory.get("nondegeneracy_status"))],
        ["Overall theory status", _show(theory.get("status"))],
        ["Decisions", _show(theory.get("decisions", "n/a"))],
    ]
    return "\n\n".join(
        [
            "## Analytical baseline",
            _table(["Quantity", "Value"], rows),
            (
                f"The analytical claims are local to g* = {_show(theory.get('critical_gain'), '.10g')}: transversality, "
                "strong nonresonance for k = 1 to 4, and nondegeneracy in the stated convention. They do not "
                "classify motion on the curve and do not extend to g = 1.2. The numerical local section is "
                "reported separately and does not confirm or refute them."
            ),
        ]
    )


def _candidate_section(cfg: Mapping[str, Any], candidate: Mapping[str, Any]) -> str:
    kind = _reference_kind(candidate)
    error = _error_name(kind)
    status_rows = [
        ["Attraction (A1)", _show(candidate.get("attraction"))],
        ["Transverse stability (A2)", _show(candidate.get("transverse"))],
        ["Motion type (A3)", _show(candidate.get("motion"))],
        ["Finite attracting-lock screen (A3)", _show(candidate.get("lock_screen"))],
        ["Classification", _show(candidate.get("classification"))],
        ["Maximum angular gap of reference block 1", _show(candidate.get("reference_gap"), ".5f")],
        ["One-step invariance error", _show(candidate.get("invariance_error"), ".3e")],
        ["Rotation range across starts and blocks", _show(candidate.get("rotation_range"), ".8f")],
        ["Best return (lag, error)", _show(candidate.get("best_return"), ".3e")],
        ["Refined periodic orbit (as recorded)", _show(candidate.get("orbit"), ".3e")],
    ]
    start_rows = []
    for entry in candidate["starts"]:
        start = entry.get("start")
        label = f"{_show(start)} (reference sample)" if start == 0 else _show(start)
        start_rows.append(
            [
                label,
                _show(entry.get("radii"), ".5f"),
                _show(entry.get("errors"), ".3e"),
                _show(entry.get("rotations"), ".8f"),
                _show(entry.get("drift"), ".3e"),
                _show(entry.get("reason") or "none"),
            ]
        )
    trial_rows = []
    for index, trial in enumerate(candidate["perturbations"]):
        trial_rows.append(
            [
                index,
                _show(trial.get("phase"), ".4f"),
                _show(trial.get("scale"), ".2f"),
                _show(trial.get("direction")),
                _show(trial.get("initial_error"), ".3e"),
                _show(trial.get("tail_rms"), ".3e"),
                _show(trial.get("ratio"), ".3e"),
                _show(trial.get("phase_end"), ".4f"),
                _show(trial.get("valid")),
                _show(trial.get("passed")),
                _show(trial.get("reason") or "none"),
            ]
        )
    phases = _spell(cfg["perturbation_phases"])
    scales = _spell(len(cfg["perturbation_scales"]))
    return "\n\n".join(
        [
            "## Candidate g = 1.2",
            _reference_text(kind),
            "### Statuses and checks",
            _table(["Check", "Value"], status_rows),
            (
                f"Configured limits: rotation spread {float(cfg['rotation_spread_max']):g}; lock rotation tolerance "
                f"{float(cfg['lock_rotation_error_max']):g}; return tolerance {float(cfg['return_error_max']):g}; "
                f"orbit residual {float(cfg['orbit_residual_max']):g}; orbit multiplier "
                f"{float(cfg['orbit_multiplier_max']):g}."
            ),
            "### Starts",
            (
                f"Per start: mean modal radius for each block, {error} for each block, rotation per block, drift "
                "between block means relative to block 1, and the reason for any ineligible start. Invalid starts keep "
                "their reason; they are not redrawn."
            ),
            _table(
                ["Start", "Mean radius per block", f"{error.capitalize()} per block", "Rotation per block", "Drift", "Reason"],
                start_rows,
            ),
            "### Perturbations",
            (
                f"{len(trial_rows)} trials: {phases} target phases, {scales} displacement scales, and two directions. "
                f"An initial {error} below half the displacement makes the trial invalid. The ratio is tail {error} RMS "
                f"divided by initial {error}; the limit is {float(cfg['recovery_ratio_max']):g}."
            ),
            _table(
                [
                    "Trial",
                    "Target phase",
                    "Scale",
                    "Direction",
                    f"Initial {error}",
                    f"Tail {error} RMS",
                    "Ratio",
                    "Phase end",
                    "Valid",
                    "Passed",
                    "Reason",
                ],
                trial_rows,
            ),
            "### Rotation and returns",
            (
                "Rotation numbers are principal-angle increments of z divided by 2 pi, estimated on each block. Return "
                "distances are the worst full-state distances over valid starts for each period q, adjacent indices "
                "entirely inside each late block."
            ),
        ]
    )


def _local_section(cfg: Mapping[str, Any], local: Mapping[str, Any]) -> str:
    rows = []
    for cell in local["cells"]:
        delta = cell.get("delta")
        rows.append(
            [
                f"{float(delta):+.3g}" if delta is not None else "n/a",
                _show(cell.get("gain"), ".10g"),
                _show(cell.get("burn")),
                _show(cell.get("mean_radius"), ".4e"),
                _show(cell.get("ratio"), ".4f"),
                _per_start(cell.get("radii")),
            ]
        )
    return "\n\n".join(
        [
            "## Local bifurcation",
            (
                f"**Status: {_show(local.get('status'))}.** OLS slope of log(final-block mean radius across starts) "
                f"against log(offset): {_show(local.get('slope'), '.4f')}; required band "
                f"{_interval(cfg['local_slope_band'])}. Per-start radii are block means [early, late] for each start "
                "index, with no best start selected."
            ),
            _table(["Offset", "Gain", "Burn", "Mean radius", "Ratio", "Per-start [early, late]"], rows),
            "**Local reasons recorded by the runner:**\n" + _bullets([_describe(r) for r in local.get("reasons") or []]),
        ]
    )


def _precision_section(cfg: Mapping[str, Any], precision: Mapping[str, Any]) -> str:
    rows = [
        ["Candidate gate", _show(precision.get("candidate"))],
        ["Local gate", _show(precision.get("local"))],
        ["float64 epsilon", _show(precision.get("float64_eps"), ".3e")],
        ["longdouble epsilon", _show(precision.get("longdouble_eps"), ".3e")],
        ["Candidate checks", _show(precision.get("candidate_checks"))],
        ["Local checks", _show(precision.get("local_checks"))],
    ]
    return "\n\n".join(
        [
            "## Precision gate",
            (
                f"Checks rerun {_spell(cfg['precision_starts'])} candidate starts and the first local start per offset in "
                "extended precision, on the same physical starts. Missing precision checks are inconclusive, not successful."
            ),
            _table(["Quantity", "Value"], rows),
        ]
    )


def _figures_section() -> str:
    return "\n\n".join(
        [
            "## Figures",
            f"![Candidate phase portraits]({FIGURES['candidate_phase']})",
            (
                "Figure 1. Illustrated candidate paths (fixed subset). Left: (x, h) block 2 orbits of the first "
                f"{_spell(ILLUSTRATION_STARTS)} starts, with the first late point marked. Right: modal radius across "
                "burn-in and both blocks, log scale, with block edges dotted."
            ),
            f"![Local trajectories]({FIGURES['local_trajectories']})",
            (
                "Figure 2. Local linear modal radius for each signed offset and every start. Burn-in is grey, block 1 "
                "pale blue and block 2 pale orange. Each title gives the offset and gain."
            ),
            f"![Perturbations]({FIGURES['perturbations']})",
            (
                "Figure 3. Perturbation trials for the candidate orbit. Upper left: radial error from the reference against "
                "transition, log scale. Upper right: time-matched phase difference. Lower left: tail-to-initial ratio per "
                "trial against the recovery limit; grey crosses mark invalid trials. Lower right: counts and invalid reasons."
            ),
            f"![Rotation and returns]({FIGURES['rotation_returns']})",
            (
                "Figure 4. Left: rotation numbers per start for block 1 (circles) and block 2 (squares), with the observed "
                "range shaded. Right: worst full-state return distance by period q, log scale, against return_error_max; "
                "the best lag is starred."
            ),
            f"![Eigenvalue crossing]({FIGURES['eigenvalues']})",
            (
                "Figure 5. Eigenvalues of the origin Jacobian over the configured local grid around g*. Left: moduli against "
                "gain, with the unit circle. Centre: the positive-imaginary eigenvalue on the complex plane, coloured by gain. "
                "Right: its argument with the resonance angles 2 pi / k for k = 2, 3 and 4 dashed."
            ),
            f"![Amplitude scaling]({FIGURES['amplitude_scaling']})",
            (
                "Figure 6. Left: final-block modal radius against positive offset, log-log, with every start, block means "
                "(diamonds) and the sqrt((1 - alpha) offset) reference. Centre: each start's ratio to that reference, with the "
                "configured band shaded. Right: block radii below g* against the origin tolerance."
            ),
        ]
    )


def _limits_section() -> str:
    return "## Limits and interpretation\n\n" + _bullets(LIMITS)


def _context_section() -> str:
    return "## Context and links\n\n" + _bullets(CONTEXT)


def build_report(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    """Render report.md text from the runner's summary and configuration."""
    critical = float(summary["theory"]["critical_gain"])
    blocks = [
        f"![J4RVIS logo]({LOGO_SVG})",
        "# Milestone 1D: geometry, stability and bifurcation",
        "\n\n".join(_headline(summary)),
        "## Scope and interpretation\n\n" + _bullets(SCOPE),
        _theory_section(summary["theory"]),
        _candidate_section(cfg, summary["candidate"]),
        _local_section(cfg, summary["local"]),
        _precision_section(cfg, summary["precision"]),
        _run_section(cfg, critical),
        _figures_section(),
        _limits_section(),
        _context_section(),
    ]
    return "\n\n".join(blocks) + "\n"


def publish(
    out: str | Path,
    cfg: Mapping[str, Any],
    summary: Mapping[str, Any],
    arrays: Mapping[str, Any],
) -> None:
    """Write report.md, the six labelled figures and the logo copy into ``out``."""
    _validate(cfg, summary, arrays)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    logo = _logo_pixels()
    _copy_logo_svg(out_dir)
    (out_dir / REPORT).write_text(build_report(cfg, summary), encoding="utf-8")
    _write_figure(_plot_candidate_phase(cfg, arrays, logo), out_dir / FIGURES["candidate_phase"])
    _write_figure(_plot_local(cfg, summary, arrays, logo), out_dir / FIGURES["local_trajectories"])
    _write_figure(_plot_perturbations(cfg, summary, arrays, logo), out_dir / FIGURES["perturbations"])
    _write_figure(_plot_rotation_returns(cfg, summary, arrays, logo), out_dir / FIGURES["rotation_returns"])
    _write_figure(_plot_eigenvalues(cfg, summary, logo), out_dir / FIGURES["eigenvalues"])
    _write_figure(_plot_amplitude(cfg, summary, logo), out_dir / FIGURES["amplitude_scaling"])
