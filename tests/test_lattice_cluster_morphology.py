import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from archetypal_dynamics import lattice_cluster_morphology as morphology
from archetypal_dynamics.lattice_discovery import digest, read_json


class FrameTests(unittest.TestCase):
    def test_equal_activity_and_edges_can_have_different_majorities(self):
        triple = np.zeros((8, 8), dtype=bool)
        triple[1, 1:4] = triple[5, 5] = True
        pairs = np.zeros_like(triple)
        pairs[1, 1:3] = pairs[5, 5:7] = True
        expected = triple.copy()
        frames = morphology.measure_run([triple, pairs], [32, 96])
        self.assertEqual(frames, [
            {"frame_index": 32, "active_count": 4, "largest_size": 3, "largest_share": 0.75},
            {"frame_index": 96, "active_count": 4, "largest_size": 2, "largest_share": 0.5},
        ])
        np.testing.assert_array_equal(triple, expected)

    def test_torus_seams_and_diagonal_contact(self):
        for sites, expected_size in (
            ([(2, 0), (2, 7)], 2),
            ([(0, 2), (7, 2)], 2),
            ([(0, 0), (7, 7)], 1),
            ([(2, 2), (3, 3)], 1),
        ):
            with self.subTest(sites=sites):
                active = np.zeros((8, 8), dtype=bool)
                for site in sites:
                    active[site] = True
                self.assertEqual(morphology.measure_frame(active), (2, expected_size))

    def test_full_and_empty_frames(self):
        self.assertEqual(morphology.measure_frame(np.ones((8, 8), dtype=bool)), (64, 64))
        self.assertEqual(morphology.measure_run([np.zeros((8, 8), dtype=bool)], [32]), [
            {"frame_index": 32, "active_count": 0, "largest_size": 0, "largest_share": 0.0},
        ])


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.config = read_json(morphology.STUDY / "cluster-morphology/config.json")
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.root / "results"
        self.source.mkdir()
        self.fields = self.root / "fields"
        self.fields.mkdir()
        self.out = self.root / "output"
        (self.root / "cluster-morphology").mkdir()
        (self.root / "cluster-morphology/config.json").write_text(json.dumps(self.config))
        self.enterContext(patch.object(morphology, "STUDY", self.root))
        self.packed = np.zeros((1024, 288), dtype=np.uint8)
        self.packed[32, 0] = 0b10000010
        self.packed[96, 6] = 0b01000001
        self.archive = self.fields / "fixture.npz"
        np.savez_compressed(self.archive, active_bits=self.packed)
        archive_digest = digest(self.archive)
        self.records = [
            {"family": family, "seed": entry["first_seed"] + i, "cohort": "confirmation",
             "active_fields": self.archive.name, "active_fields_sha256": archive_digest}
            for family, entry in self.config["families"].items() for i in range(32)
        ]
        self.save_records(self.records)

    def save_records(self, records):
        data = json.dumps(records).encode()
        (self.source / "confirmation-records.json.gz").write_bytes(gzip.compress(data))
        (self.source / "confirmation.json").write_text(json.dumps({
            "confirmation_sha256": hashlib.sha256(data).hexdigest(),
        }))

    def test_sampled_positions_use_big_bit_order(self):
        self.packed[33, 0] = 255
        np.savez_compressed(self.archive, active_bits=self.packed)
        frames = morphology.load_sampled_frames(self.archive, digest(self.archive), self.config)
        self.assertEqual(np.argwhere(frames).tolist(), [
            [0, 0, 0], [0, 0, 6], [1, 1, 1], [1, 1, 7],
        ])

    def test_frozen_run_and_family_boundaries(self):
        runs = [
            {"family": family, "majority_frames": 9 if i < qualifying else 8, "frames": []}
            for family, qualifying in [("bernoulli", 16), ("fixed_count", 17)]
            for i in range(32)
        ]
        summaries = morphology.summarize(runs, self.config)
        self.assertEqual(summaries["bernoulli"]["qualifying"], 16)
        self.assertFalse(summaries["bernoulli"]["usual"])
        self.assertEqual(summaries["fixed_count"]["qualifying"], 17)
        self.assertTrue(summaries["fixed_count"]["usual"])

    def test_exact_half_is_not_counted_as_a_majority(self):
        self.packed[32] = 0
        self.packed[32, 0] = 0b11001100
        self.packed[96] = 0
        self.packed[96, 0] = 0b11101000
        np.savez_compressed(self.archive, active_bits=self.packed)
        for record in self.records:
            record["active_fields_sha256"] = digest(self.archive)
        self.save_records(self.records)
        morphology.run_study(self.fields, self.out)
        runs = read_json(self.out / "measurements.json")["runs"]
        self.assertEqual({run["majority_frames"] for run in runs}, {1})

    def test_incomplete_duplicate_and_unexpected_runs_publish_nothing(self):
        for records, error in (
            (self.records[:-1], "missing"),
            (self.records[:-1] + self.records[:1], "duplicate"),
            (self.records[:-1] + [{**self.records[-1], "seed": 0}], "unexpected"),
        ):
            with self.subTest(error=error):
                self.save_records(records)
                with self.assertRaisesRegex(ValueError, f"confirmation-records.*{error}"):
                    morphology.run_study(self.fields, self.out)
                self.assertFalse(self.out.exists())

    def test_records_hash_mismatch_publishes_nothing(self):
        (self.source / "confirmation-records.json.gz").write_bytes(gzip.compress(b"[]"))
        with self.assertRaisesRegex(ValueError, "confirmation-records.*sha256 mismatch"):
            morphology.run_study(self.fields, self.out)
        self.assertFalse(self.out.exists())

    def test_missing_or_corrupt_archive_publishes_nothing(self):
        self.archive.unlink()
        with self.assertRaisesRegex(FileNotFoundError, "fixture.npz"):
            morphology.run_study(self.fields, self.out)
        self.assertFalse(self.out.exists())
        self.archive.write_bytes(b"not an archive")
        with self.assertRaisesRegex(ValueError, "fixture.npz.*sha256 mismatch"):
            morphology.run_study(self.fields, self.out)
        self.assertFalse(self.out.exists())

    def test_wrong_shape_or_dtype_publishes_nothing(self):
        for packed in (self.packed[:-1], self.packed.astype(bool)):
            with self.subTest(shape=packed.shape, dtype=packed.dtype):
                np.savez_compressed(self.archive, active_bits=packed)
                archive_digest = digest(self.archive)
                for record in self.records:
                    record["active_fields_sha256"] = archive_digest
                self.save_records(self.records)
                with self.assertRaisesRegex(ValueError, r"fixture.npz.*uint8.*\(1024, 288\)"):
                    morphology.run_study(self.fields, self.out)
                self.assertFalse(self.out.exists())

    def test_existing_destination_is_not_modified(self):
        self.out.mkdir()
        marker = self.out / "findings.md"
        marker.write_text("Existing result")
        with self.assertRaisesRegex(FileExistsError, "output already exists"):
            morphology.run_study(self.fields, self.out)
        self.assertEqual(marker.read_text(), "Existing result")
        self.assertEqual(list(self.out.iterdir()), [marker])
