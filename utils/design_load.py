"""Heating design load estimated from nightly averages.

The pipeline has five steps:

1. ``utils.thermostat.load_house``: combine a house's thermostats and heating
   units into one 5-minute heat-supply series.
2. ``nightly_averages``: cut one segment per night out of the series, inside
   the house's night window, and average each segment into one point. With
   ``exclude_anomalies``, the exclusion windows are left out first.
3. ``runtime_filter``: keep the nights whose average heating runtime fraction
   is above ``MIN_RUNTIME_FRAC`` (5%). Only those nights are fitted.
4. ``fit_1r1c``: fit heat supply = UA x ΔT - internal gains, where ΔT is the
   indoor-outdoor temperature difference, by least squares with both
   coefficients non-negative. No outliers are removed.
5. ``predict_design_load``: extrapolate the fit to the design ΔT with a 95%
   prediction interval.

``analyze_house`` runs steps 2-5 for each heat series, ``analyze_house_id``
runs every step for one house, and
``design_load_results`` runs every step for a list of houses and gives one row
per house, or per period for a house whose record is split into periods
(``utils.periods``). ``RunOptions`` holds
the options of ``just thermostat-design-load``; with ``--exclude-small-samples``,
houses with fewer than ``MIN_FITTED_NIGHTS`` nights fitted get no design load.

Each house's method, night window, and design temperatures are in
``data/metadata/design_load_settings.csv``:

- **Setback**: a night starts at the first
  interval at or after the window start in which the heater is off, and runs
  to the first interval after the window end.
- **Constant setpoint**: within the window, a
  night runs from the interval before the first heating cycle starts to the
  interval in which the last one starts, so it covers whole cycles.

A night is dropped if it is shorter than its method's ``MIN_INTERVALS`` (5 h for
setback, 3 h for constant setpoint), or if a thermostat is set to ``off`` or ``cool`` (``system_setting``) for
``HEATING_OFF_INTERVALS`` (1 h) or more of it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.text import Text
from scipy import stats
from scipy.optimize import lsq_linear

from utils.equipment import load_equipment
from utils.periods import house_period, house_periods
from utils.style import (
    BAND_ALPHA,
    BAR_ALPHA,
    BAR_HEIGHT,
    DATA_COLOR,
    DESIGN_COLOR,
    EXCLUDED_COLOR,
    FIT_COLOR,
    HIGHLIGHT_SIZE,
    INTERVAL_WIDTH,
    LABEL_BACKING,
    MARKER_ALPHA,
    MARKER_SIZE,
    SQUARE,
    TEXT_SIZE,
    WIDTH,
    plot_histogram,
    stats_box,
)
from utils.thermostat import HEAT_SERIES, load_house
from utils.utils import (
    KW_TO_BTUH,
    fahrenheit_to_celsius,
    project_root,
    r_squared,
    thermostat_dir,
)

TIMESTEP = pd.Timedelta(minutes=5)
Method = Literal["setback", "constant_setpoint"]

# Minimum night length, in 5-minute intervals (5 h and 3 h).
MIN_INTERVALS = {"setback": 60, "constant_setpoint": 36}
# A night with the heating switched off for this many intervals (1 h) is dropped.
HEATING_OFF_INTERVALS = 12
# Nights with an average heating runtime fraction at or below this aren't fitted.
MIN_RUNTIME_FRAC = 0.05
# With --exclude-small-samples, houses with fewer nights fitted are excluded.
MIN_FITTED_NIGHTS = 30
# House 00023's metered heater counts as on above 1 kW.
METERED_ON_KW = 1.0
# Columns a 5-minute interval needs to be used.
REQUIRED = [
    "heat_supplied_low_fire_kw",
    "heat_supplied_high_fire_kw",
    "indoor_temp_c",
    "outdoor_temp_c",
]


@dataclass(frozen=True)
class RunOptions:
    """Options of the design-load recipes in the ``Justfile``.

    A recipe passes them to the notebooks as environment variables set to
    ``1``: ``--exclude-anomalies`` as ``EXCLUDE_ANOMALIES`` (thermostat only),
    ``--exclude-small-samples`` as ``EXCLUDE_SMALL_SAMPLES``, and
    ``--shifted-dates`` as ``SHIFTED_DATES`` (utility bills only).
    """

    exclude_anomalies: bool = False
    exclude_small_samples: bool = False
    shifted_dates: bool = False

    @classmethod
    def from_env(cls) -> RunOptions:
        return cls(
            exclude_anomalies=os.environ.get("EXCLUDE_ANOMALIES") == "1",
            exclude_small_samples=os.environ.get("EXCLUDE_SMALL_SAMPLES") == "1",
            shifted_dates=os.environ.get("SHIFTED_DATES") == "1",
        )

    def describe(self) -> str:
        """One sentence per thermostat option, for the reports."""
        anomalies = (
            "Exclusion windows are left out of the nightly averages "
            "(`--exclude-anomalies`)."
            if self.exclude_anomalies
            else "Exclusion windows are kept (run without `--exclude-anomalies`)."
        )
        samples = (
            f"Houses with fewer than {MIN_FITTED_NIGHTS} nights fitted are excluded "
            "(`--exclude-small-samples`)."
            if self.exclude_small_samples
            else "Houses are fitted however few nights they have (run without "
            "`--exclude-small-samples`)."
        )
        return f"{anomalies} {samples}"


@dataclass(frozen=True)
class DesignSettings:
    """One row of ``data/metadata/design_load_settings.csv``.

    ``method`` and the window are NaN for house 00074, which has no thermostat.
    """

    house_id: int
    method: Method
    window_start: str
    window_end: str
    design_indoor_temp_f: float
    design_outdoor_temp_f: float

    @property
    def design_delta_temp_c(self) -> float:
        return fahrenheit_to_celsius(self.design_indoor_temp_f) - fahrenheit_to_celsius(
            self.design_outdoor_temp_f
        )

    @property
    def min_intervals(self) -> int:
        return MIN_INTERVALS[self.method]


def load_design_load_settings() -> pd.DataFrame:
    """``data/metadata/design_load_settings.csv``, indexed by integer house_id."""
    path = project_root() / "data" / "metadata" / "design_load_settings.csv"
    return pd.read_csv(path).set_index("house_id")


def design_settings(house_id: int) -> DesignSettings:
    """The house's row of ``design_load_settings.csv``.

    Raises ValueError if the house has none.
    """
    table = load_design_load_settings()
    if house_id not in table.index:
        message = f"House {house_id:05d} has no row in design_load_settings.csv."
        raise ValueError(message)
    row = table.loc[house_id]
    return DesignSettings(
        house_id=house_id,
        method=row.method,
        window_start=row.window_start,
        window_end=row.window_end,
        design_indoor_temp_f=float(row.design_indoor_temp_f),
        design_outdoor_temp_f=float(row.design_outdoor_temp_f),
    )


def _clock(value: str) -> pd.Timedelta:
    hours, minutes = value.split(":")
    return pd.Timedelta(hours=int(hours), minutes=int(minutes))


def night_windows(
    first: pd.Timestamp, last: pd.Timestamp, window_start: str, window_end: str
) -> pd.DataFrame:
    """``start`` and ``end`` of every night window that overlaps ``first``-``last``.

    ``window_start`` and ``window_end`` are local times (``HH:MM``). A window
    that ends earlier in the day than it starts runs past midnight.
    """
    start_offset, end_offset = _clock(window_start), _clock(window_end)
    if end_offset <= start_offset:
        end_offset += pd.Timedelta(days=1)
    days = pd.date_range(
        first.normalize() - pd.Timedelta(days=1), last.normalize(), freq="D"
    )
    windows = pd.DataFrame({"start": days + start_offset, "end": days + end_offset})
    overlaps = windows["end"].gt(first) & windows["start"].lt(last)
    return windows.loc[overlaps].reset_index(drop=True)


def runtime_share(data: pd.DataFrame) -> pd.Series:
    """Runtime fraction, or for metered heat, 1 where it exceeds 1 kW."""
    if data["runtime_frac"].notna().any():
        return data["runtime_frac"]
    on = data["heat_supplied_low_fire_kw"].gt(METERED_ON_KW)
    return on.astype(float).where(data["heat_supplied_low_fire_kw"].notna())


def _night_segment(
    times: np.ndarray,
    share: np.ndarray,
    start: pd.Timestamp,
    end: pd.Timestamp,
    method: Method,
) -> tuple[int, int] | None:
    """First and last row (inclusive) of one night's segment, or None."""
    first = int(np.searchsorted(times, np.datetime64(start)))
    if method == "setback":
        position = first
        while position < len(times) and times[position] < end and share[position] > 0:
            position += 1
        if position >= len(times) or times[position] >= end:
            return None
        # The segment includes the first interval after the window end.
        last = int(np.searchsorted(times, np.datetime64(end + TIMESTEP), "right")) - 1
        return (position, last) if last > position else None
    stop = int(np.searchsorted(times, np.datetime64(end), "right"))
    on = share[first:stop] > 0
    turn_on = np.flatnonzero(~on[:-1] & on[1:])
    if len(turn_on) < 2:
        return None
    # From the interval before the first cycle starts to the one in which the
    # last cycle starts.
    return first + int(turn_on[0]), first + int(turn_on[-1]) + 1


