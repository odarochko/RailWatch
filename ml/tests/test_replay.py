from unittest import TestCase

import pandas as pd

from railwatch.replay import compare, joint_comparison, reference_pairs, run_lengths


class ReplayTests(TestCase):
    def test_rolling_reference_excludes_later_and_overlapping_pairs(self):
        target = "2023-01-25_2023-02-06"
        history = [
            "2023-01-01_2023-01-13", "2023-01-13_2023-01-25",
            "2023-01-19_2023-01-31", target, "2023-01-25_2023-02-01",
        ]
        config = {"mode": "rolling", "max_controls": 3}
        self.assertEqual(reference_pairs(target, history, config, True), history[:2])

    def test_leave_one_out_never_uses_target(self):
        history = ["2023-01-01_2023-01-13", "2023-01-13_2023-01-25", "2023-01-25_2023-02-06"]
        self.assertEqual(reference_pairs(history[1], history, {"mode": "leave_one_out"}, False),
                         [history[0], history[2]])

    def test_event_never_uses_post_event_pairs_in_leave_one_out_mode(self):
        event = "2023-01-25_2023-02-06"
        history = ["2023-01-13_2023-01-25", "2023-02-06_2023-02-18"]
        self.assertEqual(reference_pairs(event, history, {"mode": "leave_one_out"}, True), history[:1])

    def test_missing_measurements_stay_unresolved_and_break_runs(self):
        controls = pd.DataFrame({"a": [0, 0, 0, 0], "b": [0, None, 0, 0]}, index=range(0, 400, 100))
        target = pd.Series([-2, 1, 2, 1], index=controls.index)
        result = compare(target, controls, {"absolute": True, "side": "upper", "rule": "extreme", "min_controls": 2})
        self.assertTrue(pd.isna(result.loc[100, "flagged"]))
        runs = run_lengths(result.index[result.flagged.fillna(False)], 100)
        self.assertEqual([r.tolist() for r in runs], [[0], [200, 300]])

    def test_joint_screen_distinguishes_an_unknown_vote_from_a_negative(self):
        rows = pd.DataFrame({
            "chainage_m": [0, 0, 100, 100, 200, 200],
            "series": ["a", "b"] * 3,
            "flagged": [True, False, True, True, False, False],
        })
        result = joint_comparison(rows, ["a", "b", "c"], 2)
        self.assertTrue(pd.isna(result.loc[0, "flagged"]))
        self.assertTrue(result.loc[100, "flagged"])
        self.assertFalse(result.loc[200, "flagged"])
