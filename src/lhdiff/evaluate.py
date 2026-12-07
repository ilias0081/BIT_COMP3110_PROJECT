"""Evaluate tracker predictions against contributed and Eclipse XML annotations."""

import argparse
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from xml.etree import ElementTree

from .tracker import track_lines


Annotation = tuple[int, set[int]]
Case = tuple[Path, Path, list[Annotation]]


def contributed_cases(directory: Path) -> Iterator[Case]:
    for xml_path in sorted(directory.rglob("mappings.xml")):
        root = ElementTree.parse(xml_path).getroot()
        suffix = Path(root.attrib["FILE"]).suffix
        version = root.find("VERSION[@NUMBER='2'][@CHECKED='TRUE']")
        if version is None:
            raise ValueError(f"{xml_path} has no checked version 2")
        yield xml_path.with_name(f"old{suffix}"), xml_path.with_name(f"new{suffix}"), locations(version)


def locations(version: ElementTree.Element) -> list[Annotation]:
    return [
        (
            int(row.attrib["ORIG"]),
            {int(target.attrib["NEW"]) for target in (row, *row.findall("ALT"))},
        )
        for row in version.findall("LOCATION")
    ]


def instructor_cases(directory: Path) -> Iterator[Case]:
    for xml_path in sorted(directory.glob("*.xml")):
        root = ElementTree.parse(xml_path).getroot()
        filename = Path(root.attrib["FILE"])
        old_path = directory / f"{filename.stem}_1{filename.suffix}"
        for version in root.findall("VERSION"):
            number = int(version.attrib["NUMBER"])
            if number == 1 or version.attrib["CHECKED"] != "TRUE":
                continue
            new_path = directory / f"{filename.stem}_{number}{filename.suffix}"
            yield old_path, new_path, locations(version)


def count_correct(
    predictions: Iterable[tuple[int, int]], annotations: Iterable[Annotation]
) -> int:
    """Count XML rows whose expected target is among the predicted targets."""
    targets_by_old = defaultdict(set)
    for old, new in predictions:
        targets_by_old[old].add(new)
    # The tracker omits old lines it considers unmatched. Score those as -1.
    return sum(
        bool(targets_by_old.get(old, {-1}) & accepted)
        for old, accepted in annotations
    )


def evaluate(cases: Iterable[Case]) -> tuple[int, int, int]:
    """Return the number of file comparisons, annotated rows, and correct rows."""
    pairs = total = correct = 0
    for old_path, new_path, annotations in cases:
        old = old_path.read_text(encoding="utf-8").splitlines()
        new = new_path.read_text(encoding="utf-8").splitlines()
        correct += count_correct(track_lines(old, new), annotations)
        total += len(annotations)
        pairs += 1
    if not total:
        raise ValueError("dataset contains no evaluable annotations")
    return pairs, total, correct


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instructor", type=Path, default=Path("datasets/existing/eclipseTest"))
    parser.add_argument("--contributed", type=Path, default=Path("dataset"))
    parser.add_argument("--output", type=Path, help="Also save the report to this path.")
    args = parser.parse_args()

    report = []
    for label, cases in (
        ("Instructor (Eclipse)", instructor_cases(args.instructor)),
        ("Contributed", contributed_cases(args.contributed)),
    ):
        pairs, total, correct = evaluate(cases)
        report.append(
            f"{label}\n"
            f"  File comparisons: {pairs}\n"
            f"  Ground-truth mappings: {total}\n"
            f"  Correct: {correct}\n"
            f"  Incorrect: {total - correct}\n"
            f"  Accuracy: {correct / total:.2%}"
        )
    output = "\n\n".join(report)
    print(output)
    if args.output:
        args.output.write_text(output + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
