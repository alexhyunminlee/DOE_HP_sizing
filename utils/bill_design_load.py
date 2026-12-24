"""Heating design load estimated from utility bills.

The pipeline has five steps:

1. ``utils.bill.raw_date_periods`` and ``utils.bill.bill_period_features``:
   take the billing periods from ``date_raw`` in houses that have it (with
   ``--shifted-dates``, from ``start_date`` and ``end_date`` as in the bill EDA), and
   average each period's billed energy and indoor-outdoor temperature
   difference (ΔT). Periods that start before or end after the house's weather
   file are left out.
2. ``utils.bill.find_optimal_threshold``: find the balance point τ*, as in the
   bill EDA. Periods whose mean ΔT is above τ* are fitted.
3. ``utils.design_load.fit_1r1c_points``: fit heat supply = UA x ΔT - internal
   gains by least squares with both coefficients non-negative. Heat supply is
   billed energy times ``utils.equipment.equipment_efficiency``, and ΔT is averaged
   with each hour floored at zero.
4. ``utils.design_load.predict_design_load``: the fit at the design ΔT, with a
   95% prediction interval.
5. ``bootstrap_design_load``: the same fit at the design ΔT, with a 95%
   confidence interval from the Bayesian bootstrap.

Design temperatures are in ``data/metadata/design_load_settings.csv``. With
``--exclude-small-samples``, houses with fewer than ``MIN_BILLED_DAYS`` billed
days get no design load. A house with separate periods (``utils.periods``) is
analyzed once per period.
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from utils.bill import (
    ThresholdFit,
    bill_period_features,
    find_optimal_threshold,
    mean_indoor_temperature,
    raw_date_periods,
)
from utils.design_load import (
    DesignLoad,
    DesignSettings,
    Fit1R1C,
    design_settings,
    draw_design_interval,
    fit_1r1c_points,
    predict_design_load,
)
from utils.equipment import equipment_efficiency
from utils.periods import Period, house_period
from utils.style import (
    BAND_ALPHA,
    DATA_COLOR,
    EXCLUDED_COLOR,
    FIT_COLOR,
    MARKER_ALPHA,
    MARKER_SIZE,
    SQUARE_PAIR,
    stats_box,
)
from utils.utils import load_bill_weather, load_utility_bill, utility_bill_dir

BOOTSTRAP_SAMPLES = 10_000
BOOTSTRAP_SEED = 0
CONFIDENCE = 0.95
# With --exclude-small-samples, houses with fewer billed days are excluded: a
# full year, as 12 months of 30 days.
MIN_BILLED_DAYS = 360


@dataclass(frozen=True)
class BillDesignLoad:
    """Billing periods, 1R1C fit, and both design-load intervals for one house.

    ``record`` is the part of the house's record analyzed. ``periods`` has one row per billing period: ``start_date``, ``end_date``,
    ``mean_delta_temp_c`` (compared with τ*), ``delta_temp_c`` (floored at zero
    each hour), ``heat_supply_kw``, and ``fitted``. ``prediction`` and
    ``bootstrap`` have the same central value. ``has_raw_dates`` is whether the
    bill has ``date_raw``, and ``raw_dates`` whether the periods come from it; ``without_weather`` holds the periods left
    out because they start before or end after the weather file.
    """

    record: Period
    settings: DesignSettings
    efficiency: float
    has_raw_dates: bool
    raw_dates: bool
    without_weather: pd.DataFrame
    threshold: ThresholdFit
    periods: pd.DataFrame
    fit: Fit1R1C
    prediction: DesignLoad
    bootstrap: DesignLoad

    @property
    def billed_days(self) -> int:
        """Days covered by ``periods``, fitted or not; each day counts once."""
        days = [
            pd.date_range(period.start_date, period.end_date)
            for period in self.periods.itertuples()
        ]
        return len(set().union(*days))

    @property
    def small_sample(self) -> bool:
        """Whether the billing periods cover less than a full year."""
        return self.billed_days < MIN_BILLED_DAYS


def bootstrap_predictions_kw(
    fit: Fit1R1C,
    design_delta_temp_c: float,
    samples: int = BOOTSTRAP_SAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> np.ndarray:
    """Heat supply at the design ΔT from each Bayesian bootstrap refit.

    Each sample draws one weight per fitted point from Dirichlet(1, ..., 1) and
    refits the 1R1C model by weighted least squares, with both coefficients
    non-negative. Where the unbounded fit has negative internal gains, the
    bounded solution is the weighted line through the origin.
    """
    x, y = fit.delta_temp_c, fit.heat_supply_kw
    weights = np.random.default_rng(seed).dirichlet(np.ones(len(x)), size=samples)
    mean_x, mean_y = weights @ x, weights @ y
    covariance = weights @ (x * y) - mean_x * mean_y
    slope = covariance / (weights @ x**2 - mean_x**2)
    gain = slope * mean_x - mean_y
    through_origin = (weights @ (x * y)) / (weights @ x**2)
    slope = np.where(gain < 0, through_origin, slope)
    gain = np.maximum(gain, 0)
    return slope * design_delta_temp_c - gain


def bootstrap_design_load(
    fit: Fit1R1C, design_delta_temp_c: float, confidence: float = CONFIDENCE
) -> DesignLoad:
    """The fit at the design ΔT with a Bayesian bootstrap confidence interval.

    The interval runs between the percentiles of ``bootstrap_predictions_kw``
    that leave ``(1 - confidence) / 2`` on each side.
    """
    predictions = bootstrap_predictions_kw(fit, design_delta_temp_c)
    tail = (1 - confidence) / 2
    lower, upper = np.quantile(predictions, [tail, 1 - tail])
    return DesignLoad(
        delta_temp_c=design_delta_temp_c,
        kw=float(fit.predict_kw(np.array([design_delta_temp_c]))[0]),
        lower_kw=float(lower),
        upper_kw=float(upper),
        confidence=confidence,
    )


def analyze_bill(
    house_id: int, period: str = "", *, shifted_dates: bool = False
) -> BillDesignLoad:
    """Run every step of the pipeline for one house.

    ``period`` names the part of the record to use, for a house with separate
    periods; only billing periods entirely inside it are used.
    ``shifted_dates`` uses ``start_date`` and ``end_date`` instead of ``date_raw``;
    it makes no difference in houses without ``date_raw``. Raises FileNotFoundError or ValueError if the house lacks a bill, weather,
    equipment, or design temperatures, or has fewer than three periods to fit.
    """
    record = house_period(house_id, period)
    settings = design_settings(house_id)
    efficiency = equipment_efficiency(house_id)
    bill = load_utility_bill(utility_bill_dir(house_id) / "data.csv")
    indoor_c, from_thermostat = mean_indoor_temperature(record)
    outdoor = load_bill_weather(house_id)
    has_raw_dates = "date_raw" in bill.columns
    raw_dates = has_raw_dates and not shifted_dates
    if raw_dates:
        bill = raw_date_periods(bill, house_id)
    bill = record.clip_bill(bill)
    covered = bill["start_date"].ge(outdoor.index[0].normalize()) & bill["end_date"].le(
        outdoor.index[-1].normalize()
    )
    features = bill_period_features(bill.loc[covered], indoor_c, outdoor)
    threshold = find_optimal_threshold(features, indoor_c, from_thermostat)

    periods = pd.DataFrame(
        {
            "start_date": features["start_date"],
            "end_date": features["end_date"],
            "mean_delta_temp_c": features["delta_temp_c"],
            "delta_temp_c": features["floored_delta_temp_c"],
            "heat_supply_kw": features["heat_supply_kw"] * efficiency,
            "fitted": features["delta_temp_c"] > threshold.threshold_c,
        }
    )
    fitted = periods.loc[periods["fitted"]]
    fit = fit_1r1c_points(
        fitted["delta_temp_c"].to_numpy(),
        fitted["heat_supply_kw"].to_numpy(),
        point_name="billing periods",
    )
    design_delta_c = settings.design_delta_temp_c
    return BillDesignLoad(
        record=record,
        settings=settings,
        efficiency=efficiency,
        has_raw_dates=has_raw_dates,
        raw_dates=raw_dates,
        without_weather=bill.loc[~covered, ["start_date", "end_date"]],
        threshold=threshold,
        periods=periods,
        fit=fit,
        prediction=predict_design_load(fit, design_delta_c, CONFIDENCE),
        bootstrap=bootstrap_design_load(fit, design_delta_c, CONFIDENCE),
    )


def _draw_fit(axis: Axes, result: BillDesignLoad, line_x: np.ndarray) -> None:
    """Fitted and excluded periods, the 1R1C line, and its statistics."""
    fit = result.fit
    excluded = result.periods.loc[~result.periods["fitted"]]
    axis.scatter(
        excluded["delta_temp_c"],
        excluded["heat_supply_kw"],
        s=MARKER_SIZE,
        facecolors="none",
        edgecolors=EXCLUDED_COLOR,
        zorder=3,
        label="ΔT ≤ τ* (not fitted)",
    )
    axis.scatter(
        fit.delta_temp_c,
        fit.heat_supply_kw,
        s=MARKER_SIZE,
        color=DATA_COLOR,
        alpha=MARKER_ALPHA,
        zorder=3,
        label="Monthly average",
    )
    axis.plot(line_x, fit.predict_kw(line_x), color=FIT_COLOR, label="1R1C fit")
    stats_box(
        axis,
        f"y = {fit.ua_kw_per_k:.2f}x − {fit.internal_gain_kw:.2f}\n"
        f"R² = {fit.r_squared:.2f}, n = {fit.n_days}",
        "upper left",
    )
    axis.set_xlabel("Monthly mean indoor-outdoor ΔT (°C)")


def plot_bill_design_load(result: BillDesignLoad) -> Figure:
    """The 1R1C fit with each design-load interval, side by side.

    Left: the prediction band along the line, and the prediction interval at
    the design ΔT. Right: the Bayesian bootstrap confidence interval at the
    design ΔT only. Both panels share their axis limits.
    """
    fit, prediction = result.fit, result.prediction
    x = result.periods["delta_temp_c"]
    line_x = np.linspace(
        fit.delta_temp_c.min() - 0.5,
        max(fit.delta_temp_c.max(), prediction.delta_temp_c) + 1.0,
        100,
    )
    x_min, x_max = min(x.min(), prediction.delta_temp_c) - 0.5, line_x[-1]
    lower, upper = fit.prediction_interval_kw(line_x, prediction.confidence)

    figure, (left, right) = plt.subplots(1, 2, figsize=SQUARE_PAIR, sharey=True)
    for axis in (left, right):
        _draw_fit(axis, result, line_x)
    left.fill_between(
        line_x,
        lower,
        upper,
        color=FIT_COLOR,
        alpha=BAND_ALPHA,
        linewidth=0,
        label="95% prediction band",
    )
    labels = [
        draw_design_interval(
            left, prediction, x_max - x_min, "95% prediction interval"
        ),
        draw_design_interval(
            right, result.bootstrap, x_max - x_min, "95% confidence interval"
        ),
    ]
    left.set_title("Analytical")
    right.set_title("Bayesian bootstrap")
    left.set_ylabel("Monthly mean heat supply (kW)")
    left.set_ylim(0, max(upper.max(), result.periods["heat_supply_kw"].max()) * 1.05)
    for axis in (left, right):
        axis.set_xlim(x_min, x_max)
        axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    figure.tight_layout()
    # Keep a label that would run below the x axis just above it.
    renderer = figure.canvas.get_renderer()
    for label in labels:
        if label.get_window_extent(renderer).y0 < label.axes.bbox.y0:
            label.set_y(left.get_ylim()[1] * 0.02)
            label.set_verticalalignment("bottom")
    figure.tight_layout()
    return figure
