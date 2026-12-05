"""Matched continuations of independently trained complementary-role donors."""

import numpy as np

from archetypal_dynamics.complementary_roles import (
    action_uniforms, clopper_pearson, learn_pairs, paired_interval, score_pairs,
)

# Positions in role order A1, B1, A2, B2.
PARTNERS = {
    "intact": [[0, 1], [2, 3]],
    "compatible": [[0, 3], [2, 1]],
    "conflicting": [[0, 2], [1, 3]],
}


def sustained_recovery_rounds(produced, window, minimum_fraction):
    """Return the first sustained qualifying window end, or zero if censored."""
    totals = np.pad(produced.cumsum(axis=1), ((0, 0), (1, 0)))
    rolling = totals[:, window:] - totals[:, :-window]
    bad_windows = rolling / window < minimum_fraction
    last_bad_end = np.where(bad_windows, np.arange(window, produced.shape[1] + 1), 0).max(axis=1)
    return np.where(last_bad_end == produced.shape[1], 0, np.maximum(window, last_bad_end + 1))


def simulate_blocks(config, original):
    count = config["attempted_blocks"]
    task, learner, measurement = (original[key] for key in ("task", "learner", "measurement"))
    reward = task["gross_reward_per_agent"]["joint_production"]
    payoffs = [reward[outcome] - task["cost_per_action"] for outcome in ("different_actions", "same_action")]
    windows = measurement["windows_1_indexed_inclusive"]
    cutoff = measurement["minimum_assigned_action_fraction_inclusive"]
    seeds = range(config["donor_seed_base"], config["donor_seed_base"] + 2 * count)
    training_actions, trained_values = learn_pairs(action_uniforms(seeds, task["rounds"]), learner, *payoffs)
    donors = score_pairs(training_actions, windows, cutoff)
    records = [
        {
            "block": block,
            "donors": [
                dict(donors[index], seed=seeds[index], final_action_values=trained_values[index].tolist())
                for index in (2 * block, 2 * block + 1)
            ],
            "conditions": None,
        }
        for block in range(count)
    ]
    eligible = [record for record in records if all(donor["orientation"] for donor in record["donors"])]
    if not eligible:
        return records

    blocks = [record["block"] for record in eligible]
    role_order = np.array([
        [slot for offset, donor in enumerate(record["donors"])
         for slot in (2 * offset + donor["orientation"].index("A"),
                      2 * offset + donor["orientation"].index("B"))]
        for record in eligible
    ])
    rounds = config["continuation_rounds"]
    draws = []
    for record in eligible:
        seed = config["continuation_seed_base"] + record["block"]
        record["continuation_seed"] = seed
        record["conditions"] = {}
        draws.append(np.random.Generator(np.random.PCG64(seed)).random((rounds, 4)))
    draws = np.stack(draws)
    trained_values = trained_values.reshape(count, 4, 2)
    late_windows = [[rounds - task["rounds"] + first, rounds - task["rounds"] + last]
                    for first, last in windows]
    for condition, positions in PARTNERS.items():
        slots = role_order[:, positions]
        values = trained_values[np.array(blocks)[:, None, None], slots].reshape(-1, 2, 2)
        uniforms = np.take_along_axis(draws[:, None], slots[:, :, None, :], axis=3)
        actions, _ = learn_pairs(uniforms.reshape(-1, rounds, 2), learner, *payoffs, initial_values=values)
        scored = score_pairs(actions, late_windows, cutoff)
        produced = actions[:, :, 0] != actions[:, :, 1]
        recovery = sustained_recovery_rounds(
            produced, config["recovery_window_rounds"],
            config["recovery_minimum_joint_production_inclusive"],
        )
        production = np.stack([
            produced[:, first - 1:last].mean(axis=1)
            for first, last in config["production_windows_1_indexed_inclusive"]
        ], axis=1)
        for block_index, record in enumerate(eligible):
            pairs = []
            for pair_index, pair_slots in enumerate(slots[block_index]):
                index = 2 * block_index + pair_index
                trained_roles = ("AA", "BB")[pair_index] if condition == "conflicting" else "AB"
                orientation = scored[index]["orientation"]
                switched_slots = []
                if orientation is not None:
                    switched_slots = [
                        int(slot) for slot, before, after in zip(pair_slots, trained_roles, orientation)
                        if before != after
                    ]
                pairs.append({
                    "agent_slots": pair_slots.tolist(),
                    "trained_roles": trained_roles,
                    "late_score": scored[index],
                    "switched_slots": switched_slots,
                    "recovery_round": int(recovery[index]) or None,
                    "production": production[index].tolist(),
                })
            record["conditions"][condition] = pairs
    return records


