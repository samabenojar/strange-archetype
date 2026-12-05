"""Train copied specialists and measure transfer to paired held-out partners."""

from statistics import NormalDist

import numpy as np

from .complementary_role_partner_swap import sustained_recovery_rounds
from .complementary_roles import action_uniforms, learn_pairs, paired_interval, score_pairs

HISTORIES = ("conflict", "compatible", "intact")
CHALLENGES = HISTORIES[:2]
ROLES = "AB"


def relabel(values, roles):
    """Reverse each pair's action columns where its focal starts in role B."""
    return np.where(np.asarray(roles)[:, None, None] == 0, values, values[..., ::-1])


def entry_roles(values, baseline, temperature, cutoff):
    gaps = values[:, 0] - values[:, 1]
    roles = np.where(gaps == 0, baseline, gaps < 0).astype(int)
    probability = np.exp(-np.logaddexp(0, -np.abs(gaps) / temperature))
    return roles, probability, probability < cutoff


def prepare_donors(config, original, stage, count, episodes, play):
    bases = config[stage]["seed_base"] + config["seed_stride_per_block"] * np.arange(count)
    partner_count = 2 * config["challenge_partners_per_type"]
    seed_columns = [bases]
    seed_columns.extend(bases + config["training_partner_offset"] + i for i in range(2 * episodes))
    seed_columns.extend(bases + config["challenge_partner_offset"] + i for i in range(partner_count))
    windows = original["measurement"]["windows_1_indexed_inclusive"]
    cutoff = original["measurement"]["minimum_assigned_action_fraction_inclusive"]
    records = [{"block": i, "focal_role": ROLES[i % 2], "donors": [],
                "training": None, "transfer": None} for i in range(count)]
    templates = []
    for slot, seeds in enumerate(seed_columns):
        actions, values = play(action_uniforms(seeds, original["task"]["rounds"]))
        scores = score_pairs(actions, windows, cutoff)
        a_slots = [score["orientation"].index("A") if score["orientation"] else 0 for score in scores]
        if slot == 0:
            focal_slots = np.bitwise_xor(a_slots, np.arange(count) % 2)
            focal_pairs = values[np.arange(count)[:, None],
                                 np.stack((focal_slots, 1 - focal_slots), axis=1)]
        else:
            templates.append(values[np.arange(count), a_slots])
        for i, record in enumerate(records):
            orientation = scores[i]["orientation"]
            expected = [ROLES.index(role) for role in orientation] if orientation else None
            agrees = expected is not None and all(
                values[i, j, role] > values[i, j, 1 - role] for j, role in enumerate(expected)
            )
            record["donors"].append({
                "seed": int(seeds[i]), "orientation": scores[i]["orientation"],
                "persistence": scores[i]["persistence"], "final_values": values[i].tolist(),
                "terminal_role_agreement": agrees,
            })
    eligible = np.array([all(donor["terminal_role_agreement"] for donor in record["donors"])
                         for record in records], dtype=bool)
    return records, eligible, bases[eligible], focal_pairs[eligible], np.stack(templates)[:, eligible]


def challenge_rows(actions, roles, windows, cutoff, early_rounds):
    scores = score_pairs(actions, windows, cutoff)
    produced = actions[:, :, 0] != actions[:, :, 1]
    switches = (actions[:, 1:early_rounds] != actions[:, :early_rounds - 1]).sum(axis=1)
    first = np.where(produced.any(axis=1), produced.argmax(axis=1) + 1, 0)
    recovery = sustained_recovery_rounds(produced, 100, 0.9)
    for i, score in enumerate(scores):
        orientation = score["orientation"]
        early = produced[i, :early_rounds]
        physical = "".join(ROLES[ROLES.index(role) ^ roles[i]] for role in orientation) if orientation else None
        yield {
            "early_failures": int(early_rounds - early.sum()),
            "early_produced": "".join("1" if value else "0" for value in early),
            "first_production": int(first[i]) or None,
            "focal_first_opposite": bool(actions[i, first[i] - 1, 0]) if first[i] else None,
            "early_switches": switches[i].tolist(),
            "late_orientation": physical,
            "focal_late_opposite": orientation == "BA" if orientation else None,
            "late_persistence": score["persistence"],
            "late_production": score["joint_production"],
            "recovery_round": int(recovery[i]) or None,
        }


