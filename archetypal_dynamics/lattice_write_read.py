"""Run and audit the localized lattice write–read intervention."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import subprocess

import numpy as np


SOURCE = Path(__file__).with_name("lattice_write_read.cpp")
STUDY = Path(__file__).resolve().parents[1] / "experiments/lattice-write-read-memory"
HEADER = ("block,arm,delay,write,erase,flip,baseline,recruited,disk_sites,ring_sites,"
          "center,other,disk_a,disk_b,ring_a,ring_b")
MODELS = ("coupled", "uncoupled")
LAYOUTS = ("intact", "erased")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def provenance():
    return {p.name: digest(p) for p in
            (STUDY / "config.json", STUDY / "protocol.md", SOURCE, Path(__file__))}


def generator(drive, exit_rate, recovery):
    return np.array([[-drive, drive, 0], [0, -exit_rate, exit_rate],
                     [recovery, 0, -recovery]], dtype=float)


def matrix_function(matrix, time, integrate=False):
    values, vectors = np.linalg.eig(matrix)
    factors = np.exp(values * time)
    if integrate:
        nonzero = abs(values) > 1e-12
        factors[nonzero] = np.expm1(values[nonzero] * time) / values[nonzero]
        factors[~nonzero] = time
    return np.real_if_close((vectors * factors) @ np.linalg.inv(vectors)).real


def independent_disk_effect(config, delay):
    h = config["matched_drive"]
    mu = config["active_exit"]
    recovery = config["recovery"]
    stationary = np.array([1/h, 1/mu, 1/recovery])
    stationary /= stationary.sum()
    initial_difference = np.array([0., 1., 0.]) - stationary
    difference = initial_difference @ matrix_function(generator(h, mu, recovery), delay)
    def expectation(drive):
        integral = matrix_function(generator(drive, mu, recovery), config["read_duration"], True)
        return drive * (difference @ integral)[0]
    return float(expectation(h + config["read_drive"]) - expectation(h))


def simulate(executable, config, stage, delays, workers):
    n = config[stage]["blocks"]
    batch = 16
    keys = ("spontaneous", "coupling", "matched_drive", "active_exit", "recovery", "burn",
            "radius", "ring_width", "read_drive", "read_duration")
    args = [str(config[k]) for k in keys] + list(map(str, delays))
    def run(start):
        command = [str(executable), str(start), str(min(n - start, batch)),
                   str(config[stage]["seed_base"]), *args]
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout
    with ThreadPoolExecutor(workers) as pool:
        return HEADER + "\n" + "".join(pool.map(run, range(0, n, batch)))


class Estimates:
    def __init__(self, config, n):
        rng = np.random.default_rng(config["bootstrap_seed"])
        half = n // 2
        # The same resamples apply to paired outcomes; weights avoid per-metric copies.
        self.weights = rng.multinomial(half, np.full(half, 1/half),
                                       size=(config["bootstrap_draws"], 2))
        self.size = n

    def interval(self, values):
        family = (values[::2], values[1::2])
        means = sum(np.einsum("ij,j->i", self.weights[:,i,:], part, optimize=False)
                    for i, part in enumerate(family)) / self.size
        return {"mean": float(np.mean(values)), "ci": np.quantile(means, [.025, .975]).tolist(),
                "by_start": [float(part.mean()) for part in family]}


def read_records(text, n, delays):
    records = np.genfromtxt(io.StringIO(text), names=True, dtype=int, delimiter=",")
    shape = (n, 2, len(delays), 2, 2)
    records = records.reshape(shape)
    axes = (("block", range(n)), ("arm", (0, 1)), ("delay", delays),
            ("write", (0, 1)), ("erase", (0, 1)))
    for axis, (name, expected) in enumerate(axes):
        dims = [1] * 5
        dims[axis] = -1
        if not np.all(records[name] == np.array(expected).reshape(dims)):
            raise ValueError(f"missing or misordered {name}")
    if np.any(records["ring_a"][:,1] != 0) or np.any(records["ring_b"][:,1] != 0):
        raise ValueError("uncoupled read altered an unstimulated site")
    return records


def analyze(text, config, stage, delays, frozen=None):
    records = read_records(text, config[stage]["blocks"], delays)
    estimates = Estimates(config, len(records))
    interval = estimates.interval
    base = records[:,:,0,0,0]
    diagnostics = {}
    valid = True
    for name, divisor, tolerance in (
            ("baseline", config["side"]**2, config["activity_tolerance"]),
            ("recruited", base["disk_sites"][:,0], config["write_tolerance"])):
        diff = (base[name][:,0] - base[name][:,1]) / divisor
        stat = interval(diff)
        stat["arm_means"] = [float((base[name][:,arm] / divisor).mean()) for arm in range(2)]
        stat["passes"] = bool(max(abs(v) for v in stat["ci"]) < tolerance)
        diagnostics[name] = stat
        valid = valid and stat["passes"]
    rows = []
    selected = None
    for index, delay in enumerate(delays):
        values = records[:,:,index,:,:]
        contrasts = {}
        detail = {}
        for region in ("disk", "ring"):
            sided = (values[region + "_a"] - values[region + "_b"]) / values[region + "_sites"]
            contrasts[region] = sided[:,:,1,:] - sided[:,:,0,:]
            for arm, model in enumerate(MODELS):
                for erasure, layout in enumerate(LAYOUTS):
                    detail[f"{region}_{model}_{layout}"] = interval(contrasts[region][:,arm,erasure])
            if region == "ring":
                sham = sided[:,0,0,0] - sided[:,1,0,0]
                detail["sham_write"] = interval(sham)
        effect = contrasts["ring"][:,0,0] - contrasts["ring"][:,1,0]
        primary = interval(effect)
        detail["random_labels"] = interval(effect * base["flip"][:,0])
        detail["coupled_ring_intact_minus_erased"] = interval(
            contrasts["ring"][:,0,0] - contrasts["ring"][:,0,1])
        benchmark = independent_disk_effect(config, delay)
        analytical_match = abs(detail["disk_uncoupled_intact"]["mean"] - benchmark) <= .025
        eligible = abs(benchmark) < config["analytic_floor"] and analytical_match
        margin = config["meaningful_effect"]
        direction = 1 if primary["ci"][0] > margin else -1 if primary["ci"][1] < -margin else 0
        controls = all(detail[key]["ci"][0] <= margin and detail[key]["ci"][1] >= -margin
                       for key in ("sham_write", "random_labels"))
        if eligible and direction and controls and valid and selected is None:
            selected = {"delay": delay, "direction": direction}
        rows.append({"delay": delay, "independent_disk_expected": benchmark,
                     "eligible": eligible, "controls_pass": controls, "primary_ring": primary,
                     "effects": detail})
    if stage == "development":
        decision = "qualifies" if selected else "no qualifying discovery"
    else:
        decision = "confirmed" if selected == frozen else "did not confirm"
    return {"stage": stage, "blocks": len(records), "diagnostics": diagnostics, "delays": rows,
            "selection": selected, "decision": decision, "inputs": provenance()}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("stage", choices=["development", "confirmation"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--development", type=Path)
    args = parser.parse_args()
    config = json.loads((STUDY / "config.json").read_text())
    delays = config["delays"]
    frozen = None
    if args.stage == "confirmation":
        if args.development is None:
            parser.error("confirmation requires --development pointing to a frozen results directory")
        dev = json.loads((args.development / "summary.json").read_text())
        if (dev["decision"] != "qualifies" or dev["stage"] != "development"
                or dev["inputs"] != provenance()
                or dev["records_sha256"] != digest(args.development / "records.csv")):
            parser.error("development did not freeze an eligible candidate with matching inputs")
        frozen = dev["selection"]
        delays = [frozen["delay"]]
    args.out.mkdir(exist_ok=False, parents=True)
    executable = (args.out / "lattice-write-read").resolve()
    subprocess.run(["c++", "-std=c++20", "-O3", str(SOURCE), "-o", str(executable)], check=True)
    text = simulate(executable, config, args.stage, delays, args.workers)
    archive = args.out / "records.csv"
    archive.write_text(text)
    result = analyze(text, config, args.stage, delays, frozen)
    result["records_sha256"] = digest(archive)
    if args.development is not None:
        result["development_summary_sha256"] = digest(args.development / "summary.json")
    (args.out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["decision"])


if __name__ == "__main__":
    main()
