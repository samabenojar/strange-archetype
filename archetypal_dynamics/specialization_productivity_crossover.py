"""Locate a productivity crossover in the frozen exchange model."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from .exchange_driven_interdependence import exchanges, stocks, done, SLOTS

STUDY = ROOT / "experiments/specialization-productivity-crossover"
DEPENDENCIES = [Path(__file__).with_name("exchange_driven_interdependence.py")]


def trial(seed, block, config, yields):
    def stream(purpose):
        return np.random.default_rng([seed,block,purpose])
    rounds = config["rounds"]
    types = np.repeat(stream(0).permutation(np.repeat([0,1],4))[:,None],2,axis=1)
    marks = stream(1).random((rounds,SLOTS,2))
    order = np.argsort(stream(2).random((rounds,SLOTS)),axis=1)
    preferred = stream(3).choice([-1,1],(rounds,SLOTS))
    blind_side = stream(4).choice([-1,1],(rounds,SLOTS))
    general = float(done(stocks(marks<config["generalist_yield"],np.broadcast_to([0,1],(SLOTS,2)))).mean())
    rows = []
    for rate in yields:
        initial = stocks(marks<rate,types)
        directed, blind, transfers = exchanges(initial,order,preferred,blind_side)
        rows.append([float(done(directed).mean()),float(done(blind).mean()),float(transfers.mean())])
    return general, rows


def first_passing(yields, intervals, threshold):
    return next((value for value, row in zip(yields,intervals) if row[0]>threshold),None)


def study(config, stage):
    s = config[stage]
    yields = config["specialist_yields"]
    if stage=="confirmation":
        i = yields.index(config["selected"])
        yields = yields[max(0,i-1):i+1]
    pairs = [trial(s["seed"],i,config,yields) for i in range(s["blocks"])]
    general, rows = map(np.asarray,zip(*pairs))
    intervals = [bounded(row-general,-1,1,len(yields)) for row in rows[:,:,0].T]
    selected = first_passing(yields,intervals,config["choose_margin"]) if stage=="development" else config["selected"]
    return {"advance":selected is not None,"selected":selected,"yields":yields,
            "intervals":intervals,"generalist":float(general.mean()),"specialist":rows.mean(axis=0).tolist(),
            "records":[general.tolist(),rows.tolist()],
            "confirmed":stage=="confirmation" and intervals[-1][1]>config["effect_margin"]}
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
        config["selected"] = prior["selected"]
    result.update(study(config,args.stage))
    with args.out.open("x") as stream:
        json.dump(result,stream,separators=(",",":"),allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
