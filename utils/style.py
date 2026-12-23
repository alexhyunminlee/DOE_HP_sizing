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
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from utils.utils import project_root

# Figure sizes (inches).
SQUARE = (10, 10)  # x-y scatter plots
SQUARE_PAIR = (20, 10)  # two x-y scatter plots side by side
WIDE = (10, 6)  # histograms, line plots, time series
WIDTH = 10
PANEL_HEIGHT = 5  # per panel, for stacked panels
BAR_HEIGHT = 0.75  # per bar, for one horizontal bar per item

# Font sizes (pt).
LABEL_SIZE = 30
TICK_SIZE = 25
TITLE_SIZE = 30
TEXT_SIZE = 20  # legends, statistics boxes, and labels on marks
HISTOGRAM_STATS_SIZE = 25  # the statistics box of a histogram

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
NIGHT_WINDOW_COLOR = "mistyrose"
# Funnel charts: bars, the connectors between them (bar color at this alpha),
# and stage labels.
FUNNEL_COLOR = "#e6b209"
FUNNEL_CONNECTOR_ALPHA = 0.5
FUNNEL_LABEL_COLOR = "#2a3f5f"

# Font of the figures in figures/ that set their own text.
PAPER_FONT = "Times New Roman"

# Design-load fit figure (figures/thermostat_design_load_fit.py): its own size,
# font, and marks.
DESIGN_FIT = (12, 8)  # inches
DESIGN_FIT_LAYOUT_PAD = 2.0  # tight_layout pad
DESIGN_FIT_FONT = PAPER_FONT
DESIGN_FIT_LABEL_SIZE = 35  # axis labels, tick labels, and title
DESIGN_FIT_TEXT_SIZE = 30  # design ΔT label
DESIGN_FIT_POINT_SIZE = 30
DESIGN_FIT_POINT_COLOR = "tab:blue"
DESIGN_FIT_COLOR = "red"  # fitted line and prediction band
DESIGN_FIT_INTERVAL_COLOR = "darkorange"  # design interval, drop line, label
DESIGN_FIT_INTERVAL_WIDTH = 5
DESIGN_FIT_INTERVAL_ALPHA = 0.75
DESIGN_FIT_DROP_WIDTH = 3

# Climate-zone map (figures/climate_zone_map.py): fill of each 2021 IECC zone,
# and the house pins.
CLIMATE_ZONE_COLORS = {
    1: "#d59dbb",
    2: "#cc6667",
    3: "#cc8869",
    4: "#f6f484",
    5: "#accc6f",
    6: "#679bca",
    7: "#a869ca",
}
PIN_COLOR = "#c82f10"
PIN_SIZE = 120
MAP_LABEL_COLOR = "dimgrey"  # city, country, and water labels
ZONE_PIE_LABEL_SIZE = 32  # zone names outside the climate-zone pie
ZONE_PIE_COUNT_SIZE = 30  # house counts inside its wedges

# Thermostat data-selection figure (figures/thermostat_data_selection.py).
DATA_SELECTION = (12, 8)  # inches
DATA_SELECTION_SETPOINT_COLOR = "crimson"
DATA_SELECTION_INDOOR_COLOR = "mediumblue"
DATA_SELECTION_LINE_WIDTH = 3
DATA_SELECTION_SPAN_COLOR = "lightpink"  # night segments fitted
DATA_SELECTION_SPAN_ALPHA = 0.7
DATA_SELECTION_LABEL_SIZE = 34  # y label and tick labels
DATA_SELECTION_LEGEND_SIZE = 30