def nightly_averages(
    data: pd.DataFrame, settings: DesignSettings, exclude_anomalies: bool = False
) -> pd.DataFrame:
    """One row per night in the record: its segment, averages, and checks.

    Intervals without heat supplied, indoor, or outdoor temperature, and with
    ``exclude_anomalies`` those inside an exclusion window, are left out first.
    ``heating_off_intervals`` counts those with a thermostat set to ``off`` or
    ``cool``. ``dropped`` is "too short" for nights under the method's minimum length,
    "heating off" for those with ``HEATING_OFF_INTERVALS`` or more switched
    off, and "" for complete nights, which go on to ``runtime_filter``.
    """
    keep = data[REQUIRED].notna().all(axis=1)
    if exclude_anomalies:
        keep &= ~data["exclude_heat"].astype(bool) & ~data["exclude_indoor"].astype(
            bool
        )
    usable = data.loc[keep]
    share = runtime_share(usable).to_numpy()
    times = usable.index.to_numpy()

    rows = []
    for start, end in night_windows(
        data.index[0], data.index[-1], settings.window_start, settings.window_end
    ).itertuples(index=False):
        if start < data.index[0] or end > data.index[-1]:
            continue
        segment = _night_segment(times, share, start, end, settings.method)
        if segment is None:
            continue
        first, last = segment
        rows_in = usable.iloc[first : last + 1]
        runtime = float(np.nanmean(share[first : last + 1]))
        rows.append(
            {
                "night": start.normalize(),
                "start": rows_in.index[0],
                "end": rows_in.index[-1],
                "intervals": len(rows_in),
                # Blank where system_setting is blank; those aren't counted.
                "heating_off_intervals": int(
                    (~rows_in["heating_enabled"]).fillna(False).sum()
                ),
                "runtime_frac": runtime,
                "indoor_temp_c": rows_in["indoor_temp_c"].mean(),
                "outdoor_temp_c": rows_in["outdoor_temp_c"].mean(),
                "heat_setpoint_c": rows_in["heat_setpoint_c"].mean(),
                "heat_supplied_low_fire_kw": rows_in[
                    "heat_supplied_low_fire_kw"
                ].mean(),
                "heat_supplied_high_fire_kw": rows_in[
                    "heat_supplied_high_fire_kw"
                ].mean(),
            }
        )
    nightly = pd.DataFrame(rows)
    if nightly.empty:
        return nightly
    nightly = nightly.set_index("night")
    nightly["dropped"] = np.select(
        [
            nightly["intervals"] < settings.min_intervals,
            nightly["heating_off_intervals"] >= HEATING_OFF_INTERVALS,
        ],
        ["too short", "heating off"],
        default="",
    )
    return nightly


