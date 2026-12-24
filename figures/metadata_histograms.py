"""Histograms of the houses' construction year and conditioned floor area.

Saves ``output/figures/construction_year_histogram.png`` (11 bins) and
``output/figures/floor_area_histogram.png`` (15 bins, m², x axis from 0 to 1.2
times the largest area), from ``survey.original_construction_year`` and
``survey.conditioned_floor_area_sqft`` in ``data/metadata/survey.csv``. Run
with ``just metadata-histograms``. Text is in Times New Roman.

One caption, named after the floor-area histogram, is for the two side by side
in one figure: floor area on the left, construction year on the right.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.style import PAPER_FONT, apply_style, plot_plain_histogram
from utils.utils import SQFT_TO_M2, load_survey, project_root, save_caption

OUTPUT_DIR = project_root() / "output" / "figures"
YEAR_BINS = 11
AREA_BINS = 15
AREA_XLIM_FACTOR = 1.2


def main() -> None:
    survey = load_survey()
    year = survey["survey.original_construction_year"]
    area_m2 = survey["survey.conditioned_floor_area_sqft"] * SQFT_TO_M2
    figures = {
        "construction_year_histogram.png": (
            year,
            "Construction year",
            {"bins": YEAR_BINS, "digits": 0},
        ),
        "floor_area_histogram.png": (
            area_m2,
            "Floor area (m²)",
            {
                "bins": AREA_BINS,
                "digits": 1,
                "xlim": (0, float(area_m2.max()) * AREA_XLIM_FACTOR),
            },
        ),
    }
    apply_style()
    matplotlib.rcParams["font.family"] = PAPER_FONT
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, (values, xlabel, options) in figures.items():
        figure = plot_plain_histogram(values, xlabel, **options)
        figure.savefig(OUTPUT_DIR / name)
        plt.close(figure)
        print(f"Saved {(OUTPUT_DIR / name).relative_to(project_root())}")
    save_caption(
        OUTPUT_DIR / "floor_area_histogram.png",
        "Histograms of the floor area (left) and construction year (right) for the "
        "participating houses.",
    )


if __name__ == "__main__":
    main()