def check_replays(play, uniforms, natural):
    """Use the exact partner and uniforms for each intervention."""
    for target, source in (("conflict", "compatible"), ("compatible", "conflict")):
        target_pair, _, _ = natural[target]
        source_pair, source_actions, source_final = natural[source]
        transplanted = target_pair.copy()
        transplanted[:, 0] = source_pair[:, 0]
        actions, final = play(uniforms, transplanted)
        np.testing.assert_array_equal(actions, source_actions)
        np.testing.assert_array_equal(final, source_final)
    shared_values, shared_actions, shared_final = natural["intact"]
    for initial, actions, terminal in natural.values():
        equalized = initial.copy()
        equalized[:, 0] = shared_values[:, 0]
        replay, final = play(uniforms, equalized)
        np.testing.assert_array_equal(replay, shared_actions)
        np.testing.assert_array_equal(final, shared_final)
        mirrored, final = play(1 - uniforms, initial[..., ::-1])
        np.testing.assert_array_equal(mirrored, 1 - actions)
        np.testing.assert_array_equal(final, terminal[..., ::-1])


def evaluate(config, original, blocks, bases, states, templates, episode, play):
    baseline = np.array([ROLES.index(record["focal_role"]) for record in blocks])
    temperature = original["learner"]["softmax_temperature"]
    windows = original["measurement"]["windows_1_indexed_inclusive"]
    cutoff = original["measurement"]["minimum_assigned_action_fraction_inclusive"]
    entry = {}
    endpoints = [record["transfer"].setdefault(str(episode), {}) for record in blocks]
    for history, state in states.items():
        values = state[:, 0]
        roles, probabilities, ambiguous = entry_roles(
            values, baseline, temperature, config["ambiguous_below_favored_probability"])
        entry[history] = roles
        for i, endpoint in enumerate(endpoints):
            endpoint[history] = {
                "entry_values": values[i].tolist(), "entry_role": ROLES[roles[i]],
                "favored_probability": float(probabilities[i]), "ambiguous": bool(ambiguous[i]),
                "challenges": {challenge: [] for challenge in CHALLENGES},
            }
    partner_count = config["challenge_partners_per_type"]
    replays = config["replays_per_partner"]
    for kind, challenge in enumerate(CHALLENGES):
        for partner_index in range(partner_count):
            matchup = kind * partner_count + partner_index
            template = templates[matchup]
            if kind:
                template = template[:, ::-1]
            for replay in range(replays):
                seeds = bases + config["challenge_draw_offset"] + replays * matchup + replay
                uniforms = action_uniforms(seeds, config["challenge_rounds"])
                natural = {}
                for history, state in states.items():
                    roles = entry[history]
                    focal = relabel(state, roles)[:, 0]
                    initial = np.stack((focal, template), axis=1)
                    actions, final = play(uniforms, initial)
                    natural[history] = initial, actions, final
                    rows = challenge_rows(actions, roles, windows, cutoff, config["early_rounds"])
                    for i, (endpoint, row) in enumerate(zip(endpoints, rows, strict=True)):
                        endpoint[history]["challenges"][challenge].append(dict(
                            row, partner=partner_index, replay=replay, draw_seed=int(seeds[i]),
                            partner_seed=int(bases[i] + config["challenge_partner_offset"] + matchup),
                            partner_values=(template[i] if roles[i] == 0 else template[i, ::-1]).tolist(),
                        ))
                if partner_index == replay == 0:
                    check_replays(play, uniforms, natural)
                    for endpoint in endpoints:
                        for history in HISTORIES:
                            endpoint[history]["challenges"][challenge][-1]["mechanism"] = {
                                "whole_vector_transplant_matches_source": True if history != "intact" else None,
                                "identical_state_matches_intact": True, "ab_mirror_matches": True,
                            }


