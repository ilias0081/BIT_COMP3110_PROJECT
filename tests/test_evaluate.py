import tempfile
import unittest
from pathlib import Path

from src.evaluation.evaluate import evaluate_dataset, evaluate_pair, log_experiments


class EvaluateTests(unittest.TestCase):
    def test_evaluate_pair_and_dataset_counts_matches_and_deletions(self):
        with tempfile.TemporaryDirectory() as tmp:
            pair_dir = Path(tmp) / "sample"
            pair_dir.mkdir()
            (pair_dir / "old.txt").write_text("alpha\nremoved line\nomega\n", encoding="utf-8")
            (pair_dir / "new.txt").write_text("alpha\nomega\n", encoding="utf-8")
            xml_path = pair_dir / "mappings.xml"
            xml_path.write_text(
                "<?xml version='1.0' encoding='utf-8'?>\n"
                '<line-mappings old="old.txt" new="new.txt">\n'
                '  <mapping old="1" new="1" />\n'
                '  <mapping old="2" new="-1" />\n'
                '  <mapping old="3" new="2" />\n'
                "</line-mappings>\n",
                encoding="utf-8",
            )

            pair_result = evaluate_pair(xml_path)
            self.assertEqual(pair_result["total"], 3)
            self.assertEqual(pair_result["correct"], 3)
            self.assertEqual(pair_result["incorrect"], 0)
            self.assertAlmostEqual(pair_result["accuracy"], 100.0)

            ds_result = evaluate_dataset(Path(tmp))
            self.assertEqual(ds_result["total"], 3)
            self.assertEqual(ds_result["correct"], 3)
            self.assertAlmostEqual(ds_result["accuracy"], 100.0)

    def test_log_experiments_writes_header_and_combined_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "experiments.csv"
            summaries = [
                {"dataset": "eclipseTest", "total": 10, "correct": 7, "incorrect": 3, "accuracy": 70.0},
                {"dataset": "dataset", "total": 20, "correct": 19, "incorrect": 1, "accuracy": 95.0},
            ]
            log_experiments(csv_path, summaries, scorer="jaro_winkler", threshold=0.75)
            lines = csv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 4)
            self.assertTrue(lines[0].startswith("timestamp,commit,scorer,threshold,dataset,"))
            self.assertIn(",jaro_winkler,0.75,Combined,30,26,4,86.67", lines[3])


if __name__ == "__main__":
    unittest.main()
