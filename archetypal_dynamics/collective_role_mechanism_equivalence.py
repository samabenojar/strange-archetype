"""Compare organization and partner-swap responses across local rules."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .complementary_roles import learn_pairs, score_pairs

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/collective-role-mechanism-equivalence"
REFERENCE = ROOT / "experiments/complementary-role-specialization/config.json"
MECHANISMS = ("reference", "stay_shift", "policy")
ARMS = ("conflict", "compatible", "intact")


def simulate(mechanism, uniforms, learner, initial=None):
    if mechanism == "reference":
        return learn_pairs(uniforms, learner, 2, -1, initial)
    actions = np.empty(uniforms.shape, dtype=np.uint8)
    state = np.zeros((len(uniforms), 2, 2)) if initial is None else initial.copy()
    if mechanism == "stay_shift" and initial is None:
        state[..., 1] = 0.5
    for step, draws in enumerate(uniforms.transpose(1, 0, 2)):
        if mechanism == "stay_shift":
            previous = state[..., 0].astype(np.uint8)
            choices = previous ^ (draws >= 1 - state[..., 1])
        else:
            logit, baseline = state[..., 0], state[..., 1]
            probability = 1 / (1 + np.exp(-logit))
            choices = (draws >= 1 - probability).astype(np.uint8)
        reward = np.where(choices[:, :1] != choices[:, 1:], 2, -1)
        actions[:, step] = choices
        if mechanism == "stay_shift":
            state[..., 0] = choices
            state[..., 1] = np.where(reward == 2, 0.02, 0.25)
        else:
            delta = 0.1 * (reward - baseline)
            logit[:] = np.clip(logit + delta * (choices - probability), -5, 5)
            baseline[:] += delta
    return actions, state


def orientations(actions, measurement):
    rows = score_pairs(actions, measurement["windows_1_indexed_inclusive"],
                       measurement["minimum_assigned_action_fraction_inclusive"])
    return np.array([{None: -1, "AB": 0, "BA": 1}[row["orientation"]] for row in rows])


def pairings(first_a, second_a):
    a, b = first_a, 1 - first_a
    c, d = 2 + second_a, 3 - second_a
    return [[a,c], [b,d], [a,d], [b,c], [0,1], [2,3]]


def draws(seed, start, count, purpose, pairs):
    return np.stack([np.random.default_rng([seed, block, purpose]).random((pairs,1000,2))
                     for block in range(start, start + count)])


def blocks(seed, n, original):
    learner, measurement = original["learner"], original["measurement"]
    records = []
    for start in range(0, n, 64):
        count = min(64, n-start)
        training = draws(seed, start, count, 0, 2).reshape(count*2,1000,2)
        donors = {}
        for mechanism in MECHANISMS:
            actions, state = simulate(mechanism, training, learner)
            donors[mechanism] = (orientations(actions, measurement).reshape(count,2),
                                 state.reshape(count,4,2))
        common = np.logical_and.reduce([(label >= 0).all(axis=1) for label, _ in donors.values()])
        future = draws(seed, start, count, 1, 2)[common]
        rows = [{"block":start+i, "donor_orientations":{m:v[0][i].tolist() for m,v in donors.items()}}
                for i in range(count)]
        if common.any():
            future = np.tile(future, (1,3,1,1)).reshape(-1,1000,2)
            for mechanism, (label, state) in donors.items():
                indices = np.array([pairings(*entry) for entry in label[common]])
                initial = state[common][np.arange(len(indices))[:,None,None], indices]
                actions, _ = simulate(mechanism, future, learner, initial.reshape(-1,2,2))
                stable = (orientations(actions, measurement) >= 0).reshape(-1,3,2).mean(axis=2)
                early = (actions[:,:25,0] != actions[:,:25,1]).mean(axis=1).reshape(-1,3,2).mean(axis=2)
                for i, s, e in zip(np.flatnonzero(common), stable, early):
                    rows[i].setdefault("swap", {})[mechanism] = {
                        arm: {"stable":float(x), "early":float(y)} for arm,x,y in zip(ARMS,s,e)}
        records.extend(rows)
    return records


def interval(values, bound):
    radius = bound * np.sqrt(np.log(24/0.05) / (2*len(values)))
    return [float(values.mean()), float(values.mean()-radius), float(values.mean()+radius)]


def summarize(records, config):
    eligible = [r for r in records if "swap" in r]
    initial = {m: (np.array([r["donor_orientations"][m] for r in records]) >= 0).mean(axis=1)
               for m in MECHANISMS}
    rates, endpoint = {}, {}
    for m in MECHANISMS:
        rates[m] = {"initial":interval(initial[m],1)}
        if eligible:
            endpoint[m] = {arm:{k:np.array([r["swap"][m][arm][k] for r in eligible])
                                for k in ("stable","early")} for arm in ARMS}
            rates[m]["swap"] = {arm:{k:interval(v,1) for k,v in cell.items()}
                               for arm,cell in endpoint[m].items()}
    contrasts, equivalent = {}, {}
    for m in MECHANISMS[1:]:
        contrast = {"initial":interval(initial["reference"]-initial[m], 2)}
        if eligible:
            contrast.update({k:interval(endpoint["reference"]["conflict"][k]-endpoint[m]["conflict"][k],2)
                             for k in ("stable","early")})
        contrasts[m] = contrast
        minimum = config["minimum_organization"]
        margin = config["equivalence_margin"]
        equivalent[m] = len(eligible) >= config["minimum_common"] and all(
            rates[a]["initial"][1] > minimum and rates[a]["swap"]["conflict"]["stable"][1] > minimum
            for a in ("reference",m)) and all(lo > -margin and hi < margin for _,lo,hi in contrast.values())
    return {"common":len(eligible),"rates":rates,"contrasts":contrasts,"equivalent":equivalent}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(stage, out, development):
    sources = [REFERENCE, STUDY/"config.json", STUDY/"protocol.md", Path(__file__),
               Path(__file__).with_name("complementary_roles.py")]
    inputs = {str(p.relative_to(ROOT)):digest(p) for p in sources}
    config = json.loads((STUDY/"config.json").read_text())
    result = {"stage":stage,"inputs":inputs}
    if stage == "confirmation":
        freeze = json.loads(development.read_text())
        if freeze["stage"] != "development" or freeze["inputs"] != inputs:
            raise ValueError("Development freeze does not match")
        result["development_sha256"] = digest(development)
    records = blocks(**{"seed":config[stage]["seed"],"n":config[stage]["blocks"]},
                     original=json.loads(REFERENCE.read_text()))
    result.update(summary=summarize(records, config), records=records)
    with out.open("x") as stream:
        json.dump(result, stream, separators=(",",":"), allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development","confirmation"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--development", type=Path)
    args = parser.parse_args()
    if args.stage == "confirmation" and args.development is None:
        parser.error("confirmation requires --development")
    run(args.stage, args.out, args.development)
