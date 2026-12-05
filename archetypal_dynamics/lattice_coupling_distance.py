"""Evaluate the activity-matched coupling contrast at three axial displacements."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

from . import lattice_coupling_intervention as intervention
from . import lattice_discovery as discovery
from . import lattice_discovery_metrics as metrics

STUDY = discovery.STUDY / "coupling-distance"
CONFIG = STUDY / "config.json"
PROTOCOL = STUDY / "protocol.md"
ARMS = ("full", "matched")


def spatial_scores(fields, config):
    scores = metrics.evaluate(fields, config, None)
    sites = config["side"] ** 2
    counts = fields.sum(axis=(1, 2))
    expected_overlap, _ = metrics.spatial_null(counts, sites)
    null_covariance = float((expected_overlap - (counts / sites) ** 2).mean())
    for score in scores.values():
        score["excess"] = score["score"] - null_covariance
    return scores


def validate_statistic(parent, config, archive):
    # From (0,0), (0,1) is one step, (0,7) is two via wrapping and
    # (4,0) is four vertically. Site (0,3) adds a pair at two and four.
    field = np.zeros((1, 9, 9), dtype=bool)
    field[0, (0, 0, 0, 4, 0), (0, 1, 7, 0, 3)] = True
    expected = (1, 2, 2)
    toy_config = {**config, "side": 9, "sampling": {"windows": 1}}
    scores = spatial_scores(field, toy_config)
    for distance, count in zip(config["spatial_displacements"], expected, strict=True):
        np.testing.assert_array_equal(metrics.spatial_overlaps(field, distance), [count])
        score = scores[f"spatial:{distance}"]
        np.testing.assert_allclose(score["score"], count / 162 - (5 / 81) ** 2)
        np.testing.assert_allclose(score["excess"], count / 162 - 5 * 4 / (81 * 80))

    path = discovery.STUDY / "results/confirmation-records.json.gz"
    raw = gzip.decompress(path.read_bytes())
    manifest = discovery.read_json(discovery.STUDY / "results/confirmation.json")
    if hashlib.sha256(raw).hexdigest() != manifest["confirmation_sha256"]:
        raise ValueError(f"Confirmation record hash mismatch at {path}")
    records = json.loads(raw)
    for record in records:
        path = archive / record["active_fields"]
        if discovery.digest(path) != record["active_fields_sha256"]:
            raise ValueError(f"Reference field hash mismatch at {path}")
        with np.load(path, allow_pickle=False) as packed:
            fields = np.unpackbits(packed["active_bits"], axis=1).reshape(
                -1, parent["side"], parent["side"]
            ).astype(bool)
        expected_score = record["scores"]["spatial:1"]
        original = metrics.evaluate(fields, parent, None, "spatial:1")["spatial:1"]
        candidate = spatial_scores(fields, config)["spatial:1"]
        if original != expected_score or any(candidate[key] != value for key, value in original.items()):
            raise ValueError(f"Distance-1 record mismatch at {path}")
    return {"toy_side": 9, "toy_pairs": list(expected), "distance_1_archives_verified": len(records)}


def evaluate_run(job):
    binary, config, arm, family, seed = job
    fields = discovery.simulate(binary, config, family, seed)
    return {
        "arm": arm, "family": family, "seed": seed, "activity": float(fields.mean()),
        "scores": spatial_scores(fields, config),
        "fields_sha256": hashlib.sha256(np.packbits(fields).tobytes()).hexdigest(),
    }


def evaluate(binary, config, settings, drive, workers):
    schedule = settings["evaluation"]
    matched = intervention.with_rates(config, drive, 0)
    jobs = [
        (binary, model, arm, family, schedule["seed_bases"][arm]
         + settings["family_seed_offset"] * index + i)
        for arm, model in (("full", config), ("matched", matched))
        for index, family in enumerate(config["starts"])
        for i in range(schedule["runs_per_arm_family"])
    ]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(evaluate_run, jobs))


def bootstrap_difference(a, b, resamples, rng):
    a_indices = rng.integers(0, len(a), (resamples, len(a)))
    b_indices = rng.integers(0, len(b), (resamples, len(b)))
    return a[a_indices].mean(axis=1) - b[b_indices].mean(axis=1)


def summarize(records, families, settings):
    distances = settings["distances"]
    names = [f"spatial:{d}" for d in distances]
    activity_settings = settings["activity_match"]
    effect_settings = settings["effect"]
    activity_rng = np.random.default_rng(activity_settings["seed"])
    effect_rng = np.random.default_rng(effect_settings["seed"])
    activity_tail = (1 - activity_settings["interval_coverage"]) / 2
    effect_tail = effect_settings["familywise_alpha"] / (2 * len(families) * len(names))
    n = settings["evaluation"]["runs_per_arm_family"]
    results = {}
    for family in families:
        groups = {arm: [r for r in records if r["family"] == family and r["arm"] == arm]
                  for arm in ARMS}
        if any(len(group) != n for group in groups.values()):
            raise ValueError(f"Incomplete evaluation cohort for {family}")
        activity = [np.array([r["activity"] for r in groups[arm]]) for arm in ARMS]
        activity_boot = bootstrap_difference(*activity, activity_settings["resamples"], activity_rng)
        activity_ci = np.quantile(activity_boot, [activity_tail, 1 - activity_tail]).tolist()
        difference = float(activity[0].mean() - activity[1].mean())
        tolerance = activity_settings["tolerance"]
        values = [
            np.array([[r["scores"][name]["excess"] for name in names] for r in groups[arm]])
            for arm in ARMS
        ]
        effects = values[0].mean(axis=0) - values[1].mean(axis=0)
        effect_boot = bootstrap_difference(*values, effect_settings["resamples"], effect_rng)
        intervals = np.quantile(effect_boot, [effect_tail, 1 - effect_tail], axis=0).T
        rows = {}
        for i, name in enumerate(names):
            rows[str(distances[i])] = {
                **{
                    arm: {
                        "mean_excess": float(values[j][:, i].mean()),
                        "mean_covariance": float(np.mean([r["scores"][name]["score"] for r in groups[arm]])),
                        "recognized": sum(r["scores"][name]["recognized"] for r in groups[arm]),
                        "n": n,
                    }
                    for j, arm in enumerate(ARMS)
                },
                "full_minus_matched": float(effects[i]),
                "simultaneous_interval": intervals[i].tolist(),
            }
        results[family] = {
            "activity": {arm: float(data.mean()) for arm, data in zip(ARMS, activity, strict=True)},
            "full_minus_matched_activity": difference,
            "activity_interval_97_5": activity_ci,
            "activity_match": abs(difference) <= tolerance and
                              activity_ci[0] >= -tolerance and activity_ci[1] <= tolerance,
            "distances": rows,
        }
    return results


def plot(path, families):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    fig = Figure(figsize=(9, 6.4), layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplots(2, len(families), sharex=True, sharey="row")
    for column, (family, result) in enumerate(families.items()):
        rows = result["distances"]
        distances = list(map(int, rows))
        means, contrasts = axes[:, column]
        means.set_title({"bernoulli": "Bernoulli", "fixed_count": "Fixed count"}[family])
        for arm, label in (("full", "Full model"), ("matched", "Matched uncoupled")):
            means.plot(distances, [row[arm]["mean_excess"] for row in rows.values()],
                       marker="o", label=label)
        estimates = np.array([row["full_minus_matched"] for row in rows.values()])
        bounds = np.array([row["simultaneous_interval"] for row in rows.values()])
        contrasts.plot(distances, estimates, "o", color="tab:purple", zorder=3)
        contrasts.vlines(distances, bounds[:, 0], bounds[:, 1], color="tab:purple", linewidth=3)
        contrasts.set(xticks=distances, xlabel="Axial displacement (sites)")
        for ax in (means, contrasts):
            ax.axhline(0, color="0.55", linewidth=0.8)
            ax.grid(axis="y", alpha=0.25)
    axes[0, 0].set_ylabel("Excess joint-active probability")
    axes[1, 0].set_ylabel("Full − matched\nApprox. 95% simultaneous intervals")
    axes[0, 0].legend()
    fig.savefig(path, dpi=170)


def committed_sources(commit, parent_path, parent):
    paths = (PROTOCOL, CONFIG, parent_path, Path(__file__), Path(intervention.__file__),
             Path(discovery.__file__), Path(metrics.__file__), Path(parent["simulator"]),
             Path("uv.lock"))
    hashes = {}
    for path in paths:
        relative = path.resolve().relative_to(Path.cwd())
        blob = subprocess.check_output(["git", "show", f"{commit}:{relative}"])
        digest = discovery.digest(path)
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError(f"Working file differs from frozen commit: {relative}")
        hashes[str(relative)] = digest
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("calibrate", "evaluate"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freeze-commit", required=True)
    parser.add_argument("--reference-fields", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    settings = discovery.read_json(CONFIG)
    parent_path = Path(settings["parent_config"])
    parent = discovery.read_json(parent_path)
    config = {**parent, "spatial_displacements": settings["distances"], "temporal_lags": []}
    config["recognition"] = {**parent["recognition"], "null_quantile": settings["recognition"]["null_quantile"]}
    commit = subprocess.check_output(["git", "rev-parse", args.freeze_commit], text=True).strip()
    hashes = committed_sources(commit, parent_path, parent)
    out = args.out.resolve()
    binary = out / "lattice_pilot"
    if args.stage == "calibrate":
        if args.reference_fields is None:
            parser.error("calibrate requires --reference-fields")
        out.mkdir()
        validation = validate_statistic(parent, config, args.reference_fields)
        subprocess.run(["g++", "-std=c++20", "-O3", parent["simulator"], "-o", binary], check=True)
        calibration = settings["calibration"]
        records = intervention.run(binary, parent, [("calibration", calibration["seed_base"], parent)],
                                   calibration["runs_per_family"], args.workers)
        p = float(np.mean([record["activity"] for record in records]))
        if p >= 1 / 6:
            raise ValueError("No finite activity-matched drive")
        discovery.write_json(out / "calibration.json", {"records": records, "pooled_activity": p})
        discovery.write_json(out / "freeze.json", {
            "protocol_commit": commit, "source_hashes": hashes, "frozen_at_utc": datetime.now(UTC).isoformat(),
            "binary_sha256": discovery.digest(binary), "validation": validation,
            "calibration_sha256": discovery.digest(out / "calibration.json"), "matched_drive": p / (1 - 6 * p),
            "compiler": subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
            "numpy": np.__version__,
        })
        print(f"Calibration activity {p:.8f}, matched drive {p / (1 - 6 * p):.8f}", flush=True)
        return

    evaluation_dir = out / "evaluation"
    freeze = discovery.read_json(out / "freeze.json")
    if (freeze["protocol_commit"] != commit or freeze["source_hashes"] != hashes
            or freeze["binary_sha256"] != discovery.digest(binary)
            or freeze["calibration_sha256"] != discovery.digest(out / "calibration.json")
            or freeze["numpy"] != np.__version__):
        raise ValueError("Evaluation inputs differ from the calibration freeze")
    evaluation_dir.mkdir()
    records = evaluate(binary, config, settings, freeze["matched_drive"], args.workers)
    summaries = summarize(records, tuple(parent["starts"]), settings)
    discovery.write_json(evaluation_dir / "evaluation.json", {
        "freeze_sha256": discovery.digest(out / "freeze.json"),
        "families": summaries, "records": records,
    })
    plot(evaluation_dir / "coupling-distance.png", summaries)
    print(json.dumps(summaries, indent=2), flush=True)


if __name__ == "__main__":
    main()
