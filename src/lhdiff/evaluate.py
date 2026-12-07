"""Evaluate line-tracking predictions against XML ground-truth datasets."""

import xml.etree.ElementTree as ET
from pathlib import Path

from .matching import SCORERS
from .tracker import track_lines


def load_xml_mappings(
    xml_path: Path,
) -> tuple[Path, Path, list[tuple[int, int]]]:
    """Return (old_path, new_path, expected_pairs) from a mappings.xml file."""
    root = ET.parse(xml_path).getroot()
    old_path = xml_path.parent / root.attrib["old"]
    new_path = xml_path.parent / root.attrib["new"]
    expected = [
        (int(el.attrib["old"]), int(el.attrib["new"]))
        for el in root
    ]
    return old_path, new_path, expected


def evaluate_pair(
    xml_path: Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = 0.75,
) -> dict:
    """Evaluate track_lines() against one XML ground-truth file."""
    old_path, new_path, expected = load_xml_mappings(xml_path)
    old_lines = old_path.read_text(encoding="utf-8", errors="replace").splitlines()
    new_lines = new_path.read_text(encoding="utf-8", errors="replace").splitlines()

    predicted = set(
        track_lines(old_lines, new_lines, scorer=scorer, threshold=threshold)
    )
    total = len(expected)
    correct = sum(1 for pair in expected if pair in predicted)
    incorrect = total - correct
    accuracy = (correct / total * 100.0) if total else 0.0

    return {
        "name": xml_path.parent.name,
        "total": total,
        "correct": correct,
        "incorrect": incorrect,
        "accuracy": accuracy,
    }


def evaluate_dataset(
    dataset_dir: Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = 0.75,
) -> dict:
    """Evaluate all */mappings.xml entries inside dataset_dir."""
    xml_files = sorted(dataset_dir.glob("*/mappings.xml"))
    if not xml_files:
        raise FileNotFoundError(f"No */mappings.xml files found in {dataset_dir}")

    pairs = [
        evaluate_pair(xml_path, scorer=scorer, threshold=threshold)
        for xml_path in xml_files
    ]
    total = sum(p["total"] for p in pairs)
    correct = sum(p["correct"] for p in pairs)
    incorrect = total - correct
    accuracy = (correct / total * 100.0) if total else 0.0

    return {
        "dataset": dataset_dir.name,
        "pairs": pairs,
        "total": total,
        "correct": correct,
        "incorrect": incorrect,
        "accuracy": accuracy,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Evaluate LHDiff against XML ground-truth datasets."
    )
    parser.add_argument(
        "datasets",
        nargs="*",
        type=Path,
        default=[Path("dataset")],
        help="Dataset directories containing */mappings.xml (default: dataset).",
    )
    parser.add_argument("--scorer", choices=sorted(SCORERS), default="levenshtein")
    parser.add_argument("--threshold", type=float, default=0.75)
    args = parser.parse_args()

    summaries = []
    for ds_path in args.datasets:
        result = evaluate_dataset(
            ds_path, scorer=args.scorer, threshold=args.threshold
        )
        summaries.append(result)
        print(f"\n=== {ds_path} (scorer={args.scorer}, threshold={args.threshold}) ===")
        print(f"{'File Pair':<30} {'Total':>7} {'Correct':>9} {'Incorrect':>11} {'Accuracy':>10}")
        print("-" * 71)
        for pair in result["pairs"]:
            print(
                f"{pair['name']:<30} {pair['total']:>7} {pair['correct']:>9} "
                f"{pair['incorrect']:>11} {pair['accuracy']:>9.2f}%"
            )

    print("\n=== Summary ===")
    print(f"{'Dataset':<22} {'Total':>7} {'Correct':>9} {'Incorrect':>11} {'Accuracy':>10}")
    print("-" * 63)
    for s in summaries:
        print(
            f"{s['dataset']:<22} {s['total']:>7} {s['correct']:>9} "
            f"{s['incorrect']:>11} {s['accuracy']:>9.2f}%"
        )
    if len(summaries) > 1:
        comb_total = sum(s["total"] for s in summaries)
        comb_correct = sum(s["correct"] for s in summaries)
        comb_incorrect = comb_total - comb_correct
        comb_acc = (comb_correct / comb_total * 100.0) if comb_total else 0.0
        print(
            f"{'Combined':<22} {comb_total:>7} {comb_correct:>9} "
            f"{comb_incorrect:>11} {comb_acc:>9.2f}%"
        )
