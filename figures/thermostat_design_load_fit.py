"""Nightly heat supply against ΔT with the 1R1C fit and the design-load interval.

``just thermostat-design-load-fit <house_id>`` saves the house's figure to
``output/figures/thermostat_design_load_fit.png``. It takes
``--exclude-anomalies`` as in ``just thermostat-design-load``; a house with
separate periods (``utils.periods``) also needs ``--period <name>``.

The figure shows the nights kept by the runtime filter, the 1R1C fit (low-fire
series where the two heat series differ) with its 95% prediction band, and the
prediction interval at the house's design ΔT.
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from utils.design_load import SeriesResult, analyze_house_id
from utils.periods import take_option
from utils.style import (
    BAND_ALPHA,
    DESIGN_FIT,
    DESIGN_FIT_COLOR,
    DESIGN_FIT_DROP_WIDTH,
    DESIGN_FIT_FONT,
    DESIGN_FIT_INTERVAL_ALPHA,
    DESIGN_FIT_INTERVAL_COLOR,
    DESIGN_FIT_INTERVAL_WIDTH,
    DESIGN_FIT_LABEL_SIZE,
    DESIGN_FIT_LAYOUT_PAD,
    DESIGN_FIT_POINT_COLOR,
    DESIGN_FIT_POINT_SIZE,
    DESIGN_FIT_TEXT_SIZE,
    LINE_WIDTH,
    apply_style,
)
from utils.utils import project_root, save_caption

OUTPUT_DIR = project_root() / "output" / "figures"

X_MARGIN_C = 0.5  # beyond the nights and the design ΔT
CAP_FRACTION = 0.03  # cap length, as a fraction of the nights' ΔT range
LABEL_GAP_FRACTION = 0.02  # label to drop line, as a fraction of the nights' ΔT range


def plot_design_load_fit(series: SeriesResult) -> Figure:
    """Fitted nights, 1R1C line and prediction band, and the design interval.

    The y axis runs from 0 to the first tick at or above the highest night and
    the interval's upper end; the band is clipped there.
    """
    fit, design = series.fit, series.design
    x, y = fit.delta_temp_c, fit.heat_supply_kw
    design_x = design.delta_temp_c
    x_min = min(x.min(), design_x) - X_MARGIN_C
    x_max = max(x.max(), design_x) + X_MARGIN_C
    line_x = np.linspace(x_min, x_max, 100)
    lower, upper = fit.prediction_interval_kw(line_x, design.confidence)
    ticks = MaxNLocator(nbins=3, steps=[1, 2, 5, 10]).tick_values(
        0, max(y.max(), design.upper_kw)
    )
    y_top = ticks[ticks >= max(y.max(), design.upper_kw)][0]
    font = {"fontfamily": DESIGN_FIT_FONT}

    figure, axis = plt.subplots(figsize=DESIGN_FIT)
    axis.scatter(x, y, s=DESIGN_FIT_POINT_SIZE, color=DESIGN_FIT_POINT_COLOR, zorder=3)
    axis.plot(
        line_x, fit.predict_kw(line_x), color=DESIGN_FIT_COLOR, linewidth=LINE_WIDTH
    )
    axis.fill_between(line_x, lower, upper, color=DESIGN_FIT_COLOR, alpha=BAND_ALPHA)

    # Design interval: a bar with caps, and a dashed line up from the x axis.
    bar = {
        "color": DESIGN_FIT_INTERVAL_COLOR,
        "linewidth": DESIGN_FIT_INTERVAL_WIDTH,
        "alpha": DESIGN_FIT_INTERVAL_ALPHA,
        "zorder": 2,
    }
    cap = np.ptp(x) * CAP_FRACTION / 2
    axis.plot([design_x, design_x], [design.lower_kw, design.upper_kw], **bar)
    for level in (design.lower_kw, design.upper_kw):
        axis.plot([design_x - cap, design_x + cap], [level, level], **bar)
    bar_bottom = max(design.lower_kw, 0)
    axis.plot(
        [design_x, design_x],
        [0, bar_bottom],
        color=DESIGN_FIT_INTERVAL_COLOR,
        linewidth=DESIGN_FIT_DROP_WIDTH,
        linestyle="dashed",
        zorder=2,
    )

    axis.set_xlabel(
        "Indoor-outdoor temperature difference, ΔT (°C)",
        fontsize=DESIGN_FIT_LABEL_SIZE,
        **font,
    )
    axis.set_ylabel(
        "Nightly average heat supply (kW)", fontsize=DESIGN_FIT_LABEL_SIZE, **font
    )
    axis.set_xlim(x_min, x_max)
    axis.set_ylim(0, y_top)
    axis.set_yticks(ticks[ticks <= y_top])
    axis.tick_params(axis="both", labelsize=DESIGN_FIT_LABEL_SIZE)
    for tick_label in axis.get_xticklabels() + axis.get_yticklabels():
        tick_label.set_fontfamily(DESIGN_FIT_FONT)
    axis.grid(visible=False)

    # Label halfway up the dashed line, left of it; right of it if it doesn't
    # fit on the left.
    gap = np.ptp(x) * LABEL_GAP_FRACTION
    label = axis.text(
        design_x - gap,
        max(bar_bottom / 2, y_top * 0.06),
        f"Design ΔT = {design_x:.1f}°C",
        fontsize=DESIGN_FIT_TEXT_SIZE,
        color=DESIGN_FIT_INTERVAL_COLOR,
        horizontalalignment="right",
        verticalalignment="center",
        **font,
    )
    figure.tight_layout(pad=DESIGN_FIT_LAYOUT_PAD)
    left_edge = axis.transData.inverted().transform(
        label.get_window_extent(figure.canvas.get_renderer())
    )[0, 0]
    if left_edge < x_min:
        label.set_x(design_x + gap)
        label.set_horizontalalignment("left")
    return figure


def low_fire_series(series: dict[str, SeriesResult]) -> SeriesResult | None:
    return series.get("low fire", series.get("both"))


def main(arguments: list[str]) -> None:
    period, arguments = take_option(arguments, "--period")
    exclude_anomalies = "--exclude-anomalies" in arguments
    arguments = [a for a in arguments if a != "--exclude-anomalies"]
    if len(arguments) != 1 or not arguments[0].isdigit():
        sys.exit(
            "Usage: thermostat_design_load_fit <house_id> [--period <name>] "
            "[--exclude-anomalies]"
        )
    apply_style()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    house_id = int(arguments[0])
    try:
        analysis = analyze_house_id(house_id, exclude_anomalies, period)
    except ValueError as error:
        sys.exit(str(error))
    series = low_fire_series(analysis.series)
    if series is None or series.fit is None:
        sys.exit(f"House {house_id} has no 1R1C fit.")
    output = OUTPUT_DIR / "thermostat_design_load_fit.png"
    figure = plot_design_load_fit(series)
    figure.savefig(output)
    plt.close(figure)
    confidence = rf"{series.design.confidence * 100:.0f}\%"
    save_caption(
        output,
        rf"Thermostat method example. Red band: {confidence} CI of heating load at "
        "each indoor-outdoor temperature difference. Orange interval: "
        rf"{confidence} CI at design condition.",
    )
    print(
        f"House {house_id}: R² {series.fit.r_squared:.2f}, "
        f"{series.fit.n_days} nights fitted."
    )
    print(f"Saved {output.relative_to(project_root())}")


if __name__ == "__main__":
    main(sys.argv[1:])