@dataclass(frozen=True)
class RuntimeFilter:
    """Complete nights kept for the 1R1C fit, by average heating runtime fraction.

    ``kept`` marks the nights whose ``runtime_frac`` is above
    ``min_runtime_frac``; the others are not fitted. ``delta_temp_c`` and
    ``heat_kw`` (from ``heat_column``) cover every complete night.
    """

    heat_column: str
    min_runtime_frac: float
    kept: pd.Series
    delta_temp_c: pd.Series
    heat_kw: pd.Series

    @property
    def n_kept(self) -> int:
        return int(self.kept.sum())

    @property
    def n_dropped(self) -> int:
        return int((~self.kept).sum())


def runtime_filter(
    nightly: pd.DataFrame, heat_column: str, min_runtime_frac: float = MIN_RUNTIME_FRAC
) -> RuntimeFilter:
    """Keep the nights whose average runtime fraction is above ``min_runtime_frac``."""
    return RuntimeFilter(
        heat_column=heat_column,
        min_runtime_frac=min_runtime_frac,
        kept=nightly["runtime_frac"].gt(min_runtime_frac),
        delta_temp_c=nightly["indoor_temp_c"] - nightly["outdoor_temp_c"],
        heat_kw=nightly[heat_column],
    )


@dataclass(frozen=True)
class Fit1R1C:
    """Heat supply (kW) = ua_kw_per_k x temperature difference - internal_gain_kw."""

    ua_kw_per_k: float
    internal_gain_kw: float
    delta_temp_c: np.ndarray
    heat_supply_kw: np.ndarray
    r_squared: float
    f_value: float
    f_critical: float

    @property
    def n_days(self) -> int:
        return len(self.delta_temp_c)

    @property
    def degrees_of_freedom(self) -> int:
        return self.n_days - 2

    @property
    def r_value_k_per_kw(self) -> float:
        return 1 / self.ua_kw_per_k

    @property
    def ua_btuh_per_f(self) -> float:
        return self.ua_kw_per_k * KW_TO_BTUH * 5 / 9

    @property
    def internal_gain_btuh(self) -> float:
        return self.internal_gain_kw * KW_TO_BTUH

    @property
    def is_significant(self) -> bool:
        return self.f_value > self.f_critical

    @property
    def coefficients(self) -> np.ndarray:
        return np.array([self.ua_kw_per_k, self.internal_gain_kw])

    def design_matrix(self, delta_temp_c: np.ndarray) -> np.ndarray:
        return np.column_stack([delta_temp_c, -np.ones(len(delta_temp_c))])

    def predict_kw(self, delta_temp_c: np.ndarray) -> np.ndarray:
        return self.design_matrix(delta_temp_c) @ self.coefficients

    def prediction_std_kw(self, delta_temp_c: np.ndarray) -> np.ndarray:
        """Standard error of a new night's heat supply at each temperature difference.

        ``sqrt(MSE * (1 + 1/n + (x - mean)^2 / Sxx))``.
        """
        fitted = self.design_matrix(self.delta_temp_c)
        residuals = self.heat_supply_kw - fitted @ self.coefficients
        mse = float(np.sum(residuals**2)) / self.degrees_of_freedom
        points = self.design_matrix(np.atleast_1d(delta_temp_c))
        inverse_gram = np.linalg.inv(fitted.T @ fitted)
        leverage = np.einsum("ij,jk,ik->i", points, inverse_gram, points)
        return np.sqrt(mse * (1 + leverage))

    def prediction_interval_kw(
        self, delta_temp_c: np.ndarray, confidence: float
    ) -> tuple[np.ndarray, np.ndarray]:
        """Lower and upper prediction bounds for a new night's heat supply."""
        t_value = float(stats.t.ppf(1 - (1 - confidence) / 2, self.degrees_of_freedom))
        center = self.predict_kw(np.atleast_1d(delta_temp_c))
        half_width = t_value * self.prediction_std_kw(delta_temp_c)
        return center - half_width, center + half_width