# Utility-bill balance-point figure (figures/bill_threshold_fit.py).
BILL_FIT = (15, 9)  # inches
BILL_FIT_LAYOUT_PAD = 2.0  # tight_layout pad
BILL_FIT_SAVE_PAD = 0.5  # inches around the saved image
BILL_FIT_POINT_COLOR = "blue"
BILL_FIT_POINT_SIZE = 100
BILL_FIT_POINT_ALPHA = 0.6
BILL_FIT_THRESHOLD_COLOR = "red"  # dashed τ* line and its label
BILL_FIT_LOWER_COLOR = "green"  # mean below τ*
BILL_FIT_UPPER_COLOR = "orange"  # linear fit above τ*
BILL_FIT_LINE_WIDTH = 6
BILL_FIT_LABEL_SIZE = 35  # axis labels and title
BILL_FIT_TICK_SIZE = 30
BILL_FIT_TEXT_SIZE = 40  # τ* label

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


# Histogram box plot, as fractions of the y-axis height: its center, its
# height, and the top of the statistics box when it sits below the box plot.
_BOX_Y = 1.15 / 1.3
_BOX_HEIGHT = 0.08 / 1.3
_STATS_TOP = _BOX_Y - _BOX_HEIGHT
# Top of the statistics box when the box plot leaves its corner free.
_STATS_TOP_FREE = 0.98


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


def plot_counts(
    counts: pd.Series,
    xlabel: str,
    ylabel: str = "Count",
    title: str | None = None,
) -> Figure:
    """Bar chart of counts, one bar per category, each labeled with its count.

    ``counts`` is indexed by category label, in the order to draw.
    """
    figure, axis = plt.subplots(figsize=WIDE)
    bars = axis.bar(
        [str(label) for label in counts.index],
        counts.to_numpy(),
        width=0.6,
        color=HISTOGRAM_COLOR,
        alpha=BAR_ALPHA,
        edgecolor="black",
    )
    axis.bar_label(bars, fontsize=TEXT_SIZE, padding=4)
    axis.set_ylim(0, float(counts.max()) * 1.15)
    axis.grid(visible=False, axis="x")
    axis.set_xlabel(xlabel)
    axis.set_ylabel(ylabel)
    if title:
        axis.set_title(title)
    figure.tight_layout()
    return figure


