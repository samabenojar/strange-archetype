import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from archetypal_dynamics.lattice_patch_lifetime_report import write_report
from archetypal_dynamics.lattice_patch_lifetime_study import summarize, tally_tracks
from archetypal_dynamics.lattice_patch_lifetimes import survival_curve, track_patches


def sequence(*patches):
    frames = np.zeros((len(patches), 5, 5), dtype=bool)
    for frame, sites in zip(frames, patches, strict=True):
        for row, col in sites:
            frame[row, col] = True
    return frames


class PatchTrackingTests(unittest.TestCase):
    def test_moving_patch_crosses_wrapped_edges(self):
        frames = sequence(
            (), ((2, 3), (2, 4)), ((2, 4), (2, 0)), ((2, 0), (2, 1)), (),
            ((4, 2), (0, 2)), ((0, 2), (1, 2)),
        )
        tracks, labels = track_patches(frames, range(len(frames)))
        self.assertEqual([(t.first, t.frames, t.initial_size, t.end) for t in tracks],
                         [(1, 3, 2, "no overlap"), (5, 2, 2, "window")])
        self.assertEqual(labels[1][2, 3], labels[3][2, 1])
        self.assertEqual(labels[5][4, 2], labels[6][1, 2])

    def test_nearby_replacements_do_not_inherit_labels(self):
        frames = sequence(((1, 1), (1, 2)), (), ((2, 1), (2, 2)), ((3, 1), (3, 2)))
        tracks, labels = track_patches(frames, range(len(frames)))
        self.assertEqual([(t.first, t.frames, t.end) for t in tracks],
                         [(0, 1, "no overlap"), (2, 1, "no overlap"), (3, 1, "window")])
        self.assertNotEqual(labels[0][1, 1], labels[2][2, 1])
        self.assertNotEqual(labels[2][2, 1], labels[3][3, 1])

    def test_splits_and_mergers_end_all_parent_tracks(self):
        frames = sequence(
            ((2, 1), (2, 2), (2, 3)), ((2, 1), (2, 3)), ((2, 1), (2, 2), (2, 3)),
        )
        tracks, _ = track_patches(frames)
        self.assertEqual([(t.first, t.frames, t.end) for t in tracks],
                         [(0, 1, "ambiguous overlap"), (1, 1, "ambiguous overlap"),
                          (1, 1, "ambiguous overlap"), (2, 1, "window")])

    def test_diagonal_sites_are_separate_and_one_to_one_can_shrink(self):
        frames = sequence((), ((1, 1), (1, 2), (2, 3)), ((1, 1), (2, 3)))
        tracks, _ = track_patches(frames)
        self.assertEqual([(t.initial_size, t.frames) for t in tracks], [(2, 2), (1, 2)])

    def test_censor_removes_unseen_transition_from_risk_set(self):
        ended = np.array([1, 1, 0])
        censored = np.array([1, 1, 1])
        np.testing.assert_allclose(survival_curve(ended, censored),
                                   [1, 3 / 4, 3 / 8, np.nan])

    def test_survival_stays_zero_after_all_tracks_end(self):
        np.testing.assert_allclose(survival_curve(np.array([2, 0]), np.array([0, 0])),
                                   [1, 0, 0])

    def test_run_summary_is_json_serializable(self):
        tracks, _ = track_patches(sequence((), ((2, 1), (2, 2)), ()))
        summary = summarize([tally_tracks(tracks)], "multi_site", np.random.default_rng(0))
        decoded = json.loads(json.dumps(summary, allow_nan=False))
        self.assertEqual(decoded["quantiles_frames"], {"50": 1, "90": 1, "99": 1})
        self.assertEqual(decoded["survival"][1]["frames_at_least"], 2)
        self.assertEqual(decoded["survival"][1]["probability"], 0)


    def test_report_lists_each_family_and_patch_group(self):
        summaries = {}
        for family, multi_site, singleton in (
            ("bernoulli", 0.51, 0.31), ("fixed_count", 0.52, 0.32),
        ):
            summaries[family] = {}
            for group, probability in (("multi_site", multi_site), ("singleton", singleton)):
                summaries[family][group] = {
                    "survival": [
                        {"frames_at_least": 1, "probability": 1.0, "ci95": [1.0, 1.0]},
                        {"frames_at_least": 2, "probability": probability,
                         "ci95": [probability - 0.01, probability + 0.01]},
                    ],
                    "largest_observed_frames": 2,
                    "quantiles_frames": {"50": 2, "90": 2, "99": 2},
                    "counts": {},
                }
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write_report(out, {"cadence": 1, "burn_in": 1024}, [], summaries, {},
                         (31, 32, 33, 34), (2, 3))
            report = (out / "findings.md").read_text()
        self.assertIn(
            "| 2 | 1 | 51.00% [50.00%, 52.00%] | 52.00% [51.00%, 53.00%] | "
            "31.00% [30.00%, 32.00%] | 32.00% [31.00%, 33.00%] |",
            report,
        )
        self.assertIn("| 3 | 2 | Unsupported | Unsupported | Unsupported | Unsupported |", report)
