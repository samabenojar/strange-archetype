"""Discover and experimentally probe behavioral roles in local foraging."""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments/open-ended-role-differentiation"
N, SIZE, ACTIONS, STATES = 8, 64, 7, 192
SOURCE = np.array([8, 40])
DEPOT = np.array([12, 44])
CELLS = np.arange(SIZE)
X, Y = CELLS % 8, CELLS // 8
NEIGHBORS = np.stack([8*Y+(X+1)%8,8*Y+(X-1)%8,8*((Y+1)%8)+X,8*((Y-1)%8)+X],axis=1)
DX = np.abs(X[:,None]-X)
DY = np.abs(Y[:,None]-Y)
NEAR = np.minimum(DX,8-DX)+np.minimum(DY,8-DY) <= 2
TILE = np.zeros(SIZE,dtype=int)
TILE[SOURCE], TILE[DEPOT] = 1, 2


@dataclass
class World:
    position: np.ndarray
    cargo: np.ndarray
    ground: np.ndarray
    last_holder: np.ndarray
    q: np.ndarray

    def copy(self):
        return World(*(array.copy() for array in vars(self).values()))


def initialize(seed, indices):
    position = np.stack([np.random.default_rng([seed,i,0]).integers(SIZE,size=N) for i in indices])
    count = len(position)
    return World(position,np.zeros((count,N),int),np.zeros((count,SIZE),int),
                 np.full((count,SIZE),-1,int),np.zeros((count,N,STATES,ACTIONS)))


def state(world):
    position = world.position
    row = np.arange(len(position))[:,None]
    occupied = world.ground[row,position] != 0
    nearby = world.ground[row[:,:,None],NEIGHBORS[position]] != 0
    mask = (nearby * (1 << np.arange(4))).sum(axis=-1)
    return (((world.cargo != 0)*3+TILE[position])*2+occupied)*16+mask


def act(values, exploration, choice):
    tied = values == values.max(axis=-1,keepdims=True)
    rank = (choice*tied.sum(axis=-1)).astype(int)
    greedy = ((np.cumsum(tied,axis=-1)>rank[...,None]) & tied).argmax(axis=-1)
    return np.where(exploration < 0.05,(choice*ACTIONS).astype(int),greedy)


def sweep(world, tape, spawn, step, learn, ledger=None):
    row = np.arange(len(world.position))
    empty = world.ground[:,SOURCE] == 0
    births = empty & (spawn < 0.25)
    world.ground[:,SOURCE] = np.where(births,1+2*step+np.arange(2),world.ground[:,SOURCE])
    intents = np.argsort(tape[:,:,0],axis=1)
    observed = np.empty_like(world.position)
    context = np.empty_like(world.position)
    actions = np.empty_like(world.position)
    rewards = np.zeros_like(world.position)
    deliveries = np.zeros(len(row),int)
    for agent in intents.T:
        pos = world.position[row,agent]
        local = state(world)[row,agent]
        draw = tape[row,agent]
        action = act(world.q[row,agent,local],draw[:,1],draw[:,2])
        observed[row,agent], context[row,agent], actions[row,agent] = local, pos*STATES+local, action
        item = world.cargo[row,agent]
        ground = world.ground[row,pos]
        pick = (action == 4) & (item == 0) & (ground != 0)
        deliver = (action == 5) & (item != 0) & (TILE[pos] == 2)
        drop = (action == 5) & (item != 0) & (ground == 0) & ~deliver
        move = action < 4
        previous = world.last_holder[row,pos]
        if ledger is not None:
            for i in row[pick & (previous >= 0) & (previous != agent)]:
                ledger[i].append([step,int(ground[i]),int(previous[i]),int(agent[i])])
            for i in row[deliver]:
                ledger[i].append([step,int(item[i]),int(agent[i]),-1])
        world.ground[row[pick],pos[pick]] = 0
        world.last_holder[row[pick],pos[pick]] = -1
        world.ground[row[drop],pos[drop]] = item[drop]
        world.last_holder[row[drop],pos[drop]] = agent[drop]
        world.cargo[row,agent] = np.where(pick,ground,np.where(drop | deliver,0,item))
        world.position[row[move],agent[move]] = NEIGHBORS[pos[move],action[move]]
        deliveries += deliver
        rewards += NEAR[pos[:,None],world.position] * deliver[:,None]
    if learn:
        i, a = row[:,None], np.arange(N)
        old = world.q[i,a,observed,actions]
        nxt = world.q[i,a,state(world)].max(axis=-1)
        world.q[i,a,observed,actions] = old + 0.1*(rewards+0.95*nxt-old)
    return context, actions, deliveries


