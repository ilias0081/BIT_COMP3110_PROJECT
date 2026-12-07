import unittest

from src.lhdiff.stages.s05_line_splits import detect_line_splits
from src.lhdiff.stages.s02_unchanged import unix_diff


class LineSplitTests(unittest.TestCase):
    def test_grows_split_and_stops_when_similarity_drops(self):
        old = ["before", "protected Size2D arrangeRR(Range w, Range h)", "after"]
        new = [
            "before",
            "protected Size2D arrangeRR(",
            "    Range w,",
            "    Range h)",
            "unrelated();",
            "after",
        ]
        diff = unix_diff(old, new)
        self.assertEqual(
            detect_line_splits(old, new, diff["unmatched_old"], diff["unmatched_new"]),
            {2: [2, 3, 4]},
        )

    def test_does_not_bridge_a_matched_line(self):
        self.assertEqual(
            detect_line_splits(["alpha beta"], ["alpha", "matched", "beta"], [1], [3, 1]),
            {},
        )

    def test_rejects_single_line_and_low_similarity(self):
        self.assertEqual(detect_line_splits(["alpha"], ["alpha"], [1], [1]), {})
        self.assertEqual(
            detect_line_splits(["alpha beta gamma"], ["alpha", "beta"], [1], [1, 2]),
            {},
        )

    def test_overlapping_spans_prefer_the_higher_score(self):
        self.assertEqual(
            detect_line_splits(
                ["alpha beta!", "alpha beta", "gamma delta"],
                ["alpha", "beta", "gamma", "delta"],
                [1, 2, 3],
                [4, 2, 1, 3],
            ),
            {2: [1, 2], 3: [3, 4]},
        )