def summarize_recovery(pairs, deadlines):
    recovery = np.array([pair["recovery_round"] or 0 for pair in pairs])
    observed = recovery[recovery > 0]
    return {
        "observed": len(observed),
        "censored": len(recovery) - len(observed),
        "fraction_recovered_by_round": {
            deadline: float(np.count_nonzero(observed <= deadline) / len(recovery))
            for deadline in deadlines
        },
        "observed_round_quantiles_10_50_90": (
            np.quantile(observed, [0.1, 0.5, 0.9]).tolist() if len(observed) else None
        ),
    }


def summarize_blocks(records, config):
    eligible = [record["conditions"] for record in records if record["conditions"] is not None]
    report = {
        "attempted_blocks": len(records),
        "eligible_blocks": len(eligible),
        "excluded_blocks": len(records) - len(eligible),
        "trained_donors": 2 * len(records),
        "failed_donors": sum(
            donor["orientation"] is None for record in records for donor in record["donors"]
        ),
    }
    if not eligible:
        return report

    horizon = config["continuation_rounds"]
    deadlines = config["recovery_deadlines"]
    block_production, block_recovery, report["conditions"] = {}, {}, {}
    for condition in PARTNERS:
        grouped = [block[condition] for block in eligible]
        pairs = [pair for group in grouped for pair in group]
        block_production[condition] = np.array([
            [pair["production"] for pair in group] for group in grouped
        ]).mean(axis=1)
        block_recovery[condition] = np.array([
            [pair["recovery_round"] or horizon for pair in group] for group in grouped
        ]).mean(axis=1)
        report["conditions"][condition] = {
            "pairs": len(pairs),
            "late_complementary": sum(pair["late_score"]["orientation"] is not None for pair in pairs),
            "late_reversals": sum(len(pair["switched_slots"]) == 2 for pair in pairs),
            "mean_production": block_production[condition].mean(axis=0).tolist(),
            "restricted_mean_recovery_round": float(block_recovery[condition].mean()),
            **summarize_recovery(pairs, deadlines),
        }

    report["conflicting_by_role"] = {}
    switches, recovery_by_role = {}, {}
    for index, role in enumerate(("AA", "BB")):
        pairs = [block["conflicting"][index] for block in eligible]
        switches[role] = np.array([len(pair["switched_slots"]) == 1 for pair in pairs])
        successes = int(switches[role].sum())
        recovery_by_role[role] = np.array([pair["recovery_round"] or horizon for pair in pairs])
        report["conflicting_by_role"][role] = {
            "sustained_switches": successes,
            "pairs": len(pairs),
            "switch_rate_ci95": clopper_pearson(successes, len(pairs), 0.95),
            "mean_production": np.mean([pair["production"] for pair in pairs], axis=0).tolist(),
            "restricted_mean_recovery_round": float(recovery_by_role[role].mean()),
            **summarize_recovery(pairs, deadlines),
        }
    aa_only = int(np.count_nonzero(switches["AA"] & ~switches["BB"]))
    bb_only = int(np.count_nonzero(switches["BB"] & ~switches["AA"]))
    report["aa_minus_bb_switch_rate"] = {
        "difference": (aa_only - bb_only) / len(eligible),
        "ci95": paired_interval(aa_only, bb_only, len(eligible), 0.975),
        "aa_only": aa_only,
        "bb_only": bb_only,
    }

    differences = {}
    contrasts = (("compatible", "intact"), ("conflicting", "intact"), ("conflicting", "compatible"))
    for first, second in contrasts:
        production_delta = block_production[first] - block_production[second]
        differences[f"{first}_minus_{second}"] = {
            "first_25_round_production": production_delta[:, 0],
            "final_window_production": production_delta[:, -1],
            "restricted_mean_recovery_round": block_recovery[first] - block_recovery[second],
        }
    differences["aa_minus_bb"] = {
        "restricted_mean_recovery_round": recovery_by_role["AA"] - recovery_by_role["BB"],
    }
    rng = np.random.Generator(np.random.PCG64(config["bootstrap_seed"]))
    resamples = rng.integers(len(eligible), size=(config["bootstrap_replicates"], len(eligible)))
    report["contrasts"] = {}
    for contrast, metrics in differences.items():
        report["contrasts"][contrast] = {
            name: {
                "difference": float(delta.mean()),
                "ci95": np.quantile(delta[resamples].mean(axis=1), [0.025, 0.975]).tolist(),
            }
            for name, delta in metrics.items()
        }
    return report
