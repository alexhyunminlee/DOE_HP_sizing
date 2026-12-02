"""Values and plots for the metadata report (``notebooks/metadata_analysis.qmd``)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure

from utils.style import DATA_COLOR, MARKER_ALPHA, MARKER_SIZE, SQUARE, stats_box


def house_rated_output_btuh(equipment: pd.DataFrame) -> pd.Series:
    """Each house's rated heating output, summed over its units, BTU/h.

    ``equipment`` is ``utils.equipment.load_equipment()``. A unit counts at
    its highest rate: high fire on a two-stage or modulating furnace, its only
    stage otherwise. Houses without a rated output (electric resistance) are
    left out.
    """
    units = equipment.drop_duplicates(["house_id", "equipment_id"])
    highest = units.stage_2_output_btuh.fillna(units.stage_1_output_btuh)
    return highest.groupby(units.house_id).sum(min_count=1).dropna()


def plot_output_vs_floor_area(
    floor_area_sqft: pd.Series, output_btuh: pd.Series, title: str | None = None
) -> Figure:
    """Each house's rated heating output against its conditioned floor area.

    Both series are indexed by house_id; only houses in both are plotted.
    """
    houses = pd.concat(
        {"area": floor_area_sqft, "output": output_btuh}, axis=1, join="inner"
    )
    figure, axis = plt.subplots(figsize=SQUARE)
    axis.scatter(
        houses.area,
        houses.output / 1000,
        color=DATA_COLOR,
        s=MARKER_SIZE,
        alpha=MARKER_ALPHA,
    )
    axis.set_xlim(0, houses.area.max() * 1.05)
    axis.set_ylim(0, houses.output.max() / 1000 * 1.1)
    axis.set_xlabel("Conditioned floor area (ft²)")
    axis.set_ylabel("Rated heating output (kBTU/h)")
    stats_box(axis, f"n = {len(houses)}", "upper left")
    if title:
        axis.set_title(title)
    figure.tight_layout()
    return figure