def fit_1r1c_points(
    delta_temp_c: np.ndarray,
    heat_supply_kw: np.ndarray,
    alpha: float = 0.05,
    point_name: str = "nights",
) -> Fit1R1C:
    """Fit the 1R1C model once to every point given.

    Both coefficients are bounded at zero. The F-test compares the fit against
    predicting the mean heat supply at significance ``alpha``. ``point_name`` is
    what the error message calls the points.

    Raises ValueError if fewer than three points, or no spread in temperature
    difference, are given.
    """
    n = len(delta_temp_c)
    if n <= 2 or np.ptp(delta_temp_c) == 0:
        message = (
            f"Not enough {point_name} to fit the model ({n} usable; at least "
            "3 with different temperature differences are needed)."
        )
        raise ValueError(message)
    design = np.column_stack([delta_temp_c, -np.ones(n)])
    coefficients = lsq_linear(design, heat_supply_kw, bounds=(0, np.inf)).x
    predicted = design @ coefficients
    dof = n - 2
    sse_mean_only = float(np.sum((heat_supply_kw - heat_supply_kw.mean()) ** 2))
    sse_model = float(np.sum((heat_supply_kw - predicted) ** 2))
    return Fit1R1C(
        ua_kw_per_k=float(coefficients[0]),
        internal_gain_kw=float(coefficients[1]),
        delta_temp_c=delta_temp_c,
        heat_supply_kw=heat_supply_kw,
        r_squared=r_squared(predicted, heat_supply_kw),
        f_value=(sse_mean_only - sse_model) / (sse_model / dof),
        f_critical=float(stats.f.ppf(1 - alpha, 1, dof)),
    )