def plot_histogram(
    values: pd.Series,
    xlabel: str,
    bins: int = 15,
    xlim: tuple[float, float] | None = None,
    digits: int = 2,
) -> Figure:
    """Histogram with a box plot above the bars and a statistics box.

    The bins span the data's range. Whiskers reach the furthest values within
    1.5 IQR of the box; values beyond them are outliers, marked with black
    crosses. The statistics box (count, mean, median, Q1, Q3, outliers, one
    per line) sits in the upper corner where the y-axis needs the least room
    for it to clear every bar (the side away from the median when both need
    the same): at the top of the axes when the box plot leaves that corner
    free, otherwise below the box plot.
    """
    data = pd.Series(values).dropna().astype(float)
    figure, axis = plt.subplots(figsize=WIDE)
    counts, edges, _ = axis.hist(
        data,
        bins=bins,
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
    if xlim is not None:
        axis.set_xlim(xlim)
    axis.set_ylim(0, top * 1.3)
    axis.set_xlabel(xlabel)
    axis.set_ylabel("Count")
    stats = axis.text(
        0.02,
        _STATS_TOP_FREE,
        f"Count: {len(data)}\n"
        f"Mean: {data.mean():.{digits}f}\n"
        f"Median: {median:.{digits}f}\n"
        f"Q1: {q1:.{digits}f}\n"
        f"Q3: {q3:.{digits}f}\n"
        f"Outliers: {len(outliers)}",
        transform=axis.transAxes,
        horizontalalignment="left",
        verticalalignment="top",
        fontsize=HISTOGRAM_STATS_SIZE,
        bbox=STATS_BOX,
        zorder=6,
    )
    figure.tight_layout()

    # The y-axis top each side needs for the statistics box to clear its bars.
    figure.canvas.draw()
    box = stats.get_bbox_patch().get_window_extent()
    frame = axis.get_window_extent()
    width, height = box.width / frame.width, box.height / frame.height
    x_low, x_high = axis.get_xlim()
    reach = (width + 0.02) * (x_high - x_low)
    plot_low = min(low, float(outliers.min())) if len(outliers) else low
    plot_high = max(high, float(outliers.max())) if len(outliers) else high
    spans = {"left": (x_low, x_low + reach), "right": (x_high - reach, x_high)}

    def stats_top(side: str) -> float:
        start, end = spans[side]
        clear = plot_high < start or plot_low > end
        return _STATS_TOP_FREE if clear else _STATS_TOP

    def needed_top(side: str) -> float:
        start, end = spans[side]
        under = counts[(edges[:-1] < end) & (edges[1:] > start)]
        tallest = float(under.max()) if len(under) else 0.0
        return max(top * 1.3, tallest / (stats_top(side) - height) * 1.03)

    needed = {side: needed_top(side) for side in spans}
    away = "left" if median > (x_low + x_high) / 2 else "right"
    side = min(needed, key=lambda s: (needed[s], s != away))
    y_top = needed[side]
    axis.set_ylim(0, y_top)
    stats.set_x(0.02 if side == "left" else 0.98)
    stats.set_y(stats_top(side))
    stats.set_horizontalalignment(side)

    box_y, box_height = _BOX_Y * y_top, _BOX_HEIGHT * y_top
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
    figure.tight_layout()
    return figure


def plot_plain_histogram(
    values: pd.Series,
    xlabel: str,
    bins: int = 15,
    xlim: tuple[float, float] | None = None,
    digits: int = 2,
) -> Figure:
    """Histogram with a statistics box and no box plot.

    The bins span the data's range; the y axis runs to 1.3 times the tallest
    bar. The statistics box (count, mean, median, Q1, Q3, one per line) sits
    in the upper corner on the side of the x axis away from the median, with
    its text aligned to that side.
    """
    data = pd.Series(values).dropna().astype(float)
    figure, axis = plt.subplots(figsize=WIDE)
    counts, _, _ = axis.hist(
        data, bins=bins, color=HISTOGRAM_COLOR, alpha=BAR_ALPHA, edgecolor="black"
    )
    if xlim is not None:
        axis.set_xlim(xlim)
    axis.set_ylim(0, float(counts.max()) * 1.3)
    axis.set_xlabel(xlabel)
    axis.set_ylabel("Count")
    q1, median, q3 = (float(np.percentile(data, p)) for p in (25, 50, 75))
    x_low, x_high = axis.get_xlim()
    side = "left" if median > (x_low + x_high) / 2 else "right"
    axis.text(
        0.02 if side == "left" else 0.98,
        _STATS_TOP_FREE,
        f"Count: {len(data)}\n"
        f"Mean: {data.mean():.{digits}f}\n"
        f"Median: {median:.{digits}f}\n"
        f"Q1: {q1:.{digits}f}\n"
        f"Q3: {q3:.{digits}f}",
        transform=axis.transAxes,
        horizontalalignment=side,
        verticalalignment="top",
        fontsize=HISTOGRAM_STATS_SIZE,
        bbox=STATS_BOX,
        zorder=6,
    )
    figure.tight_layout()
    return figure


def plot_pie(counts: pd.Series) -> Figure:
    """Pie chart of category counts, with a legend of counts and shares.

    Wedges run clockwise from the top in the order of ``counts``, filled in
    ``SERIES_COLORS`` order at ``BAR_ALPHA`` with black edges, like histogram
    bars. The legend, right of the pie, gives each category's count and
    percentage of the total.
    """
    total = int(counts.sum())
    figure, axis = plt.subplots(figsize=WIDE)
    wedges, _ = axis.pie(
        counts,
        colors=[to_rgba(color, BAR_ALPHA) for color in SERIES_COLORS[: len(counts)]],
        startangle=90,
        counterclock=False,
        wedgeprops={"edgecolor": "black", "linewidth": 1},
    )
    axis.legend(
        wedges,
        [f"{name}: {count} ({count / total:.1%})" for name, count in counts.items()],
        loc="center left",
        bbox_to_anchor=(1.0, 0.5),
        fontsize=TICK_SIZE,
    )
    axis.set_aspect("equal")
    figure.tight_layout()
    return figure
