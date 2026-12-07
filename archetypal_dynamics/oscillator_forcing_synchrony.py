"""Test conditional growth and distant-start phase separation in the frozen 001L maps."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from . import decisive_rematch
from .oscillator_comparison import candidate_step


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/oscillator-forcing-synchrony"
MODELS = ("candidate", "revised")


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def drives(seed, count, steps):
    phases = []
    tapes = []
    for index in range(count):
        rng = np.random.default_rng([seed, index])
        phases.append(rng.integers(16) * np.pi / 8)
        tapes.append(rng.standard_normal((steps, 2)))
    return np.array(phases), np.array(tapes)


def inputs(common, independent, correlations):
    """Keep the marginal variance fixed, including exact endpoint copies."""
    return np.stack([r * common + np.sqrt(1 - r*r) * independent for r in correlations], axis=-1)


def model_step(model, name, z, innovation):
    if name == "candidate":
        return candidate_step(z, model.cfg["candidate"]["sigma"] * innovation, model.anchor, model.params)
    return model.circle_step(z, innovation)


def numerical_audit(model, name, cfg, dose):
    if np.finfo(np.longdouble).nmant <= np.finfo(np.float64).nmant:
        raise ValueError("Precision audit requires extended precision")
    phi, noise = drives(78123010, 4, 128)
    radius = model.anchor.ref.radius_at(phi) if name == "candidate" else model.radius
    z = np.stack([radius * np.exp(1j * phi)] * 2, axis=1)
    extended = z.astype(np.clongdouble)
    max_error = 0.0
    for xi in (dose * noise[:, :, :1]).transpose(1, 0, 2):
        z = model_step(model, name, z, xi)
        extended = model_step(model, name, extended, xi.astype(np.longdouble))
        if not np.array_equal(z[:, 0], z[:, 1]):
            raise ValueError("Identical shadow replay failed")
        max_error = max(max_error, float(np.abs(z - extended).max()))
    if max_error > cfg["precision_absolute"]:
        raise ValueError("Extended precision replay diverged")
    return max_error


def block_observations(model, name, phases, noise, dose, cfg):
    """Trace one shadow, nine finite branches and three rescaled neighbors per block."""
    correlations = cfg["correlations"]
    horizons = [h for h in cfg["horizons"] if h <= noise.shape[1]]
    window = cfg["terminal_window"]
    eps = model.radius * np.array(cfg["relative_radii"])
    n = len(phases)
    radius = model.anchor.ref.radius_at(phases) if name == "candidate" else model.radius
    distant_radius = model.anchor.ref.radius_at(phases + np.pi) if name == "candidate" else model.radius
    direction = np.exp(1j * phases)
    shadow = radius * direction
    group = np.stack([-distant_radius * direction, shadow * np.exp(-1j * model.angle),
                      shadow * np.exp(1j * model.angle)], axis=1)
    branches = np.tile(group, (1, len(correlations)))
    states = np.column_stack([shadow, branches, shadow[:, None] + 1j * direction[:, None] * eps])
    finite_end = 1 + branches.shape[1]
    growth = np.zeros((n, len(eps)))
    support = np.zeros(n)
    min_resolution = np.full(n, np.inf)
    terminal = np.zeros((n, len(correlations), 5))
    records = {}
    unit = np.finfo(float).eps
    for t in range(1, noise.shape[1] + 1):
        c, i = (dose * noise[:, t-1]).T
        mixed = inputs(c, i, correlations)
        repeated = np.repeat(mixed, group.shape[1], axis=1)
        xi = np.column_stack([c, repeated, np.broadcast_to(c[:, None], (n, len(eps)))])
        old_radii = np.abs(states[:, :finite_end])
        outside = ((np.abs(old_radii / model.radius - 1) > model.settings["support_diagnostic_offset_abs"])
                   | (np.abs(xi[:, :finite_end]) > model.settings["support_diagnostic_innovation_abs"]))
        support += outside.mean(axis=1)
        states = model_step(model, name, states, xi)
        if not np.isfinite(states).all():
            raise FloatingPointError("Nonfinite state")
        shadow = states[:, :1]
        displacement = states[:, finite_end:] - shadow
        length = np.abs(displacement)
        resolution = length / (unit * np.maximum(np.abs(shadow), model.radius))
        min_resolution = np.minimum(min_resolution, resolution.min(axis=1))
        if np.any(resolution <= 64):
            raise FloatingPointError("Local perturbation reached its numerical floor")
        if t > cfg["growth_burn"]:
            growth += np.log(length / eps)
        states[:, finite_end:] = shadow + eps * displacement / length
        if any(h - window < t <= h for h in horizons):
            finite = states[:, 1:finite_end].reshape(n, len(correlations), 3)
            ref = shadow[:, :, None]
            eligible = (np.abs(finite) >= model.floor) & (np.abs(ref) >= model.floor)
            delta = np.angle(finite * ref.conjugate())
            terminal[:, :, 0] += np.where(eligible[:, :, 0], 1 - np.cos(delta[:, :, 0]), 0)
            terminal[:, :, 1] += eligible[:, :, 0]
            signed = np.sin(delta[:, :, 1:]) * [-1, 1] / np.sin(model.angle)
            terminal[:, :, 2] += np.where(eligible[:, :, 1:], signed, 0).sum(axis=2)
            terminal[:, :, 3] += eligible[:, :, 1:].sum(axis=2)
            terminal[:, :, 4] += np.abs(finite[:, :, 0] - shadow) <= 64 * unit * np.maximum(np.abs(shadow), model.radius)
        if t in horizons:
            slope = growth / (t - cfg["growth_burn"])
            def divide(total, observed):
                return np.divide(total, observed, out=np.zeros_like(total), where=observed > 0)
            records[str(t)] = {
                "growth": slope.tolist(), "growth_signal_min_ulps": min_resolution.tolist(),
                "separation": divide(terminal[:, :, 0], terminal[:, :, 1]).tolist(),
                "distant_eligible": (terminal[:, :, 1] / window).tolist(),
                "alignment": divide(terminal[:, :, 2], terminal[:, :, 3]).tolist(),
                "kick_eligible": (terminal[:, :, 3] / (2 * window)).tolist(),
                "floor_fraction": (terminal[:, :, 4] / window).tolist(),
                "support_excursion": (support / t).tolist(),
            }
            terminal.fill(0)
    return records


def summarize(record, cfg, resamples):
    growth = np.array(record["growth"])
    separation = np.array(record["separation"])
    values = {"growth": growth[:, 1], "distant_contrast": separation[:, 0] - separation[:, -1]}
    summary = {k: float(v.mean()) for k, v in values.items()}
    size_error = float(np.ptp(growth, axis=1).max())
    minimum_eligible = min(np.min(record[k]) for k in ("distant_eligible", "kick_eligible"))
    excursion = np.mean(record["support_excursion"])
    summary.update(size_error=size_error, min_eligible=float(minimum_eligible), mean_excursion=float(excursion),
                   min_signal_ulps=float(np.min(record["growth_signal_min_ulps"])),
                   valid=bool(size_error <= cfg["size_agreement"] and minimum_eligible >= cfg["minimum_eligible"]
                              and excursion <= cfg["maximum_mean_support_excursion"]))
    for key in ("separation", "alignment", "floor_fraction"):
        summary[key] = np.mean(record[key], axis=0).tolist()
    if resamples is not None:
        for k, v in values.items():
            summary[k + "_interval"] = np.quantile(v[resamples].mean(axis=1), [.05/16, 1-.05/16]).tolist()
    return summary


def source_hashes(cfg):
    for filename, expected in cfg["source_pins"].items():
        if file_hash(Path(__file__).with_name(filename)) != expected:
            raise ValueError("Changed model source: " + filename)
    return {p.name: file_hash(p) for p in (Path(__file__), STUDY / "protocol.md", STUDY / "config.json")}


def stage_run(stage, discovery_path=None):
    cfg = json.loads((STUDY / "config.json").read_text())
    hashes = source_hashes(cfg)
    model = decisive_rematch.load_models(ROOT / "experiments/001l-oscillator-circle-rematch/protocol.md")
    validation, _ = decisive_rematch.probe_validation(model)
    if not validation["valid"]:
        raise ValueError("Frozen calibration gates failed")
    settings = cfg[stage]
    phases, noise = drives(settings["seed"], settings["blocks"], settings["steps"])
    result = {"stage": stage, "hashes": hashes, "seed": settings["seed"],
              "innovations_sha256": sha256(noise.tobytes()).hexdigest(),
              "doses": [], "selected": None}
    doses = cfg["doses"]
    resamples = None
    if stage == "confirmation":
        if discovery_path is None:
            raise ValueError("Confirmation requires a frozen discovery record")
        discovery = json.loads(discovery_path.read_text())
        if discovery["stage"] != "discovery" or discovery["hashes"] != hashes or discovery["selected"] not in doses[1:]:
            raise ValueError("No matching qualifying discovery")
        result["discovery_sha256"] = file_hash(discovery_path)
        result["selected"] = discovery["selected"]
        doses = [0, discovery["selected"]]
        resamples = np.random.default_rng([settings["seed"], 4294967295]).integers(
            len(phases), size=(cfg["bootstrap_replicates"], len(phases)))
    for dose in doses:
        cell = {"dose": dose, "models": {},
                "precision_error": {m: numerical_audit(model, m, cfg, dose) for m in MODELS}}
        passed = True
        for name in MODELS:
            records = block_observations(model, name, phases, noise, dose, cfg)
            summaries = {}
            for horizon, record in records.items():
                stats = summarize(record, cfg, resamples)
                if dose == 0:
                    same = all(np.ptp(record[k], axis=1).max() < 1e-12 for k in ("separation", "alignment"))
                    passed &= stats["valid"] and same and abs(stats["growth"]) <= cfg["zero_growth_tolerance"]
                elif stage == "discovery":
                    passed &= (stats["valid"] and stats["growth"] < -cfg["growth_margin"]
                               and stats["distant_contrast"] > cfg["separation_margin"])
                else:
                    passed &= (stats["valid"] and stats["growth_interval"][1] < -cfg["growth_margin"]
                               and stats["distant_contrast_interval"][0] > cfg["separation_margin"])
                summaries[horizon] = stats
            cell["models"][name] = {"summary": summaries, "records": records}
        cell["passed"] = bool(passed)
        result["doses"].append(cell)
    if stage == "discovery" and result["doses"][0]["passed"]:
        result["selected"] = next((c["dose"] for c in result["doses"][1:] if c["passed"]), None)
    if stage == "confirmation":
        result["confirmed"] = all(c["passed"] for c in result["doses"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("discovery", "confirmation"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--discovery", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output path")
    result = stage_run(args.stage, args.discovery)
    with args.out.open("x") as stream:
        json.dump(result, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