def train(seed, count, duration, window):
    world = initialize(seed,range(count))
    rng = [np.random.default_rng([seed,i,1]) for i in range(count)]
    contexts = np.empty((count,2*window,N),dtype=np.int16)
    actions = np.empty_like(contexts,dtype=np.int8)
    deliveries = np.zeros(count,int)
    ledger = [[] for _ in range(count)]
    for step in range(duration):
        tape = np.stack([r.random((N,3)) for r in rng])
        spawn = np.stack([r.random(2) for r in rng])
        recent = step >= duration-2*window
        c, a, d = sweep(world,tape,spawn,step,True,ledger if recent else None)
        if recent:
            index = step-(duration-2*window)
            contexts[:,index], actions[:,index] = c, a
            deliveries += d
    return world, contexts, actions, deliveries, ledger


def expected_actions(context, actions):
    counts = np.zeros((SIZE*STATES,ACTIONS))
    np.add.at(counts,(context.ravel(),actions.ravel()),1)
    pooled = counts.reshape(SIZE,STATES,ACTIONS).sum(axis=0)
    by_state = (pooled+8/ACTIONS)/(pooled.sum(axis=1,keepdims=True)+8)
    return (counts+8*np.tile(by_state,(SIZE,1)))/(counts.sum(axis=1,keepdims=True)+8)


def profiles(context, actions, expected):
    return (np.eye(ACTIONS)[actions]-expected[context]).mean(axis=1)


def labels(features, fit):
    normalized = (features-fit["center"])/fit["scale"]
    return ((normalized[...,None,:]-fit["centroids"])**2).sum(axis=-1).argmin(axis=-1)


def fit_profiles(features):
    flat = features.reshape(-1,ACTIONS)
    center = flat.mean(axis=0)
    scale = flat.std(axis=0)
    scale[scale == 0] = 1
    z = (flat-center)/scale
    first = z[(z*z).sum(axis=1).argmax()]
    second = z[((z-first)**2).sum(axis=1).argmax()]
    fit = {"center":center,"scale":scale,"centroids":np.stack([first,second])}
    previous = None
    for _ in range(100):
        label = labels(flat,fit)
        if np.array_equal(previous,label):
            break
        if not np.any(label==0) or not np.any(label==1):
            break
        fit["centroids"] = np.stack([z[label==j].mean(axis=0) for j in (0,1)])
        previous = label
    fit["centroids"] = np.array(sorted(fit["centroids"].tolist()))
    return {k:v.tolist() for k,v in fit.items()}


def donor_matches(role, active):
    matches = []
    for run, (classification,rates) in enumerate(zip(role,active)):
        for target in range(N):
            difference = abs(rates-rates[target])
            choices = []
            for label in (classification[target],1-classification[target]):
                eligible = np.flatnonzero((classification==label) & (difference<=0.10)
                                         & (np.arange(N)!=target))
                if eligible.size:
                    choices.append(int(eligible[np.argmin(difference[eligible])]))
            if len(choices) == 2:
                matches.append((run,target,*choices))
    return matches


