"""Two days of heating setpoint and indoor temperature, with fitted nights shaded.

``just thermostat-data-selection`` saves one page per house to
``output/figures/thermostat_data_selection_all_houses.pdf``, each titled with
the house number and the dates shown.
``just thermostat-data-selection <house_id>`` saves that house's figure,
without a title, to ``output/figures/thermostat_data_selection.png``;
add ``--start YYYY-MM-DD`` to start at noon on that day. Text is in Times New
Roman.

Each figure covers ``PERIOD`` from noon, with the series averaged over
``RESAMPLE``. By default the period starts at the noon before the first night
that is kept by the runtime filter (low-fire series where the two heat series
differ) and followed by another kept night. The segments of the kept nights in
the period are shaded. Temperatures are labelled to one decimal.
"""

from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.ticker import FormatStrFormatter, MaxNLocator

from utils.design_load import (
    HouseAnalysis,
    analyze_house,
    design_load_house_ids,
    design_settings,
)
from utils.style import (
    DATA_SELECTION,
    DATA_SELECTION_INDOOR_COLOR,
    DATA_SELECTION_LABEL_SIZE,
    DATA_SELECTION_LEGEND_SIZE,
    DATA_SELECTION_LINE_WIDTH,
    DATA_SELECTION_SETPOINT_COLOR,
    DATA_SELECTION_SPAN_ALPHA,
    DATA_SELECTION_SPAN_COLOR,
    PAPER_FONT,
    apply_style,
)
from utils.thermostat import HEAT_SERIES, load_house
from utils.utils import project_root

OUTPUT_DIR = project_root() / "output" / "figures"
ALL_HOUSES = OUTPUT_DIR / "thermostat_data_selection_all_houses.pdf"
PERIOD = pd.Timedelta(hours=51)
RESAMPLE = "15min"
TIMESTEP = pd.Timedelta(minutes=5)  # of the thermostat series
Y_TICKS = 8  # intervals at most, in steps of 0.5, 1, 2, or 5 °C
NOON = pd.Timedelta(hours=12)


def kept_segments(analysis: HouseAnalysis) -> pd.DataFrame:
    """``start`` and ``end`` of each night kept by the runtime filter."""
    series = analysis.series.get("low fire", analysis.series.get("both"))
    if series is None:
        return pd.DataFrame(columns=["start", "end"])
    kept = series.selection.kept
    return analysis.complete_nights.loc[kept[kept].index, ["start", "end"]]


def default_start(segments: pd.DataFrame) -> pd.Timestamp | None:
    """Noon before the first kept night followed by another, else the first."""
    if segments.empty:
        return None
    nights = segments.index
    followed = nights[nights.isin(nights - pd.Timedelta(days=1))]
    first = segments.loc[followed[0] if len(followed) else nights[0], "start"]
    noon = first.normalize() + NOON
    return noon if noon <= first else noon - pd.Timedelta(days=1)


def plot_data_selection(
    data: pd.DataFrame,
    segments: pd.DataFrame,
    start: pd.Timestamp,
    title: str | None = None,
) -> Figure:
    """Setpoint and indoor temperature over ``PERIOD``, kept nights shaded."""
    end = start + PERIOD
    window = (
        data.loc[start:end, ["heat_setpoint_c", "indoor_temp_c"]]
        .resample(RESAMPLE)
        .mean()
    )
    font = {"fontfamily": PAPER_FONT}

    figure, axis = plt.subplots(figsize=DATA_SELECTION)
    axis.plot(
        window.index,
        window["heat_setpoint_c"],
        label="Heating setpoint",
        color=DATA_SELECTION_SETPOINT_COLOR,
        linewidth=DATA_SELECTION_LINE_WIDTH,
    )
    axis.plot(
        window.index,
        window["indoor_temp_c"],
        label="Indoor temperature",
        color=DATA_SELECTION_INDOOR_COLOR,
        linewidth=DATA_SELECTION_LINE_WIDTH,
    )
    shown = segments.loc[segments["end"].gt(start) & segments["start"].lt(end)]
    for segment_start, segment_end in shown.itertuples(index=False):
        axis.axvspan(
            segment_start,
            segment_end + TIMESTEP,
            color=DATA_SELECTION_SPAN_COLOR,
            alpha=DATA_SELECTION_SPAN_ALPHA,
        )

    axis.set_xlim(window.index[0], window.index[-1])
    axis.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axis.yaxis.set_major_locator(MaxNLocator(nbins=Y_TICKS, steps=[1, 2, 5, 10]))
    axis.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
    axis.tick_params(axis="both", labelsize=DATA_SELECTION_LABEL_SIZE)
    axis.tick_params(axis="x", labelrotation=30)
    for tick_label in axis.get_xticklabels() + axis.get_yticklabels():
        tick_label.set_fontfamily(PAPER_FONT)
    axis.set_ylabel("Temperature (°C)", fontsize=DATA_SELECTION_LABEL_SIZE, **font)
    axis.grid(visible=False)
    axis.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.2),
        ncol=2,
        framealpha=1.0,
        prop={"family": PAPER_FONT, "size": DATA_SELECTION_LEGEND_SIZE},
    )
    if title:
        axis.set_title(title, fontsize=DATA_SELECTION_LABEL_SIZE, **font)
    figure.tight_layout()
    return figure


def house_inputs(house_id: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The house's 5-minute series and its kept night segments."""
    house = load_house(house_id)
    series = (
        dict(HEAT_SERIES) if house.stage_unlogged else {"both": HEAT_SERIES["low fire"]}
    )
    analysis = analyze_house(house.data, design_settings(house_id), series)
    return house.data, kept_segments(analysis)


def main(arguments: list[str]) -> None:
    start_text = None
    if "--start" in arguments:
        position = arguments.index("--start")
        start_text = arguments[position + 1 : position + 2]
        arguments = arguments[:position] + arguments[position + 2 :]
    if (
        len(arguments) > 1
        or not all(a.isdigit() for a in arguments)
        or start_text == []
        or (start_text and not arguments)
    ):
        sys.exit("Usage: thermostat_data_selection [house_id [--start YYYY-MM-DD]]")
    apply_style()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if arguments:
        house_id = int(arguments[0])
        data, segments = house_inputs(house_id)
        start = (
            pd.Timestamp(start_text[0]) + NOON
            if start_text
            else default_start(segments)
        )
        if start is None:
            sys.exit(f"House {house_id} has no night kept for the fit.")
        output = OUTPUT_DIR / "thermostat_data_selection.png"
        figure = plot_data_selection(data, segments, start)
        figure.savefig(output)
        plt.close(figure)
        print(f"House {house_id}: from {start:%Y-%m-%d %H:%M}.")
        print(f"Saved {output.relative_to(project_root())}")
        return

    skipped = []
    with PdfPages(ALL_HOUSES) as pdf:
        for house_id in design_load_house_ids():
            data, segments = house_inputs(house_id)
            start = default_start(segments)
            if start is None:
                skipped.append(str(house_id))
                continue
            title = f"House {house_id}: {start:%Y-%m-%d} to {start + PERIOD:%Y-%m-%d}"
            figure = plot_data_selection(data, segments, start, title)
            pdf.savefig(figure)
            plt.close(figure)
    if skipped:
        print(f"Left out (no night kept for the fit): {', '.join(skipped)}.")
    print(f"Saved {ALL_HOUSES.relative_to(project_root())}")


if __name__ == "__main__":
    main(sys.argv[1:])
