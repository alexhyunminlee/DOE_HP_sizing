"""Balance-point exploration of monthly utility-bill heat supply.

Split monthly points at the temperature difference that minimizes the overall
RMSE of a piecewise model (constant mean below the threshold, linear
regression above it), then plot average heat supply against average
indoor-outdoor temperature difference.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from utils.style import (
    DATA_COLOR,
    FIT_COLOR,
    MARKER_ALPHA,
    MARKER_SIZE,
    REFERENCE_LINE,
    SQUARE,
)
from utils.utils import (
    BTUH_TO_KW,
    celsius_to_fahrenheit,
    fahrenheit_to_celsius,
    load_bill_weather,
    load_utility_bill,
    thermostat_dir,
)

DEFAULT_INDOOR_TEMP_F = 70.0
# Houses whose source gives average use per day instead of use per period.
DAILY_AVERAGE_HOUSES = (75,)
# Houses whose month labels name the month of use (context/bill_periods.md); in
# the others, the use is before the label's date.
LABELLED_MONTH_HOUSES = (56,)


@dataclass(frozen=True)
class ThresholdFit:
    """Best split of monthly bill points, plus the per-hour series used to plot."""

    threshold_c: float
    total_rmse: float
    delta_temp_c: np.ndarray
    heat_supply_kw: np.ndarray
    lower_mean_kw: float
    intercept_kw: float | None
    slope_kw_per_k: float | None
    indoor_temp_c: float
    indoor_from_thermostat: bool


def mean_indoor_temperature(house_id: int) -> tuple[float, bool]:
    """Mean indoor temperature (°C) from ``data_thermostat_1.csv``, or 70 °F."""
    path = thermostat_dir(house_id) / "data_thermostat_1.csv"
    if not path.is_file():
        return fahrenheit_to_celsius(DEFAULT_INDOOR_TEMP_F), False
    indoor_f = pd.to_numeric(
        pd.read_csv(path, usecols=["indoor_temp_f"])["indoor_temp_f"],
        errors="coerce",
    ).dropna()
    if indoor_f.empty:
        return fahrenheit_to_celsius(DEFAULT_INDOOR_TEMP_F), False
    return float(fahrenheit_to_celsius(float(indoor_f.mean()))), True


def indoor_temperature_note(fit: ThresholdFit) -> str:
    """Markdown stating how indoor and outdoor temperatures were obtained."""
    indoor_f = celsius_to_fahrenheit(fit.indoor_temp_c)
    if fit.indoor_from_thermostat:
        indoor_source = (
            "Indoor temperature is the mean of `indoor_temp_f` in the house "
            f"thermostat `data_thermostat_1.csv` ({indoor_f:.1f} °F / "
            f"{fit.indoor_temp_c:.1f} °C)."
        )
    else:
        indoor_source = (
            "No thermostat `data_thermostat_1.csv` was found, so indoor "
            f"temperature is assumed to be {DEFAULT_INDOOR_TEMP_F:.0f} °F "
            f"({fit.indoor_temp_c:.1f} °C)."
        )
    return (
        f"{indoor_source} Outdoor temperature is `outdoor_temp_c` in the "
        "house's file in `data/weather/utility_bill/`.\n"
    )


def raw_date_periods(bill: pd.DataFrame, house_id: int) -> pd.DataFrame:
    """``bill`` with its periods taken from ``date_raw``.

    Each period runs from the previous source date to the day before its own:
    for a month (``YYYY-MM``, the 1st of that month in the source), the calendar
    month before it, or in ``LABELLED_MONTH_HOUSES`` that month itself. The oldest bill date (``YYYY-MM-DD``) has no previous one,
    so that period keeps its length in days from ``start_date`` to
    ``end_date``. In ``DAILY_AVERAGE_HOUSES``, ``consumption_btu`` is scaled to
    the period's number of days. A bill without ``date_raw`` is returned as is.
    """
    if "date_raw" not in bill.columns:
        return bill
    bill = bill.copy()
    days = (bill["end_date"] - bill["start_date"]).dt.days + 1
    is_month = bill["date_raw"].str.fullmatch(r"\d{4}-\d{2}")
    source_date = pd.to_datetime(
        bill["date_raw"].where(~is_month, bill["date_raw"] + "-01")
    )
    previous = source_date.shift().fillna(source_date - pd.to_timedelta(days, unit="D"))
    bill["start_date"] = previous.where(
        ~is_month, source_date - pd.DateOffset(months=1)
    )
    bill["end_date"] = source_date - pd.Timedelta(days=1)
    if house_id in LABELLED_MONTH_HOUSES:
        bill["start_date"] = source_date
        bill["end_date"] = source_date + pd.offsets.MonthEnd(0)
    if house_id in DAILY_AVERAGE_HOUSES:
        raw_days = (bill["end_date"] - bill["start_date"]).dt.days + 1
        bill["consumption_btu"] *= raw_days / days
    return bill


def bill_period_features(
    bill: pd.DataFrame, indoor_c: float, outdoor: pd.Series
) -> pd.DataFrame:
    """Degree-hours and billed hours for each period with outdoor weather.

    Indoor temperature is a single value: the mean of thermostat
    ``data_thermostat_1.csv``, or 70 °F if that file is missing. Outdoor temperature is
    ``outdoor_temp_c`` from ``data/weather/utility_bill/``. ``HeatSupply`` is billed
    energy in BTU. ``deltaTemp`` is the indoor-outdoor temperature difference
    times billed hours, so dividing both by ``TotalHours`` recovers average kW
    and average ΔT, as in ``dev/BillPreprocess.py``. ``flooredDeltaTemp`` is the
    same with each hour's temperature difference floored at zero before
    averaging.
    """
    rows: list[dict[str, object]] = []
    for row in bill.itertuples(index=False):
        start = pd.Timestamp(row.start_date)
        end = pd.Timestamp(row.end_date)
        hours = (end + pd.Timedelta(days=1) - start) / pd.Timedelta(hours=1)
        if hours <= 0:
            continue
        outdoor_period = outdoor.loc[
            (outdoor.index >= start) & (outdoor.index < end + pd.Timedelta(days=1))
        ]
        if outdoor_period.empty:
            continue
        delta_c = indoor_c - float(outdoor_period.mean())
        floored_delta_c = float((indoor_c - outdoor_period).clip(lower=0).mean())
        rows.append(
            {
                "start_date": start,
                "end_date": end,
                "HeatSupply": float(row.consumption_btu),
                "TotalHours": float(hours),
                "deltaTemp": delta_c * hours,
                "flooredDeltaTemp": floored_delta_c * hours,
            }
        )
    if not rows:
        message = "No billing periods overlap the house's bill weather file."
        raise ValueError(message)
    return pd.DataFrame(rows)


def _rmse(observed: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((observed - predicted) ** 2)))


def _linear_coefficients(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    design = np.column_stack([np.ones(len(x)), x])
    return np.linalg.lstsq(design, y, rcond=None)[0]


def find_optimal_threshold(
    periods: pd.DataFrame, indoor_temp_c: float, indoor_from_thermostat: bool
) -> ThresholdFit:
    """Threshold that minimizes overall RMSE of the piecewise model.

    For each candidate split, months at or below the threshold are predicted
    by their mean and months above it by a linear fit. The score is RMSE over
    every month, not the sum of the two group RMSEs.
    """
    frame = periods.sort_values("deltaTemp").reset_index(drop=True)
    delta_temp = frame["deltaTemp"].to_numpy()
    heat_supply = frame["HeatSupply"].to_numpy()
    best_threshold = None
    best_rmse = float("inf")

    for index, threshold in enumerate(delta_temp):
        predicted = np.empty(len(heat_supply))
        predicted[: index + 1] = heat_supply[: index + 1].mean()
        upper_x = delta_temp[index + 1 :]
        upper_y = heat_supply[index + 1 :]
        if len(upper_x) > 1:
            intercept, slope = _linear_coefficients(upper_x, upper_y)
            predicted[index + 1 :] = intercept + slope * upper_x
        else:
            predicted[index + 1 :] = upper_y
        rmse = _rmse(heat_supply, predicted)
        if rmse < best_rmse:
            best_rmse = rmse
            best_threshold = float(threshold)

    if best_threshold is None:
        message = "Could not find a temperature-difference threshold."
        raise ValueError(message)

    mean_hours = float(frame["TotalHours"].mean())
    threshold_c = best_threshold / mean_hours
    delta_temp_c = (frame["deltaTemp"] / frame["TotalHours"]).to_numpy()
    heat_supply_kw = (frame["HeatSupply"] / frame["TotalHours"] * BTUH_TO_KW).to_numpy()
    lower = heat_supply_kw[delta_temp_c <= threshold_c]
    upper_x = delta_temp_c[delta_temp_c > threshold_c]
    upper_y = heat_supply_kw[delta_temp_c > threshold_c]
    intercept_kw = slope_kw_per_k = None
    if len(upper_x) > 1:
        intercept_kw, slope_kw_per_k = (
            float(value) for value in _linear_coefficients(upper_x, upper_y)
        )
    return ThresholdFit(
        threshold_c=threshold_c,
        total_rmse=best_rmse,
        delta_temp_c=delta_temp_c,
        heat_supply_kw=heat_supply_kw,
        lower_mean_kw=float(lower.mean()) if len(lower) else float("nan"),
        intercept_kw=intercept_kw,
        slope_kw_per_k=slope_kw_per_k,
        indoor_temp_c=indoor_temp_c,
        indoor_from_thermostat=indoor_from_thermostat,
    )


def plot_threshold_fit(fit: ThresholdFit) -> Figure:
    """Scatter of monthly averages with the constant-mean / linear split."""
    x, y = fit.delta_temp_c, fit.heat_supply_kw
    figure, axis = plt.subplots(figsize=SQUARE)
    axis.scatter(
        x,
        y,
        s=MARKER_SIZE,
        color=DATA_COLOR,
        alpha=MARKER_ALPHA,
        zorder=3,
        label="Monthly average",
    )
    axis.axvline(
        fit.threshold_c,
        **REFERENCE_LINE,
        zorder=2,
        label=f"Balance point, τ* = {fit.threshold_c:.1f} °C",
    )
    if np.isfinite(fit.lower_mean_kw) and (x <= fit.threshold_c).any():
        x_lower = np.linspace(float(x.min()), fit.threshold_c, 100)
        axis.plot(
            x_lower,
            np.full_like(x_lower, fit.lower_mean_kw),
            color=FIT_COLOR,
            linestyle="dotted",
            label="Mean below τ*",
        )
    if (
        fit.intercept_kw is not None
        and fit.slope_kw_per_k is not None
        and (x > fit.threshold_c).any()
    ):
        x_upper = np.linspace(fit.threshold_c, float(x.max()), 100)
        axis.plot(
            x_upper,
            fit.intercept_kw + fit.slope_kw_per_k * x_upper,
            color=FIT_COLOR,
            label="Linear fit above τ*",
        )
    axis.set_xlabel("Monthly mean indoor-outdoor ΔT (°C)")
    axis.set_ylabel("Monthly mean heat supply (kW)")
    axis.set_ylim(bottom=0)
    axis.legend(loc="upper left")
    figure.tight_layout()
    return figure


def load_bill_threshold_fit(bill_path: Path, house_id: int) -> ThresholdFit:
    """Read one bill CSV, join indoor and weather temperatures, and fit the split."""
    bill = load_utility_bill(bill_path)
    indoor_c, from_thermostat = mean_indoor_temperature(house_id)
    outdoor = load_bill_weather(house_id)
    periods = bill_period_features(bill, indoor_c, outdoor)
    return find_optimal_threshold(periods, indoor_c, from_thermostat)