def fit_1r1c(nightly: pd.DataFrame, heat_column: str, alpha: float = 0.05) -> Fit1R1C:
    """``fit_1r1c_points`` for every night given.

    ``heat_column`` is the heat-supply series to fit, e.g.
    ``heat_supplied_low_fire_kw``.
    """
    return fit_1r1c_points(
        (nightly["indoor_temp_c"] - nightly["outdoor_temp_c"]).to_numpy(),
        nightly[heat_column].to_numpy(),
        alpha,
    )


@dataclass(frozen=True)
class DesignLoad:
    """Predicted heat supply at the design temperature difference, in kW."""

    delta_temp_c: float
    kw: float
    lower_kw: float
    upper_kw: float
    confidence: float

    @property
    def btuh(self) -> float:
        return self.kw * KW_TO_BTUH

    @property
    def lower_btuh(self) -> float:
        return self.lower_kw * KW_TO_BTUH

    @property
    def upper_btuh(self) -> float:
        return self.upper_kw * KW_TO_BTUH


def predict_design_load(
    fit: Fit1R1C, design_delta_temp_c: float, confidence: float = 0.95
) -> DesignLoad:
    """Extrapolate the fit to the design conditions with a prediction interval."""
    lower, upper = fit.prediction_interval_kw(design_delta_temp_c, confidence)
    return DesignLoad(
        delta_temp_c=design_delta_temp_c,
        kw=float(fit.predict_kw(np.array([design_delta_temp_c]))[0]),
        lower_kw=float(lower[0]),
        upper_kw=float(upper[0]),
        confidence=confidence,
    )


@dataclass(frozen=True)
class SeriesResult:
    """The nights kept, 1R1C fit, and design load for one heat series.

    ``fit`` and ``design`` are None when the series can't be fitted; ``error``
    then says why.
    """

    name: str
    heat_column: str
    selection: RuntimeFilter
    fit: Fit1R1C | None
    design: DesignLoad | None
    error: str | None = None

    @property
    def fitted_delta_range_c(self) -> tuple[float, float]:
        """Lowest and highest nightly ΔT among the fitted nights."""
        return float(self.fit.delta_temp_c.min()), float(self.fit.delta_temp_c.max())

    @property
    def interpolated(self) -> bool:
        """Whether the design ΔT lies within the fitted nights' ΔT range."""
        low, high = self.fitted_delta_range_c
        return low <= self.design.delta_temp_c <= high


@dataclass(frozen=True)
class HouseAnalysis:
    """Nights, runtime filters, fits, and design loads for one house.

    ``series`` is keyed "low fire" and "high fire", or "both" when the two
    heat series are identical.
    """

    house_id: int
    settings: DesignSettings
    nightly: pd.DataFrame
    series: dict[str, SeriesResult]

    @property
    def complete_nights(self) -> pd.DataFrame:
        if self.nightly.empty:
            return self.nightly
        return self.nightly.loc[self.nightly["dropped"].eq("")]

    @property
    def nights_fitted(self) -> int:
        """Nights kept by the runtime filter; the fewest if the series differ."""
        return min((r.selection.n_kept for r in self.series.values()), default=0)


