import unittest

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from archetypal_dynamics.presentation import draw_match_panel, first_nonidentical_match


class FirstNonidenticalMatchTests(unittest.TestCase):
    def test_absent_match_returns_none_and_labels_no_match(self):
        sustained = np.zeros((3, 3), dtype=bool)
        exact = np.zeros((3, 3), dtype=bool)
        self.assertIsNone(first_nonidentical_match(sustained, exact))

        fig = Figure()
        FigureCanvasAgg(fig)
        ax = fig.subplots()
        xa = np.arange(6.0)
        xb = xa + 1.0
        self.assertIsNone(draw_match_panel(ax, xa, xb, sustained, exact, 4))
        self.assertTrue(any("no match" in text.get_text() for text in ax.texts))

    def test_only_exact_matches_is_absent(self):
        sustained = np.array([[True, False], [False, True]])
        exact = sustained.copy()
        self.assertIsNone(first_nonidentical_match(sustained, exact))

    def test_returns_lexicographically_first_nonidentical_pair(self):
        sustained = np.array(
            [
                [False, True, True],
                [True, True, False],
                [False, False, False],
            ]
        )
        exact = np.array(
            [
                [False, True, False],
                [False, True, False],
                [False, False, False],
            ]
        )
        self.assertEqual(first_nonidentical_match(sustained, exact), (0, 2))


if __name__ == "__main__":
    unittest.main()
