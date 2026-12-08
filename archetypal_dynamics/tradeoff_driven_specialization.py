"""Separate narrow production from complementary specialization."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

STUDY = ROOT / "experiments/tradeoff-driven-specialization"
REFERENCE = ROOT / "experiments/complementary-role-specialization/config.json"
DEPENDENCIES = [REFERENCE]


def finished(actions):
    units_b = actions.sum(axis=-1)
    return np.minimum(units_b, 4-units_b)


def specialist(actions, windows, cutoff):
    result = np.full(actions.shape[::2], -1, dtype=int)
    for narrow in (0,2):
        stable = np.logical_and.reduce([(actions[:,lo-1:hi] == narrow).mean(axis=1) >= cutoff
                                        for lo,hi in windows])
        result[stable] = narrow
    return result


def train(draws, costs, learner):
    pairs, rounds, _ = draws.shape
    actions = np.empty(draws.shape,dtype=np.uint8)
    values = np.full((pairs,2,3),learner["initial_action_value"],dtype=float)
    row, player = np.arange(pairs)[:,None], np.arange(2)
    for step, uniform in enumerate(draws.transpose(1,0,2)):
        scaled = (values-values.max(axis=-1,keepdims=True))/learner["softmax_temperature"]
        mass = np.exp(scaled)
        cdf = np.cumsum(mass,axis=-1)/mass.sum(axis=-1,keepdims=True)
        choice = (uniform[...,None] >= cdf[...,:2]).sum(axis=2)
        old = values[row,player,choice]
        payoff = finished(choice)[:,None]-costs[choice]
        values[row,player,choice] = old+learner["learning_rate"]*(payoff-old)
        actions[:,step] = choice
    return actions


def measurements(actions, measurement):
    roles = specialist(actions, measurement["windows_1_indexed_inclusive"],
                       measurement["minimum_assigned_action_fraction_inclusive"]).reshape(-1,2,2)
    left, right = roles.transpose(2,0,1)
    def complementary(a,b):
        return ((a+b==2) & (a>=0) & (b>=0)).mean(axis=1)
    return np.column_stack([(roles>=0).mean(axis=(1,2)),complementary(left,right),
                           complementary(left,right[:,::-1]),
                           finished(actions[:,800:]).mean(axis=1).reshape(-1,2).mean(axis=1),
                           (actions[:,800:]==1).mean(axis=(1,2)).reshape(-1,2).mean(axis=1),
                           (roles==0).mean(axis=(1,2)), (roles==2).mean(axis=(1,2))])


def study(config, stage):
    source = json.loads(REFERENCE.read_text())
    setup = config[stage]
    draws = np.concatenate([np.random.default_rng([setup["seed"],i,0]).random((2,1000,2))
                            for i in range(setup["blocks"])])
    costs = {str(c):[0,c,0] for c in config["costs"]}
    costs["flat"] = [config["flat_cost"]]*3
    rows = {name:measurements(train(draws,np.asarray(cost),source["learner"]),source["measurement"])
            for name,cost in costs.items()}
    primary = rows[str(config["primary_cost"])]
    contrasts = [primary[:,0]-rows["0"][:,0],primary[:,0]-rows["flat"][:,0],primary[:,1]-primary[:,2]]
    intervals = [bounded(a,-1,1,3) for a in contrasts]
    return {"advance":True,"block_count":setup["blocks"],"records":{k:v.tolist() for k,v in rows.items()},
            "columns":["specialist","complementary","rewired","goods","broad","AA","BB"],
            "means":{k:v.mean(axis=0).tolist() for k,v in rows.items()},"intervals":intervals,
            "confirmed":stage=="confirmation" and all(i[1]>config["margin"] for i in intervals)}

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
