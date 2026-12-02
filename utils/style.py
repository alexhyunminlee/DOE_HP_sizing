"""Figure style for every plot in the repo, as set out in style/FIGURE_STYLE.md.

Call ``apply_style()`` once before plotting, then take sizes and colors from
the constants below.
"""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from utils.utils import project_root

# Figure sizes (inches).
SQUARE = (10, 10)  # x-y scatter plots
WIDE = (10, 6)  # histograms, line plots, time series
WIDTH = 10
PANEL_HEIGHT = 5  # per panel, for stacked panels
BAR_HEIGHT = 0.75  # per bar, for one horizontal bar per item

# Font sizes (pt).
LABEL_SIZE = 30
TICK_SIZE = 25
TITLE_SIZE = 30
TEXT_SIZE = 20  # legends, statistics boxes, and labels on marks

# Marks.
LINE_WIDTH = 2
DENSE_LINE_WIDTH = 1  # 5-minute series
MEDIAN_WIDTH = 3
INTERVAL_WIDTH = 4
MARKER_SIZE = 50
MARKER_ALPHA = 0.6
HIGHLIGHT_SIZE = 150
BAR_ALPHA = 0.7
BAND_ALPHA = 0.2
GRID_ALPHA = 0.3
DPI = 300

# Series colors, assigned in this order.
SERIES_COLORS = ("blue", "orange", "red", "purple", "seagreen")
DATA_COLOR = "blue"
FIT_COLOR = "red"
REFERENCE_COLOR = "black"
EXCLUDED_COLOR = "grey"
HISTOGRAM_COLOR = "lightskyblue"
BOX_COLOR = "wheat"
SPAN_COLOR = "lightgrey"

# Colors of the quantities plotted in this repo.
INDOOR_TEMP_COLOR = "blue"
SETPOINT_COLOR = "red"
OUTDOOR_TEMP_COLOR = "seagreen"
HEAT_COLORS = {"low fire": "orange", "high fire": "purple"}
DESIGN_COLOR = "orange"

REFERENCE_LINE = {
    "color": REFERENCE_COLOR,
    "linestyle": "dashed",
    "linewidth": LINE_WIDTH,
}
STATS_BOX = {"facecolor": BOX_COLOR, "alpha": 0.8}
# Behind a label that sits on top of data.
LABEL_BACKING = {"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 2}

_CORNERS = {
    "upper left": (0.02, 0.98, "left", "top"),
    "upper right": (0.98, 0.98, "right", "top"),
    "lower left": (0.02, 0.02, "left", "bottom"),
    "lower right": (0.98, 0.02, "right", "bottom"),
}


def apply_style() -> None:
    """Set matplotlib defaults to the repo figure style.

    Uses TeX Gyre Termes, the Times font committed under ``style/fonts/``, so
    figures look the same on every machine.
    """
    font_files = sorted((project_root() / "style" / "fonts").glob("*.otf"))
    if not font_files:
        message = "No .otf fonts in style/fonts/."
        raise FileNotFoundError(message)
    for font_file in font_files:
        font_manager.fontManager.addfont(str(font_file))
    mpl.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": [
                "TeX Gyre Termes",
                "Times New Roman",
                "STIXGeneral",
                "DejaVu Serif",
            ],
            "mathtext.fontset": "stix",
            "font.size": TEXT_SIZE,
            "axes.labelsize": LABEL_SIZE,
            "axes.titlesize": TITLE_SIZE,
            "axes.titlepad": 20,
            "xtick.labelsize": TICK_SIZE,
            "ytick.labelsize": TICK_SIZE,
            "legend.fontsize": TEXT_SIZE,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.alpha": GRID_ALPHA,
            "axes.prop_cycle": mpl.cycler(color=SERIES_COLORS),
            "lines.linewidth": LINE_WIDTH,
            "figure.figsize": WIDE,
            "figure.dpi": DPI,
            "savefig.dpi": DPI,
            "savefig.bbox": "tight",
        }
    )