def analyze_house(
    data: pd.DataFrame,
    settings: DesignSettings,
    heat_series: dict[str, str],
    exclude_anomalies: bool = False,
) -> HouseAnalysis:
    """Run steps 2-5 of the pipeline for each heat series.

    ``data`` is ``load_house(house_id).data``; ``heat_series`` maps a series
    name to its column, e.g. ``{"low fire": "heat_supplied_low_fire_kw", ...}``.
    ``exclude_anomalies`` leaves the exclusion windows out of the nights.
    """
    nightly = nightly_averages(data, settings, exclude_anomalies)
    complete = nightly.loc[nightly["dropped"].eq("")] if not nightly.empty else nightly
    series = {}
    if len(complete):
        for name, column in heat_series.items():
            selection = runtime_filter(complete, column)
            try:
                fit = fit_1r1c(complete.loc[selection.kept], column)
            except ValueError as error:
                series[name] = SeriesResult(
                    name, column, selection, None, None, str(error)
                )
                continue
            design = predict_design_load(fit, settings.design_delta_temp_c)
            series[name] = SeriesResult(name, column, selection, fit, design)
    return HouseAnalysis(settings.house_id, settings, nightly, series)


def analyze_house_id(
    house_id: int, exclude_anomalies: bool = False, period: str = ""
) -> HouseAnalysis:
    """``analyze_house`` for one house, from its data and settings.

    ``period`` names the part of the record to use, for a house with separate
    periods (``utils.periods.house_period``).

    Fits the low-fire and high-fire series when the house's heating stage is
    unlogged, otherwise one series named "both".
    """
    record = house_period(house_id, period)
    house = load_house(house_id)
    series_to_fit = (
        dict(HEAT_SERIES) if house.stage_unlogged else {"both": HEAT_SERIES["low fire"]}
    )
    return analyze_house(
        record.clip(house.data),
        design_settings(house_id),
        series_to_fit,
        exclude_anomalies,
    )


def design_load_house_ids() -> list[int]:
    """Every house with equipment specs and a thermostat folder."""
    return [
        int(h)
        for h in sorted(load_equipment().house_id.unique())
        if thermostat_dir(int(h)).is_dir()
    ]


def design_load_results(
    house_ids: list[int] | None = None, options: RunOptions | None = None
) -> pd.DataFrame:
    """One row per house: method, nights, fit, and design load.

    A house with separate periods has one row per period. Defaults to
    ``design_load_house_ids()`` and ``RunOptions()``. Columns: ``house_id``,
    ``period`` ("" for the whole record), ``label`` (e.g. "00001" or
    "00069 (before)"), ``method``, ``design_dt`` (°C), ``fitted``, ``nights_fitted``,
    and ``excluded`` (fewer than ``MIN_FITTED_NIGHTS`` nights fitted, with
    ``--exclude-small-samples``). Fitted houses also have ``nights``,
    ``min_dt``, ``max_dt`` (°C), ``interpolated``, ``r2_low``,
    ``r2_high``, ``load_low``, and ``load_high`` (BTU/h), from the low-fire and
    high-fire series (the same values where the two series are identical).
    """
    house_ids = design_load_house_ids() if house_ids is None else house_ids
    options = RunOptions() if options is None else options
    rows = []
    for period in [p for house_id in house_ids for p in house_periods(house_id)]:
        analysis = analyze_house_id(
            period.house_id, options.exclude_anomalies, period.name
        )
        settings = analysis.settings
        low = analysis.series.get("low fire", analysis.series.get("both"))
        high = analysis.series.get("high fire", low)
        row = {
            "house_id": period.house_id,
            "period": period.name,
            "label": period.label,
            "method": settings.method,
            "design_dt": settings.design_delta_temp_c,
            "fitted": low is not None and low.fit is not None,
            "nights_fitted": analysis.nights_fitted,
        }
        if row["fitted"]:
            row |= {
                "nights": low.fit.n_days,
                "min_dt": low.fitted_delta_range_c[0],
                "max_dt": low.fitted_delta_range_c[1],
                "interpolated": low.interpolated,
                "r2_low": low.fit.r_squared,
                "r2_high": high.fit.r_squared,
                "load_low": low.design.btuh,
                "load_high": high.design.btuh,
            }
        rows.append(row)
    results = pd.DataFrame(rows)
    results["excluded"] = (
        results["nights_fitted"].lt(MIN_FITTED_NIGHTS) & options.exclude_small_samples
    )
    return results


