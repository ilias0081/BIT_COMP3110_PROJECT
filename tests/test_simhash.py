import os
import subprocess
import sys
import unittest
from pathlib import Path

from src.lhdiff.stage_03_similarity import (
    DEFAULT_SIMHASH_WIDTH,
    content_fingerprint,
    context_fingerprint,
)


class SimHashTests(unittest.TestCase):
    def test_empty_content_and_context(self):
        self.assertEqual(content_fingerprint(""), 0)
        self.assertEqual(content_fingerprint(" \t"), 0)
        self.assertEqual(context_fingerprint(""), 0)
        self.assertEqual(context_fingerprint([]), 0)
        self.assertEqual(context_fingerprint(["", " \t"]), 0)

    def test_identical_inputs(self):
        line = "total += quantity"
        neighbors = ["total = 0", "return total"]
        self.assertEqual(content_fingerprint(line), content_fingerprint(line))
        self.assertEqual(context_fingerprint(neighbors), context_fingerprint(iter(neighbors)))

    def test_different_inputs(self):
        self.assertNotEqual(content_fingerprint("alpha"), content_fingerprint("beta"))
        self.assertNotEqual(context_fingerprint(["alpha"]), context_fingerprint(["beta"]))
        self.assertNotEqual(content_fingerprint("a+b"), content_fingerprint("a-b"))

    def test_context_and_content_can_be_fingerprinted_independently(self):
        self.assertEqual(content_fingerprint("alpha"), 0xB1BB4C04)
        self.assertEqual(context_fingerprint(["beta"]), 0x9CBB1D85)

    def test_both_functions_use_the_same_tokenization(self):
        expected = content_fingerprint("café += quantity")
        self.assertEqual(content_fingerprint("\tcafé+=quantity  "), expected)
        self.assertEqual(context_fingerprint("café\n+= quantity"), expected)
        self.assertEqual(context_fingerprint(["café", "+= quantity"]), expected)
        self.assertEqual(context_fingerprint(["+= quantity", "café"]), expected)

    def test_token_frequency_and_ties(self):
        alpha = content_fingerprint("alpha")
        beta = content_fingerprint("beta")
        self.assertEqual(content_fingerprint("alpha beta"), alpha & beta)
        self.assertEqual(content_fingerprint("alpha alpha beta"), alpha)
        self.assertEqual(context_fingerprint(["alpha", "alpha beta"]), alpha)

    def test_configured_width(self):
        self.assertEqual(DEFAULT_SIMHASH_WIDTH, 32)
        self.assertEqual(content_fingerprint("alpha", width=7), 0x04)
        self.assertEqual(content_fingerprint("alpha", width=64), 0x6D72313FB1BB4C04)
        for width in (1, 7, 32, 64, 257):
            with self.subTest(width=width):
                content = content_fingerprint("beta", width=width)
                self.assertGreaterEqual(content, 0)
                self.assertLess(content, 1 << width)
                self.assertEqual(len(format(content, f"0{width}b")), width)
                self.assertEqual(context_fingerprint(["beta"], width=width), content)

    def test_invalid_widths(self):
        for width in (0, -1):
            with self.subTest(width=width):
                self.assertRaises(ValueError, content_fingerprint, "", width=width)
                self.assertRaises(ValueError, context_fingerprint, [], width=width)

        for width in (True, 32.0):
            with self.subTest(width=width):
                self.assertRaises(TypeError, content_fingerprint, "", width=width)
                self.assertRaises(TypeError, context_fingerprint, [], width=width)

    def test_fingerprints_are_stable_across_processes(self):
        script = (
            "from src.lhdiff.stage_03_similarity import content_fingerprint, context_fingerprint\n"
            "print(content_fingerprint('total += quantity'))\n"
            "print(context_fingerprint(['total = 0', 'return total']))\n"
        )
        expected = (
            f"{content_fingerprint('total += quantity')}\n"
            f"{context_fingerprint(['total = 0', 'return total'])}\n"
        )
        for seed in ("1", "2"):
            with self.subTest(seed=seed):
                output = subprocess.check_output(
                    [sys.executable, "-c", script],
                    cwd=Path(__file__).resolve().parents[1],
                    env={**os.environ, "PYTHONHASHSEED": seed},
                    text=True,
                )
                self.assertEqual(output, expected)


if __name__ == "__main__":
    unittest.main()
