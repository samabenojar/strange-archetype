"""Factorial intervention on founders and newcomers during turnover."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from .collective_role_frustration import update_encounter
from .collective_role_turnover import (PARENT, STUDY as PARENT_STUDY, classify,
                                       donor_states, encounters, prepare_copies, snapshot)

STUDY = ROOT / "experiments/collective-memory-carriers"
DEPENDENCIES = [PARENT,PARENT_STUDY/"config.json",Path(__file__).with_name("collective_role_turnover.py"),
                Path(__file__).with_name("collective_role_frustration.py")]
ARMS = ("sham","newcomers","founders","both")


def reverse_values(state, newcomers):
    flip = np.stack([np.zeros_like(newcomers),newcomers,~newcomers,np.ones_like(newcomers)],axis=1)
    return np.where(flip[:,None,:,:,None],state[...,::-1],state)


def effects(score):
    sham, new, old, both = score.T
    return np.column_stack([(sham-new+old-both)/2,(sham-old+new-both)/2,old-new])


def follow(config, learner, stage, states, indices):
    out = []
    for begin in range(0,len(indices),48):
        blocks = indices[begin:begin+48]
        count = len(blocks)
        seed = config[stage]["seed"]
        copies,order,rotations = prepare_copies(states[blocks],blocks,seed)
        q = np.repeat(copies[:,:,:1],4,axis=2)
        values = q.reshape(count,8,32,2)
        original = snapshot(q)[:,:,0]
        rules = np.zeros(values.shape[:-1],bool)
        arrivals = np.argsort(order,axis=1)*8
        first = config["intervention_sweep"]
        horizon = 248 + config["post_sweeps"]
        half = config["primary_half_window"]
        tail = np.zeros((2*half,count,2,4),dtype=np.int8)
        success_count = np.zeros((count,8),int)
        for sweep,(edges,draws) in enumerate(encounters(seed,2,blocks,32,horizon)):
            if sweep <= 248 and sweep%8 == 0:
                q *= (arrivals[:,None,None,:,None] != sweep)
            if sweep == first:
                newcomers = arrivals < first
                if np.any(newcomers.sum(axis=1)!=16):
                    raise AssertionError("Intervention requires two equally sized cohorts")
                q[:] = reverse_values(q,newcomers)
            late = sweep-(horizon-2*half)
            for step in range(32):
                success = update_encounter(values,rules,edges[:,step],draws[:,step].T[:,:,None],learner)
                if late >= 0:
                    success_count += success
            if late >= 0:
                tail[late] = snapshot(q)
        final = classify(tail,half,config["primary_fraction"])
        production = success_count.reshape(count,2,4)/(64*32)
        for i, block in enumerate(blocks):
            out.append({"block":int(block),"rotation":rotations[i],"order":order[i].tolist(),
                        "original":original[i].tolist(),"final":final[i].tolist(),"production":production[i].tolist()})
    return out


def study(config,stage):
    config = json.loads((PARENT_STUDY/"config.json").read_text()) | config
    learner = json.loads(PARENT.read_text())["learner"]
    states, history = donor_states(config,learner,stage)
    label = classify(history,64,config["qualification_fraction"])
    indices = np.flatnonzero(label>=0)
    result = {"attempted":len(states),"eligible":len(indices),"donor_labels":label.tolist(),
              "advance":False,"arms":ARMS}
    if len(indices)<config[stage]["minimum"]:
        return result
    rows = follow(config,learner,stage,states,indices)
    original = np.array([r["original"] for r in rows])[:,:,None]
    final = np.array([r["final"] for r in rows])
    score = ((final==original).mean(axis=1)-(final==1-original).mean(axis=1))/2
    intervals = [bounded(v,-0.5,0.5,7) for v in score.T]
    contrast = [bounded(v,-1,1,7) for v in effects(score).T]
    advance = intervals[0][0]>config["sham_gate"] and intervals[3][0]< -config["sham_gate"]
    return result | {"records":rows,"advance":advance,"scores":intervals,"newcomer_founder_difference":contrast,
                     "confirmed_carriers":[name for name,e in zip(ARMS[1:3],contrast)
                                           if stage=="confirmation" and advance and e[1]>config["margin"]],
                     "production":np.mean([r["production"] for r in rows],axis=(0,1)).tolist(),
                     "unclassified":(final==-1).mean(axis=(0,1)).tolist()}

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