def plot_r_squared_histogram(r_squared: pd.Series) -> Figure:
    """Histogram of the 1R1C fit's R² across houses."""
    low = min(0.0, float(r_squared.min()))
    return plot_histogram(
        r_squared, "Coefficient of determination (R²)", xlim=(low, 1.0)
    )


def plot_results_r_squared(results: pd.DataFrame) -> Figure:
    """R² histogram (low-fire series) of the fitted, non-excluded houses.

    ``results`` is ``design_load_results()``.
    """
    fitted = results.loc[results["fitted"] & ~results["excluded"]]
    return plot_r_squared_histogram(fitted["r2_low"])


_LEGEND_ORDER = [
    "ΔT range of the fitted nights",
    "Design ΔT above the largest fitted ΔT",
    "Design ΔT",
]


def plot_design_extrapolation(houses: pd.DataFrame, title: str | None = None) -> Figure:
    """Fitted nightly ΔT range and design ΔT, one horizontal bar per house.

    ``houses`` has columns ``house_id``, ``label``, ``min_dt``, ``max_dt``, and
    ``design_dt`` (°C). Each row shows the fitted nights' ΔT range, labeled
    with its smallest (left) and largest (below) value, and the design ΔT,
    labeled on its right and followed in bold by its gap above the largest
    fitted ΔT.
    """
    rows = houses.sort_values("house_id", kind="stable").iloc[::-1]
    rows = rows.reset_index(drop=True)
    y = np.arange(len(rows))
    figure, axis = plt.subplots(figsize=(WIDTH, 2.5 + BAR_HEIGHT * len(rows)))
    bar = {"height": 0.35, "alpha": BAR_ALPHA, "edgecolor": "black"}
    axis.barh(
        y,
        rows["max_dt"] - rows["min_dt"],
        left=rows["min_dt"],
        color=DATA_COLOR,
        label="ΔT range of the fitted nights",
        **bar,
    )
    axis.barh(
        y,
        rows["design_dt"] - rows["max_dt"],
        left=rows["max_dt"],
        color=DESIGN_COLOR,
        label="Design ΔT above the largest fitted ΔT",
        **bar,
    )
    axis.scatter(
        rows["design_dt"],
        y,
        marker="D",
        s=HIGHLIGHT_SIZE,
        color=DESIGN_COLOR,
        edgecolors="black",
        linewidths=1,
        zorder=3,
        label="Design ΔT",
    )
    pad = 0.4
    for position, row in zip(y, rows.itertuples(), strict=True):
        gap = row.design_dt - row.max_dt
        axis.text(
            row.min_dt - pad,
            position,
            f"{row.min_dt:.1f}",
            horizontalalignment="right",
            verticalalignment="center",
        )
        axis.text(
            row.max_dt,
            position - 0.25,
            f"{row.max_dt:.1f}",
            horizontalalignment="center",
            verticalalignment="top",
        )
        design_label = axis.text(
            row.design_dt + pad + 0.8,
            position,
            f"{row.design_dt:.1f}",
            horizontalalignment="left",
            verticalalignment="center",
        )
        axis.annotate(
            f"(+{gap:.1f})" if round(gap, 1) > 0 else f"(+{gap:.2f})",
            xy=(1, 0.5),
            xycoords=design_label,
            xytext=(5, 0),
            textcoords="offset points",
            horizontalalignment="left",
            verticalalignment="center",
            fontweight="bold",
        )
    axis.set_yticks(y, [f"House {label}" for label in rows["label"]])
    axis.set_ylim(-0.8, len(rows) - 0.4)
    low = float(rows["min_dt"].min())
    high = float(rows["design_dt"].max())
    axis.set_xlim(low - 5, high + 9)
    axis.set_xlabel("Indoor-outdoor ΔT (°C)")
    axis.yaxis.grid(False)
    axis.tick_params(axis="y", length=0)
    if title:
        axis.set_title(title)
    handles, labels = axis.get_legend_handles_labels()
    order = [labels.index(name) for name in sorted(labels, key=_LEGEND_ORDER.index)]
    figure.legend(
        [handles[i] for i in order], [labels[i] for i in order], loc="lower center"
    )
    # Leave about 1.3 in at the bottom for the three-line legend.
    figure.tight_layout(rect=(0, 1.3 / figure.get_figheight(), 1, 1))
    return figure