def simulate(config, original, stage, count, checkpoints):
    learner = original["learner"]
    task = original["task"]
    reward = task["gross_reward_per_agent"]["joint_production"]
    different, same = (reward[name] - task["cost_per_action"]
                       for name in ("different_actions", "same_action"))

    def play(uniforms, values=None):
        return learn_pairs(uniforms, learner, different, same, initial_values=values)

    episodes = max(checkpoints)
    records, eligible, bases, focal_pairs, templates = prepare_donors(
        config, original, stage, count, episodes, play)
    blocks = [record for record, keep in zip(records, eligible, strict=True) if keep]
    if not blocks:
        return records
    baseline = np.array([ROLES.index(record["focal_role"]) for record in blocks])
    states = dict.fromkeys(HISTORIES, focal_pairs)
    for record in blocks:
        record["training"] = {history: [] for history in HISTORIES}
        record["transfer"] = {}
    for episode in range(episodes):
        seeds = bases + config["training_draw_offset"] + episode
        uniforms = action_uniforms(seeds, config["training_episode_rounds"])
        for index, (history, state) in enumerate(states.items()):
            roles, probability, ambiguous = entry_roles(
                state[:, 0], baseline, learner["softmax_temperature"],
                config["ambiguous_below_favored_probability"])
            initial = relabel(state, roles)
            if history != "intact":
                template = templates[2 * episode + index]
                initial[:, 1] = template if history == "conflict" else template[:, ::-1]
            partner_role = initial[:, 1].argmax(axis=1) ^ roles
            actions, final = play(uniforms, initial)
            states[history] = relabel(final, roles)
            produced = actions[:, :, 0] != actions[:, :, 1]
            early = config["early_rounds"]
            for i, record in enumerate(blocks):
                record["training"][history].append({
                    "episode": episode + 1, "focal_role": ROLES[roles[i]],
                    "partner_role": ROLES[partner_role[i]], "ambiguous": bool(ambiguous[i]),
                    "favored_probability": float(probability[i]), "draw_seed": int(seeds[i]),
                    "early_failures": int(early - produced[i, :early].sum()),
                    "later_production": float(produced[i, early:].mean()),
                })
        if episode + 1 in checkpoints:
            evaluate(config, original, blocks, bases, states, templates[2 * episodes:], episode + 1, play)
    return records


def block_metrics(eligible, checkpoint, history, challenge):
    groups = [r["transfer"][str(checkpoint)][history]["challenges"][challenge] for r in eligible]
    return {
        "failures": np.array([np.mean([r["early_failures"] for r in group]) for group in groups]),
        "unstable": np.array([any(r["late_orientation"] is None for r in group) for group in groups]),
    }


def contrast(values, resamples, tail):
    return {"estimate": float(values.mean()),
            "interval": np.quantile(values[resamples].mean(axis=1), [tail, 1 - tail]).tolist(),
            "block_sd": float(values.std(ddof=1))}


def classify(comparison, config):
    benefit = comparison["benefit"]["interval"]
    compatible = comparison["compatible_cost"]["interval"]
    stability = comparison["stability_cost"]["interval"]
    if benefit[1] < 0:
        return "c"
    if benefit[0] < config["minimum_worthwhile_failure_reduction"]:
        return "d"
    if stability[0] > 0 or compatible[0] > config["maximum_compatible_failure_increase"]:
        return "b"
    if (compatible[1] <= config["maximum_compatible_failure_increase"]
            and stability[1] <= config["maximum_late_instability_risk_increase"]):
        return "a"
    return "d"


def challenge_summary(entries, challenge):
    rows = [row for entry in entries for row in entry["challenges"][challenge]]
    first = [row["first_production"] for row in rows if row["first_production"] is not None]
    recovery = [row["recovery_round"] for row in rows if row["recovery_round"] is not None]
    late = sum(row["late_orientation"] is not None for row in rows)
    summary = {
        "continuations": len(rows),
        "focal_roles": {role: sum(e["entry_role"] == role for e in entries) for role in ROLES},
        "ambiguous_focals": sum(e["ambiguous"] for e in entries),
        "mean_value_gap": float(np.mean([abs(e["entry_values"][0] - e["entry_values"][1]) for e in entries])),
        "mean_favored_probability": float(np.mean([e["favored_probability"] for e in entries])),
        "mean_early_failures": float(np.mean([r["early_failures"] for r in rows])),
        "early_production_by_round": np.mean(
            [list(map(int, r["early_produced"])) for r in rows], axis=0).tolist(),
        "mean_first_production": float(np.mean(first)) if first else None,
        "no_first_production": len(rows) - len(first),
        "early_switches_focal_partner": np.mean([r["early_switches"] for r in rows], axis=0).tolist(),
        "late_qualified": late,
        "late_production": np.mean([r["late_production"] for r in rows], axis=0).tolist(),
        "mean_recovery_round_observed": float(np.mean(recovery)) if recovery else None,
        "recovery_at_floor": recovery.count(100), "recovery_censored": len(rows) - len(recovery),
    }

    if challenge == "conflict":
        focal_first = sum(row["focal_first_opposite"] is True for row in rows)
        focal_late = sum(row["focal_late_opposite"] is True for row in rows)
        summary.update(
            focal_first_opposite=focal_first, partner_first_opposite=len(first) - focal_first,
            focal_late_opposite=focal_late, focal_late_retained=late - focal_late,
        )
    return summary


