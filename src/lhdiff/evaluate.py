"""Evaluate line-tracking predictions against XML ground-truth datasets."""

import csv
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .matching import SCORERS
from .tracker import track_lines


def _read_contributed(
    xml_path: Path,
) -> tuple[Path, Path, list[tuple[int, set[int]]]]:
    root = ET.parse(xml_path).getroot()
    if root.tag == "TEST":
        suffix = Path(root.attrib["FILE"]).suffix
        version = root.find("VERSION[@NUMBER='2'][@CHECKED='TRUE']")
        if version is None:
            raise ValueError(f"{xml_path} has no checked version 2")
        return xml_path.with_name(f"old{suffix}"), xml_path.with_name(f"new{suffix}"), _locations(version)

    old_path = xml_path.parent / root.attrib["old"]
    new_path = xml_path.parent / root.attrib["new"]
    expected = [
        (int(el.attrib["old"]), {int(el.attrib["new"])})
        for el in root
    ]
    return old_path, new_path, expected


def load_xml_mappings(xml_path: Path) -> tuple[Path, Path, list[tuple[int, int]]]:
    """Return the accepted mapping pairs from a contributed annotation file."""
    old_path, new_path, annotations = _read_contributed(xml_path)
    return old_path, new_path, [
        (old, new) for old, targets in annotations for new in sorted(targets)
    ]


def _locations(version: ET.Element) -> list[tuple[int, set[int]]]:
    return [
        (int(row.attrib["ORIG"]), {int(target.attrib["NEW"]) for target in (row, *row.findall("ALT"))})
        for row in version.findall("LOCATION")
    ]


def evaluate_pair(
    xml_path: Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = 0.75,
) -> dict:
    """Evaluate track_lines() against one XML ground-truth file."""
    old_path, new_path, expected = _read_contributed(xml_path)
    return _evaluate_comparison(
        xml_path.parent.name, old_path, new_path, expected, scorer=scorer, threshold=threshold
    )


def _evaluate_comparison(name, old_path, new_path, expected, *, scorer, threshold):
    old_lines = old_path.read_text(encoding="utf-8", errors="replace").splitlines()
    new_lines = new_path.read_text(encoding="utf-8", errors="replace").splitlines()

    predicted = defaultdict(set)
    for old, new in track_lines(old_lines, new_lines, scorer=scorer, threshold=threshold):
        predicted[old].add(new)
    total = len(expected)
    correct = sum(bool(predicted.get(old, {-1}) & accepted) for old, accepted in expected)
    incorrect = total - correct
    accuracy = (correct / total * 100.0) if total else 0.0

    return {
        "name": name,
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
    if xml_files:
        pairs = [
            evaluate_pair(xml_path, scorer=scorer, threshold=threshold)
            for xml_path in xml_files
        ]
    else:
        pairs = []
        for xml_path in sorted(dataset_dir.glob("*.xml")):
            root = ET.parse(xml_path).getroot()
            filename = Path(root.attrib["FILE"])
            old = dataset_dir / f"{filename.stem}_1{filename.suffix}"
            for version in root.findall("VERSION[@CHECKED='TRUE']"):
                number = int(version.attrib["NUMBER"])
                if number == 1:
                    continue
                new = dataset_dir / f"{filename.stem}_{number}{filename.suffix}"
                pairs.append(_evaluate_comparison(
                    f"{filename.stem}: 1 -> {number}", old, new, _locations(version),
                    scorer=scorer, threshold=threshold,
                ))
        if not pairs:
            raise FileNotFoundError(f"No evaluable XML file pairs found in {dataset_dir}")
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


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def log_experiments(
    log_path: Path,
    summaries: list[dict],
    *,
    scorer: str,
    threshold: float,
) -> None:
    """Append evaluation summary rows to a CSV file."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not log_path.exists() or log_path.stat().st_size == 0
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    commit = _git_commit()

    rows = list(summaries)
    if len(summaries) > 1:
        comb_total = sum(s["total"] for s in summaries)
        comb_correct = sum(s["correct"] for s in summaries)
        comb_incorrect = comb_total - comb_correct
        comb_acc = (comb_correct / comb_total * 100.0) if comb_total else 0.0
        rows.append({
            "dataset": "Combined",
            "total": comb_total,
            "correct": comb_correct,
            "incorrect": comb_incorrect,
            "accuracy": comb_acc,
        })

    with log_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if write_header:
            writer.writerow([
                "timestamp", "commit", "scorer", "threshold",
                "dataset", "total", "correct", "incorrect", "accuracy",
            ])
        for row in rows:
            writer.writerow([
                timestamp,
                commit,
                scorer,
                f"{threshold:.2f}",
                row["dataset"],
                row["total"],
                row["correct"],
                row["incorrect"],
                f"{row['accuracy']:.2f}",
            ])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Evaluate LHDiff against XML ground-truth datasets."
    )
    parser.add_argument(
        "datasets",
        nargs="*",
        type=Path,
        help="Dataset directories to evaluate (default: instructor and contributed).",
    )
    parser.add_argument("--instructor", type=Path, default=Path("datasets/existing/eclipseTest"))
    parser.add_argument("--contributed", type=Path, default=Path("dataset"))
    parser.add_argument("--output", type=Path, help="Also save the report to this path.")
    parser.add_argument("--log", type=Path, help="Append summary rows to a CSV log.")
    parser.add_argument("--scorer", choices=sorted(SCORERS), default="levenshtein")
    parser.add_argument("--threshold", type=float, default=0.75)
    args = parser.parse_args()

    summaries = []
    report = []
    for ds_path in args.datasets or [args.instructor, args.contributed]:
        result = evaluate_dataset(
            ds_path, scorer=args.scorer, threshold=args.threshold
        )
        summaries.append(result)
        report.append(f"\n=== {ds_path} (scorer={args.scorer}, threshold={args.threshold}) ===")
        report.append(f"{'File Pair':<30} {'Total':>7} {'Correct':>9} {'Incorrect':>11} {'Accuracy':>10}")
        report.append("-" * 71)
        for pair in result["pairs"]:
            report.append(
                f"{pair['name']:<30} {pair['total']:>7} {pair['correct']:>9} "
                f"{pair['incorrect']:>11} {pair['accuracy']:>9.2f}%"
            )

    report.append("\n=== Summary ===")
    report.append(f"{'Dataset':<22} {'Total':>7} {'Correct':>9} {'Incorrect':>11} {'Accuracy':>10}")
    report.append("-" * 63)
    for s in summaries:
        report.append(
            f"{s['dataset']:<22} {s['total']:>7} {s['correct']:>9} "
            f"{s['incorrect']:>11} {s['accuracy']:>9.2f}%"
        )
    if len(summaries) > 1:
        comb_total = sum(s["total"] for s in summaries)
        comb_correct = sum(s["correct"] for s in summaries)
        comb_incorrect = comb_total - comb_correct
        comb_acc = (comb_correct / comb_total * 100.0) if comb_total else 0.0
        report.append(
            f"{'Combined':<22} {comb_total:>7} {comb_correct:>9} "
            f"{comb_incorrect:>11} {comb_acc:>9.2f}%"
        )
    output = "\n".join(report).lstrip()
    print(output)
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    if args.log:
        log_experiments(args.log, summaries, scorer=args.scorer, threshold=args.threshold)
