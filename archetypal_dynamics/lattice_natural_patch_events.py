"""Find conservative local endings and match translations using their observed past."""

from collections import Counter
from itertools import chain

import numpy as np

from archetypal_dynamics.lattice_patch_lifetimes import label_patches, neighbors

SIDE = 48
SITES = SIDE * SIDE
Q, A, R = range(3)
TRANSITION = np.dtype([("time", "<f8"), ("site", "<u2"), ("state", "u1")])


def adjacent(site):
    return neighbors(SIDE, SIDE)[site]


def neighborhood(footprint, radius):
    reached = set(footprint)
    for _ in range(radius):
        reached.update({neighbor for site in reached for neighbor in adjacent(site)})
    return reached


def regions(footprint, config):
    local = neighborhood(footprint, config["local_radius"])
    surround = neighborhood(footprint, config["surround_radius"])
    return tuple(np.array(sorted(group), dtype=int) for group in (footprint, local - set(footprint), surround - local))


def decode_trace(raw):
    return np.frombuffer(raw[:SITES], dtype="u1"), np.frombuffer(raw[SITES:], dtype=TRANSITION)


def isolated_activations(initial, steps):
    state = initial.copy()
    isolated = np.zeros(len(steps), dtype=bool)
    for index, (_, site, after) in enumerate(steps):
        if after == A:
            isolated[index] = all(state[neighbor] != A for neighbor in adjacent(site))
        state[site] = after
    return isolated


def snapshots(initial, steps, times):
    """Reconstruct right-continuous full Q/A/R states at event or frame times."""
    state = initial.copy()
    start = 0
    for stop in np.searchsorted(steps["time"], times, side="right"):
        for _, site, after in steps[start:stop]:
            state[site] = after
        yield state.copy()
        start = stop


def connected(sites):
    if not sites:
        return True
    seen = {next(iter(sites))}
    pending = list(seen)
    while pending:
        for neighbor in adjacent(pending.pop()):
            if neighbor in sites and neighbor not in seen:
                seen.add(neighbor)
                pending.append(neighbor)
    return len(seen) == len(sites)


def classify_ending(state, footprint, local, interval, last_exit):
    """Audit terminal transitions through the last first exit, including that exit."""
    remaining = set(footprint)
    local = set(local)
    buffer_active = set(np.flatnonzero(state == A)) & (local - remaining)
    for time, site, after in interval:
        if time > last_exit:
            break
        if site not in local:
            continue
        if after == A:
            if any(neighbor in remaining for neighbor in adjacent(site)):
                if any(neighbor in buffer_active for neighbor in adjacent(site)):
                    return "terminal_merger"
                return "terminal_growth"
            return "terminal_nearby_activation"
        if after == R:
            if site in remaining:
                remaining.remove(site)
                if not connected(remaining):
                    return "terminal_split"
            else:
                buffer_active.discard(site)
    if remaining:
        raise ValueError("Terminal inspection must include all first exits")
    return "buffer_still_active" if buffer_active else "local_ending"


def patch_groups(labels, count):
    sites = np.flatnonzero(labels)
    order = sites[np.argsort(labels[sites], kind="stable")]
    return np.split(order, np.cumsum(count[1:])[:-1]) if len(count) > 1 else []


def inherited_births(old, old_birth, labels, groups, broken, audit):
    shared = (old > 0) & (labels > 0) & ~np.isin(old, list(broken))
    edges = np.unique(old[shared] * (len(groups) + 1) + labels[shared])
    parent, child = np.divmod(edges, len(groups) + 1)
    children = np.bincount(parent, minlength=len(old_birth))
    parents = np.bincount(child, minlength=len(groups) + 1)
    births = [0, *(len(group) for group in groups)]
    for p, c in zip(parent, child, strict=True):
        if children[p] == parents[c] == 1:
            births[c] = old_birth[p]
    ambiguous = {p for p, c in zip(parent, child, strict=True) if children[p] > 1 or parents[c] > 1}
    audit["sampled_multi_ambiguous_overlap"] += sum(old_birth[p] >= 2 for p in ambiguous)
    return births


