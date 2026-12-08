"""Test cross-history recurrence of structural signatures on a ring."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

from .collective_role_frustration import update_encounter

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/independent-organization-recurrence"
PARENT = ROOT / "experiments/collective-role-frustration/config.json"
PAIRS = tuple(itertools.combinations(range(3),2))
DESCRIPTORS = ("sites","edges")
ARMS = ("observed","site_permutation","snapshot_rotation")


def simulate(seed, blocks, sites, sweeps, learner):
    records = []
    for first in range(0, blocks, 32):
        count = min(32, blocks-first)
        tapes = []
        states = np.zeros((count*3,1,sites,2))
        for index, (block, family) in enumerate(itertools.product(range(first,first+count), range(3))):
            rng = np.random.default_rng([seed, block, family, 0])
            if family == 1:
                bias = rng.choice([-0.25,0.25], sites)
            elif family == 2:
                bias = np.roll(np.repeat([-0.25,0.25], sites//2), rng.integers(sites))
                bias *= rng.choice([-1,1])
            else:
                bias = np.zeros(sites)
            states[index,0,:,1] = bias/2
            states[index,0,:,0] = -bias/2
            edges = (np.argsort(rng.random((sweeps,sites)),axis=1) if family == 1
                     else rng.integers(sites,size=(sweeps,sites)))
            uniform = rng.random((sweeps,sites,2))
            mask = np.zeros((sweeps, sites),dtype=bool)
            if family == 1:
                mask[:1024] = rng.random((1024,sites)) < 0.10
            elif family == 2:
                mask[:256] = ((np.arange(256)//32)%2 == 0)[:,None]
            tapes.append((edges, uniform, mask))
        edges, uniforms, mask = map(np.stack, zip(*tapes))
        same = np.zeros(states.shape[:-1],dtype=bool)
        snapshots = np.empty((count*3,128,sites),dtype=np.int8)
        for sweep in range(sweeps):
            for encounter in range(sites):
                choose_edge = edges[:,sweep,encounter]
                indices = np.flatnonzero(mask[:,sweep,encounter])
                saved = states[indices].copy()
                update_encounter(states, same, choose_edge,
                                 uniforms[:,sweep,encounter].T[:,:,None], learner)
                if len(indices):
                    quiet = learner | {"success_payoff":0.0,"failure_payoff":0.0}
                    update_encounter(saved, same[indices], choose_edge[indices],
                                     uniforms[indices,sweep,encounter].T[:,:,None], quiet)
                    states[indices] = saved
            if sweep >= sweeps-128:
                gap = states[:,0,:,1] - states[:,0,:,0]
                snapshots[:,sweep-(sweeps-128)] = np.where(gap == 0, -1, gap > 0)
        records.append(snapshots.reshape(count,3,128,sites))
    return np.concatenate(records)


def signatures(histories, descriptor):
    right = np.roll(histories,-1,axis=-1)
    edge = np.where((histories < 0) | (right < 0),-1,histories != right)
    edge = edge.reshape(*edge.shape[:2],2,64,edge.shape[-1])
    eligible = ((edge == 1).mean(axis=(-1,-2)) >= 0.70).all(axis=-1)
    window = edge if descriptor == "edges" else histories.reshape(*histories.shape[:2],2,64,histories.shape[-1])
    profiles = np.full(window.shape[:3] + window.shape[-1:],-1,dtype=np.int8)
    for value in (0,1):
        profiles[(window == value).mean(axis=-2) >= 0.80] = value
    return profiles, eligible


def matched(left, right, flip_labels):
    keep = np.zeros(len(left),bool)
    for flipped in (right, right[...,::-1]):
        for shift in range(left.shape[-1]):
            aligned = np.roll(flipped,shift,axis=-1)
            for candidate in (aligned, np.where(aligned >= 0,1-aligned,-1)) if flip_labels else (aligned,):
                keep |= (((left == candidate) & (left >= 0)).mean(axis=-1) >= 0.75).all(axis=-1)
    return keep


def surrogates(histories, seed):
    permuted = np.empty_like(histories)
    rotated = np.empty_like(histories)
    for block, rings in enumerate(histories):
        for family, ring in enumerate(rings):
            rng = np.random.default_rng([seed,block,family,1])
            permuted[block,family] = ring[:,rng.permutation(ring.shape[-1])]
            rotated[block,family] = np.stack([np.roll(frame,shift) for frame,shift in
                                             zip(ring,rng.integers(ring.shape[-1],size=len(ring)))])
    return histories, permuted, rotated


def evaluate(histories):
    results = []
    for descriptor in DESCRIPTORS:
        calls = []
        for arm in histories:
            profiles, eligible = signatures(arm, descriptor)
            calls.append(np.column_stack([eligible[:,i] & eligible[:,j] &
                         matched(profiles[:,i],profiles[:,j],descriptor == "sites") for i,j in PAIRS]))
        values = np.array(calls, dtype=int)
        gains = values[0]-values[1:]
        mean = gains.mean(axis=1)
        radius = 2*np.sqrt(np.log(12/0.05)/(2*values.shape[1]))
        results.append({"descriptor":descriptor,"calls":values.tolist(),"rates":values.mean(axis=1).tolist(),
                        "gain":mean.tolist(),"lower":(mean-radius).tolist(),"minimum_gain":float(mean.min())})
    return results


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(stage, out, development):
    files = (Path(__file__), Path(__file__).with_name("collective_role_frustration.py"),
             PARENT, STUDY/"config.json",STUDY/"protocol.md")
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in files}
    config = json.loads((STUDY/"config.json").read_text())
    selected = None
    result = {"stage":stage,"inputs":inputs}
    if stage == "confirmation":
        freeze = json.loads(development.read_text())
        selected = freeze["selected"]
        if freeze["stage"] != "development" or selected not in DESCRIPTORS or freeze["inputs"] != inputs:
            raise ValueError("No matching development freeze")
        result["development_sha256"] = sha(development)
    setting = config[stage]
    histories = simulate(setting["seed"],setting["blocks"], config["sites"],config["sweeps"],
                         json.loads(PARENT.read_text())["learner"])
    rows = evaluate(surrogates(histories, setting["seed"]))
    best = max(rows,key=lambda r:r["minimum_gain"])
    if stage == "development":
        selected = best["descriptor"] if best["minimum_gain"] > config["margin"] else None
    else:
        rows = [r for r in rows if r["descriptor"] == selected]
        result["confirmed"] = bool(np.min(rows[0]["lower"]) > config["margin"])
    result.update(selected=selected,descriptors=rows,blocks=setting["blocks"])
    with out.open("x") as stream:
        json.dump(result, stream, separators=(",",":"), allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("development","confirmation"))
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--development",type=Path)
    args = parser.parse_args()
    if args.stage == "confirmation" and args.development is None:
        parser.error("confirmation requires --development")
    run(args.stage,args.out,args.development)
