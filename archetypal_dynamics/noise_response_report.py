"""Milestone 1I report: gates, signed and unsigned observables, fit limits and the frozen interpretation branches.

``publish(out, cfg, summary)`` writes ``report.md`` and the J4RVIS logo copy into ``out``. It renders the runner's
summary only. It does not refit the response, regenerate trajectories, or recompute intervals, eligibility or
decisions. The one interpretation it applies is the frozen mapping from a runner decision label to its meaning, and
the frozen branch that follows from the matched and original labels. Anything the summary does not carry is shown as
missing or unavailable. A missing validity flag is treated as an unavailable gate.

Summary layout read here (absent entries render as missing):

- ``response``: ``valid``, ``gates`` (named booleans), and ``per_model`` keyed by ``original`` and ``matched``. Each model
  has ``relative_errors`` keyed by ``twist``, ``angular`` and ``radial``, ``minimum_arrival_radius`` and ``probe_clamps``
  (``fit`` and ``validation``, each with ``any``, ``steps``, ``clipped`` and ``floored``). Other entries are listed as reported.
- ``natural``: ``unique`` and ``models`` keyed by ``candidate``, ``original`` and ``matched``, each with ``rms``,
  ``relative_rms_error``, ``band_fraction``, ``max_clamp_fraction``, ``valid`` and optional ``reasons``.
- ``challenge``: ``unique``, ``models`` keyed as above, each with ``finite``, ``kick``, ``zero_kick``, ``precision``
  (``valid``, ``state_max``, ``eligible_equal``, ``clamp_equal``), ``max_clamp_fraction``, ``valid`` and optional
  ``reasons``; and ``curves`` keyed by model, then metric, as arrays.
- ``windows``: ``primary`` and ``benchmark``, each with ``first``, ``last``, ``candidate`` (interval or None),
  ``amplitude`` keyed by model (interval or None), ``contrasts`` keyed by ``original`` and ``matched`` (each with
  ``interval``, ``decision``, ``min_joint_eligible``, ``valid`` and ``reasons``), ``min_candidate_eligible``, and
  optional ``models`` in the descriptive layout.
- ``descriptive``: list of ``{first, last, models}``. Each model has ``alignment``, ``circular``, ``reversals``,
  ``eligibility`` and ``amplitude``.

Intervals are mappings with ``mean``, ``lower`` and ``upper``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from .presentation import LOGO_SVG, _copy_logo_svg

REPORT = "report.md"
REPLAY = (
    "uv run --locked python -m archetypal_dynamics.noise_response "
    "--config experiments/001i-noise-response/config.json --out NEW_DIR"
)
HISTORICAL = "experiments/001h-oscillator/results/report.md"
ARTIFACTS = (
    ("config.json", "configuration used for this run"),
    ("protocol.md", "frozen protocol copy"),
    ("summary.json", "summary rendered in this report"),
    ("manifest.json", "config and protocol hashes, source and dependency versions, stream scheme"),
)
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
MODELS = ("candidate", "original", "matched")
CONTROLS = ("original", "matched")
WINDOWS = ("primary", "benchmark")
LABELS = {"candidate": "Candidate", "original": "Original circle", "matched": "Matched circle"}
WINDOW_LABELS = {"primary": "Primary", "benchmark": "Benchmark"}
DECISIONS = ("inconclusive due to validity", "candidate higher", "candidate lower", "equivalent", "unresolved")
DECIDED = ("candidate higher", "candidate lower", "equivalent", "unresolved")
SHORT = {
    "inconclusive due to validity": "Inconclusive due to validity",
    "candidate higher": "Meaningful difference, candidate higher",
    "candidate lower": "Meaningful difference, candidate lower",
    "equivalent": "Equivalent on signed alignment",
    "unresolved": "Unresolved",
    "missing": "No decision reported",
    "other": "Outside the frozen set; no branch applied",
}
RESPONSE_KEYS = frozenset({"valid", "gates", "per_model"})
MODEL_KEYS = frozenset({"relative_errors", "minimum_arrival_radius", "probe_clamps"})
REQUIRED = (
    ("seed",),
    ("candidate", "g"),
    ("candidate", "b"),
    ("candidate", "alpha"),
    ("candidate", "sigma"),
    ("reference", "sha256"),
    ("reference", "max_modal_gap_rad"),
    ("original_circle", "sha256"),
    ("response_fit", "phases_per_split"),
    ("response_fit", "validation_phase_shift_in_cells"),
    ("response_fit", "harmonics"),
    ("response_fit", "fit_relative_radii"),
    ("response_fit", "fit_innovations"),
    ("response_fit", "validation_relative_radii"),
    ("response_fit", "validation_innovations"),
    ("response_fit", "maximum_relative_rmse"),
    ("response_fit", "minimum_probe_arrival_radius_relative"),
    ("response_fit", "amplitude_argument_clip"),
    ("response_fit", "radius_floor_relative"),
    ("response_fit", "maximum_clamp_fraction_per_run"),
    ("natural_validation", "runs"),
    ("natural_validation", "burn"),
    ("natural_validation", "samples"),
    ("natural_validation", "relative_rms_error_maximum"),
    ("natural_validation", "radius_band_relative"),
    ("natural_validation", "minimum_band_fraction"),
    ("challenge", "blocks"),
    ("challenge", "phases"),
    ("challenge", "steps"),
    ("challenge", "kick_rad"),
    ("challenge", "benchmark_inclusive"),
    ("challenge", "primary_inclusive"),
    ("challenge", "minimum_phase_radius_relative"),
    ("challenge", "minimum_eligible_fraction_each_block"),
    ("challenge", "maximum_amplitude_error_upper_bound"),
    ("inference", "family_alpha"),
    ("inference", "interval_count"),
    ("inference", "bootstrap_resamples"),
    ("inference", "difference_margin"),
    ("inference", "equivalence_margin"),
    ("precision", "kick_tolerance"),
    ("precision", "state_absolute_tolerance"),
)


def publish(out: str | Path, cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> None:
    """Write ``report.md`` and the logo copy into ``out``; refuse to overwrite earlier results."""
    if not isinstance(cfg, Mapping) or not isinstance(summary, Mapping):
        raise TypeError("cfg and summary must be mappings")
    _check_config(cfg)
    out_dir = Path(out)
    present = [path.name for path in (out_dir / REPORT, out_dir / LOGO_SVG) if path.exists()]
    if present:
        raise FileExistsError(f"refusing to overwrite existing results: {', '.join(present)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    text = build_report(cfg, summary, out_dir)
    _copy_logo_svg(out_dir)
    (out_dir / REPORT).write_text(text, encoding="utf-8")


def build_report(cfg: Mapping[str, Any], summary: Mapping[str, Any], out_dir: Path | None = None) -> str:
    blocks = [
        f"![J4RVIS logo]({LOGO_SVG})",
        "# Milestone 1I: noise-response matching",
        "## Conclusion",
        _conclusion(cfg, summary),
        "## Decision intervals",
        _intervals_section(cfg, summary),
        "## Interpretation branches",
        _branch_section(cfg, summary),
        "## Gates",
        _gates_section(cfg, summary),
        "## Signed, unsigned and reversal observables",
        _observables_section(cfg, summary),
        "## Response fit limits",
        _fit_section(cfg, summary),
        "## Moment limits",
        _bullets(_moment_limits(cfg)),
        "## Challenge curves",
        _curves_section(summary),
        "## Limits",
        _bullets(_limits(cfg)),
        "## Artifacts and replay",
        _artifacts_section(cfg, out_dir),
    ]
    return "\n\n".join(blocks) + "\n"


# --- configuration and access helpers -------------------------------------------------------------------------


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
        if not isinstance(current, Mapping):
            return None
        current = current.get(key)
    return current


def _ordered(mapping: Mapping[str, Any]) -> list[str]:
    keys = list(mapping.keys())
    return [key for key in MODELS if key in mapping] + [key for key in keys if key not in MODELS]


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, (bool, np.bool_)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _n(value: Any) -> str:
    return format(float(value), "g")


def _count(value: Any) -> str:
    number = int(value)
    return WORDS[number] if 0 <= number < len(WORDS) else str(number)


def _truth(value: Any) -> bool | None:
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    return None


def _text(value: Any, spec: str = ".4f") -> str:
    if value is None:
        return "missing"
    truth = _truth(value)
    if truth is not None:
        return "yes" if truth else "no"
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


def _flag(value: Any) -> str:
    truth = _truth(value)
    if truth is None:
        return "missing" if value is None else _text(value)
    return "yes" if truth else "no"


def _reasons(value: Any) -> str:
    if value is None:
        return "none recorded"
    if isinstance(value, str):
        return value or "none recorded"
    if isinstance(value, Sequence):
        return "; ".join(str(item) for item in value) or "none recorded"
    return _text(value)


def _interval(item: Any, spec: str = ".4f") -> str:
    if item is None:
        return "unavailable"
    if not isinstance(item, Mapping):
        return "missing"
    mean, lower, upper = (_number(item.get(key)) for key in ("mean", "lower", "upper"))
    if mean is None or lower is None or upper is None:
        return "unavailable"
    return f"{mean:{spec}} [{lower:{spec}}, {upper:{spec}}]"


def _metric(value: Any, spec: str = ".4f") -> str:
    if isinstance(value, Mapping) and {"mean", "lower", "upper"} <= set(value):
        return _interval(value, spec)
    if value is None:
        return "unavailable"
    return _text(value, spec)


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    lines = ["| " + " | ".join(_cell(h) for h in headers) + " |"]
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(_cell(item) for item in row) + " |")
    return "\n".join(lines)


def _captioned(number: int, title: str, headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    return f"**Table {number}. {title}**\n\n" + _table(headers, rows)


def _bullets(items: Sequence[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _span(window: Any, cfg: Mapping[str, Any], name: str) -> str:
    first, last = _get(window, "first"), _get(window, "last")
    if first is None or last is None:
        first, last = cfg["challenge"]["primary_inclusive" if name == "primary" else "benchmark_inclusive"]
    return f"steps {first} to {last}"


def _verdict(decision: Any) -> str:
    if not isinstance(decision, str) or not decision.strip():
        return "missing"
    text = " ".join(decision.lower().split())
    return text if text in DECISIONS else "other"


def _consistency(verdict: str, valid: Any) -> str:
    if verdict in ("missing", "other"):
        return "no frozen decision to check"
    truth = _truth(valid)
    if truth is None:
        return "validity flag not reported; a decision that reads a result needs review"
    if truth and verdict == "inconclusive due to validity":
        return "flags disagree: valid yes but decision inconclusive; review before reading"
    if not truth and verdict in DECIDED:
        return "flags disagree: valid no but decision reads a result; review before reading"
    return "consistent"


def _model_flags(summary: Mapping[str, Any], section: str) -> str:
    models = _get(summary, section, "models")
    if not isinstance(models, Mapping) or not models:
        return "not reported"
    return ", ".join(
        f"{LABELS.get(key, key).lower()} {_flag(_get(models[key], 'valid'))}" for key in _ordered(models)
    )


def _array(values: Any) -> np.ndarray | None:
    if isinstance(values, np.ndarray):
        values = values.tolist()
    if not isinstance(values, Sequence) or isinstance(values, str):
        return None
    try:
        return np.array([np.nan if v is None else float(v) for v in values], dtype=float)
    except (TypeError, ValueError):
        return None


# --- frozen readings -------------------------------------------------------------------------------------------


def _branch(original: str, matched: str) -> str:
    if matched in ("candidate higher", "candidate lower"):
        direction = "lower" if matched == "candidate lower" else "higher"
        return (
            f"After matching, the candidate is {direction} than the matched circle by a valid meaningful difference. "
            "The three matched local responses did not suffice under this design. This does not identify the "
            "feedback loop as the cause."
        )
    if matched == "equivalent":
        if original == "candidate lower":
            return (
                "The original contrast is meaningfully negative and the matched contrast is equivalent. Joint local "
                "matching is sufficient to reproduce the measured signed alignment under this design."
            )
        return (
            "The matched contrast is equivalent, but the original difference is not confirmed as meaningfully "
            "negative. This reports equivalence without claiming closure of a replicated gap."
        )
    if matched == "inconclusive due to validity":
        return (
            "The matched comparison is inconclusive due to validity. A failed match prevents reading a retention "
            "difference as survival after matching."
        )
    if matched == "unresolved":
        return (
            "The matched contrast is unresolved. Valid data meet neither rule, so no conclusion about retention after "
            "matching follows."
        )
    return (
        "The matched decision is missing or outside the frozen set, so no branch applies after matching. The labels "
        "are shown verbatim."
    )


# --- sections --------------------------------------------------------------------------------------------------


def _conclusion(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    windows = _get(summary, "windows")
    primary = _get(windows, "primary")
    if primary is None:
        lead = "The runner reported no primary window, so no main reading is made."
    else:
        lead = _branch(
            _verdict(_get(primary, "contrasts", "original", "decision")),
            _verdict(_get(primary, "contrasts", "matched", "decision")),
        )
    lines = []
    for name in WINDOWS:
        window = _get(windows, name)
        original = _get(window, "contrasts", "original", "decision")
        matched = _get(window, "contrasts", "matched", "decision")
        lines.append(
            f"{WINDOW_LABELS[name]} window, {_span(window, cfg, name)}: original contrast `{_text(original)}`; "
            f"matched contrast `{_text(matched)}`."
        )
    return "\n\n".join(
        [
            f"**Main reading, primary window.** {lead}",
            _bullets(lines),
            "Gate flags as reported. Response fit valid: "
            f"{_flag(_get(summary, 'response', 'valid'))}. Natural validation: {_model_flags(summary, 'natural')}. "
            f"Challenge: {_model_flags(summary, 'challenge')}.",
            "Table 3 gives the reading and validity reasons for each control and window. The decision labels are the "
            "runner's. This report maps them to their frozen meaning and does not recompute them.",
        ]
    )


def _intervals_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    inference, challenge = cfg["inference"], cfg["challenge"]
    tail = inference["family_alpha"] / (2 * inference["interval_count"])
    eligible = _n(challenge["minimum_eligible_fraction_each_block"])
    amplitude_limit = _n(challenge["maximum_amplitude_error_upper_bound"])
    rows = []
    for name in WINDOWS:
        window = _get(summary, "windows", name)
        span = f"{WINDOW_LABELS[name]}, {_span(window, cfg, name)}"
        rows.append([span, "Candidate mean signed alignment", _interval(_get(window, "candidate")),
                     f"Candidate eligibility at least {eligible} in each block"])
        for control in CONTROLS:
            rows.append([
                span,
                f"Candidate minus {LABELS[control].lower()}, signed alignment",
                _interval(_get(window, "contrasts", control, "interval")),
                f"Joint eligibility at least {eligible} in each block",
            ])
        for key in MODELS:
            rows.append([span, f"Amplitude error, {LABELS[key].lower()}",
                         _interval(_get(window, "amplitude", key)),
                         f"Adjusted upper bound below {amplitude_limit}"])
        rows.append([span, "Minimum candidate eligibility over blocks",
                     _text(_get(window, "min_candidate_eligible")), f"At least {eligible}"])
    intro = (
        f"The family has {_count(inference['interval_count'])} two-sided percentile intervals: in each decision "
        "window, the candidate mean, two candidate-minus-control contrasts and three amplitude-error means. They come "
        f"from {_n(inference['bootstrap_resamples'])} paired block-bootstrap resamples over "
        f"{_n(challenge['blocks'])} blocks, at quantiles {tail:.6f} and {1 - tail:.6f} by linear interpolation. An "
        "unavailable interval stays in the family and is shown as unavailable. The minimum eligibility row is a gate, "
        "not a family member."
    )
    return "\n\n".join([
        intro,
        _captioned(1, "Decision intervals, primary and benchmark windows",
                   ["Window", "Quantity", "Estimate [lower, upper]", "Gate"], rows),
    ])


def _rule_rows(cfg: Mapping[str, Any]) -> list[list[str]]:
    challenge, inference, response = cfg["challenge"], cfg["inference"], cfg["response_fit"]
    difference, equivalence = _n(inference["difference_margin"]), _n(inference["equivalence_margin"])
    return [
        ["Eligible phase sample",
         f"Branch and shadow radii both at least {_n(challenge['minimum_phase_radius_relative'])} R̄"],
        ["Block eligibility",
         f"At least {_n(challenge['minimum_eligible_fraction_each_block'])} in each block, for the candidate and each joint mask"],
        ["Amplitude gate",
         f"Each involved model's adjusted upper bound below {_n(challenge['maximum_amplitude_error_upper_bound'])}"],
        ["Clamp gate (matched circle)",
         f"At most {_n(response['maximum_clamp_fraction_per_run'])} of transitions in each block and each validation run"],
        ["Meaningful difference",
         f"Interval wholly above +{difference} or wholly below -{difference}; the direction is reported"],
        ["Equivalent", f"Interval strictly inside (-{equivalence}, +{equivalence})"],
        ["Unresolved", "Valid data satisfy neither the difference rule nor the equivalence rule"],
        ["Inconclusive due to validity",
         "A reference, numerical, support, observability, amplitude, response or clamp gate failed or is unavailable"],
        ["Main inference", "Late candidate-versus-matched comparison in the primary window; the benchmark window is a "
         "second decision window"],
    ]


def _branch_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    windows = _get(summary, "windows")
    rows, lines = [], []
    for name in WINDOWS:
        window = _get(windows, name)
        original = _verdict(_get(window, "contrasts", "original", "decision"))
        matched = _verdict(_get(window, "contrasts", "matched", "decision"))
        lines.append(f"**{WINDOW_LABELS[name]} window ({_span(window, cfg, name)}).** {_branch(original, matched)}")
        for control in CONTROLS:
            contrast = _get(window, "contrasts", control)
            decision = _get(contrast, "decision")
            verdict = _verdict(decision)
            valid = _get(contrast, "valid")
            rows.append([
                f"{WINDOW_LABELS[name]}, {_span(window, cfg, name)}",
                LABELS[control],
                f"`{_text(decision)}`",
                SHORT[verdict],
                _flag(valid),
                _text(_get(contrast, "min_joint_eligible")),
                _reasons(_get(contrast, "reasons")),
                _consistency(verdict, valid),
            ])
    eligible = _n(cfg["challenge"]["minimum_eligible_fraction_each_block"])
    rules = _captioned(2, "Frozen decision rules", ["Criterion", "Rule"], _rule_rows(cfg))
    decisions = _captioned(
        3,
        "Decisions, reading and validity by window and control",
        ["Window", "Control", "Runner decision", "Reading", "Valid", f"Minimum joint eligibility (at least {eligible})",
         "Reasons recorded", "Flag check"],
        rows,
    )
    note = (
        "Each control is read separately. An invalid matched fit does not invalidate the original contrast when the "
        "original's own gates pass. A precision failure applies to every comparison that uses the failing model."
    )
    return "\n\n".join([rules, decisions, *lines, note])


def _gates_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    intro = (
        "Each row gives the runner's value, the configured threshold and the runner's validity flag. The report does "
        "not recompute flags. A missing flag is an unavailable gate, which the frozen rules count as inconclusive due "
        "to validity for any comparison it applies to. A response or clamp failure applies to the matched contrast "
        "only. Original-circle response errors are descriptive: the protocol does not use them as a validity gate."
    )
    return "\n\n".join([
        intro,
        _response_table(cfg, summary),
        _natural_table(cfg, summary),
        _challenge_table(cfg, summary),
        _precision_table(cfg, summary),
    ])


def _probe_clamps(entry: Any) -> str:
    probe = _get(entry, "probe_clamps")
    if not isinstance(probe, Mapping):
        return "missing"
    parts = []
    for stage in ("fit", "validation"):
        item = probe.get(stage)
        if not isinstance(item, Mapping):
            parts.append(f"{stage} missing")
            continue
        parts.append(
            f"{stage}: any {_flag(item.get('any'))}, steps {_text(item.get('steps'))}, "
            f"clipped {_text(item.get('clipped'))}, floored {_text(item.get('floored'))}"
        )
    return "; ".join(parts)


def _response_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    rf = cfg["response_fit"]
    rmse = _n(rf["maximum_relative_rmse"])
    arrival = _n(rf["minimum_probe_arrival_radius_relative"])
    rows = []
    for key in CONTROLS:
        entry = _get(summary, "response", "per_model", key)
        errors = _get(entry, "relative_errors")
        rows.append([
            LABELS[key],
            _text(_get(errors, "twist")),
            _text(_get(errors, "angular")),
            _text(_get(errors, "radial")),
            _text(_get(entry, "minimum_arrival_radius")),
            _probe_clamps(entry),
        ])
    headers = [
        "Circle",
        f"Twist error (at most {rmse})",
        f"Angular response error (at most {rmse})",
        f"Radial response error (at most {rmse})",
        f"Minimum probe arrival radius, over R̄ (at least {arrival})",
        "Probe clamps, fit and validation (matched circle: none allowed)",
    ]
    head = (
        f"Response fit valid, as reported: {_flag(_get(summary, 'response', 'valid'))}. Named gates, as reported: "
        f"{_text(_get(summary, 'response', 'gates'))}."
    )
    return head + "\n\n" + _captioned(4, "Response gates, pooled over fit and validation probes", headers, rows)


def _natural_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    nv = cfg["natural_validation"]
    band_low, band_high = nv["radius_band_relative"]
    rows = []
    for key in MODELS:
        entry = _get(summary, "natural", "models", key)
        rows.append([
            LABELS[key],
            _text(_get(entry, "rms"), ".5f"),
            _text(_get(entry, "relative_rms_error")),
            _text(_get(entry, "band_fraction")),
            _text(_get(entry, "max_clamp_fraction")),
            _flag(_get(entry, "valid")),
            _reasons(_get(entry, "reasons")),
        ])
    headers = [
        "Circle",
        "Pooled raw modal RMS",
        f"Relative RMS error to candidate (at most {_n(nv['relative_rms_error_maximum'])})",
        f"Retained radii in [{_n(band_low)}, {_n(band_high)}] R̄ (at least {_n(nv['minimum_band_fraction'])})",
        f"Max clamp fraction (at most {_n(cfg['response_fit']['maximum_clamp_fraction_per_run'])}; matched circle)",
        "Valid",
        "Reasons",
    ]
    head = (
        f"Natural validation: {_n(nv['runs'])} independent runs, discarding {_n(nv['burn'])} transitions and retaining "
        f"{_n(nv['samples'])}. Innovations unique, as reported: {_flag(_get(summary, 'natural', 'unique'))}."
    )
    return head + "\n\n" + _captioned(5, "Natural validation gates", headers, rows)


def _challenge_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    challenge = cfg["challenge"]
    clamp = _n(cfg["response_fit"]["maximum_clamp_fraction_per_run"])
    rows = []
    for key in MODELS:
        entry = _get(summary, "challenge", "models", key)
        rows.append([
            LABELS[key],
            _flag(_get(entry, "finite")),
            _flag(_get(entry, "kick")),
            _flag(_get(entry, "zero_kick")),
            _text(_get(entry, "max_clamp_fraction")),
            _flag(_get(entry, "valid")),
            _reasons(_get(entry, "reasons")),
        ])
    headers = [
        "Circle",
        "Finite",
        "Kick check",
        "Zero-kick check",
        f"Max clamp fraction (at most {clamp})",
        "Valid",
        "Reasons",
    ]
    head = (
        f"Challenge: {_n(challenge['blocks'])} blocks, {_n(challenge['phases'])} phases, {_n(challenge['steps'])} "
        f"steps, kick {_n(challenge['kick_rad'])} rad. Innovations unique, as reported: "
        f"{_flag(_get(summary, 'challenge', 'unique'))}."
    )
    return head + "\n\n" + _captioned(6, "Challenge checks", headers, rows)


def _precision_table(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    tolerance = _n(cfg["precision"]["state_absolute_tolerance"])
    rows = []
    for key in MODELS:
        precision = _get(summary, "challenge", "models", key, "precision")
        rows.append([
            LABELS[key],
            _flag(_get(precision, "valid")),
            _text(_get(precision, "state_max"), ".3g"),
            _flag(_get(precision, "eligible_equal")),
            _flag(_get(precision, "clamp_equal")),
        ])
    headers = [
        "Circle",
        "Precision valid",
        f"State max, absolute (at most {tolerance})",
        "Eligibility masks equal",
        "Clamp masks equal (where applicable)",
    ]
    return _captioned(7, "Precision replay of the first challenge block", headers, rows)


def _observables_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    kick = float(cfg["challenge"]["kick_rad"])
    persist = 1 - math.cos(kick)
    intro = (
        "Signed alignment is sin(sign·Δφ) divided by sin(kick), where sign is the kick direction. A branch that keeps "
        "the full kick offset reads 1. No retained offset reads 0. A reversed offset reads below 0. It is not a "
        "probability and does not alone measure synchronisation. Circular separation, 1 - cos(Δφ), is unsigned: it "
        f"cannot tell a persisting offset from a reversed one. For a persisting kick of {_n(kick)} rad it reads "
        f"{persist:.4f}. Signed-offset reversals are the fraction of eligible samples with sign·wrap(Δφ) < 0. The "
        "principal-angle reversal statistic counts wraps of the principal angle, so it is reported separately and is "
        "not a count of continuous crossings. Absolute raw-radius error divided by R̄ uses every sample, including "
        "phases excluded by eligibility. Descriptive windows never enter a decision."
    )
    rows: list[list[str]] = []
    for name in WINDOWS:
        window = _get(summary, "windows", name)
        rows += _metric_rows(f"{WINDOW_LABELS[name]}, {_span(window, cfg, name)}", _get(window, "models"))
    descriptive = _get(summary, "descriptive")
    if isinstance(descriptive, Sequence) and not isinstance(descriptive, str):
        for item in descriptive:
            if isinstance(item, Mapping):
                span = f"Descriptive, steps {_text(item.get('first'))} to {_text(item.get('last'))}"
                rows += _metric_rows(span, item.get("models"))
    if not rows:
        return intro + "\n\nNo observables were reported."
    headers = [
        "Window",
        "Circle",
        "Signed alignment",
        "Circular separation",
        "Reversals",
        "Eligibility",
        "Absolute raw-radius error / R̄",
    ]
    return intro + "\n\n" + _captioned(8, "Signed, unsigned and reversal observables", headers, rows)


def _metric_rows(span: str, models: Any) -> list[list[str]]:
    if not isinstance(models, Mapping):
        return []
    return [
        [
            span,
            LABELS.get(key, key),
            _metric(_get(models[key], "alignment")),
            _metric(_get(models[key], "circular")),
            _metric(_get(models[key], "reversals")),
            _metric(_get(models[key], "eligibility")),
            _metric(_get(models[key], "amplitude")),
        ]
        for key in _ordered(models)
    ]


def _basis(harmonics: int) -> list[str]:
    terms = ["1"]
    for k in range(1, harmonics + 1):
        phase = "φ" if k == 1 else f"{k}φ"
        terms += [f"cos {phase}", f"sin {phase}"]
    return terms


def _fit_section(cfg: Mapping[str, Any], summary: Mapping[str, Any]) -> str:
    rf, candidate = cfg["response_fit"], cfg["candidate"]
    harmonics = int(rf["harmonics"])
    basis = _basis(harmonics)
    fit_radii = ", ".join(_n(x) for x in rf["fit_relative_radii"])
    validation_radii = ", ".join(_n(x) for x in rf["validation_relative_radii"])
    clip_low, clip_high = rf["amplitude_argument_clip"]
    rows = [
        ["Candidate parameters",
         f"g {_n(candidate['g'])}, b {_n(candidate['b'])}, alpha {_n(candidate['alpha'])}; sigma "
         f"{_n(candidate['sigma'])} scales each standardised innovation"],
        ["Fit probe grid",
         f"{_n(rf['phases_per_split'])} phases by {_count(len(rf['fit_relative_radii']))} radii "
         f"({fit_radii}) by {_count(len(rf['fit_innovations']))} innovations; twist is fitted once per phase and radius from unforced probes"],
        ["Validation grid",
         f"{_n(rf['phases_per_split'])} phase midpoints shifted {_n(rf['validation_phase_shift_in_cells'])} cells by "
         f"{_count(len(rf['validation_relative_radii']))} radii ({validation_radii}) by "
         f"{_count(len(rf['validation_innovations']))} innovations"],
        ["Basis", f"{_count(len(basis))} terms per profile: {', '.join(basis)}"],
        ["Harmonics", _count(harmonics)],
        ["Gate thresholds",
         f"Target relative error at most {_n(rf['maximum_relative_rmse'])}; probe arrival radius at least "
         f"{_n(rf['minimum_probe_arrival_radius_relative'])} R̄"],
        ["Clip and floor", f"Offset clipped to [{_n(clip_low)}, {_n(clip_high)}]; radius floored at "
         f"{_n(rf['radius_floor_relative'])} R̄"],
        ["Clamp limit", f"At most {_n(rf['maximum_clamp_fraction_per_run'])} of transitions per run"],
    ]
    parts = [
        "Each profile is a fixed-basis Fourier fit. Twist is one profile. Angular and radial responses are three "
        "profiles each: the ξ term A, the d·ξ term B and the ξ² term C. Coefficient arrays are not rendered from the "
        "summary here; the archives under Artifacts hold them.",
        _captioned(9, "Fit design and thresholds, from the configuration", ["Quantity", "Value"], rows),
        _bullets(_fit_limits(cfg)),
    ]
    extras = _extra_entries(summary)
    if extras:
        parts.append(_bullets(extras))
    return "\n\n".join(parts)


def _extra_entries(summary: Mapping[str, Any]) -> list[str]:
    response = _get(summary, "response")
    lines: list[str] = []
    if not isinstance(response, Mapping):
        return lines
    top = {key: value for key, value in response.items() if key not in RESPONSE_KEYS}
    if top:
        lines.append("Other response entries, as reported: " + _text(top, ".4g") + ".")
    for key in CONTROLS:
        entry = _get(response, "per_model", key)
        if isinstance(entry, Mapping):
            extra = {name: value for name, value in entry.items() if name not in MODEL_KEYS}
            if extra:
                lines.append(f"{LABELS[key]} other entries, as reported: {_text(extra, '.4g')}.")
    return lines


def _curves_section(summary: Mapping[str, Any]) -> str:
    curves = _get(summary, "challenge", "curves")
    if not isinstance(curves, Mapping) or not curves:
        return "No challenge curves were reported."
    rows = []
    for key in _ordered(curves):
        metrics = curves[key]
        if not isinstance(metrics, Mapping):
            continue
        for metric, values in metrics.items():
            array = _array(values)
            rows.append([
                LABELS.get(key, key),
                str(metric),
                "unreadable" if array is None else str(array.size),
                "unreadable" if array is None else str(int(np.isfinite(array).sum())),
            ])
    if not rows:
        return "No challenge curves were reported."
    intro = (
        "Curves are archived in full in the summary. The counts show coverage only: points and finite points along "
        "the challenge step axis. Window statistics come from the block-level windows, not from these curves."
    )
    return intro + "\n\n" + _captioned(10, "Challenge curve coverage", ["Circle", "Metric", "Points", "Finite points"], rows)


def _fit_limits(cfg: Mapping[str, Any]) -> list[str]:
    rf = cfg["response_fit"]
    clip_low, clip_high = rf["amplitude_argument_clip"]
    return [
        "The probes are one-step and local, covering the listed phases, offsets and standardised inputs only. "
        "Responses outside that grid are not fitted.",
        f"The profiles are fixed Fourier series with {_count(rf['harmonics'])} harmonics. Twist is linear in the "
        "offset. The input response is ξ[A(φ) + d·B(φ)] + ξ²C(φ), so offset and input couple only through B.",
        "Validation uses phase midpoints shifted by the configured cell offset, and radii and innovations the fit did "
        "not use. The gates are the pooled target errors.",
        f"Matched steps clip the offset to [{_n(clip_low)}, {_n(clip_high)}] and floor the arriving radius at "
        f"{_n(rf['radius_floor_relative'])} R̄. The phase of an off-circle start can change through twist.",
    ]


def _moment_limits(cfg: Mapping[str, Any]) -> list[str]:
    blocks = _n(cfg["challenge"]["blocks"])
    return [
        "Natural matching uses the pooled raw modal RMS, a second moment, and a band fraction for shape. Neither "
        "matches spectra, full radial distributions or innovation-to-state coupling.",
        f"Each interval resamples the {blocks} blocks as independent units. A window mean describes the block "
        "averages, not a single phase or the spread across phases.",
        "Signed alignment is a first moment of signed offsets. A mean near zero can come from balanced reversals or "
        "from no retained offset. Circular separation and the reversal fraction are needed to tell those cases apart.",
        "Circular separation is unsigned and cannot tell a persisting offset from a reversed one. The principal-angle "
        "reversal statistic counts wraps, not continuous crossings.",
        "Amplitude error uses all samples, including phase observations excluded from eligibility. It is a radial "
        "moment and is not conditioned on the phase result.",
        "Eligibility depends on both radii. Contrasts use joint masks, so a contrast can rest on fewer phase samples "
        "than either member's own summary.",
    ]


def _limits(cfg: Mapping[str, Any]) -> list[str]:
    kick = _n(cfg["challenge"]["kick_rad"])
    sigma = _n(cfg["candidate"]["sigma"])
    benchmark = cfg["challenge"]["benchmark_inclusive"]
    return [
        f"The design fixes one noise level (sigma {sigma}), kicks of plus or minus {kick} rad and a finite window "
        "per decision. Results concern this control family and these conditions only.",
        "The protocol has no fourth arm. The twist effect is not separately identified from the input-response effect, "
        "so the matched circle does not attribute a difference to either one alone.",
        "A valid meaningful difference after matching shows the three matched local responses did not suffice under "
        "this design. It does not identify the feedback loop as the cause.",
        "Equivalence on signed alignment does not establish identical phase behaviour at every angle, multi-step "
        "response or permanent phase memory.",
        f"Steps {benchmark[0]} to {benchmark[1]} form a distinct benchmark decision window. Its result is reported "
        "beside the primary window and does not replace it.",
        "The 1H result, a late candidate-minus-circle contrast of -0.335 (adjusted interval [-0.408, -0.261]) and a "
        "one-step angular-response mismatch of 23.9%, is historical context. It does not enter 1I inference.",
        "A matched-fit failure does not invalidate the original contrast when that contrast's own gates pass. Failed "
        "or unavailable gates are reported as such.",
    ]


def _artifacts_section(cfg: Mapping[str, Any], out_dir: Path | None) -> str:
    lines: list[str] = []
    if out_dir is not None:
        for name, note in ARTIFACTS:
            state = "present" if (out_dir / name).exists() else "not present when this report was written"
            lines.append(f"- `{name}`: {note}; {state}.")
        archives = sorted(path.name for path in out_dir.glob("*.npz"))
        listed = ", ".join(f"`{name}`" for name in archives) if archives else "none present when this report was written"
        lines.append(f"- Archives with replay arrays: {listed}.")
    lines.append(f"- Logo copy `{LOGO_SVG}`.")
    digests = _get(cfg, "reference", "sha256")
    digest_text = "; ".join(f"`{name}` `{digest}`" for name, digest in digests.items())
    lines.append(
        f"- Configured SHA-256 values, which the runner verifies before use: 1H summary "
        f"`{cfg['original_circle']['sha256']}`; {digest_text}."
    )
    lines.append(
        f"Replay into a new directory: `{REPLAY}`. The runner refuses to overwrite earlier results, and this report "
        f"refuses to overwrite `{REPORT}`."
    )
    lines.append(f"Historical context only, not 1I inference: `{HISTORICAL}`.")
    return "\n".join(lines)
