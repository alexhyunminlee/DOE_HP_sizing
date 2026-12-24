"""Combine per-house PDF reports into one PDF, with a bookmark for each house.

Used by ``just thermostat-eda all`` and ``just thermostat-design-load all``,
which pass only the reports rendered in that run, so a stale report from an
earlier run is never included.

Usage (from the repo root):
    uv run python -m utils.merge_reports OUTPUT.pdf REPORT.pdf [REPORT.pdf ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

from pypdf import PdfWriter

from utils.periods import house_periods


def bookmark(report: Path) -> str:
    """'House 00052' for output/house_00052/house_00052_design_load.pdf.

    A report of one period, house_00069_design_load_before.pdf, is bookmarked
    "House 00069 (before)".
    A summary report (``*_summary.pdf``) is bookmarked "Summary of all houses".
    """
    folder = report.parent.name
    if folder.startswith("house_"):
        house = folder.removeprefix("house_")
        for period in house_periods(int(house)):
            if period.name and report.stem.endswith(f"_{period.name}"):
                return f"House {period.label}"
        return f"House {house}"
    if report.stem.endswith("_summary"):
        return "Summary of all houses"
    return report.stem


def merge_reports(target: Path, reports: list[Path]) -> Path:
    """Write ``reports`` into ``target`` in the order given."""
    if not reports:
        message = "No reports to combine."
        raise ValueError(message)
    writer = PdfWriter()
    for report in reports:
        writer.append(report, outline_item=bookmark(report))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as file:
        writer.write(file)
    return target


def main(arguments: list[str]) -> None:
    if len(arguments) < 2:
        raise SystemExit(__doc__)
    target = merge_reports(Path(arguments[0]), [Path(a) for a in arguments[1:]])
    print(f"Combined {len(arguments) - 1} reports into {target}")


if __name__ == "__main__":
    main(sys.argv[1:])