def local_endings(initial, steps, config, cadence):
    times = np.arange(0, config["lookback"] + config["ending_window"] + cadence / 2, cadence)
    boundaries = np.searchsorted(steps["time"], times, side="right")
    audit = Counter()
    endings = []
    old = np.zeros(SITES, dtype=int)
    old_birth = [0]
    broken = set()
    for frame, state in enumerate(snapshots(initial, steps, times)):
        labels, sizes = label_patches((state == A).reshape(SIDE, SIDE))
        groups = patch_groups(labels, sizes)
        births = inherited_births(old, old_birth, labels, groups, broken, audit)
        if frame == 0:
            births = [0] * len(births)
            audit["left_censored_tracks"] = len(groups)
        if frame == len(times) - 1:
            audit["multi_tracks_at_observation_cutoff"] = sum(size >= 2 for size in births)
            break
        old, old_birth, broken = labels, births, set()
        interval = steps[boundaries[frame]:boundaries[frame + 1]]
        first_exits = np.full(SITES, np.inf)
        exits = interval[interval["state"] == R]
        np.minimum.at(first_exits, exits["site"], exits["time"])
        for identifier, group in enumerate(groups, 1):
            last_exit = float(first_exits[group].max())
            if not np.isfinite(last_exit):
                continue
            separated = regions(group, config)
            local = np.concatenate(separated[:2])
            status = classify_ending(state, group, local, interval, last_exit)
            if status in ("buffer_still_active", "local_ending"):
                broken.add(identifier)
            category = status
            if births[identifier] == 0:
                category = "unknown_birth"
            elif births[identifier] == 1:
                category = "singleton_birth"
            elif last_exit < config["lookback"]:
                category = "history_warmup"
            audit[category] += 1
            if status == "local_ending" and births[identifier] >= 2:
                endings.append((last_exit, births[identifier], separated))
    return sorted(endings, key=lambda event: event[0]), dict(audit)


def translated(sites):
    shifts = np.arange(SITES)[:, None]
    return (((sites // SIDE + shifts // SIDE) % SIDE) * SIDE
            + (sites % SIDE + shifts % SIDE) % SIDE)


def match_locations(groups, state, time, recent_ending, activated, isolated, lookback, rng):
    footprint, ring, outer = groups
    translated_groups = [translated(group) for group in groups]
    inner = np.concatenate(translated_groups[:2], axis=1)
    full = np.concatenate(translated_groups, axis=1)
    active = state == A
    eligible = (~np.isin(full, np.concatenate(groups)).any(axis=1)
                & ~active[inner].any(axis=1)
                & (recent_ending[inner].max(axis=1) <= time - lookback))
    outer_active = int(active[outer].sum())
    mismatch = np.abs(active[translated_groups[2]].sum(axis=1) - outer_active)
    eligible &= mismatch <= 1
    own_burden = [int(activated[group].sum()) for group in (footprint, ring)]
    footprint_activity = activated[translated_groups[0]]
    footprint_burden = footprint_activity.sum(axis=1)
    distinct_footprint = np.count_nonzero(footprint_activity, axis=1)
    own_distinct = int(np.count_nonzero(activated[footprint]))
    ring_difference = np.abs(activated[translated_groups[1]].sum(axis=1) - own_burden[1])
    result = {}
    for name, candidate in (
        ("primary", eligible),
        ("burden", eligible & (footprint_burden == own_burden[0])
         & (distinct_footprint == own_distinct) & (ring_difference <= 2)),
    ):
        options = np.flatnonzero(candidate)
        if not len(options):
            result[name] = None
            continue
        options = options[mismatch[options] == mismatch[options].min()]
        if name == "burden":
            options = options[ring_difference[options] == ring_difference[options].min()]
        shift = int(rng.choice(options))
        control = tuple(group[shift] for group in translated_groups)
        result[name] = {
            "shift": [shift // SIDE, shift % SIDE],
            "groups": control,
            "surround_active": [outer_active, int(active[control[2]].sum())],
            "recent_burden": [own_burden, [int(activated[group].sum()) for group in control[:2]]],
            "recent_distinct_footprint": [own_distinct, int(distinct_footprint[shift])],
            "control_recent_isolated": [int(isolated[group].sum()) for group in control[:2]],
            "candidate_count": int(candidate.sum()),
        }
    return result


def select_events(initial, steps, config, rng):
    endings, audit = local_endings(initial, steps, config, config["cadence"])
    prior_ending = np.full(SITES, -np.inf)
    isolated = isolated_activations(initial, steps)
    selected = []
    examined = 0
    times = steps["time"]
    for ending, state in zip(endings, snapshots(initial, steps, [e[0] for e in endings]), strict=True):
        time, birth_size, groups = ending
        if time >= config["lookback"] and examined < config["max_events_per_run"]:
            examined += 1
            start = times.searchsorted(time - config["lookback"], side="right")
            stop = times.searchsorted(time, side="right")
            recent = steps[start:stop]
            activated = np.bincount(recent["site"][recent["state"] == A], minlength=SITES)
            isolated_counts = np.bincount(recent["site"][isolated[start:stop]], minlength=SITES)
            matches = match_locations(groups, state, time, prior_ending, activated, isolated_counts,
                                      config["lookback"], rng)
            selected.append({"time": time, "birth_size": birth_size, "groups": groups, "matches": matches})
        prior_ending[groups[0]] = time
        if examined == config["max_events_per_run"]:
            break
    _, coarse = local_endings(initial, steps, config, 1.0)
    return selected, {"fine": audit, "unit_cadence": coarse}


def region_labels(former, control):
    labels = np.zeros(SITES, dtype=np.uint8)
    for label, sites in enumerate(chain(former[:2], control[:2]), 1):
        labels[sites] = label
    return labels