def stats_box(axis: Axes, text: str, loc: str = "upper left") -> None:
    """Statistics text in a wheat box in one corner of the axes."""
    x, y, horizontal, vertical = _CORNERS[loc]
    axis.text(
        x,
        y,
        text,
        transform=axis.transAxes,
        horizontalalignment=horizontal,
        verticalalignment=vertical,
        fontsize=TEXT_SIZE,
        bbox=STATS_BOX,
        zorder=6,
    )


def plot_histogram(
    values: pd.Series,
    xlabel: str,
    bins: int = 15,
    xlim: tuple[float, float] | None = None,
    title: str | None = None,
    digits: int = 2,
) -> Figure:
    """Histogram with a box plot above the bars and a statistics box.

    Whiskers reach the furthest values within 1.5 IQR of the box; values
    beyond them are outliers, marked with black crosses. The statistics box
    sits below the box plot, on the side away from the median.
    """
    data = pd.Series(values).dropna().astype(float)
    figure, axis = plt.subplots(figsize=WIDE)
    counts, _, _ = axis.hist(
        data,
        bins=bins,
        range=xlim,
        color=HISTOGRAM_COLOR,
        alpha=BAR_ALPHA,
        edgecolor="black",
    )
    q1, median, q3 = (float(np.percentile(data, p)) for p in (25, 50, 75))
    iqr = q3 - q1
    inside = data[data.between(q1 - 1.5 * iqr, q3 + 1.5 * iqr)]
    low, high = float(inside.min()), float(inside.max())
    outliers = data[(data < low) | (data > high)]

    top = float(counts.max())
    box_y, box_height = top * 1.15, top * 0.08
    axis.add_patch(
        Rectangle(
            (q1, box_y - box_height / 2),
            q3 - q1,
            box_height,
            facecolor=BOX_COLOR,
            alpha=0.8,
            edgecolor="black",
            linewidth=LINE_WIDTH,
            zorder=4,
        )
    )
    axis.plot(
        [median, median],
        [box_y - box_height / 2, box_y + box_height / 2],
        color=FIT_COLOR,
        linewidth=MEDIAN_WIDTH,
        zorder=5,
    )
    whisker = {"color": "black", "linewidth": LINE_WIDTH, "zorder": 4}
    axis.plot([low, q1], [box_y, box_y], **whisker)
    axis.plot([q3, high], [box_y, box_y], **whisker)
    for end in (low, high):
        axis.plot(
            [end, end], [box_y - box_height / 4, box_y + box_height / 4], **whisker
        )
    if len(outliers):
        axis.scatter(
            outliers,
            np.full(len(outliers), box_y),
            color="black",
            marker="x",
            s=MARKER_SIZE,
            linewidth=1,
            zorder=5,
            clip_on=False,
        )

    if xlim is not None:
        axis.set_xlim(xlim)
    axis.set_ylim(0, top * 1.3)
    axis.set_xlabel(xlabel)
    axis.set_ylabel("Count")
    if title:
        axis.set_title(title)
    # Statistics box: just below the box plot, on the side away from the median.
    x_low, x_high = axis.get_xlim()
    left = median > (x_low + x_high) / 2
    axis.text(
        0.02 if left else 0.98,
        (box_y - box_height) / axis.get_ylim()[1],
        f"Count: {len(data)}, Outliers: {len(outliers)}\n"
        f"Mean: {data.mean():.{digits}f}, Median: {median:.{digits}f}\n"
        f"Q1: {q1:.{digits}f}, Q3: {q3:.{digits}f}",
        transform=axis.transAxes,
        horizontalalignment="left" if left else "right",
        verticalalignment="top",
        fontsize=TEXT_SIZE,
        bbox=STATS_BOX,
        zorder=6,
    )
    figure.tight_layout()
    return figure
