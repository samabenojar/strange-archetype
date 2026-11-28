"""Milestone 1F report: amplitude recovery, phase separation, calibration, sweep and the frozen decision.

``publish`` writes ``report.md``, ``amplitude.png``, ``phase.png``, ``sweep.png`` and the logo copy into
``out``. Calibration records, challenge scores, intervals, gates, the decision and sweep rows arrive in
``summary`` from the runner and are rendered here, not recomputed. Anything the runner did not report is
shown as missing. Nothing assumes an outcome, so a missing comparison, an invalid reference or a failed gate
produces a report that says so.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np

from .presentation import (
    LOGO_SVG,
    _copy_logo_svg,
    _logo_pixels,
    _new_figure,
    _stamp_logo,
    _write_figure,
)

REPORT = "report.md"
FIGURES = {"amplitude": "amplitude.png", "phase": "phase.png", "sweep": "sweep.png"}
ARTIFACTS = (
    ("config.json", "configuration used for this run"),
    ("protocol.md", "frozen protocol copy, hashed in the manifest"),
    ("summary.json", "summary rendered in this report"),
    ("manifest.json", "SHA-256 of config and protocol, source and dependency versions, stream scheme"),
)
REPLAY = (
    "uv run --locked python -m archetypal_dynamics.discrimination --config experiments/001f-discrimination/config.json "
    "--out NEW_DIR"
)
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
FAMILY_SIZE = 8  # two candidate recovery means plus six candidate-minus-control contrast intervals
GSTAR = 91 / 85  # analytic Neimark-Sacker gain of the 1D reference
MODELS = ("candidate", "stable_gain_original", "resonator_original", "stable_gain_matched", "resonator_matched")
MATCHED = ("stable_gain_matched", "resonator_matched")
LABELS = {
    "candidate": "Candidate",
    "stable_gain_original": "Stable-gain, original drive",
    "resonator_original": "Resonator, original drive",
    "stable_gain_matched": "Stable-gain, RMS-matched",
    "resonator_matched": "Resonator, RMS-matched",
}
STYLE = {
    "candidate": ("#083645", "-"),
    "stable_gain_original": ("#8fbfcf", "--"),
    "resonator_original": ("#d9a370", "--"),
    "stable_gain_matched": ("#5fa5bb", "-"),
    "resonator_matched": ("#b5651d", "-"),
}
ROLES = {
    "candidate": "Subject of the test",
    "stable_gain_original": "Descriptive: candidate input scale",
    "resonator_original": "Descriptive: candidate input scale",
}
CONTRAST_PARTS = ("inward", "outward", "asymmetry")
DIFFERENCE_LABELS = {
    "inward": "R_- difference",
    "outward": "R_+ difference",
    "asymmetry": "K difference",
}
# Configuration paths the renderer reads. Missing paths fail before any file is written.
REQUIRED = (
    ("seed",),
    ("model", "candidate_g"),
    ("model", "baseline_g"),
    ("model", "b"),
    ("model", "alpha"),
    ("reference", "max_modal_gap_rad"),
    ("reference", "phase_count"),
    ("reference", "sha256"),
    ("calibration", "replicates"),
    ("calibration", "relative_rms_tolerance"),
    ("calibration", "support_ratio_band"),
    ("calibration", "min_support_fraction"),
    ("perturbation", "candidate_sigma"),
    ("perturbation", "replicates"),
    ("perturbation", "radial_fraction"),
    ("perturbation", "steps"),
    ("perturbation", "primary_window_inclusive"),
    ("perturbation", "secondary_windows_inclusive"),
    ("perturbation", "min_shadow_band_fraction"),
    ("inference", "family_alpha"),
    ("inference", "bootstrap_resamples"),
    ("inference", "candidate_min_recovery"),
    ("inference", "asymmetry_advantage_margin"),
    ("inference", "component_noninferiority_margin"),
    ("inference", "equivalence_margin"),
    ("secondary", "gain_grid"),
    ("secondary", "noise_grid"),
    ("secondary", "replicates"),
    ("secondary", "burn"),
    ("secondary", "samples"),
    ("secondary", "origin_radius_relative"),
    ("secondary", "phase_radius_floor_relative"),
    ("secondary", "phase_lags"),
    ("precision", "absolute_state_tolerance"),
    ("precision", "absolute_score_tolerance"),
)
LIMITS = (
    "The recovery scores use fixed anchor phases, fixed starting states and a finite window. The intervals are "
    "approximate for that design. They do not describe the attractor or its basin.",
    "Every model is scored in the candidate's radial coordinate, R(arg z). That removes radius variation with angle "
    "but is not an equilibrium coordinate for the controls.",
    "Anchors are not equilibria, and they are not typical conditioning events under every model. A score at an "
    "anchor outside a model's typical amplitude says where the model was started, not how often that happens.",
    "Original-drive controls share the candidate's input scale and are descriptive. RMS-matched controls match "
    "pooled modal RMS within tolerance on the validation split only. They do not match spectra, full distributions or "
    "innovation-to-state coupling.",
    "Equivalence is restricted to these scores, conditions and margins. It is not proof of identical mechanisms or "
    "path laws, and a nonsignificant difference is not equivalence.",
    "Phase separation is a circular branch-timing diagnostic. It is not synchronisation evidence and not the primary "
    "test. Excluded times are those where either radius is below the phase floor, and they appear as gaps.",
    "Sweep and other-window results are secondary. They do not substitute for the weak-forcing test, and the zero "
    "and nominal noise cells are descriptive.",
    "A fixed burn-in is not proof of stationarity. Slow transients near g* can look like first-half and second-half "
    "differences, and noise can smooth the crossing.",
    "A radial density peak away from zero does not show an origin hole. Angular dispersion is a phase-diffusion "
    "diagnostic, not a diffusion coefficient.",
    "Divergence after a small kick under identical input is a finite-time response. It is not a Lyapunov estimate "
    "and not deterministic sensitivity.",
    "Nothing here supports a claim of chaos, a stochastic invariant curve, a noise-robust limit cycle, necessary "
    "feedback across architectures, basins or archetypal emergence.",
)


def publish(out: str | Path, cfg: Mapping[str, Any], summary: Mapping[str, Any], *, archive: Path | None = None) -> None:
    """Write the report, the three figures and the logo copy into ``out``; refuse to overwrite them."""
    if not isinstance(cfg, Mapping) or not isinstance(summary, Mapping):
        raise TypeError("cfg and summary must be mappings")
    _check_config(cfg)
    out_dir = Path(out)
    targets = [out_dir / REPORT, out_dir / LOGO_SVG, *(out_dir / name for name in FIGURES.values())]
    present = [path.name for path in targets if path.exists()]
    if present:
        raise FileExistsError(f"refusing to overwrite existing results: {', '.join(present)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    logo = _logo_pixels()
    _copy_logo_svg(out_dir)
    _write_figure(_amplitude_figure(cfg, summary, logo), out_dir / FIGURES["amplitude"])
    _write_figure(_phase_figure(cfg, summary, logo), out_dir / FIGURES["phase"])
    _write_figure(_sweep_figure(cfg, summary, logo), out_dir / FIGURES["sweep"])
    (out_dir / REPORT).write_text(build_report(cfg, summary, archive or out_dir), encoding="utf-8")


def build_report(cfg: Mapping[str, Any], summary: Mapping[str, Any], out_dir: Path | None = None) -> str:
    """Return the markdown report body. Sections are rendered from the summary and configuration only."""
    blocks = [
        f"![J4RVIS logo]({LOGO_SVG})",
        "# Milestone 1F: weak-forcing mechanism discrimination",
        _headline(summary),
        "## Decision and intervals",
        _decision_section(summary),
        "## Frozen rules",
        _rules_section(cfg),
        "## Models and controls",
        _models_section(cfg, summary),
        "## Perturbation windows",
        _windows_section(summary),
        "## Phase separation",
        _phase_section(cfg, summary),
        "## Calibration",
        _calibration_section(cfg, summary),
        "## Reference",
        _reference_section(cfg, summary),
        "## Quality gates and precision",
        _gates_section(cfg, summary),
        "## Secondary sweep",
        _sweep_section(cfg, summary),
        "## Figures",
        _figures_section(),
        "## Limits and interpretation",
        "\n".join(f"- {line}" for line in LIMITS),
        "## Artifacts and replay",
        _artifacts_section(out_dir),
    ]
    return "\n\n".join(blocks) + "\n"


# ---------------------------------------------------------------------------
# Validation and access helpers
# ---------------------------------------------------------------------------


def _check_config(cfg: Mapping[str, Any]) -> None:
    missing = []
    for path in REQUIRED:
        current: Any = cfg
        for key in path:
            if not isinstance(current, Mapping) or key not in current:
                missing.append(".".join(path))
                break
            current = current[key]
    if missing:
        raise ValueError("configuration missing: " + ", ".join(missing))


def _get(mapping: Any, *path: str) -> Any:
    current = mapping
    for key in path:
        if not isinstance(current, Mapping) or key not in current:
            return None
        current = current[key]
    return current


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _text(value: Any, spec: str = ".3f") -> str:
    if value is None:
        return "missing"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return format(number, spec) if math.isfinite(number) else "missing"
    if isinstance(value, Mapping):
        return "; ".join(f"{key}: {_text(item, spec)}" for key, item in value.items()) or "none"
    if isinstance(value, Sequence) and not isinstance(value, str):
        return ", ".join(_text(item, spec) for item in value) or "none"
    return str(value)


def _n(value: Any) -> str:
    return format(float(value), "g")


def _spell(count: int) -> str:
    return WORDS[count] if 0 <= count < len(WORDS) else str(count)


def _label(key: str) -> str:
    return LABELS.get(key, str(key))


def _style(key: str) -> tuple[str, str]:
    return STYLE.get(key, ("0.4", "-."))


def _ordered_keys(preferred: Sequence[str], mapping: Any) -> list[str]:
    extra = list(mapping.keys()) if isinstance(mapping, Mapping) else []
    return list(dict.fromkeys([*preferred, *extra]))


def _model_keys(summary: Mapping[str, Any]) -> list[str]:
    models = _get(summary, "models")
    if not isinstance(models, Mapping):
        return []
    return [key for key in MODELS if key in models] + [key for key in models if key not in MODELS]


def _primary_span(cfg: Mapping[str, Any]) -> tuple[int, int]:
    first, last = cfg["perturbation"]["primary_window_inclusive"]
    return int(first), int(last)


def _time_axis(values: np.ndarray, steps: int) -> np.ndarray:
    length = len(values)
    if length == steps + 1:
        return np.arange(0, length)
    if length == steps:
        return np.arange(1, length + 1)
    return np.arange(length)


def _curve(entry: Any, name: str) -> np.ndarray | None:
    values = _get(entry, "curves", name)
    if not isinstance(values, Sequence) or isinstance(values, str) or len(values) == 0:
        return None
    return np.array([np.nan if item is None else float(item) for item in values], dtype=float)


def _in_window(curve: np.ndarray | None, steps: int, first: int, last: int) -> np.ndarray | None:
    if curve is None:
        return None
    t = _time_axis(curve, steps)
    values = curve[(t >= first) & (t <= last) & np.isfinite(curve)]
    return values if values.size else None


def _mean_text(values: np.ndarray | None) -> str:
    return "missing" if values is None else f"{values.mean():.3f}"


def _span_text(values: np.ndarray | None) -> str:
    if values is None:
        return "missing"
    return f"{values.mean():.3f} (min {values.min():.3f})"


def _primary_window(entry: Any, field: str) -> Any:
    windows = _get(entry, "windows")
    if isinstance(windows, Sequence) and not isinstance(windows, str) and windows and isinstance(windows[0], Mapping):
        return windows[0].get(field)
    return None


def _availability(summary: Mapping[str, Any], key: str) -> str:
    record = _get(summary, "calibration", key)
    if not isinstance(record, Mapping):
        return "no calibration record reported"
    valid = record.get("valid")
    if valid is True:
        return "RMS match valid"
    if valid is False:
        return "RMS match not valid; comparison unavailable for confirmatory decisions"
    return "RMS match validity not reported"


def _role(summary: Mapping[str, Any], key: str) -> str:
    if key in ROLES:
        return ROLES[key]
    if key in MATCHED:
        return f"Confirmatory: RMS-matched; {_availability(summary, key)}"
    return "Reported"


def _interval(item: Any) -> str:
    if not isinstance(item, Mapping):
        return "missing"
    return f"{_text(item.get('mean'))} [{_text(item.get('lower'))}, {_text(item.get('upper'))}]"


def _names(value: Any) -> str:
    if value is None:
        return "missing"
    if isinstance(value, Sequence) and not isinstance(value, str):
        return ", ".join(_label(str(item)) for item in value) or "none"
    return _text(value)


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    lines += ["| " + " | ".join(_cell(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def _sweep_rows(summary: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    sweep = summary.get("sweep")
    if isinstance(sweep, Mapping):
        sweep = sweep.get("rows")
    if not isinstance(sweep, Sequence) or isinstance(sweep, str):
        return []
    return [row for row in sweep if isinstance(row, Mapping)]


def _close(a: Any, b: float) -> bool:
    value = _number(a)
    return value is not None and math.isclose(value, b, rel_tol=1e-12, abs_tol=1e-12)


def _find_row(rows: Sequence[Mapping[str, Any]], gain: float, noise: float) -> Mapping[str, Any] | None:
    for row in rows:
        if _close(row.get("gain"), gain) and _close(row.get("sigma"), noise):
            return row
    return None


def _lag_entry(row: Mapping[str, Any], key: str, lag: int, lags: Sequence[int]) -> Any:
    values = row.get(key)
    if isinstance(values, Mapping):
        for name in (str(lag), lag):
            if name in values:
                return values[name]
        return None
    if isinstance(values, Sequence) and not isinstance(values, str) and lag in lags:
        index = list(lags).index(lag)
        return values[index] if index < len(values) else None
    return None


def _gain_label(gain: float) -> str:
    label = f"{gain:.4g}"
    return label + "\ng*" if math.isclose(gain, GSTAR, abs_tol=1e-9) else label




def _shade(ax: Any, first: int, last: int) -> None:
    ax.axvspan(first - 0.5, last + 0.5, color="0.92", zorder=0)


def _finish(ax: Any, title: str, drawn: int, ylabel: str) -> None:
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("steps after kick", fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    if drawn:
        ax.legend(fontsize=7)
    else:
        ax.text(0.5, 0.5, "not reported", transform=ax.transAxes, ha="center", va="center", color="0.4")


# ---------------------------------------------------------------------------
# Text sections
# ---------------------------------------------------------------------------


def _decision_sentence(decision: Any) -> str:
    if not isinstance(decision, str) or not decision.strip():
        return "The runner reported no decision label, so no decision is read from this run."
    text = decision.lower()
    if "inconclusive" in text:
        return "A required validity gate or comparison was unavailable. This is not evidence of failed restoration."
    if "unresolved" in text:
        return "Valid data met neither the joint distinctiveness rule nor the equivalence criterion."
    if "equivalen" in text:
        return (
            "The directional response is equivalent to a named control within the frozen margin. This is equivalence "
            "of these scores, conditions and margins only. It is not proof of identical mechanisms or path laws, and "
            "it is not evidence of meaningful restoration unless the candidate recovery gate also passes."
        )
    if "not supported" in text or "unsupported" in text:
        return (
            "The runner does not record distinctive restoration as supported. The frozen rules define no separate "
            "failure category, so the intervals below carry the detail. Nothing here establishes equivalence."
        )
    if "supported" in text:
        return (
            "Distinctive restoration is supported under the frozen rule: both candidate recovery lower bounds, and "
            "the matched-control contrasts, pass their thresholds as recorded by the runner. This concerns these "
            "scores, conditions and margins. It does not show a mechanism, archetypal emergence or anything about "
            "people."
        )
    return "The runner's label is shown verbatim. The frozen rules below define what each criterion means."


def _headline(summary: Mapping[str, Any]) -> str:
    inference = _get(summary, "inference")
    decision = _get(inference, "decision")
    if isinstance(decision, str) and decision:
        head = f"**Decision: {decision}**"
    else:
        head = "**Decision: missing.** The runner reported no decision label."
    bullets = [
        f"Candidate recovery, inward: {_interval(_get(inference, 'candidate', 'inward'))}. "
        f"Outward: {_interval(_get(inference, 'candidate', 'outward'))}.",
    ]
    contrasts = _get(inference, "contrasts")
    for key in _ordered_keys(MATCHED, contrasts):
        entry = _get(contrasts, key)
        if entry is None:
            bullets.append(f"{_label(key)}, K difference: missing; {_availability(summary, key)}.")
        else:
            bullets.append(
                f"{_label(key)}, K difference: {_interval(_get(entry, 'asymmetry'))}; "
                f"{_availability(summary, key)}."
            )
    bullets.append(f"Equivalent controls named by the runner: {_names(_get(inference, 'equivalent_controls'))}.")
    bullets.append(
        f"Reference valid: {_text(_get(summary, 'reference', 'valid'))}. "
        f"Candidate valid: {_text(_get(summary, 'models', 'candidate', 'valid'))}."
    )
    return "\n\n".join([f"{head}. {_decision_sentence(decision)}", "\n".join(f"- {b}" for b in bullets)])


def _rules_section(cfg: Mapping[str, Any]) -> str:
    m, r, c = cfg["model"], cfg["reference"], cfg["calibration"]
    p, i, s, pr = cfg["perturbation"], cfg["inference"], cfg["secondary"], cfg["precision"]
    lo = i["family_alpha"] / (2 * FAMILY_SIZE)
    band_lo, band_hi = c["support_ratio_band"]
    first, last = _primary_span(cfg)
    secondary = "; ".join(f"{a} to {b}" for a, b in p["secondary_windows_inclusive"])
    rows = [
        ["Seed", _text(cfg["seed"])],
        ["Update", "x' = tanh(g x - b h + e), h' = (1 - alpha) h + alpha x; simultaneous old-state update"],
        [
            "Parameters",
            f"candidate g {_n(m['candidate_g'])}; stable-gain control g {_n(m['baseline_g'])}; "
            f"b {_n(m['b'])}; alpha {_n(m['alpha'])}",
        ],
        [
            "Reference",
            f"1D radial graph; {r['phase_count']} anchor phases; maximum modal phase gap "
            f"{_n(r['max_modal_gap_rad'])} rad",
        ],
        [
            "Calibration",
            f"{c['replicates']} realizations; first half fit, second half validate; validation relative RMS error "
            f"at most {_n(c['relative_rms_tolerance'])}; a in [{_n(band_lo)}, {_n(band_hi)}] for at least "
            f"{_n(c['min_support_fraction'])} of arrivals",
        ],
        [
            "Challenge",
            f"{p['replicates']} blocks; {r['phase_count']} anchor phases; radial kick plus or minus "
            f"{_n(p['radial_fraction'])}; {p['steps']} steps; primary window {first} to {last}; secondary windows "
            f"{secondary}; shadow a-band at least {_n(p['min_shadow_band_fraction'])} of primary-window samples",
        ],
        [
            "Inference",
            f"{_text(i['bootstrap_resamples'])} paired block-bootstrap resamples; family of {FAMILY_SIZE} intervals; "
            f"Bonferroni quantiles {lo:.6f} and {1 - lo:.6f}",
        ],
        [
            "Margins",
            f"candidate minimum recovery {_n(i['candidate_min_recovery'])}; asymmetry advantage "
            f"{_n(i['asymmetry_advantage_margin'])}; component non-inferiority "
            f"{_n(i['component_noninferiority_margin'])}; equivalence {_n(i['equivalence_margin'])}",
        ],
        [
            "Secondary",
            f"gains {', '.join(_n(g) for g in s['gain_grid'])}; noise {', '.join(_n(x) for x in s['noise_grid'])}; "
            f"{s['replicates']} starts per cell; burn {_text(s['burn'])}; retained {_text(s['samples'])}; origin "
            f"radius {_n(s['origin_radius_relative'])} times mean R; phase floor "
            f"{_n(s['phase_radius_floor_relative'])} times mean R; lags {', '.join(str(x) for x in s['phase_lags'])}",
        ],
        [
            "Precision",
            f"replicate {_text(pr.get('audit_replicate'))} replayed in wider longdouble; absolute state tolerance "
            f"{_n(pr['absolute_state_tolerance'])}; absolute score tolerance {_n(pr['absolute_score_tolerance'])}",
        ],
    ]
    criteria = [
        [
            "1. Distinctive restoration supported",
            f"Both candidate recovery lower bounds exceed {_n(i['candidate_min_recovery'])}. Against each matched "
            f"control, the K difference lower bound exceeds {_n(i['asymmetry_advantage_margin'])}, and both recovery "
            f"difference lower bounds exceed {_n(-i['component_noninferiority_margin'])}. A difference in the opposite "
            "direction is reported, not counted.",
        ],
        [
            "2. Equivalent to a simpler control",
            f"Against at least one valid matched control, all three difference intervals lie strictly within "
            f"({_n(-i['equivalence_margin'])}, {_n(i['equivalence_margin'])}). The control is named. If the candidate "
            "fails its own recovery gate, this describes equivalence of directional response only.",
        ],
        [
            "3. Unresolved",
            "Valid data establish neither criterion. Reported as inconclusive due to validity when a required "
            "comparison is unavailable or a run-wide quality gate fails and equivalence is not established against a "
            "valid control. Failed restoration is not claimed.",
        ],
    ]
    return "\n\n".join(
        [
            _table(["Setting", "Value"], rows),
            _table(["Criterion", "Rule"], criteria),
            "Intervals are approximate for the fixed-phase, finite-window design. The family denominator stays "
            f"{FAMILY_SIZE} when a contrast is invalid, and the 128 blocks are the independent observations.",
        ]
    )


def _decision_section(summary: Mapping[str, Any]) -> str:
    inference = _get(summary, "inference")
    if not isinstance(inference, Mapping):
        return "The runner reported no inference block, so no intervals or decision appear in this report."
    rows: list[list[str]] = []
    cand = _get(inference, "candidate")
    rows.append(["Candidate inward recovery, R_-", _interval(_get(cand, "inward")), "see frozen rules"])
    rows.append(["Candidate outward recovery, R_+", _interval(_get(cand, "outward")), "see frozen rules"])
    contrasts = _get(inference, "contrasts")
    for key in _ordered_keys(MATCHED, contrasts):
        entry = _get(contrasts, key)
        if entry is None:
            rows.append([f"{_label(key)}, all differences", "missing", _availability(summary, key)])
            continue
        for part in CONTRAST_PARTS:
            rows.append([f"{_label(key)}: {DIFFERENCE_LABELS[part]}", _interval(_get(entry, part)), "see frozen rules"])
    decision = _get(inference, "decision")
    return "\n\n".join(
        [
            f"Runner decision, verbatim: `{_text(decision)}`.",
            _table(["Quantity", "Estimate [lower, upper]", "Threshold"], rows),
            f"Candidate recovery gate, as reported: {_text(_get(inference, 'candidate_recovery'))}.",
            f"Controls named as equivalent, as reported: {_names(_get(inference, 'equivalent_controls'))}.",
        ]
    )


def _models_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    intro = (
        "Original-drive controls share the candidate's input scale. They answer the same-input question and are "
        "descriptive. RMS-matched controls match the candidate's pooled modal RMS within tolerance on the validation split. They are "
        "confirmatory only when their calibration record is valid. A failed match keeps its scores, and its "
        "comparison is unavailable for confirmatory decisions."
    )
    keys = _model_keys(summary)
    if not keys:
        return intro + "\n\nThe runner reported no model summaries."
    rows = []
    for key in keys:
        entry = _get(summary, "models", key)
        rows.append(
            [
                _label(key),
                _role(summary, key),
                _text(_get(entry, "sigma"), ".4g"),
                _text(_get(entry, "valid")),
                _text(_get(entry, "precision", "valid")),
                _text(_get(entry, "shadow_band_fraction")),
                _text(_primary_window(entry, "asymmetry")),
            ]
        )
    headers = ["Model", "Role", "Sigma", "Model valid", "Precision valid", "Shadow a-band fraction", "Primary K"]
    band = cfg["perturbation"]["min_shadow_band_fraction"]
    return "\n\n".join(
        [
            intro,
            _table(headers, rows),
            f"The candidate shadow band check requires at least {_n(band)} of primary-window samples in the a-band. "
            "The reported fraction is shown beside that threshold; the runner's gate decides.",
        ]
    )


def _windows_section(summary: Mapping[str, Any]) -> str:
    rows = []
    for key in _model_keys(summary):
        windows = _get(summary, "models", key, "windows")
        if not isinstance(windows, Sequence) or isinstance(windows, str) or not windows:
            rows.append([_label(key), "missing", "missing", "missing", "missing"])
            continue
        for index, window in enumerate(windows):
            if not isinstance(window, Mapping):
                continue
            name = "primary" if index == 0 else "secondary"
            span = f"{name}, steps {_text(window.get('first'))} to {_text(window.get('last'))}"
            rows.append(
                [
                    _label(key),
                    span,
                    _text(window.get("inward")),
                    _text(window.get("outward")),
                    _text(window.get("asymmetry")),
                ]
            )
    if not rows:
        return "No window scores were reported."
    return (
        "Point estimates as archived by the runner, averaged over blocks and phases. Only the primary window enters "
        "the decision. Secondary windows are descriptive and show how the response changes after the kick.\n\n"
        + _table(["Model", "Window", "Inward R_-", "Outward R_+", "K"], rows)
    )


def _phase_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    steps = int(cfg["perturbation"]["steps"])
    first, last = _primary_span(cfg)
    floor = _n(cfg["secondary"]["phase_radius_floor_relative"])
    intro = (
        f"Circular separation, 1 - cos(arg z_branch - arg z_shadow), uses only times where both radii are at least "
        f"{floor} times the mean reference radius. Excluded times are gaps, not zeros. Validity columns give the "
        "fraction of samples retained in the primary window; min is the lowest retained value in that window."
        " Separation means give equal weight to each time point after averaging its eligible phase comparisons."
    )
    keys = _model_keys(summary)
    if not keys:
        return intro + "\n\nThe runner reported no model summaries."
    rows = []
    for key in keys:
        entry = _get(summary, "models", key)
        rows.append(
            [
                _label(key),
                _mean_text(_in_window(_curve(entry, "phase_inward"), steps, first, last)),
                _mean_text(_in_window(_curve(entry, "phase_outward"), steps, first, last)),
                _span_text(_in_window(_curve(entry, "phase_valid_inward"), steps, first, last)),
                _span_text(_in_window(_curve(entry, "phase_valid_outward"), steps, first, last)),
            ]
        )
    headers = [
        "Model",
        "Inward separation (mean)",
        "Outward separation (mean)",
        "Inward valid fraction",
        "Outward valid fraction",
    ]
    return intro + "\n\n" + _table(headers, rows)


def _calibration_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    c = cfg["calibration"]
    half = int(c["replicates"]) // 2
    band_lo, band_hi = c["support_ratio_band"]
    intro = (
        f"Calibration uses {c['replicates']} independent realizations. The first {half} fit the scale and the rest "
        "validate without refitting. A matched control is valid when its validation relative RMS error is at most "
        f"{_n(c['relative_rms_tolerance'])}, and the candidate and each matched control have at least "
        f"{_n(c['min_support_fraction'])} of validation arrivals with a in [{_n(band_lo)}, {_n(band_hi)}]. A failed "
        "match keeps all scores but is unavailable for confirmatory decisions. No alternate match or expanded grid "
        "is tried."
    )
    calibration = _get(summary, "calibration")
    if not isinstance(calibration, Mapping):
        return intro + "\n\nThe runner reported no calibration summary."
    records = [
        (key, value)
        for key, value in calibration.items()
        if isinstance(value, Mapping) and "fit_rms" in value
    ]
    parts = [intro]
    if records:
        rows = [
            [
                _label(key),
                _text(value.get("sigma"), ".4g"),
                _text(value.get("fit_rms"), ".5f"),
                _text(value.get("validation_rms"), ".5f"),
                _text(value.get("validation_relative_error"), ".4f"),
                _text(value.get("validation_band_fraction")),
                _text(value.get("valid")),
            ]
            for key, value in records
        ]
        headers = [
            "Model",
            "Sigma",
            "Fit RMS",
            "Validation RMS",
            "Validation relative error",
            "Validation band fraction",
            "Valid",
        ]
        parts.append(_table(headers, rows))
    else:
        parts.append("No calibration records were reported.")
    grid = calibration.get("fit_grid")
    if isinstance(grid, Sequence) and not isinstance(grid, str) and grid and all(isinstance(r, Mapping) for r in grid):
        headers = list(dict.fromkeys(name for row in grid for name in row.keys()))
        parts.append("Stable-gain sigma grid on the fit split, as evaluated:")
        parts.append(_table(headers, [[_text(row.get(name), ".5g") for name in headers] for row in grid]))
    else:
        parts.append("The fit grid was not reported.")
    known = {"fit_grid", *(key for key, _ in records)}
    extra = {key: value for key, value in calibration.items() if key not in known}
    if extra:
        parts.append("Other calibration entries: " + _text(extra, ".4g") + ".")
    return "\n\n".join(parts)


def _reference_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    r = cfg["reference"]
    reference = _get(summary, "reference")
    parts = [
        f"The 1D reference supplies the radial coordinate for every model: {r['phase_count']} anchor phases and a "
        f"maximum modal phase gap of {_n(r['max_modal_gap_rad'])} rad."
    ]
    if isinstance(reference, Mapping) and reference:
        parts.append(_table(["Field", "Value"], [[key, _text(value, ".5g")] for key, value in reference.items()]))
    else:
        parts.append("The runner reported no reference summary, so no radial coordinate is shown as valid.")
    digests = r["sha256"]
    parts.append(
        "Archived 1D inputs, SHA-256 from the configuration:\n\n"
        + "\n".join(f"- `{name}`: `{digest}`" for name, digest in digests.items())
    )
    return "\n\n".join(parts)


def _reason(value: Any) -> str:
    return "none recorded" if value is None else _text(value)


def _gates_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    pr = cfg["precision"]
    intro = (
        "Reference or candidate failure invalidates the confirmatory comparisons. Secondary and sweep failures are "
        "reported separately and neither rescue nor invalidate the primary test. Precision checks the numerical "
        f"implementation against an absolute state tolerance of {_n(pr['absolute_state_tolerance'])} and an absolute "
        f"score tolerance of {_n(pr['absolute_score_tolerance'])}; the wider-longdouble replay is required: "
        f"{_text(pr.get('require_wider_longdouble'))}."
    )
    parts = [intro]
    gates = _get(summary, "gates")
    if isinstance(gates, Mapping) and gates:
        parts.append(_table(["Gate", "Reported"], [[key, _text(value, ".4g")] for key, value in gates.items()]))
    else:
        parts.append("The runner reported no gates block.")
    rows = []
    for key in _model_keys(summary):
        precision = _get(summary, "models", key, "precision")
        rows.append(
            [
                _label(key),
                _text(_get(precision, "valid")),
                _text(_get(precision, "state_max"), ".3g"),
                _text(_get(precision, "score_max"), ".3g"),
                _reason(_get(precision, "reason")),
            ]
        )
    if rows:
        parts.append(_table(["Model", "Precision valid", "State max", "Score max", "Reason"], rows))
    return "\n\n".join(parts)


def _sweep_table(
    cfg: Mapping[str, Any],
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[tuple[str, Callable[[Mapping[str, Any]], str]]],
) -> str:
    body = []
    for gain in cfg["secondary"]["gain_grid"]:
        for noise in cfg["secondary"]["noise_grid"]:
            row = _find_row(rows, float(gain), float(noise))
            cells = [f"{float(gain):.4g}", f"{float(noise):g}"]
            cells += [fn(row) if row is not None else "not reported" for _, fn in columns]
            body.append(cells)
    return _table(["Gain", "Noise", *(title for title, _ in columns)], body)


def _eig(row: Mapping[str, Any]) -> str:
    real, imag = _number(row.get("pole_real")), _number(row.get("pole_imag"))
    if real is None or imag is None:
        return "missing"
    return f"{real:.4f} {imag:+.4f}i"


def _sweep_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    s = cfg["secondary"]
    rows = _sweep_rows(summary)
    lags = [int(lag) for lag in s["phase_lags"]]
    gains, noises = s["gain_grid"], s["noise_grid"]
    total = len(gains) * len(noises)
    missing = sum(
        1 for gain in gains for noise in noises if _find_row(rows, float(gain), float(noise)) is None
    )
    invalid = [row for row in rows if row.get("valid") is False]
    intro = (
        f"The sweep covers {_spell(len(gains))} gains by {_spell(len(noises))} noise levels, with {s['replicates']} "
        f"starts per cell, burn {_text(s['burn'])} and {_text(s['samples'])} retained arrivals. Gains include g*. "
        "At zero and nominal noise, anchor results are descriptive, not separate confirmations. The natural a-band "
        "fraction labels anchors outside a gain's typical amplitude. First-half and second-half RMS expose slow "
        "transients near g*, and a fixed burn-in is not a stationarity proof. Phase dispersion uses only intervals "
        f"whose endpoint radii both exceed {_n(s['phase_radius_floor_relative'])} times mean R. Empty estimates are "
        "undefined and shown as missing."
    )
    notes = [
        f"Cells not reported: {missing} of {total}.",
        (
            "Invalid cells: "
            + "; ".join(
                f"gain {_text(row.get('gain'), '.6g')}, noise {_text(row.get('sigma'), '.3g')}: "
                f"{_reason(row.get('reason'))}"
                for row in invalid
            )
            if invalid
            else "No reported sweep cell is marked invalid."
        ),
    ]
    amplitude_columns = [
        ("Valid", lambda r: _text(r.get("valid"))),
        ("Origin eigenvalues", _eig),
        ("Pole modulus", lambda r: _text(r.get("pole_modulus"), ".4f")),
        ("Modal RMS", lambda r: _text(r.get("modal_rms"))),
        ("First-half RMS", lambda r: _text(r.get("first_rms"))),
        ("Second-half RMS", lambda r: _text(r.get("second_rms"))),
        ("Fraction at origin", lambda r: _text(r.get("origin_fraction"))),
        ("Natural a-band fraction", lambda r: _text(r.get("band_fraction"))),
    ]
    anchor_columns = [
        ("Anchor R_-", lambda r: _text(r.get("challenge_inward"))),
        ("Anchor R_+", lambda r: _text(r.get("challenge_outward"))),
        ("Anchor K", lambda r: _text(r.get("challenge_asymmetry"))),
        ("Anchor a-band fraction", lambda r: _text(r.get("challenge_shadow_band_fraction"))),
    ]
    phase_columns = [
        (f"Dispersion lag {lag}", lambda r, lag=lag: _text(_lag_entry(r, "phase_dispersion", lag, lags)))
        for lag in lags
    ] + [
        (f"Valid fraction lag {lag}", lambda r, lag=lag: _text(_lag_entry(r, "phase_valid", lag, lags)))
        for lag in lags
    ]
    return "\n\n".join(
        [
            intro,
            "\n".join(f"- {note}" for note in notes),
            "Amplitude and origin-eigenvalue summaries:",
            _sweep_table(cfg, rows, amplitude_columns),
            "Anchor challenge at each cell:",
            _sweep_table(cfg, rows, anchor_columns),
            "Circular phase dispersion and valid interval fractions:",
            _sweep_table(cfg, rows, phase_columns),
        ]
    )


def _figures_section() -> str:
    return "\n\n".join(
        [
            f"![Amplitude recovery]({FIGURES['amplitude']})",
            "Figure 1. Inward recovery, outward recovery, directional contrast and the candidate radial curves against "
            "time after the kick. The shaded band is the primary window. A panel without a curve says so.",
            f"![Phase separation]({FIGURES['phase']})",
            "Figure 2. Circular phase separation from the shadow branch, and the fraction of samples retained after "
            "the both-radii exclusion. Gaps are excluded times.",
            f"![Sweep]({FIGURES['sweep']})",
            "Figure 3. Descriptive sweep over gain and noise. Rows are noise levels, columns are gains with g* marked. "
            "Grey cells are missing or not reported, and invalid cells are labelled.",
        ]
    )


def _artifacts_section(out_dir: Path | None) -> str:
    lines = []
    if out_dir is not None:
        for name, note in ARTIFACTS:
            if (out_dir / name).exists():
                lines.append(f"- `{name}`: {note}")
        npz = sorted(path.name for path in out_dir.glob("*.npz"))
        if npz:
            lines.append(f"- {_spell(len(npz))} compressed archives with replay arrays: {', '.join(npz)}")
        csv = sorted(path.name for path in out_dir.glob("*.csv"))
        if csv:
            lines.append(f"- Tables: {', '.join(csv)}")
    lines.append(f"- Figures: {', '.join(FIGURES.values())}, and the logo copy `{LOGO_SVG}`.")
    lines.append(
        f"Replay into a new directory with the same lock and interpreter: `{REPLAY}`. The runner refuses to overwrite "
        "earlier results."
    )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _draw_models(ax: Any, summary: Mapping[str, Any], models: Sequence[str], name: str, steps: int,
                 first: int, last: int) -> int:
    _shade(ax, first, last)
    drawn = 0
    for key in models:
        values = _curve(_get(summary, "models", key), name)
        if values is None:
            continue
        colour, style = _style(key)
        ax.plot(_time_axis(values, steps), values, color=colour, linestyle=style, marker=".", ms=3,
                label=_label(key))
        drawn += 1
    return drawn


def _amplitude_figure(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: np.ndarray) -> Any:
    steps = int(cfg["perturbation"]["steps"])
    first, last = _primary_span(cfg)
    models = _model_keys(summary)
    fig = _new_figure(14, 9)
    axes = fig.subplots(2, 2, squeeze=False).ravel()
    specs = (
        ("inward", "Inward recovery R_- (1 means no radial separation)", 1.0),
        ("outward", "Outward recovery R_+ (1 means no radial separation)", 1.0),
        ("asymmetry", "Directional contrast K = R_+ - R_- (0 means equal recovery)", 0.0),
    )
    for ax, (name, title, level) in zip(axes[:3], specs):
        drawn = _draw_models(ax, summary, models, name, steps, first, last)
        ax.axhline(level, color="0.5", linewidth=0.8)
        _finish(ax, title, drawn, "score")
    ax = axes[3]
    _shade(ax, first, last)
    drawn = 0
    entry = _get(summary, "models", "candidate")
    for name, label, colour in (
        ("shadow_radius", "Shadow", "#083645"),
        ("inward_radius", "Inward", "#5fa5bb"),
        ("outward_radius", "Outward", "#b5651d"),
    ):
        values = _curve(entry, name)
        if values is None:
            continue
        ax.plot(_time_axis(values, steps), values, color=colour, marker=".", ms=3, label=label)
        drawn += 1
    _finish(ax, "Candidate raw modal radii", drawn, "Raw modal radius |z|")
    _stamp_logo(fig, logo)
    fig.suptitle(
        "Amplitude recovery after radial kicks (primary window shaded)", x=0.02, ha="left", fontsize=13
    )
    fig.subplots_adjust(left=0.07, right=0.97, top=0.86, bottom=0.08, hspace=0.42, wspace=0.22)
    return fig


def _phase_figure(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: np.ndarray) -> Any:
    steps = int(cfg["perturbation"]["steps"])
    first, last = _primary_span(cfg)
    models = _model_keys(summary)
    fig = _new_figure(15, 5.2)
    axes = fig.subplots(1, 3, squeeze=False).ravel()
    panels = (
        ("phase_inward", "Inward branch: 1 - cos(phase difference from shadow)"),
        ("phase_outward", "Outward branch: 1 - cos(phase difference from shadow)"),
    )
    for ax, (name, title) in zip(axes[:2], panels):
        drawn = _draw_models(ax, summary, models, name, steps, first, last)
        ax.axhline(0.0, color="0.5", linewidth=0.8)
        _finish(ax, title, drawn, "mean separation")
    ax = axes[2]
    _shade(ax, first, last)
    drawn = 0
    for key in models:
        entry = _get(summary, "models", key)
        colour, _ = _style(key)
        for name, style, branch in (
            ("phase_valid_inward", "-", "inward"),
            ("phase_valid_outward", ":", "outward"),
        ):
            values = _curve(entry, name)
            if values is None:
                continue
            ax.plot(_time_axis(values, steps), values, color=colour, linestyle=style,
                    label=f"{_label(key)}, {branch}")
            drawn += 1
    ax.set_ylim(-0.05, 1.05)
    _finish(ax, "Fraction of samples used for phase separation", drawn, "valid fraction")
    _stamp_logo(fig, logo)
    fig.suptitle(
        "Circular phase separation from the shadow branch (diagnostic, not synchronisation evidence)",
        x=0.02, ha="left", fontsize=13,
    )
    fig.subplots_adjust(left=0.06, right=0.97, top=0.82, bottom=0.14, wspace=0.28)
    return fig


def _sweep_panel(fig: Any, ax: Any, cfg: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
                 getter: Callable[[Mapping[str, Any]], Any], title: str) -> None:
    gains = [float(g) for g in cfg["secondary"]["gain_grid"]]
    noises = [float(s) for s in cfg["secondary"]["noise_grid"]]
    # The noise levels are labeled by row; no model name is needed in each panel.
    grid = np.full((len(noises), len(gains)), np.nan)
    texts: list[list[str]] = []
    for r, noise in enumerate(noises):
        line = []
        for c, gain in enumerate(gains):
            row = _find_row(rows, gain, noise)
            if row is None:
                line.append("–")
                continue
            value = _number(getter(row))
            if value is None:
                line.append("–")
                continue
            grid[r, c] = value
            line.append(f"{value:.3f}" + (" (invalid)" if row.get("valid") is False else ""))
        texts.append(line)
    cmap = matplotlib.colormaps["YlGnBu"].copy()
    cmap.set_bad("0.85")
    finite = grid[np.isfinite(grid)]
    vmin, vmax = (float(finite.min()), float(finite.max())) if finite.size else (0.0, 1.0)
    image = ax.imshow(np.ma.masked_invalid(grid), cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    midpoint = (vmin + vmax) / 2
    for r in range(len(noises)):
        for c in range(len(gains)):
            colour = "white" if np.isfinite(grid[r, c]) and grid[r, c] > midpoint else "black"
            ax.text(c, r, texts[r][c], ha="center", va="center", fontsize=6, color=colour)
    ax.set_xticks(range(len(gains)), labels=[_gain_label(g) for g in gains], fontsize=7)
    ax.set_yticks(range(len(noises)), labels=[f"σ={s:g}" for s in noises], fontsize=7)
    ax.set_title(title, fontsize=9)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.03)


def _sweep_figure(cfg: Mapping[str, Any], summary: Mapping[str, Any], logo: np.ndarray) -> Any:
    rows = _sweep_rows(summary)
    lags = [int(lag) for lag in cfg["secondary"]["phase_lags"]]
    radius = _n(cfg["secondary"]["origin_radius_relative"])
    panels: list[tuple[str, Callable[[Mapping[str, Any]], Any]]] = [
        ("Modal RMS", lambda row: row.get("modal_rms")),
        ("First-half RMS", lambda row: row.get("first_rms")),
        ("Second-half RMS", lambda row: row.get("second_rms")),
        (f"Fraction with |z| <= {radius} times mean R", lambda row: row.get("origin_fraction")),
    ]
    panels += [
        (f"Phase dispersion, lag {lag}", lambda row, lag=lag: _lag_entry(row, "phase_dispersion", lag, lags))
        for lag in lags
    ]
    cols = 4
    nrows = math.ceil(len(panels) / cols)
    fig = _new_figure(4.2 * cols, 3.6 * nrows + 1.4)
    axes = fig.subplots(nrows, cols, squeeze=False).ravel()
    for ax in axes[len(panels):]:
        ax.set_axis_off()
    for ax, (title, getter) in zip(axes, panels):
        _sweep_panel(fig, ax, cfg, rows, getter, title)
    _stamp_logo(fig, logo, width=0.09)
    fig.suptitle(
        "Sweep (descriptive): rows are noise levels, columns are gains, g* marked",
        x=0.02, ha="left", fontsize=13,
    )
    fig.subplots_adjust(left=0.07, right=0.97, top=0.85, bottom=0.06, hspace=0.6, wspace=0.5)
    return fig
