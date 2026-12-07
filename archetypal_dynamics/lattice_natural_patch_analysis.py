"""Run-weighted natural-ending estimates and prespecified development gate."""

from collections import Counter

import numpy as np

from archetypal_dynamics.lattice_natural_patch_probe import independent_gain


def read_metrics(event, read, repeats, gain):
    states = np.array(read["states"])
    sizes = states.sum(axis=1)
    increment = np.array(read["increment"]) / (repeats * sizes)
    sham = np.array(read["sham_activations"]) / (repeats * sizes)
    sham_end_active = np.array(read["sham_end_active"]) / (repeats * np.r_[2304, sizes])
    baseline = states / sizes[:, None]
    independent = baseline @ gain
    metrics = {}
    for index, region in enumerate(("footprint", "ring")):
        own, control = index, index + 2
        intact, shuffled = increment[:, own] - increment[:, control]
        predicted = independent[own] - independent[control] if index == 0 else 0.0
        metrics[region] = {
            "intact": intact,
            "shuffled": shuffled,
            "intact_minus_shuffled": intact - shuffled,
            "independent": predicted,
            "intact_minus_independent": intact - predicted,
            "random_labels": intact * event["random_sign"],
            "intact_former": increment[0, own],
            "intact_control": increment[0, control],
            "checkpoint_refractory_former": baseline[own, 2],
            "checkpoint_refractory_control": baseline[control, 2],
            "checkpoint_active_former": baseline[own, 1],
            "checkpoint_active_control": baseline[control, 1],
            "reactivation_former": read["unforced_reactivation"][own],
            "reactivation_control": read["unforced_reactivation"][control],
            "sham_intact_former": sham[0, own],
            "sham_intact_control": sham[0, control],
            "sham_shuffle_minus_intact_former": sham[1, own] - sham[0, own],
            "sham_shuffle_minus_intact_control": sham[1, control] - sham[0, control],
            "sham_end_active_shuffle_minus_intact_former": (
                sham_end_active[1, own + 1] - sham_end_active[0, own + 1]
            ),
            "sham_end_active_shuffle_minus_intact_control": (
                sham_end_active[1, control + 1] - sham_end_active[0, control + 1]
            ),
            "sham_end_active_shuffle_minus_intact_lattice": sham_end_active[1, 0] - sham_end_active[0, 0],
        }
    return metrics


def average(rows):
    return {key: float(np.mean([row[key] for row in rows])) for key in rows[0]}


def match_quality(runs, kind):
    per_run = [[event["matches"][kind] for event in run["events"] if event["matches"][kind] is not None]
               for run in runs]
    match_counts = [len(matches) for matches in per_run]
    matched = [match for matches in per_run for match in matches]
    attempted = sum(len(run["events"]) for run in runs)
    return {
        "attempted": attempted,
        "matched": len(matched),
        "unmatched": attempted - len(matched),
        "zero_matched_runs": sum(count == 0 for count in match_counts),
        "median_matches_per_run": float(np.median(match_counts)),
        "match_rate": len(matched) / attempted if attempted else 0.0,
        "exact_surround_active_count": sum(a == b for a, b in (m["surround_active"] for m in matched)),
        "mean_eligible_translations": float(np.mean([m["candidate_count"] for m in matched])) if matched else None,
        "any_control_isolated_activation": [
            sum(m["control_recent_isolated"][i] > 0 for m in matched) for i in range(2)
        ],
        "mean_former_minus_control_activation_burden": [
            float(np.mean([m["recent_burden"][0][i] - m["recent_burden"][1][i] for m in matched]))
            if matched else None for i in range(2)
        ],
    }


def summarize(runs, config):
    rng = np.random.default_rng(config["bootstrap_seed"])
    report = {
        "runs": len(runs),
        "zero_selected_event_runs": sum(not run["events"] for run in runs),
        "selected_terminal_singletons": sum(len(e["groups"][0]) == 1 for run in runs for e in run["events"]),
        "eligibility": {},
        "matches": {kind: match_quality(runs, kind) for kind in ("primary", "burden")},
        "effects": {},
    }
    for cadence in ("fine", "unit_cadence"):
        combined = Counter()
        for run in runs:
            combined.update(run["audit"][cadence])
        report["eligibility"][cadence] = dict(combined)

    gain = independent_gain(config)
    report["independent_extra_activations_by_start_state"] = gain.tolist()
    for kind in report["matches"]:
        by_family = {family: [] for family in ("bernoulli", "fixed_count")}
        for run in runs:
            event_results = []
            for event in run["events"]:
                match = event["matches"][kind]
                if match is not None:
                    event_results.append([
                        read_metrics(event, read, config["probe_repetitions"], gain)
                        for read in match["reads"]
                    ])
            if event_results:
                by_family[run["family"]].append([
                    {region: average([event[d][region] for event in event_results]) for region in ("footprint", "ring")}
                    for d in range(len(config["delays"]))
                ])
        if not all(by_family.values()):
            report["effects"][kind] = {}
            continue
        samples = [
            rng.integers(len(family), size=(config["bootstrap_resamples"], len(family)))
            for family in by_family.values()
        ]
        estimates = {}
        for d, delay in enumerate(config["delays"]):
            estimates[str(delay)] = {}
            for region in ("footprint", "ring"):
                metrics = {}
                for metric in next(iter(by_family.values()))[0][d][region]:
                    family_values = [np.array([r[d][region][metric] for r in family]) for family in by_family.values()]
                    pooled = np.mean([values.mean() for values in family_values])
                    bootstrap = np.mean([values[draws].mean(axis=1)
                                         for values, draws in zip(family_values, samples, strict=True)], axis=0)
                    metrics[metric] = {"mean": float(pooled), "ci95": np.quantile(bootstrap, [0.025, 0.975]).tolist()}
                estimates[str(delay)][region] = metrics
        report["effects"][kind] = estimates
    return report


def primary_candidate(summary, validation, config):
    matches = summary["matches"]["primary"]
    if not (validation["passed"] and matches["match_rate"] >= config["minimum_primary_match_rate"]
            and matches["median_matches_per_run"] >= config["minimum_median_matched_events"]
            and summary["effects"]["primary"]):
        return None
    margin = config["meaningful_effect"]
    for delay in config["delays"]:
        row = summary["effects"]["primary"][str(delay)]["footprint"]
        null_lo, null_hi = row["random_labels"]["ci95"]
        if row["intact"]["ci95"][1] < -margin and null_lo < margin and null_hi > -margin:
            return {"delay": delay, "region": "footprint", "direction": "suppression", "threshold": margin}
    return None
