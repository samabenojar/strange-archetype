import unittest

from archetypal_dynamics import lattice_coupling_intervention as intervention


class CouplingInterventionTests(unittest.TestCase):
    def records(self):
        return [{'family': family, 'arm': arm, 'activity': .1 if arm != 'zero' else .018,
                 'score': {'recognized': arm == 'full'}}
                for family in intervention.FAMILIES for arm in intervention.ARMS for _ in range(32)]

    def test_detects_matched_recurrence_contrast(self):
        result = intervention.summarize(self.records())
        for family in intervention.FAMILIES:
            self.assertTrue(result[family]['activity_match'])
            self.assertGreater(result[family]['advantage_lower']['matched'], .1)
            self.assertEqual(result[family]['proportions']['matched']['recognized'], 0)

    def test_mismatched_activity_and_incomplete_cohort(self):
        records = self.records()
        for record in records:
            if record['family'] == 'bernoulli' and record['arm'] == 'matched':
                record['activity'] = .11
        self.assertFalse(intervention.summarize(records)['bernoulli']['activity_match'])
        with self.assertRaises(ValueError):
            intervention.summarize(records[:-1])
