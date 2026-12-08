"""Compare recovery in the two strongly qualifying role learners."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from .collective_role_mechanism_equivalence import REFERENCE, ARMS, draws, orientations, pairings, simulate

STUDY = ROOT / "experiments/cross-mechanism-recovery"
DEPENDENCIES = [REFERENCE,Path(__file__).with_name("collective_role_mechanism_equivalence.py"),
                Path(__file__).with_name("complementary_roles.py")]
MODELS = ("reference","policy")
WINDOWS = ((0,25),(25,50),(50,100))


def outcome(actions, measurement):
    done = actions[:,:,0] != actions[:,:,1]
    rates = [done[:,first:last].mean(axis=1).reshape(-1,3,2).mean(axis=2)
             for first,last in WINDOWS]
    qualifies = (orientations(actions,measurement)>=0).reshape(-1,3,2).mean(axis=2)
    return np.stack([*rates,qualifies],axis=-1)


def blocks(seed, n, original):
    learner, measurement = original["learner"], original["measurement"]
    records = []
    for start in range(0,n,64):
        size = min(n-start,64)
        uniforms = draws(seed,start,size,0,2).reshape(-1,1000,2)
        donors = {}
        for model in MODELS:
            actions,state = simulate(model,uniforms,learner)
            donors[model] = (orientations(actions,measurement).reshape(size,2),state.reshape(size,4,2))
        common = np.logical_and.reduce([(l>=0).all(axis=1) for l,_ in donors.values()])
        rows = [{"block":start+i,"donors":{m:a[0][i].tolist() for m,a in donors.items()}}
                for i in range(size)]
        if common.any():
            future = np.tile(draws(seed,start,size,1,2)[common],(1,3,1,1)).reshape(-1,1000,2)
            for model,(label,state) in donors.items():
                layouts = np.array([pairings(*pair) for pair in label[common]])
                initial = state[common][np.arange(len(layouts))[:,None,None],layouts].reshape(-1,2,2)
                actions,_ = simulate(model,future,learner,initial)
                for i, matrix in zip(np.flatnonzero(common),outcome(actions,measurement)):
                    rows[i].setdefault("swaps",{})[model] = dict(zip(ARMS,matrix.tolist()))
        records.extend(rows)
    return records


def study(config,stage):
    setting = config[stage]
    records = blocks(setting["seed"],setting["blocks"],json.loads(REFERENCE.read_text()))
    common = [r["swaps"] for r in records if "swaps" in r]
    result = {"records":records,"common":len(common),"advance":True}
    if not common:
        return result | {"decision":"unresolved"}
    matrices = {m:{arm:np.array([r[m][arm] for r in common]) for arm in ARMS} for m in MODELS}
    early, late = {}, {}
    for model, cells in matrices.items():
        early[model] = cells["compatible"][:,0]-cells["conflict"][:,0]
        late[model] = cells["conflict"][:,3]
    intervals = {"early_penalty_delta":bounded(early["policy"]-early["reference"],-2,2,4),
                 "late_recovery_delta":bounded(late["policy"]-late["reference"],-1,1,4)}
    positive = {m:bounded(v,0,1,4) for m,v in late.items()}
    margin = config["margin"]
    decision = "unresolved"
    if stage=="confirmation" and len(common)>=config["minimum_eligible"]:
        if any(lo>margin or hi< -margin for _,lo,hi in intervals.values()):
            decision = "practically different"
        elif all(lo> -margin and hi<margin for _,lo,hi in intervals.values()) and all(
                v[1]>config["minimum_late"] for v in positive.values()):
            decision = "equivalent"
    return result | {"decision":decision,"intervals":intervals,"late":positive,
                     "early_penalty":{m:float(v.mean()) for m,v in early.items()},
                     "means":{m:{k:v.mean(axis=0).tolist() for k,v in cells.items()}
                              for m,cells in matrices.items()}}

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
