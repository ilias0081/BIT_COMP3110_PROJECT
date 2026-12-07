import unittest

from src.lhdiff.stages.s01_preprocessing import normalize_line, normalize_lines
from src.lhdiff.stages.s02_unchanged import unix_diff


class PreprocessingTests(unittest.TestCase):
    def test_normalizes_capitalization_and_whitespace(self):
        self.assertEqual(
            normalize_line("  \tRETURN\tTotal  +   TAX;\r\n"),
            "return total + tax;",
        )

    def test_preserves_word_boundaries_and_punctuation(self):
        self.assertEqual(normalize_line("  LET   name_1=Value(); "), "let name_1=value();")

    def test_preserves_blank_line_positions(self):
        self.assertEqual(
            normalize_lines(iter([" START ", " \t", "", " End "])),
            ["start", "", "", "end"],
        )
        self.assertEqual(normalize_lines([]), [])

    def test_unix_diff_matches_formatting_changes_at_original_line_numbers(self):
        old = normalize_lines(["Start", "", "    RETURN  Total;", "End"])
        new = normalize_lines(["start", "\t", "log();", "\treturn total;", "end"])
        self.assertEqual(
            unix_diff(old, new),
            {
                "matches": [(1, 1), (2, 2), (3, 4), (4, 5)],
                "unmatched_old": [],
                "unmatched_new": [3],
            },
        )
