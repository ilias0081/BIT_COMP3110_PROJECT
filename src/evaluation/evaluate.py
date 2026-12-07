"""Evaluate line-tracking predictions against XML ground-truth datasets."""

import csv
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from src.lhdiff.similarity import DEFAULT_THRESHOLD, SCORERS
from src.lhdiff.tracker import track_lines


# --- Load ground truth from XML ---


def _locations(version: ET.Element) -> list[tuple[int, set[int]]]:
    """Return (orig_line, accepted_new_lines) pairs from a VERSION element, including ALT targets.

    Contract: (Element) -> list[tuple[int, set[int]]]
    """
    return [
        (int(row.attrib["ORIG"]), {int(target.attrib["NEW"]) for target in (row, *row.findall("ALT"))})
        for row in version.findall("LOCATION")
    ]


def _read_contributed(
    xml_path: Path,
) -> tuple[Path, Path, list[tuple[int, set[int]]]]:
    """Return the old/new file paths and expected mappings described by xml_path.

    Contract: (Path) -> tuple[Path, Path, list[tuple[int, set[int]]]]
    Requires: xml_path is an instructor (TEST) or contributed mapping XML file
    Effects: Reads xml_path; raises ValueError if an instructor file has no checked version 2
    """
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
    """Load expected (old_line, new_line) pairs from a contributed XML file.

    Contract: (Path) -> tuple[Path, Path, list[tuple[int, int]]]
    Requires: xml_path exists and contains valid mapping XML
    Effects: Reads XML file from disk
    """
    old_path, new_path, annotations = _read_contributed(xml_path)
    return old_path, new_path, [
        (old, new) for old, targets in annotations for new in sorted(targets)
    ]


# --- Score predictions against ground truth ---


def _build_metrics(total: int, correct: int) -> dict:
    """Return total, correct, incorrect and accuracy (percent) counts.

    Contract: (int, int) -> dict
    Requires: 0 <= correct <= total
    """
    incorrect = total - correct
    accuracy = (correct / total * 100.0) if total else 0.0
    return {
        "total": total,
        "correct": correct,
        "incorrect": incorrect,
        "accuracy": accuracy,
    }


def _evaluate_comparison(name, old_path, new_path, expected, *, scorer, threshold):
    """Score track_lines() predictions for one file pair against expected mappings.

    Contract: (str, Path, Path, list[tuple[int, set[int]]], scorer=str, threshold=float) -> dict
    Requires: scorer in SCORERS; 0 <= threshold <= 1
    Effects: Reads old_path and new_path
    """
    old_lines = old_path.read_text(encoding="utf-8", errors="replace").splitlines()
    new_lines = new_path.read_text(encoding="utf-8", errors="replace").splitlines()

    predicted = defaultdict(set)
    for old, new in track_lines(old_lines, new_lines, scorer=scorer, threshold=threshold):
        predicted[old].add(new)
    total = len(expected)
    correct = sum(bool(predicted.get(old, {-1}) & accepted) for old, accepted in expected)

    return {"name": name, **_build_metrics(total, correct)}


def evaluate_pair(
    xml_path: Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
) -> dict:
    """Evaluate track_lines() against one contributed XML ground-truth file.

    Contract: (Path, scorer=str, threshold=float) -> dict
    Requires: xml_path exists; scorer in SCORERS; 0 <= threshold <= 1
    Effects: Reads XML and source files from disk
    """
    old_path, new_path, expected = _read_contributed(xml_path)
    return _evaluate_comparison(
        xml_path.parent.name, old_path, new_path, expected, scorer=scorer, threshold=threshold
    )


def evaluate_dataset(
    dataset_dir: Path,
    *,
    scorer: str = "levenshtein",
    threshold: float = DEFAULT_THRESHOLD,
) -> dict:
    """Evaluate all XML ground-truth comparisons inside dataset_dir.

    Contract: (Path, scorer=str, threshold=float) -> dict
    Requires: dataset_dir contains */mappings.xml or Eclipse *.xml files
    Effects: Reads dataset files from disk
    """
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
    return {
        "dataset": dataset_dir.name,
        "pairs": pairs,
        **_build_metrics(sum(p["total"] for p in pairs), sum(p["correct"] for p in pairs)),
    }


# --- Report and log results ---


def _with_combined(summaries: list[dict]) -> list[dict]:
    """Return summaries with a Combined row appended when there is more than one.

    Contract: (list[dict]) -> list[dict]
    """
    rows = list(summaries)
    if len(summaries) > 1:
        rows.append({
            "dataset": "Combined",
            **_build_metrics(
                sum(s["total"] for s in summaries),
                sum(s["correct"] for s in summaries),
            ),
        })
    return rows


def format_report(
    datasets: list[Path],
    *,
    scorer: str,
    threshold: float,
) -> tuple[str, list[dict]]:
    """Run dataset evaluations and format the summary report text.

    Contract: (list[Path], scorer=str, threshold=float) -> tuple[str, list[dict]]
    Requires: each dataset directory exists; scorer in SCORERS; 0 <= threshold <= 1
    Effects: Reads every XML and file pair in datasets
    """
    summaries = []
    report = []
    for ds_path in datasets:
        result = evaluate_dataset(ds_path, scorer=scorer, threshold=threshold)
        summaries.append(result)
        report.append(f"\n=== {ds_path} (scorer={scorer}, threshold={threshold}) ===")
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
    for s in _with_combined(summaries):
        report.append(
            f"{s['dataset']:<22} {s['total']:>7} {s['correct']:>9} "
            f"{s['incorrect']:>11} {s['accuracy']:>9.2f}%"
        )
    return "\n".join(report).lstrip(), summaries


def _git_commit() -> str:
    """Return the short hash of the current HEAD, or 'unknown' outside a git repo.

    Contract: () -> str
    Effects: Runs git rev-parse
    """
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
    """Append evaluation summary rows to a CSV experiment log.

    Contract: (Path, list[dict], scorer=str, threshold=float) -> None
    Effects: Creates parent directories and appends rows to log_path
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not log_path.exists() or log_path.stat().st_size == 0
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    commit = _git_commit()

    rows = _with_combined(summaries)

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


# --- CLI ---


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, print evaluation results, and optionally save logs.

    Contract: (list[str] | None) -> int
    Effects: Prints the report; writes --output and appends to --log when given
    """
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
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    args = parser.parse_args(argv)

    output, summaries = format_report(
        args.datasets or [args.instructor, args.contributed],
        scorer=args.scorer,
        threshold=args.threshold,
    )
    print(output)
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")
    if args.log:
        log_experiments(args.log, summaries, scorer=args.scorer, threshold=args.threshold)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