def summarize(records, config, stage, checkpoints):
    eligible = [r for r in records if r["training"] is not None]
    report = {
        "attempted_blocks": len(records), "eligible_blocks": len(eligible),
        "qualified_focal_roles": {role: sum(r["focal_role"] == role for r in eligible) for role in ROLES},
        "failed_donors": sum(d["orientation"] is None for r in records for d in r["donors"]),
        "trained_donors": sum(len(r["donors"]) for r in records),
        "terminal_role_disagreements": sum(
            d["orientation"] is not None and not d["terminal_role_agreement"]
            for r in records for d in r["donors"]),
    }
    if len(eligible) < 2:
        return report
    n = len(eligible)
    rng = np.random.default_rng(config[stage]["seed_base"] + config["bootstrap_offset"])
    resamples = rng.integers(n, size=(config["bootstrap_replicates"], n))
    tail = config["familywise_alpha"] / 6
    report["training"] = {}
    for history in HISTORIES:
        episodes = zip(*(r["training"][history] for r in eligible), strict=True)
        report["training"][history] = [{
            "early_failures": float(np.mean([r["early_failures"] for r in episode])),
            "later_production": float(np.mean([r["later_production"] for r in episode])),
            "focal_A": sum(r["focal_role"] == "A" for r in episode),
            "ambiguous": sum(r["ambiguous"] for r in episode),
        } for episode in episodes]

    report["transfer"] = {}
    for checkpoint in checkpoints:
        by_history = {
            history: {kind: block_metrics(eligible, checkpoint, history, kind) for kind in CHALLENGES}
            for history in HISTORIES
        }
        conflict, compatible = (by_history[name] for name in CHALLENGES)
        benefit = compatible["conflict"]["failures"] - conflict["conflict"]["failures"]
        cost = conflict["compatible"]["failures"] - compatible["compatible"]["failures"]
        unstable = [np.logical_or(hist["conflict"]["unstable"], hist["compatible"]["unstable"])
                    for hist in (conflict, compatible)]
        losses = int(np.count_nonzero(unstable[0] & ~unstable[1]))
        gains = int(np.count_nonzero(unstable[1] & ~unstable[0]))
        intervals = {
            "benefit": contrast(benefit, resamples, tail),
            "compatible_cost": contrast(cost, resamples, tail),
            "stability_cost": {"estimate": (losses - gains) / n, "discordant_cost_gain": [losses, gains],
                               "interval": paired_interval(losses, gains, n, 1 - tail)},
        }
        baseline = compatible["conflict"]["failures"]
        comparisons = {
            history: {
                kind: contrast(by_history["intact"][kind]["failures"] - by_history[history][kind]["failures"],
                               resamples, .025)
                for kind in CHALLENGES
            } for history in CHALLENGES
        }
        report["transfer"][str(checkpoint)] = {
            "intervals": intervals,
            "intact_minus_history_early_failures_pointwise": comparisons,
            "floor_lower_95": float(baseline.mean() - NormalDist().inv_cdf(.95) * baseline.std(ddof=1) / n**.5),
            "classification": classify(intervals, config),
            "histories": {
                history: {kind: challenge_summary([r["transfer"][str(checkpoint)][history] for r in eligible], kind)
                          for kind in CHALLENGES}
                for history in HISTORIES
            },
        }
    return report