def draw_design_interval(
    axis: Axes, design: DesignLoad, x_span: float, label: str | None = None
) -> Text:
    """Mark the design ΔT with a bar spanning ``design``'s interval.

    The bar has caps, a dashed line up from the x axis, and a rotated
    ``Design ΔT`` label. ``x_span`` is the width of the x axis (°C), which
    scales the caps; ``label`` names the bar in the legend. Returns the
    ``Design ΔT`` label.
    """
    design_x = design.delta_temp_c
    design_style = {
        "color": DESIGN_COLOR,
        "linewidth": INTERVAL_WIDTH,
        "alpha": BAR_ALPHA,
        "zorder": 2,
    }
    cap = x_span * 0.015
    axis.plot(
        [design_x, design_x],
        [design.lower_kw, design.upper_kw],
        label=label,
        **design_style,
    )
    for level in (design.lower_kw, design.upper_kw):
        axis.plot([design_x - cap, design_x + cap], [level, level], **design_style)
    axis.plot(
        [design_x, design_x],
        [0, max(design.lower_kw, 0)],
        color=DESIGN_COLOR,
        linestyle="dashed",
        zorder=2,
    )
    return axis.text(
        design_x - x_span * 0.01,
        max(design.lower_kw, 0) / 2,
        f"Design ΔT = {design_x:.1f} °C",
        fontsize=TEXT_SIZE,
        rotation=90,
        horizontalalignment="right",
        verticalalignment="center",
        bbox=LABEL_BACKING,
        zorder=5,
    )


def plot_1r1c_fit(
    fit: Fit1R1C,
    design: DesignLoad,
    title: str | None = None,
    selection: RuntimeFilter | None = None,
) -> Figure:
    """Nightly heat supply against temperature difference, with the 1R1C fit.

    Shows the fitted line with its prediction band, and marks the design
    temperature difference with a bar spanning the prediction interval. With
    ``selection``, the nights it leaves out (runtime fraction at or below its
    threshold) are shown as hollow grey points; the 1R1C line covers only the
    nights it was fitted to.
    """
    x, y = fit.delta_temp_c, fit.heat_supply_kw
    below_x = below_y = np.array([])
    if selection is not None:
        below_x = selection.delta_temp_c[~selection.kept].to_numpy()
        below_y = selection.heat_kw[~selection.kept].to_numpy()
    line_x = np.linspace(x.min() - 0.5, max(x.max(), design.delta_temp_c) + 1.0, 100)
    x_min = min(x.min(), design.delta_temp_c, *below_x) - 0.5
    x_max = line_x[-1]
    lower, upper = fit.prediction_interval_kw(line_x, design.confidence)

    figure, axis = plt.subplots(figsize=SQUARE)
    if len(below_x):
        axis.scatter(
            below_x,
            below_y,
            s=MARKER_SIZE,
            facecolors="none",
            edgecolors=EXCLUDED_COLOR,
            zorder=3,
            label=f"Runtime ≤ {selection.min_runtime_frac:.0%} (not fitted)",
        )
    axis.scatter(
        x,
        y,
        s=MARKER_SIZE,
        color=DATA_COLOR,
        alpha=MARKER_ALPHA,
        zorder=3,
        label="Nightly average",
    )
    axis.plot(line_x, fit.predict_kw(line_x), color=FIT_COLOR, label="1R1C fit")
    axis.fill_between(
        line_x,
        lower,
        upper,
        color=FIT_COLOR,
        alpha=BAND_ALPHA,
        linewidth=0,
        label=f"{design.confidence:.0%} prediction interval",
    )

    draw_design_interval(axis, design, x_max - x_min)
    stats_box(
        axis,
        f"y = {fit.ua_kw_per_k:.2f}x − {fit.internal_gain_kw:.2f}\n"
        f"R² = {fit.r_squared:.2f}, n = {len(x)}",
        "upper left",
    )

    axis.set_xlabel("Nightly mean indoor-outdoor ΔT (°C)")
    axis.set_ylabel("Nightly mean heat supply (kW)")
    axis.set_xlim(x_min, x_max)
    axis.set_ylim(0, max(upper.max(), y.max(), *below_y) * 1.05)
    if title:
        axis.set_title(title)
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    figure.tight_layout()
    return figure
