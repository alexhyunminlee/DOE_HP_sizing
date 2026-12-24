"""Histogram of the houses' heating output and pie chart of heating types.

Saves ``output/figures/heating_output_histogram.png`` and
``output/figures/heating_type_pie.png`` from ``data/equipment/equipment.csv``.
Run with ``just heating-equipment``. Text is in Times New Roman.

The histogram shows each house's rated heating output in kW, summed over its
units, with each unit at its highest rate (``house_rated_output_btuh``): 15
bins, x axis from 0 to 1.2 times the largest output. Houses without a rated
output (electric resistance) are left out. The pie chart counts houses by
``heating_type``.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.equipment import load_equipment
from utils.metadata import house_rated_output_btuh
from utils.style import PAPER_FONT, apply_style, plot_pie, plot_plain_histogram
from utils.utils import BTUH_TO_KW, project_root, save_caption

OUTPUT_DIR = project_root() / "output" / "figures"
OUTPUT_BINS = 15
OUTPUT_XLIM_FACTOR = 1.2
HEATING_TYPE_LABELS = {
    "natural_gas_furnace": "Natural gas furnace",
    "propane_furnace": "Propane furnace",
    "electric_resistance": "Electric resistance",
}


def main() -> None:
    equipment = load_equipment()
    output_kw = house_rated_output_btuh(equipment) * BTUH_TO_KW
    heating_types = (
        equipment.drop_duplicates("house_id")
        .heating_type.map(HEATING_TYPE_LABELS)
        .value_counts()
        .reindex(HEATING_TYPE_LABELS.values())
        .dropna()
        .astype(int)
        .sort_values(ascending=False, kind="stable")
    )

    apply_style()
    matplotlib.rcParams["font.family"] = PAPER_FONT
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "heating_output_histogram.png": plot_plain_histogram(
            output_kw,
            "Rated heating output (kW)",
            bins=OUTPUT_BINS,
            xlim=(0, float(output_kw.max()) * OUTPUT_XLIM_FACTOR),
            digits=1,
        ),
        "heating_type_pie.png": plot_pie(heating_types),
    }
    captions = {
        "heating_output_histogram.png": (
            f"Rated heating output of {len(output_kw)} houses, summed over each "
            "house's units at their highest firing rate. Houses with electric "
            "resistance heating are not included."
        ),
        "heating_type_pie.png": (
            f"Number of houses by heating type ({heating_types.sum()} houses)."
        ),
    }
    for name, figure in figures.items():
        figure.savefig(OUTPUT_DIR / name)
        plt.close(figure)
        save_caption(OUTPUT_DIR / name, captions[name])
        print(f"Saved {(OUTPUT_DIR / name).relative_to(project_root())}")


if __name__ == "__main__":
    main()
