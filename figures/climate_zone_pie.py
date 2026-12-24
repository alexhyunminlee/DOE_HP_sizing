"""Pie chart of the number of houses in each IECC climate zone.

Saves ``output/figures/climate_zone_pie.png``. Run with
``just climate-zone-pie``, or ``just climate-zone-pie --iecc 2015`` for the
2015 zones (default 2021). Text is in Times New Roman.

Each house's zone is the zone of the county at its survey city
(``utils.location.house_climate_zones``). Wedges run counterclockwise from the
top in zone order, filled with ``CLIMATE_ZONE_COLORS`` without edges, with the
zone name outside each wedge and its house count inside. The caption is saved
by ``climate_zone_map.py``.
"""

from __future__ import annotations

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.location import house_climate_zones
from utils.style import (
    CLIMATE_ZONE_COLORS,
    PAPER_FONT,
    SQUARE,
    ZONE_PIE_COUNT_SIZE,
    ZONE_PIE_LABEL_SIZE,
    apply_style,
)
from utils.utils import project_root

OUTPUT = project_root() / "output" / "figures" / "climate_zone_pie.png"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--iecc", choices=("2015", "2021"), default="2021")
    edition = parser.parse_args().iecc

    zones = house_climate_zones()[f"iecc_{edition}"]
    counts = zones.value_counts().sort_index()
    total = int(counts.sum())

    apply_style()
    matplotlib.rcParams["font.family"] = PAPER_FONT
    figure, axis = plt.subplots(figsize=SQUARE)
    _, labels, numbers = axis.pie(
        counts,
        labels=[f"Zone {zone}" for zone in counts.index],
        colors=[CLIMATE_ZONE_COLORS[zone] for zone in counts.index],
        startangle=90,
        autopct=lambda percent: f"{round(percent * total / 100)}",
    )
    for text in labels:
        text.set_fontsize(ZONE_PIE_LABEL_SIZE)
    for text in numbers:
        text.set_fontsize(ZONE_PIE_COUNT_SIZE)
    axis.set_aspect("equal")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT)
    plt.close(figure)

    print(
        f"{total} houses by {edition} IECC zone: "
        + ", ".join(f"{zone}: {n}" for zone, n in counts.items())
    )
    print(f"Saved {OUTPUT.relative_to(project_root())}")


if __name__ == "__main__":
    main()
