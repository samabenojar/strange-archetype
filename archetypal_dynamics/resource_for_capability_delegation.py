"""Test whether agents learn to purchase a capability they lack."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]

STUDY = ROOT / "experiments/resource-for-capability-delegation"
DEPENDENCIES = []


def execute(foreign, action, provider, budget):
    paid = action != 0
    if np.any((budget == 0) & paid):
        raise AssertionError("Request exceeded available tokens")
    success = np.where(paid, (action==provider)==foreign, ~foreign)
    return success, paid, budget-paid


def experiment(config,stage):
    s = config[stage]
    n, train, test = s["blocks"],config["training"],config["evaluation"]
    steps = train+test
    def stream(i,purpose):
        return np.random.default_rng([s["seed"],i,purpose])
    provider = np.array([stream(i,0).integers(1,3) for i in range(n)])
    tasks = np.stack([stream(i,1).random(steps) < .5 for i in range(n)])
    draws = np.stack([stream(i,2).random((steps,2)) for i in range(n)])
    blind = np.stack([stream(i,3).integers(1,3,steps) for i in range(n)])
    balance = np.ones(n,dtype=int)
    value = np.zeros((n,2,3,3))
    index = np.arange(n)
    totals = np.zeros((n,5),int)
    receipts = np.zeros((n,2),int)
    for step in range(steps):
        if step and step%4==0:
            balance = np.minimum(balance+1,2)
        demand = tasks[:,step]
        scores = value[index,demand.astype(int),balance].copy()
        valid = np.where(balance==0,1,3)
        scores[balance==0,1:] = -np.inf
        tied = scores==scores.max(axis=1,keepdims=True)
        rank = (draws[:,step,1]*tied.sum(axis=1)).astype(int)
        greedy = (np.cumsum(tied,axis=1)>rank[:,None]).argmax(axis=1)
        random = (draws[:,step,1]*valid).astype(int)
        action = np.where((step<train) & (draws[:,step,0]<.1),random,greedy)
        old_balance = balance
        success, paid, balance = execute(demand,action,provider,balance)
        if step<train:
            prior = value[index,demand.astype(int),old_balance,action]
            value[index,demand.astype(int),old_balance,action] += .1*(success.astype(float)-.2*paid-prior)
        else:
            blind_success = (~demand) | (paid & (blind[:,step]==provider))
            totals += np.column_stack([demand, success & demand, blind_success & demand,paid,success])
            receipts[index[paid],action[paid]-1] += 1
    if not np.array_equal(receipts.sum(axis=1),totals[:,3]):
        raise AssertionError("Provider receipts did not match requester spending")
    return provider,totals,receipts


def study(config,stage):
    provider, totals, receipts = experiment(config,stage)
    demands, paid_success, blind_success, tokens, all_success = totals.T
    paid = paid_success/np.maximum(demands,1)
    blind = blind_success/np.maximum(demands,1)
    intervals = [bounded(paid,0,1,2), bounded(paid-blind,-1,1,2)]
    return {"advance":True,"intervals":intervals,"provider":provider.tolist(),"records":totals.tolist(),
            "columns":["foreign_demand","foreign_paid","foreign_blind","tokens_spent","completed"],
            "receipts":receipts.tolist(),"means":{"foreign_paid":float(paid.mean()),
                "foreign_blind":float(blind.mean()),"tokens_per_round":float(tokens.mean()/config["evaluation"]),
                "net_value_per_round":float((all_success-.2*tokens).mean()/config["evaluation"])},
            "confirmed":stage=="confirmation" and all(row[1]>config["margin"] for row in intervals)}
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
