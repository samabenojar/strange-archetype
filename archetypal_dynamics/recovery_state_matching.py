"""Intervene on starting commitment in two frozen learning rules."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from .collective_role_mechanism_equivalence import REFERENCE, ARMS, draws, orientations, pairings, simulate
from .cross_mechanism_recovery import outcome

STUDY = ROOT / "experiments/recovery-state-matching"
DEPENDENCIES = [REFERENCE]+[Path(__file__).with_name(name+".py") for name in
                            ("complementary_roles","collective_role_mechanism_equivalence","cross_mechanism_recovery")]
MODELS = ("reference","policy")
STATES = ("native","matched")


def match_state(state, model, roles, probability, temperature):
    result = state.copy()
    log_odds = np.log(probability/(1-probability))*(2*roles-1)
    if model=="policy":
        result[...,0] = log_odds
    else:
        midpoint = state.mean(axis=-1)
        half = temperature*log_odds/2
        result[...,0], result[...,1] = midpoint-half, midpoint+half
    return result


def blocks(seed, n, original, probability):
    learner, measurement = original["learner"], original["measurement"]
    records = []
    for start in range(0,n,64):
        count = min(n-start,64)
        uniforms = draws(seed,start,count,0,2).reshape(-1,1000,2)
        donors = {}
        for model in MODELS:
            actions, state = simulate(model,uniforms,learner)
            donors[model] = (orientations(actions,measurement).reshape(count,2),state.reshape(count,4,2))
        common = np.logical_and.reduce([(l>=0).all(axis=1) for l,_ in donors.values()])
        rows = [{"block":start+i,"donors":{m:z[0][i].tolist() for m,z in donors.items()}} for i in range(count)]
        if common.any():
            future = np.tile(draws(seed,start,count,1,2)[common],(1,3,1,1)).reshape(-1,1000,2)
            for model, (label,state) in donors.items():
                label = label[common]
                layout = np.array([pairings(*row) for row in label])
                index = np.arange(len(layout))[:,None,None]
                initial = state[common][index,layout].reshape(-1,2,2)
                roles = np.stack([label,1-label],axis=-1).reshape(-1,4)[index,layout].reshape(-1,2)
                adjusted = match_state(initial,model,roles,probability,learner["softmax_temperature"])
                for state_name, entry in zip(STATES,(initial,adjusted)):
                    actions,_ = simulate(model,future,learner,entry)
                    for i, matrix in zip(np.flatnonzero(common),outcome(actions,measurement)):
                        arm = rows[i].setdefault("outcomes",{}).setdefault(model,{})
                        arm[state_name] = dict(zip(ARMS,matrix.tolist()))
        records.extend(rows)
    return records


def study(config,stage):
    s = config[stage]
    records = blocks(s["seed"],s["blocks"],json.loads(REFERENCE.read_text()),config["pref_probability"])
    common = [r["outcomes"] for r in records if "outcomes" in r]
    result = {"records":records,"common":len(common),"advance":True}
    if not common:
        return result
    starts = {}
    for state_name in STATES:
        starts[state_name] = {}
        for model in MODELS:
            cells = {arm:np.array([r[model][state_name][arm] for r in common]) for arm in ARMS}
            starts[state_name][model] = cells
    penalties = {k:{m:v["compatible"][:,0]-v["conflict"][:,0] for m,v in cells.items()}
                 for k,cells in starts.items()}
    gaps = [penalties[k]["policy"]-penalties[k]["reference"] for k in STATES]
    intervals = [bounded(x,-2,2,3) for x in gaps]+[bounded(gaps[0]-gaps[1],-4,4,3)]
    valid = stage=="confirmation" and len(common)>=config["minimum_eligible"]
    margin = config["margin"]
    return result | {"intervals":intervals,"remaining_gap":valid and intervals[1][1]>margin,
                     "equivalent":valid and intervals[1][1]>-margin and intervals[1][2]<margin,
                     "attenuated":valid and intervals[2][1]>margin,
                     "means":{k:{m:{a:p.mean(axis=0).tolist() for a,p in v.items()}
                                 for m,v in cells.items()} for k,cells in starts.items()}}
def bounded(values, low, high, family):
    n = len(values)
    mean = float(np.mean(values))
    radius = (high-low)*np.sqrt(np.log(40*family)/(2*n))
    return [mean,float(max(low,mean-radius)),float(min(high,mean+radius))]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("development","confirmation"))
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--development",type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    config = json.loads((STUDY/"config.json").read_text())
    files = [Path(__file__),STUDY/"config.json",STUDY/"protocol.md",*DEPENDENCIES]
    inputs = {str(p.relative_to(ROOT)):digest(p) for p in files}
    result = {"stage":args.stage,"inputs":inputs}
    if args.stage == "confirmation":
        if args.development is None:
            parser.error("confirmation requires --development")
        prior = json.loads(args.development.read_text())
        if prior["stage"] != "development" or prior["inputs"] != inputs or not prior["advance"]:
            raise ValueError("No qualifying development record with matching frozen inputs")
        result["development_sha256"] = digest(args.development)
    result.update(study(config,args.stage))
    with args.out.open("x") as stream:
        json.dump(result,stream,separators=(",",":"),allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
