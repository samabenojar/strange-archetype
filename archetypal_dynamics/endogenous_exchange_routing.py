"""Learn local exchange partners from realized contribution feedback."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from .exchange_driven_interdependence import done, SLOTS

STUDY = ROOT / "experiments/endogenous-exchange-routing"
DEPENDENCIES = [Path(__file__).with_name("exchange_driven_interdependence.py")]


def batch_play(initial, order, draws, values, strategy, config, learn=False):
    inventory = initial.copy()
    offered = initial.max(axis=2)==2
    rows = np.arange(len(initial))
    completed = np.zeros(len(rows),int)
    for step, sender in enumerate(order.T):
        i = rows[offered[rows,sender]]
        source = sender[i]
        targets = (source[:,None]+[-1,1]) % SLOTS
        kind = initial[i,source].argmax(axis=1)
        scores = values[i,source]
        if strategy == "oracle":
            scores = ((inventory[i[:,None],targets,kind[:,None]]==0)
                      & (inventory[i[:,None],targets,1-kind[:,None]]>0))
        uniform = draws[i,step]
        random_side = (uniform[:,1] >= .5).astype(int)
        explore = (strategy=="random") | (learn & (uniform[:,0]<config["epsilon"]))
        use_random = explore | (scores[:,0]==scores[:,1])
        side = np.where(use_random,random_side,scores.argmax(axis=1))
        target = targets[np.arange(len(i)),side]
        gain = (inventory[i,target,kind]==0) & (inventory[i,target,1-kind]>0)
        inventory[i,source,kind] -= 1
        inventory[i,target,kind] += 1
        if learn:
            values[i,source,side] += config["alpha"]*(gain-values[i,source,side])
        completed[i] += gain
    if (inventory<0).any() or not np.array_equal(inventory.sum(axis=1),initial.sum(axis=1)):
        raise AssertionError("Exchange violated stock conservation")
    jobs = done(inventory).sum(axis=1)
    if not np.array_equal(jobs,completed):
        raise AssertionError("Incremental jobs disagree with completed output")
    return np.column_stack([offered.sum(axis=1),completed,jobs])


def play(initial, order, draws, values, strategy, config, learn=False):
    return tuple(batch_play(initial[None],order[None],draws[None],values[None],strategy,config,learn)[0])


def trials(seed, start, count, config):
    def stream(block,purpose):
        return np.random.default_rng([seed,block,purpose])
    train, test = config["training_rounds"], config["test_rounds"]
    total = train+test
    blocks = range(start,start+count)
    roles = np.stack([stream(i,0).permutation(np.repeat([0,1],4)) for i in blocks])
    marks = np.stack([stream(i,1).random((total,SLOTS,2))<config["yield"] for i in blocks])
    initial = ((marks[...,None]) & (roles[:,None,:,None,None]==np.arange(2))).sum(axis=3)
    order = np.argsort(np.stack([stream(i,2).random((total,SLOTS)) for i in blocks]),axis=2)
    draws = np.stack([stream(i,3).random((total,SLOTS,2)) for i in blocks])
    values = np.zeros((count,SLOTS,2))
    for i in range(train):
        batch_play(initial[:,i],order[:,i],draws[:,i],values,"learned",config,learn=True)
    sums = np.zeros((count,3,3),dtype=int)
    for i in range(train,total):
        for j, strategy in enumerate(("learned","random","oracle")):
            sums[:,j] += batch_play(initial[:,i],order[:,i],draws[:,i],values,strategy,config)
    if np.any(np.ptp(sums[:,:,0],axis=1)!=0):
        raise AssertionError("Evaluation transfer volume was not matched")
    return [{"roles":r.tolist(),"values":v.tolist(),"totals":t.tolist()}
            for r,v,t in zip(roles,values,sums)]


def study(config,stage):
    s = config[stage]
    rows = []
    for start in range(0,s["blocks"],128):
        rows.extend(trials(s["seed"],start,min(128,s["blocks"]-start),config))
    totals = np.array([r["totals"] for r in rows])
    transferred = totals[:,:,0]
    rates = totals[:,:,1]/np.maximum(transferred,1)
    estimate = bounded(rates[:,0]-rates[:,1],-1,1,1)
    return {"advance":True,"records":rows,"learned_minus_random":estimate,
            "delivery_per_transfer":rates.mean(axis=0).tolist(),
            "jobs_per_agent_round":(totals[:,:,2].mean(axis=0)/(SLOTS*config["test_rounds"])).tolist(),
            "zero_offer_groups":int((transferred[:,0]==0).sum()),
            "confirmed":stage=="confirmation" and estimate[1]>config["margin"]}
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