def challenges(world, matches, seed, first_step, duration):
    effects = []
    for first in range(0,len(matches),64):
        entries = matches[first:first+64]
        run,target,same,other = np.array(entries).T
        base = World(*(array[run].copy() for array in vars(world).values()))
        arms = [base.copy(),base.copy()]
        row = np.arange(len(run))
        for arm, donors in zip(arms,(same,other)):
            arm.q[row,target] = world.q[run,donors]
        rng = [np.random.default_rng([seed,int(i),int(a),2]) for i,a in zip(run,target)]
        counts = np.zeros((2,len(run)),int)
        for step in range(first_step,first_step+duration):
            tape = np.stack([r.random((N,3)) for r in rng])
            spawn = np.stack([r.random(2) for r in rng])
            for index, arm in enumerate(arms):
                counts[index] += sweep(arm,tape,spawn,step,False)[2]
        effects.extend(counts.T.tolist())
    return effects


def estimate(values, seed):
    values = np.array(values,dtype=float)
    if not len(values):
        return None
    rng = np.random.default_rng(seed)
    draws = values[rng.integers(len(values),size=(20000,len(values)))].mean(axis=1)
    return [float(values.mean()),*np.quantile(draws,[.0125,.9875]).tolist()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(stage, out, development):
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in
              (Path(__file__),STUDY/"protocol.md",STUDY/"config.json")}
    config = json.loads((STUDY/"config.json").read_text())
    settings = config[stage]
    seed, count = settings["seed"], settings["runs"]
    duration, window = config["sweeps"], config["window"]
    result = {"stage":stage,"inputs":inputs}
    freeze = None
    if stage == "confirmation":
        freeze = json.loads(development.read_text())
        if freeze["stage"] != "development" or not freeze["advance"] or freeze["inputs"] != inputs:
            raise ValueError("No matching qualifying development record")
        result["development_sha256"] = sha(development)
    world, c, a, deliveries, ledger = train(seed,count,duration,window)
    expected = expected_actions(c[:,:window],a[:,:window]) if freeze is None else np.array(freeze["expected"])
    early = profiles(c[:,:window],a[:,:window],expected)
    late = profiles(c[:,window:],a[:,window:],expected)
    fit = fit_profiles(early) if freeze is None else freeze["fit"]
    first, second = labels(early,fit), labels(late,fit)
    expected_agreement = (first[:,:,None] == second[:,None,:]).mean(axis=(1,2))
    persistence = (first == second).mean(axis=1)-expected_agreement
    active = (a[:,window:] != 6).mean(axis=1)
    matches = donor_matches(second, active)
    counts = challenges(world,matches,seed,duration,config["challenge"])
    by_run = [[] for _ in range(count)]
    for (i,*_), (same,other) in zip(matches,counts):
        by_run[i].append(same-other)
    effects = [float(np.mean(row)) if row else None for row in by_run]
    delivery = estimate([x for x in effects if x is not None],seed+2)
    agreement = estimate(persistence,seed+1)
    shares = np.bincount(first.ravel(),minlength=2)/(count*N)
    matched_runs = sum(bool(row) for row in by_run)
    advance = bool(shares.min() >= .20 and agreement[0] > config["persistence_margin"]
                   and delivery and delivery[0] > 0)
    result.update(advance=advance, fit=fit, shares=shares.tolist(), persistence=agreement,
                  delivery=delivery, matched_runs=matched_runs, runs=count,
                  agent_labels=[first.tolist(),second.tolist()], late_profiles=late.tolist(),
                  run_persistence=persistence.tolist(), late_deliveries=deliveries.tolist(),
                  delivery_effects=effects, late_ledger=ledger, candidate_matches=matches,
                  challenge_deliveries=counts)
    if stage == "development":
        result["expected"] = expected.tolist()
    else:
        result["confirmed"] = bool(matched_runs >= count/2 and delivery and
                                   agreement[1] > config["persistence_margin"] and
                                   delivery[1] > config["delivery_margin"])
    with out.open("x") as stream:
        json.dump(result,stream,separators=(",",":"),allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=("development","confirmation"))
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--development",type=Path)
    args = cli.parse_args()
    if args.stage == "confirmation" and args.development is None:
        cli.error("confirmation requires --development")
    run(args.stage,args.out,args.development)
