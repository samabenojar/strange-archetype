"""Audit one-step reciprocity and test centered arrival credit if warranted."""

import argparse
import hashlib
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist
from tempfile import TemporaryDirectory

import numpy as np

from . import social_reciprocity as model

VARIANCE_REDUCTION = .25
CREDIT_MISMATCH = .10
TAIL = .0125
CANDIDATE = "centered_arrival"


class FeedbackAudit:
    """Evaluate one outgoing intervention per population on each live transition."""

    def __init__(self, size):
        self.rows = np.arange(size)
        self.last = [None] * len(model.ARMS)
        self.records = [[] for _ in model.ARMS]

    def __call__(self, window, block, step, arm, tables, state, values, opened,
                 sources, opens_arrival, closed_arrival, arrived):
        previous = self.last[arm] if step else None
        if previous is not None:
            prior_state, prior_values, prior_opened, prior_sources, eligibility, update_state, update_action = previous
            focal = (window + block + step - 1) % model.ACTORS
            sender = sources[:, focal]
            linked = prior_sources[self.rows, sender] == focal
            sender_state = tuple(np.broadcast_to(part, opened.shape)[self.rows, sender] for part in state)
            opening_values = []
            for forced in (0, 1):
                flag = np.where(linked, forced, sender_state[-1])
                counterfactual = (*sender_state[:-1], flag)
                action_values = tables[self.rows, sender, *counterfactual].copy()
                if update_state is not None:
                    same_key = np.logical_and.reduce([
                        np.broadcast_to(part, opened.shape)[self.rows, sender] == feature
                        for part, feature in zip(update_state, counterfactual, strict=True)
                    ])
                    shift = (model.LEARNING_RATE * model.ARRIVAL_PAYOFF * linked * same_key
                             * eligibility[self.rows, sender] * (forced - prior_opened[:, focal]))
                    action_values[self.rows, update_action[self.rows, sender]] += shift
                opening_values.append(model.opening_probability(action_values))

            return_effect = opening_values[1] - opening_values[0]
            arrival_effect = return_effect * (opens_arrival[:, 0] & ~closed_arrival[:, focal])
            previous_action = prior_opened[:, focal]
            reward = model.ARRIVAL_PAYOFF * arrived[:, focal] - previous_action
            target = (prior_state[0][:, focal] == 1) & (prior_state[1][:, focal] == 0)
            recipient = np.argmax(prior_sources == focal, axis=1)
            effective_giving = eligibility[self.rows, recipient]
            self.records[arm].append(np.column_stack((
                target, prior_state[2][:, 0], prior_state[3][:, focal], previous_action,
                *opening_values, arrival_effect,
                prior_values[:, focal, 1] - prior_values[:, focal, 0], reward,
                reward - model.ARRIVAL_PAYOFF * closed_arrival[:, focal], effective_giving,
            )))
        self.last[arm] = (state, values, opened, sources, opens_arrival & ~closed_arrival,
                          None if previous is None else previous[0], None if previous is None else previous[2])


def residual_variances(records):
    totals = np.zeros(2)
    for traffic in range(2):
        for history in range(2):
            for action in range(2):
                cell = records[(records[:, 1:4] == (traffic, history, action)).all(axis=1), 8:10]
                if len(cell):
                    totals += len(cell) * cell.var(axis=0)
    return totals / len(records)


def summarize_feedback(records):
    results = []
    for arm, transitions in zip(model.ARMS, records, strict=True):
        flat = transitions.reshape(-1, transitions.shape[-1])
        is_target = flat[:, 0] == 1
        groups = (("all", flat), ("familiar/novice", flat[is_target]),
                  ("familiar/novice, effective giving", flat[is_target & (flat[:, 10] == 1)]))
        for group, subset in groups:
            if len(subset) == 0:
                continue
            closed, opened, arrival, learned = subset[:, 4:8].mean(axis=0)
            net = model.ARRIVAL_PAYOFF * arrival - 1
            raw_variance, centered_variance = residual_variances(subset)
            results.append(dict(arm=arm, group=group, count=len(subset), close=closed, open=opened,
                                arrival=arrival, net=net, learned=learned, variance=raw_variance,
                                centered_variance=centered_variance,
                                variance_reduction=1 - centered_variance / raw_variance if raw_variance else 0.0))
    return results


