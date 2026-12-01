"""Short-block registered complex closure for motion-transfer development."""

import numpy as np

from archetypal_dynamics import lattice_endpoint_identity as identity
from archetypal_dynamics import lattice_motion_aware as aware
from archetypal_dynamics import lattice_support as support


def registered_profile(points, block_size):
    """Align each block to its first frame on the integer torus and average closure."""
    if block_size not in (2, 4, 8) or len(points) != 192:
        raise ValueError("Expected 192 frames and a block size of 2, 4 or 8")
    shifts = np.array([(x, y) for x in range(support.SIDE) for y in range(support.SIDE)])
    phases = np.exp((-2j * np.pi / support.SIDE) * (shifts @ support.POWER_MODES.T))
    profiles = []
    for start in range(0, len(points), block_size):
        block = points[start:start + block_size]
        sums = aware.frame_sums(block, support.POWER_MODES)
        aligned = [block[0]]
        for frame, frame_sum in zip(block[1:], sums[1:], strict=True):
            losses = np.abs(frame_sum * phases - sums[0]) ** 2
            shift = shifts[np.argmin(losses.sum(axis=1))]
            aligned.append((frame + shift) % support.SIDE)
        pooled = np.concatenate(aligned)[None, :, :]
        profiles.append(aware.frame_closure(pooled)[0])
    return np.mean(profiles, axis=0)


def shape_distance(early, late, block_size):
    return identity.shape_distance(registered_profile(early, block_size),
                                   registered_profile(late, block_size))
