"""Test productive interdependence with matched exchange opportunities."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

STUDY = ROOT / "experiments/exchange-driven-interdependence"
DEPENDENCIES = []
SLOTS = 8


def stocks(marks, types):
    return ((marks[...,None]) & (types[...,None] == np.arange(2))).sum(axis=2)


def exchanges(initial, order, preferred, blind_side):
    directed, blind = initial.copy(), initial.copy()
    rows = np.arange(len(initial))
    transfers = np.zeros(len(rows),int)
    for step, sender in enumerate(order.T):
        surplus = initial[rows,sender]
        kind = surplus.argmax(axis=1)
        first = (sender+preferred[rows,step]) % SLOTS
        second = (sender-preferred[rows,step]) % SLOTS
        first_needs = directed[rows,first,kind] == 0
        second_needs = directed[rows,second,kind] == 0
        target = np.where(first_needs,first,second)
        take = ((surplus==2).any(axis=1)) & (first_needs | second_needs)
        i, source, resource = rows[take], sender[take], kind[take]
        directed[i,source,resource] -= 1
        directed[i,target[take],resource] += 1
        blind_target = (sender+blind_side[rows,step]) % SLOTS
        blind[i,source,resource] -= 1
        blind[i,blind_target[take],resource] += 1
        transfers += take
    for final in (directed,blind):
        if (final<0).any() or not np.array_equal(initial.sum(axis=1),final.sum(axis=1)):
            raise AssertionError("Exchange changed total resources")
    return directed,blind,transfers


def done(stock):
    return (stock>0).all(axis=2)


def trial(seed, block, config):
    rng = np.random.default_rng([seed,block,0])
    rounds = config["rounds"]
    roles = rng.permutation(np.repeat([0,1],4))
    focal = int(rng.integers(SLOTS))
    marks = rng.random((rounds,SLOTS,2)) < config["yield"]
    order = np.argsort(rng.random((rounds,SLOTS)),axis=1)
    preferred = rng.choice([-1,1],(rounds,SLOTS))
    blind_side = rng.choice([-1,1],(rounds,SLOTS))
    specialist = np.repeat(roles[:,None],2,axis=1)
    generalist = np.broadcast_to([0,1],(SLOTS,2))
    rows = []
    for types in (specialist,generalist):
        initial = stocks(marks,types)
        directed, blind, transfers = exchanges(initial,order,preferred,blind_side)
        rows.append([float(done(initial).mean()),float(done(directed).mean()),
                     float(done(blind).mean()),float(transfers.mean()), int(initial.sum())])
        if types is specialist:
            silenced = initial.copy()
            silenced[:,focal] = 0
            without, _, _ = exchanges(silenced,order,preferred,blind_side)
            delta = done(directed).astype(int)-done(without).astype(int)
            if (delta<0).any() or (delta.sum(axis=1)>2).any():
                raise AssertionError("Silencing exceeded the covered-site bound")
            delta[:,focal] = 0
            gain = delta.sum(axis=1).mean()
    return {"roles":roles.tolist(),"focal":focal,"specialist":rows[0],"generalist":rows[1],
            "others_gain":float(gain)}


def study(config,stage):
    setup = config[stage]
    rows = [trial(setup["seed"],i,config) for i in range(setup["blocks"])]
    specialist = np.array([r["specialist"] for r in rows])
    contrasts = [specialist[:,1]-specialist[:,0],specialist[:,1]-specialist[:,2],
                 [r["others_gain"] for r in rows]]
    intervals = [bounded(v,lo,hi,3) for v,(lo,hi) in zip(contrasts,[(0,1),(-1,1),(0,2)])]
    return {"advance":True,"records":rows,"intervals":intervals,
            "means":{key:np.mean([r[key] for r in rows],axis=0).tolist()
                     for key in ("specialist","generalist")},
            "columns":["blocked","directed","blind","transfers","total_supply"],
            "confirmed":stage=="confirmation" and all(row[1]>m for row,m in zip(intervals,config["margins"]))}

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