def evaluate(config, seed, probe_seed, size, *, audit=None, compare=False):
    generator = np.random.default_rng(seed)
    routes = model.familiar_routes(generator, size)
    learning_state = generator.bit_generator.state
    probes = model.make_probes(np.random.default_rng(probe_seed), routes)
    result = {"familiar_routes": routes}
    for name, centered in (("original", False), (CANDIDATE, True)) if compare else (("original", False),):
        generator.bit_generator.state = learning_state
        policies = model.learn(routes, generator, config["blocks_per_layout"], config["rounds_per_block"],
                               audit=audit, center_reward=centered)
        pooled, windows, rates = model.measure(probes, policies)
        result.update({f"{name}_{key}": value for key, value in
                       zip(("policies", "pooled", "windows", "rates"), (policies, pooled, windows, rates), strict=True)})
    return result


def persistence(data, learner):
    pooled = (data[f"{learner}_pooled"] > model.CUTOFF).any(axis=-1)
    repeat = (data[f"{learner}_windows"] > model.CUTOFF).all(axis=2).any(axis=-1)
    fresh = data[f"{learner}_rates"][:, 0]
    gap = fresh[..., 3] - np.maximum(fresh[..., 1], fresh[..., 2])
    exact = gap.min(axis=1).max(axis=-1)
    return pooled, repeat, exact


def paired_difference(direct, comparator):
    n = len(direct)
    plus = int((direct & ~comparator).sum())
    minus = int((~direct & comparator).sum())
    z = NormalDist().inv_cdf(1 - TAIL)
    def wilson_bound(count, direction):
        rate = count / n
        correction = z * z / n
        margin = z * sqrt((rate * (1 - rate) + correction / 4) / n)
        return (rate + correction / 2 + direction * margin) / (1 + correction)

    lower = wilson_bound(plus, -1) - wilson_bound(minus, 1)
    return (plus - minus) / n, lower


def comparison(data):
    original = persistence(data, "original")
    candidate = persistence(data, CANDIDATE)
    stats = []
    for name, repeat, exact in (("candidate shuffled", candidate[1][1], candidate[2][1]),
                                ("original direct", original[1][0], original[2][0])):
        point, lower = paired_difference(candidate[1][0], repeat)
        stats.append((name, point, lower, float((candidate[2][0] - exact).mean())))
    return stats


