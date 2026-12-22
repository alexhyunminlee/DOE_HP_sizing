"""Monthly bill heat supply against ΔT, split at the balance point τ*.

``just bill-threshold-fit`` saves one page per house with a processed bill to
``output/figures/bill_threshold_fit_all_houses.pdf``, each titled with the
house number, τ*, and number of billing periods.
``just bill-threshold-fit <house_id>`` saves that house's figure, without a
title, to ``output/figures/bill_threshold_fit.png``. Text is in Times New
Roman.

Each figure shows every billing period's average heat supply and ΔT, the
balance point τ* from ``utils.bill.load_bill_threshold_fit`` as a dashed line
with a rotated label, the mean of the periods at or below τ*, and the linear
fit of those above it.
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

from utils.bill import ThresholdFit, load_bill_threshold_fit
from utils.style import (
    BILL_FIT,
    BILL_FIT_LABEL_SIZE,
    BILL_FIT_LAYOUT_PAD,
    BILL_FIT_LINE_WIDTH,
    BILL_FIT_LOWER_COLOR,
    BILL_FIT_POINT_ALPHA,
    BILL_FIT_POINT_COLOR,
    BILL_FIT_POINT_SIZE,
    BILL_FIT_SAVE_PAD,
    BILL_FIT_TEXT_SIZE,
    BILL_FIT_THRESHOLD_COLOR,
    BILL_FIT_TICK_SIZE,
    BILL_FIT_UPPER_COLOR,
    PAPER_FONT,
    apply_style,
)
from utils.utils import project_root, utility_bill_dir

OUTPUT_DIR = project_root() / "output" / "figures"
ALL_HOUSES = OUTPUT_DIR / "bill_threshold_fit_all_houses.pdf"
LABEL_GAP_C = 0.02  # τ* label to the dashed line
LABEL_HEIGHT_FRACTION = 0.8  # τ* label centre, as a fraction of the y-axis top


def plot_bill_threshold_fit(fit: ThresholdFit, title: str | None = None) -> Figure:
    """Billing periods, τ* line and label, mean below τ*, linear fit above."""
    x, y = fit.delta_temp_c, fit.heat_supply_kw
    threshold = fit.threshold_c
    line = {"linewidth": BILL_FIT_LINE_WIDTH}

    figure, axis = plt.subplots(figsize=BILL_FIT)
    axis.scatter(
        x,
        y,
        s=BILL_FIT_POINT_SIZE,
        color=BILL_FIT_POINT_COLOR,
        alpha=BILL_FIT_POINT_ALPHA,
    )
    axis.axvline(threshold, color=BILL_FIT_THRESHOLD_COLOR, linestyle="--", **line)
    axis.text(
        threshold - LABEL_GAP_C,
        axis.get_ylim()[1] * LABEL_HEIGHT_FRACTION,
        rf"τ$^*$ = {threshold:.1f} °C",
        fontsize=BILL_FIT_TEXT_SIZE,
        color=BILL_FIT_THRESHOLD_COLOR,
        horizontalalignment="right",
        verticalalignment="center",
        rotation=90,
    )
    if np.isfinite(fit.lower_mean_kw) and (x <= threshold).any():
        x_lower = np.linspace(float(x.min()), threshold, 100)
        axis.plot(
            x_lower,
            np.full_like(x_lower, fit.lower_mean_kw),
            color=BILL_FIT_LOWER_COLOR,
            **line,
        )
    upper = x > threshold
    if fit.slope_kw_per_k is not None and upper.any():
        x_upper = np.linspace(threshold, float(x[upper].max()), 100)
        axis.plot(
            x_upper,
            fit.intercept_kw + fit.slope_kw_per_k * x_upper,
            color=BILL_FIT_UPPER_COLOR,
            **line,
        )

    axis.set_xlabel(
        "Monthly average indoor-outdoor temperature difference, ΔT (°C)",
        fontsize=BILL_FIT_LABEL_SIZE,
    )
    axis.set_ylabel("Monthly average heat supply (kW)", fontsize=BILL_FIT_LABEL_SIZE)
    axis.tick_params(axis="both", labelsize=BILL_FIT_TICK_SIZE)
    axis.grid(visible=False)
    if title:
        axis.set_title(title, fontsize=BILL_FIT_LABEL_SIZE)
    figure.tight_layout(pad=BILL_FIT_LAYOUT_PAD)
    return figure


def bill_house_ids() -> list[int]:
    """Every house with a processed bill (``data/utility_bill/house_*/data.csv``)."""
    root = project_root() / "data" / "utility_bill"
    return sorted(
        int(path.parent.name.removeprefix("house_"))
        for path in root.glob("house_*/data.csv")
    )


def house_fit(house_id: int) -> ThresholdFit:
    return load_bill_threshold_fit(utility_bill_dir(house_id) / "data.csv", house_id)


def main(arguments: list[str]) -> None:
    if len(arguments) > 1 or not all(a.isdigit() for a in arguments):
        sys.exit("Usage: bill_threshold_fit [house_id]")
    apply_style()
    matplotlib.rcParams["font.family"] = PAPER_FONT
    matplotlib.rcParams["savefig.pad_inches"] = BILL_FIT_SAVE_PAD
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if arguments:
        house_id = int(arguments[0])
        fit = house_fit(house_id)
        output = OUTPUT_DIR / "bill_threshold_fit.png"
        figure = plot_bill_threshold_fit(fit)
        figure.savefig(output)
        plt.close(figure)
        print(
            f"House {house_id}: τ* = {fit.threshold_c:.1f} °C, "
            f"{len(fit.delta_temp_c)} billing periods."
        )
        print(f"Saved {output.relative_to(project_root())}")
        return

    skipped = []
    with PdfPages(ALL_HOUSES) as pdf:
        for house_id in bill_house_ids():
            try:
                fit = house_fit(house_id)
            except (ValueError, FileNotFoundError) as error:
                skipped.append(f"{house_id} ({error})")
                continue
            title = (
                f"House {house_id}: τ* = {fit.threshold_c:.1f} °C, "
                f"n = {len(fit.delta_temp_c)}"
            )
            figure = plot_bill_threshold_fit(fit, title)
            pdf.savefig(figure)
            plt.close(figure)
    if skipped:
        print(f"Left out: {'; '.join(skipped)}.")
    print(f"Saved {ALL_HOUSES.relative_to(project_root())}")


if __name__ == "__main__":
    main(sys.argv[1:])
