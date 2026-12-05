"""Track connected activity between consecutive Experiment 003 fields."""

from dataclasses import dataclass
from functools import cache

import numpy as np


@dataclass
class Track:
    first: int
    last: int
    initial_size: int
    end: str = "window"

    @property
    def frames(self):
        return self.last - self.first + 1


@cache
def neighbors(rows, cols):
    return [
        (((row - 1) % rows) * cols + col, ((row + 1) % rows) * cols + col,
         row * cols + (col - 1) % cols, row * cols + (col + 1) % cols)
        for row in range(rows) for col in range(cols)
    ]


def label_patches(active):
    """Label side-connected toroidal components by their first row-major site."""
    occupied = np.flatnonzero(active).tolist()
    unseen = set(occupied)
    adjacent = neighbors(*active.shape)
    labels = [0] * active.size
    sizes = [0]
    for site in occupied:
        if site not in unseen:
            continue
        component = len(sizes)
        unseen.remove(site)
        stack = [site]
        size = 0
        while stack:
            current = stack.pop()
            labels[current] = component
            size += 1
            for neighbor in adjacent[current]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        sizes.append(size)
    return np.asarray(labels), sizes


def track_patches(frames, example_indices=()):
    """Return tracks and track-ID images at any requested frame indices."""
    tracks = [None]  # Zero labels inactive sites.
    examples = {}
    previous = np.zeros(frames.shape[1] * frames.shape[2], dtype=int)
    previous_ids = [0]
    for index, active in enumerate(frames):
        current, sizes = label_patches(active)
        shared = (previous > 0) & (current > 0)
        # Encode each old/new label pair so repeated shared sites count as one edge.
        pairs = np.unique(previous[shared] * len(sizes) + current[shared])
        parents, children = np.divmod(pairs, len(sizes))
        out_degree = np.bincount(parents, minlength=len(previous_ids))
        in_degree = np.bincount(children, minlength=len(sizes))
        current_ids = [0] * len(sizes)
        for patch, track_id in enumerate(previous_ids[1:], start=1):
            tracks[track_id].end = "ambiguous overlap" if out_degree[patch] else "no overlap"
        for parent, child in zip(parents, children, strict=True):
            if out_degree[parent] == in_degree[child] == 1:
                track_id = previous_ids[parent]
                current_ids[child] = track_id
                tracks[track_id].last = index
                tracks[track_id].end = "window"

        for patch, size in enumerate(sizes[1:], start=1):
            if current_ids[patch] == 0:
                current_ids[patch] = len(tracks)
                tracks.append(Track(index, index, size))
        if index in example_indices:
            examples[index] = np.asarray(current_ids)[current].reshape(active.shape)
        previous, previous_ids = current, current_ids

    return tracks[1:], examples


def survival_curve(ended, censored):
    """Return P(L >= k), at index k-1, for observed discrete track lengths."""
    # A track censored at length k was seen at frame k, but its next transition
    # was unobserved. It is excluded from the risk set for that transition.
    observed = np.cumsum((ended + censored)[::-1])[::-1] - censored
    survival = np.ones(len(ended) + 1)
    for index, (failures, at_risk) in enumerate(zip(ended, observed, strict=True)):
        prior = survival[index]
        if at_risk:
            survival[index + 1] = prior * (1 - failures / at_risk)
        else:
            survival[index + 1] = 0 if prior == 0 else np.nan
    return survival