def probe_report(data, compare):
    lines = [
        "| Learner | Returns | Pooled labels | Repeat qualifiers | Mean exact repeat gap |",
        "|---|---|---:|---:|---:|",
    ]
    for name in ("original", CANDIDATE) if compare else ("original",):
        pooled, repeat, exact = persistence(data, name)
        for arm, found, repeated, gaps in zip(model.ARMS, pooled, repeat, exact, strict=True):
            lines.append(f"| {name} | {arm} | {found.sum()}/{len(found)} | "
                         f"{repeated.sum()}/{len(found)} | {gaps.mean():+.3f} |")
    return lines


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def run(stage, config_path, output):
    if stage not in ("develop", "confirm"):
        raise ValueError(f"unknown stage {stage}")
    config = json.loads(config_path.read_text())
    seeds = [value for key, value in config.items() if key.endswith("_seed")]
    if len(set(seeds)) != len(seeds):
        raise ValueError("each research stream requires a distinct seed")
    root = Path(__file__).resolve().parents[1]
    paths = [config_path, config_path.with_name("protocol.md"), Path(__file__),
             Path(model.__file__), root / "uv.lock"]
    paths.extend(Path(m.__file__) for m in (model.analysis, model.social_roles, model.social_observation_validation))
    settings = {str(p.resolve().relative_to(root)) if p.resolve().is_relative_to(root) else p.name:
                hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    freeze = dict(candidate=CANDIDATE, hashes=settings, seed=config["confirmation_seed"],
                  probe_seed=config["confirmation_probe_seed"], size=config["confirmation_populations"],
                  minimum_effect=config["minimum_effect"], tail=TAIL,
                  rule="Both conservative paired lower bounds must strictly exceed the minimum effect.")
    destination = output / stage
    if destination.exists():
        raise FileExistsError(destination)
    if stage == "confirm":
        freeze_path = output / "develop/freeze.json"
        if not freeze_path.is_file() or json.loads(freeze_path.read_text()) != freeze:
            raise ValueError("matching development freeze required")

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temporary:
        archive = Path(temporary) / stage
        archive.mkdir()
        write_json(archive / "settings.json", dict(numpy=np.__version__, hashes=settings, config=config))
        lines = ["# Experiment 002G — Feedback and credit", ""]
        if stage == "develop":
            audit = FeedbackAudit(config["development_populations"])
            diagnostic = evaluate(config, config["diagnostic_seed"], config["diagnostic_probe_seed"],
                                  config["development_populations"], audit=audit)
            records = np.asarray(audit.records)
            results = summarize_feedback(records)
            np.savez_compressed(archive / "diagnostic.npz", transitions=records, **diagnostic)
            write_json(archive / "feedback.json", results)
            lines.extend([
                "## Original learner", "",
                "Open and close are exact next-round return opening probabilities under intervention.", "",
                "| Returns | State | Open | Close | Arrival gain | Net payoff | Stored gap | Reward variance reduction |",
                "|---|---|---:|---:|---:|---:|---:|---:|",
            ])
            for row in results:
                lines.append(f"| {row['arm']} | {row['group']} | {row['open']:.2%} | {row['close']:.2%} | "
                             f"{row['arrival']:+.2%} | {row['net']:+.3f} | {row['learned']:+.3f} | "
                             f"{row['variance_reduction']:.1%} |")
            lines.extend(["", *probe_report(diagnostic, False), ""])
            feature = next(row for row in results
                           if row["arm"] == "direct" and row["group"] == "familiar/novice")
            compare = (feature["variance_reduction"] >= VARIANCE_REDUCTION
                       and abs(feature["learned"] - feature["net"]) >= CREDIT_MISMATCH)
            if compare:
                lines.extend(["## Centered arrival development comparison", ""])
                data = evaluate(config, config["development_seed"], config["development_probe_seed"],
                                config["development_populations"], compare=True)
            else:
                lines.extend(["The diagnostic gate did not support testing centered arrival credit."])
        else:
            compare = True
            lines.extend(["## Fresh confirmation", ""])
            data = evaluate(config, freeze["seed"], freeze["probe_seed"], freeze["size"], compare=True)

        advanced = False
        if compare:
            np.savez_compressed(archive / "comparison.npz", **data)
            stats = comparison(data)
            lines.extend([*probe_report(data, True), "",
                          "| Candidate direct advantage over | Repeat difference | Conservative lower bound | Exact gap improvement |",
                          "|---|---:|---:|---:|"])
            for name, point, lower, exact in stats:
                lines.append(f"| {name} | {point:+.2%} | {lower:+.2%} | {exact:+.3f} |")
            if stage == "develop":
                advanced = all(point >= freeze["minimum_effect"] and lower > 0 and exact > 0
                               for _, point, lower, exact in stats)
                if advanced:
                    write_json(archive / "freeze.json", freeze)
            else:
                advanced = all(lower > freeze["minimum_effect"] for _, _, lower, _ in stats)
        decision = ("advance" if advanced else "stop") if stage == "develop" else ("passed" if advanced else "failed")
        lines.extend(["", f"Decision **{decision}**.",
                      ("Confirmation was not opened in development." if stage == "develop" else "")])
        (archive / "findings.md").write_text("\n".join(lines) + "\n")
        write_json(archive / "decision.json", dict(stage=stage, decision=decision, candidate_tested=bool(compare)))
        archive.rename(destination)
    return advanced


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("develop", "confirm"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.stage, args.config, args.out) else 2)
