"""Histogram of the thermostat design-load fits' R², one value per house.

A house with separate periods (``utils.periods``) has one value per period.

Saves ``output/figures/thermostat_design_load_r_squared.png``: the R² of each house's 1R1C
fit (low-fire series), as in Figure 1 of the design-load summary. Run with
``just thermostat-design-load-r-squared``, optionally with ``--exclude-anomalies`` and
``--exclude-small-samples`` (as in ``just thermostat-design-load``).
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.design_load import RunOptions, design_load_results, plot_results_r_squared
from utils.style import apply_style
from utils.utils import project_root, save_caption

OUTPUT = project_root() / "output" / "figures" / "thermostat_design_load_r_squared.png"
FLAGS = {"--exclude-anomalies", "--exclude-small-samples"}


def main(arguments: list[str]) -> None:
    unknown = set(arguments) - FLAGS
    if unknown:
        sys.exit(
            f"Unknown option: {' '.join(sorted(unknown))} (use {', '.join(FLAGS)})"
        )
    options = RunOptions(
        exclude_anomalies="--exclude-anomalies" in arguments,
        exclude_small_samples="--exclude-small-samples" in arguments,
    )
    apply_style()
    results = design_load_results(options=options)
    figure = plot_results_r_squared(results)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT)
    plt.close(figure)

    shown = results.loc[results.fitted & ~results.excluded]
    r2 = shown["r2_low"]
    houses = shown["house_id"].nunique()
    split = shown.loc[shown["period"].ne(""), "house_id"].nunique()
    split_text = (
        f" ({len(r2)} fits, with {'one house' if split == 1 else f'{split} houses'} fitted "
        "separately before and after an envelope retrofit)"
        if split
        else ""
    )
    save_caption(
        OUTPUT,
        rf"Coefficient of determination ($R^2$) of the thermostat design-load fit "
        rf"for {houses} houses{split_text}. The median is {r2.median():.2f}.",
    )
    print(options.describe())
    print(
        f"{houses} houses, {len(r2)} fits: median R² {r2.median():.2f} (quartiles "
        f"{r2.quantile(0.25):.2f} and {r2.quantile(0.75):.2f}), mean {r2.mean():.2f}."
    )
    print(f"Saved {OUTPUT.relative_to(project_root())}")


if __name__ == "__main__":
    main(sys.argv[1:])
