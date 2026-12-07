"""Paired readouts and donor-block uncertainty for the flexibility study."""

import numpy as np

from .complementary_role_flexibility import CHALLENGES, ENDPOINTS, HISTORIES


def metrics(result, config):
    terminal, challenges, endpoints = result
    early = config["primary_rounds"]
    late = config["late_rounds"]
    prechange = config["prechange_rounds"]
    blocks = np.arange(len(terminal))
    values = {}
    curves = {}
    for endpoint, histories in endpoints.items():
        values[endpoint], curves[endpoint] = {}, {}
        for history, (favored, _, trained, upcoming) in histories.items():
            row = {
                "training_production": trained.production.mean(axis=1),
                "training_favored_choice": (trained.choices == favored).mean(axis=1),
                "prechange_production": trained.production[:, -prechange:].mean(axis=1),
                "gap": trained.values[blocks, terminal] - trained.values[blocks, 1 - terminal],
                "absolute_gap": np.abs(trained.values[:, 0] - trained.values[:, 1]),
                "level": trained.values.mean(axis=1),
            }
            curves[endpoint][history] = {}
            for name, (actual, fixed) in upcoming.items():
                role, _ = challenges[name]
                preferred = actual.choices == role[:, None]
                row.update({
                    f"{name}_failures": early - actual.production[:, :early].sum(axis=1),
                    f"{name}_later_failures": early - 1 - actual.production[:, 1:early].sum(axis=1),
                    f"{name}_first_favored_choice": preferred[:, 0].astype(float),
                    f"{name}_first_production": actual.production[:, 0].astype(float),
                    f"{name}_late_production": actual.production[:, -late:].mean(axis=1),
                    f"{name}_feedback_gain_early": (actual.production[:, 1:early].mean(axis=1)
                                                     - fixed.production[:, 1:early].mean(axis=1)),
                    f"{name}_feedback_gain_late": (actual.production[:, -late:].mean(axis=1)
                                                    - fixed.production[:, -late:].mean(axis=1)),
                })
                curves[endpoint][history][name] = {
                    "production": actual.production.mean(axis=0).tolist(),
                    "favored_choice": preferred.mean(axis=0).tolist(),
                    "fixed_policy_production": fixed.production.mean(axis=0).tolist(),
                }
            values[endpoint][history] = row
    return values, curves


def development_checks(values, config):
    slow, fast = (values["matched"][history] for history in HISTORIES[:2])
    gate = config["development"]
    lower, upper = gate["slow_reversal_failure_range"]
    return {
        "reversal_headroom": bool(lower <= slow["reversal_failures"].mean() <= upper),
        "late_production": bool(all(row[f"{name}_late_production"].mean()
                                    >= gate["minimum_late_production"]
                                    for row in (slow, fast) for name in CHALLENGES)),
        "prechange_production": bool(all(row["prechange_production"].mean()
                                         >= gate["minimum_prechange_production"]
                                         for row in (slow, fast))),
        "state_contrast": bool(
            abs((fast["gap"] - slow["gap"]).mean()) >= gate["minimum_absolute_gap_difference"]
            or abs((fast["level"] - slow["level"]).mean()) >= gate["minimum_absolute_level_difference"]
        ),
    }


def summarize(result, config, *, confirmation=False):
    values, curves = metrics(result, config)
    means = {
        endpoint: {history: {key: float(value.mean()) for key, value in row.items()}
                   for history, row in histories.items()}
        for endpoint, histories in values.items()
    }
    summary = {
        "blocks": len(result[0]),
        "blocks_by_final_favored_action": np.bincount(result[0]).tolist(),
        "exact_replays": len(result[0]) * len(ENDPOINTS) * len(HISTORIES) * len(CHALLENGES),
        "exact_transplants": len(result[0]) * len(ENDPOINTS) * 2 * len(CHALLENGES),
        "means": means,
        "per_round": curves,
    }
    if not confirmation:
        summary["checks"] = development_checks(values, config)
        return summary

    spec = config["confirmation"]
    rng = np.random.default_rng(spec["bootstrap_seed"])
    groups = [np.flatnonzero(result[0] == role) for role in (0, 1)]
    weights = np.zeros((spec["bootstrap_draws"], len(result[0])))
    for group in groups:
        weights[:, group] = rng.multinomial(
            len(group), np.full(len(group), 1 / len(group)), size=len(weights)
        ) / len(result[0])

    for endpoint, histories in values.items():
        contrasts = {}
        for treatment, reference in (("fast", "slow"), ("shuffled", "slow"), ("shuffled", "fast")):
            a, b = histories[treatment], histories[reference]
            keys = tuple(a)
            differences = np.column_stack([a[key] - b[key] for key in keys])
            lower, upper = np.percentile(weights @ differences, [2.5, 97.5], axis=0)
            contrasts[f"{treatment}_minus_{reference}"] = {
                key: {"estimate": float(estimate), "ci95": [float(lo), float(hi)]}
                for key, estimate, lo, hi in zip(keys, differences.mean(axis=0), lower, upper, strict=True)
            }
        summary.setdefault("contrasts", {})[endpoint] = contrasts

    primary = summary["contrasts"]["matched"]["fast_minus_slow"]
    reversal = primary["reversal_failures"]
    summary["primary"] = {
        "reversal_benefit": {"estimate": -reversal["estimate"],
                            "ci95": [-reversal["ci95"][1], -reversal["ci95"][0]]},
        "unchanged_cost": primary["unchanged_failures"],
    }
    return summary


def digit_string(bits):
    return "".join("1" if bit else "0" for bit in bits)


def records(result):
    """Store training inputs, pre-challenge values and outcomes by donor block."""
    terminal, challenges, endpoints = result
    for block, final in enumerate(terminal.tolist()):
        row = {
            "block": block, "final_favored_action": final,
            "challenge_partner_actions": {key: digit_string(actions[block])
                                          for key, (_, actions) in challenges.items()},
            "endpoints": {},
        }
        for endpoint, histories in endpoints.items():
            row["endpoints"][endpoint] = {}
            for history, (favored, partner, trained, upcoming) in histories.items():
                row["endpoints"][endpoint][history] = {
                    "training_favored_actions": digit_string(favored[block]),
                    "training_partner_actions": digit_string(partner[block]),
                    "training_choices": digit_string(trained.choices[block]),
                    "initial_values": trained.values[block].tolist(),
                    "challenges": {
                        name: {"choices": digit_string(actual.choices[block]),
                               "fixed_policy_choices": digit_string(fixed.choices[block]),
                               "terminal_values": actual.values[block].tolist()}
                        for name, (actual, fixed) in upcoming.items()
                    },
                }
        yield row
