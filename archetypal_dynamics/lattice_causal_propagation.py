"""Paired single-source intervention in the Experiment 003 excitable lattice."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

import numpy as np


SOURCE = Path(__file__).with_suffix(".cpp")
ROOT = SOURCE.parent.parent
STUDY = ROOT / "experiments/003-causal-propagation"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    paths = [SOURCE, Path(__file__), STUDY / "protocol.md", STUDY / "config.json"]
    return {p.name: digest(p) for p in paths}


def simulate(executable, config, stage, workers):
    n = config[stage]["histories"]
    ends = config["window_ends"]
    groups = config["side"] + 1 + len(config["axial_offsets"])
    counts = np.zeros((n, len(ends), 6, groups), dtype=np.int32)
    metadata = np.zeros((n, 2, 4), dtype=np.int32)
    keys = ["drive", "coupling", "matched_drive", "active_exit", "recovery", "barrier_radius", "burn"]
    def run(start):
        amount = min(16, n - start)
        cmd = [str(executable), str(start), str(amount), str(config[stage]["seed_base"]),
               *(str(config[k]) for k in keys), *map(str, ends)]
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        data = np.frombuffer(raw, dtype=np.int32)
        pos = 0
        for history in range(start, start + amount):
            for arm, first, paths in [(0,0,4), (1,4,2)]:
                metadata[history,arm] = data[pos:pos+4]
                pos += 4
                size = len(ends)*paths*groups
                counts[history,:,first:first+paths] = data[pos:pos+size].reshape(len(ends), paths, groups)
                pos += size
        if pos != len(data):
            raise ValueError("unexpected simulation record length")
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(run, range(0, n, 16)))
    return metadata, counts


def group_sizes(config):
    side = config["side"]
    y, x = np.indices((side, side))
    distance = np.minimum(x, side-x) + np.minimum(y, side-y)
    return np.r_[np.bincount(distance.ravel()), np.full(len(config["axial_offsets"]), 4)]


class Bootstrap:
    def __init__(self, config, n):
        rng = np.random.default_rng(config["bootstrap_seed"])
        self.weights = []
        for _ in range(2):
            half = n // 2
            weights = rng.multinomial(half, np.full(half, 1/half), size=config["bootstrap_samples"])
            self.weights.append(weights.astype(float) / half)

    def describe(self, series, coverage=.95, family=None):
        levels = [(1-coverage)/2, (1+coverage)/2]
        groups = [family] if family is not None else [0,1]
        samples = sum(self.weights[g] @ series[g::2] for g in groups) / len(groups)
        means = [float(np.mean(series[g::2])) for g in groups]
        return {"mean": float(np.mean(means)), "ci": np.quantile(samples, levels).tolist(),
                "family_means": means}


def choose(candidates, margin):
    passing = []
    for row in candidates:
        lo, hi = row["ci"]
        means = row["family_means"]
        if lo > margin and min(means) > 0:
            passing.append((lo, row["distance"], row["window"], 1))
        elif hi < -margin and max(means) < 0:
            passing.append((-hi, row["distance"], row["window"], -1))
    if not passing:
        return None
    bound, distance, window, sign = min(passing, key=lambda r: (-r[0], r[1], r[2]))
    return {"distance": distance, "window": window, "sign": sign, "meaningful_rate": margin}


def analyze(meta, counts, cfg, stage, candidate=None):
    n = cfg[stage]["histories"]
    side = cfg["side"]
    end = cfg["window_ends"]
    sizes = group_sizes(cfg)
    if meta.shape != (n,2,4) or counts.shape != (n,len(end),6,len(sizes)):
        raise ValueError("incorrect history, arm, or measurement count")
    if (np.any(meta[:,:,0] != np.arange(n)[:,None]) or np.any(meta[:,:,1] < 0)
            or np.any(meta[:,:,1] >= side**2) or np.any(meta[:,:,2:] < 0)
            or np.any(meta[:,:,3] == 0) or np.any(meta[:,:,2:].sum(axis=2) > side**2)
            or np.any(counts < 0)):
        raise ValueError("invalid source or checkpoint record")
    differences = counts[:,:,1::2,:] - counts[:,:,::2,:]
    if np.any(differences[:,:,2,1:]) or np.any(differences[:,:,1,cfg["barrier_radius"]+1:side+1]):
        raise ValueError("counterfactual difference outside allowed support")
    for offset_index, offset in enumerate(cfg["axial_offsets"]):
        if offset > cfg["barrier_radius"] and np.any(differences[:,:,1,side+1+offset_index]):
            raise ValueError("axial difference beyond cut")
    bootstrap = Bootstrap(cfg, n)
    baseline = (meta[:,0,2] - meta[:,1,2]) / side**2
    matches = [bootstrap.describe(baseline, .975, g) for g in range(2)]
    for g, match in enumerate(matches):
        match["arm_means"] = (meta[g::2,:,2].mean(axis=0) / side**2).tolist()
        match["passes"] = max(map(abs, match["ci"])) < cfg["match_tolerance"]
    valid = all(row["passes"] for row in matches)
    divisor = np.diff([0, *end])[:,None] * sizes
    effect = (differences[:,:,0] - differences[:,:,1]) / divisor
    candidates = []
    for d in cfg["candidate_shells"]:
        for w in range(len(end)):
            if stage == "confirmation" and (d,w) != (candidate["distance"],candidate["window"]):
                continue
            result = bootstrap.describe(effect[:,w,d])
            candidates.append({"distance":d, "window":w, **result})
    selected = choose(candidates, cfg["meaningful_rate"]) if valid else None
    if not valid:
        decision = "activity-match gate failed"
    elif stage == "development":
        decision = "qualifies" if selected else "no qualifying discovery"
    else:
        decision = "confirmed" if selected == candidate else "did not confirm"
    rate = counts.mean(axis=0) / divisor[:,None,:]
    labels = [("shell", d) for d in range(side+1)] + [("axial", d) for d in cfg["axial_offsets"]]
    profile = io.StringIO()
    writer = csv.writer(profile, lineterminator="\n")
    writer.writerow(["group","distance","start","end","sites","full_pulse_minus_sham",
                     "cut_pulse_minus_sham","uncoupled_pulse_minus_sham","cut_minus_full_sham",
                     "full_sham_rate","cut_sham_rate","uncoupled_sham_rate"])
    for w, stop in enumerate(end):
        for j, (name, distance) in enumerate(labels):
            sham, pulse, cut_sham, cut_pulse, uncoupled_sham, uncoupled_pulse = rate[w,:,j]
            writer.writerow([name, distance, ([0,*end])[w], stop, int(sizes[j]), pulse-sham,
                             cut_pulse-cut_sham, uncoupled_pulse-uncoupled_sham, cut_sham-sham,
                             sham, cut_sham, uncoupled_sham])
    return {"stage": stage, "histories":n, "inputs":inputs(), "baseline":matches, "decision":decision,
            "candidates": candidates, "selected":selected, "windows":end}, profile.getvalue()


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["development","confirmation"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    config = json.loads((STUDY / "config.json").read_text())
    candidate = None
    if args.stage == "confirmation":
        if args.freeze is None:
            parser.error("confirmation requires a committed development freeze")
        freeze = json.loads(args.freeze.read_text())
        if freeze["inputs"] != inputs() or freeze["selected"] is None:
            parser.error("freeze has mismatched inputs or no qualifying candidate")
        dev = args.freeze.parent
        recorded = json.loads((dev / "summary.json").read_text())
        if (freeze["development_sha256"] != digest(dev / "summary.json")
                or recorded["selected"] != freeze["selected"] or recorded["decision"] != "qualifies"
                or recorded["records_sha256"] != digest(dev / "records.npz")):
            parser.error("invalid development record")
        relative = args.freeze.resolve().relative_to(ROOT)
        tracked = subprocess.run(["git","show",f"HEAD:{relative}"], cwd=ROOT, capture_output=True)
        if tracked.returncode or tracked.stdout != args.freeze.read_bytes():
            parser.error("commit the development freeze before confirmation")
        candidate = freeze["selected"]
    args.out.mkdir(exist_ok=False, parents=True)
    exe = (args.out / "simulate").resolve()
    subprocess.run(["c++","-O3","-std=c++20",str(SOURCE),"-o",str(exe)],check=True)
    meta, counts = simulate(exe,config,args.stage,args.workers)
    result, profile = analyze(meta,counts,config,args.stage,candidate)
    np.savez_compressed(args.out / "records.npz", metadata=meta, counts=counts)
    result["records_sha256"] = digest(args.out / "records.npz")
    if args.freeze:
        result["freeze_sha256"] = digest(args.freeze)
    (args.out / "profiles.csv").write_text(profile)
    write_json(args.out / "summary.json", result)
    if args.stage == "development" and result["selected"]:
        write_json(args.out / "freeze.json", {"selected":result["selected"], "inputs":inputs(),
                                              "development_sha256":digest(args.out / "summary.json")})
    print(result["decision"], result["selected"])


if __name__ == "__main__":
    main()
