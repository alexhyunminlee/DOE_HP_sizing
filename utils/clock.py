"""Checks that timestamps follow the house's local clock.

Timestamps in ``data/`` are local clock time with daylight saving in the
house's time zone, the ``timezone`` column of ``data/metadata/survey.csv``.

- ``dst_problems``: at each daylight-saving change inside a record, the
  skipped spring hour has no readings and the repeated fall hour has twice the
  readings of the hour before it.
- ``solar_problems``: for hourly weather, the time of day that splits each
  day's solar radiation in half follows the zone's UTC offset through the
  year. With a longitude, it also sits half an hour after local solar noon
  (ERA5 radiation is the mean over the hour ending at the timestamp).

Usage (from the repo root): ``just check-clocks`` for every house, or
``just check-clocks 64`` for one.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from utils.utils import (
    bill_weather_path,
    load_survey,
    thermostat_csv_files,
    thermostat_weather_path,
)

# Radiation is the mean over the hour ending at its timestamp.
RADIATION_LABEL_HOURS = 0.5
TOLERANCE_HOURS = 0.5
MIN_DAYS = 10
MIN_SUNNY_HOURS = 6


def house_timezone(house_id: int) -> str:
    """The house's IANA time zone, from ``data/metadata/survey.csv``."""
    return str(load_survey().loc[house_id, "timezone"])


def _utc_offsets(zone: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    """The zone's UTC offset in hours at each UTC hour from start to end."""
    utc = pd.date_range(start.floor("D"), end.ceil("D"), freq="h", tz="UTC")
    local = utc.tz_convert(zone).tz_localize(None)
    offsets = (local - utc.tz_localize(None)) / pd.Timedelta(hours=1)
    return pd.Series(offsets, index=utc.tz_localize(None))


def dst_problems(timestamps: pd.Series | pd.DatetimeIndex, zone: str) -> list[str]:
    """Daylight-saving changes in ``zone`` that the naive local timestamps don't follow."""
    times = pd.Series(pd.DatetimeIndex(timestamps)).dropna()
    if times.empty:
        return []
    first, last = times.min(), times.max()
    offsets = _utc_offsets(
        zone, first - pd.Timedelta(days=1), last + pd.Timedelta(days=1)
    )
    changes = offsets[offsets.diff().fillna(0) != 0]
    problems = []
    previous = offsets.shift(1)
    for utc, after in changes.items():
        before = previous[utc]
        start = utc + pd.Timedelta(hours=min(before, after))
        end = utc + pd.Timedelta(hours=max(before, after))
        if not first <= start <= last:
            continue
        inside = int(((times >= start) & (times < end)).sum())
        if after > before and inside > 0:
            problems.append(
                f"{inside} readings at {start:%Y-%m-%d %H:%M}–{end:%H:%M}, "
                f"a time skipped by the spring change in {zone}."
            )
        prior = int(((times >= start - (end - start)) & (times < start)).sum())
        if after < before and prior > 0 and inside < 1.5 * prior:
            problems.append(
                f"{start:%Y-%m-%d %H:%M}–{end:%H:%M}, repeated by the fall change "
                f"in {zone}, has {inside} readings against {prior} in the hour before."
            )
    return problems


def _equation_of_time_hours(dates: pd.DatetimeIndex) -> np.ndarray:
    angle = 2 * np.pi * (dates.dayofyear.to_numpy() - 81) / 364
    minutes = 9.87 * np.sin(2 * angle) - 7.53 * np.cos(angle) - 1.5 * np.sin(angle)
    return minutes / 60


def solar_problems(
    timestamps: pd.Series | pd.DatetimeIndex,
    radiation: pd.Series,
    zone: str,
    longitude: float | None = None,
) -> list[str]:
    """Signs that hourly weather timestamps are not local clock time in ``zone``.

    Each day's radiation midpoint is compared with local solar noon. Without
    ``longitude`` only its change through the year is checked: days in and
    out of the US daylight-saving season must agree within half an hour.
    """
    series = pd.Series(
        pd.to_numeric(radiation, errors="coerce").to_numpy(),
        index=pd.DatetimeIndex(timestamps),
    ).dropna()
    series = series[~series.index.duplicated(keep=False)]
    sunny = series[series > 0]
    hours = sunny.index.hour + sunny.index.minute / 60
    frame = pd.DataFrame(
        {"day": sunny.index.normalize(), "weighted": hours * sunny, "r": sunny}
    )
    days = frame.groupby("day").agg(
        weighted=("weighted", "sum"), r=("r", "sum"), n=("r", "size")
    )
    days = days[days.n >= MIN_SUNNY_HOURS]
    if len(days) < MIN_DAYS:
        return []
    midpoint = days.weighted / days.r
    noon_local = days.index + pd.Timedelta(hours=12)
    offset = (
        noon_local.tz_localize(zone).tz_convert("UTC").tz_localize(None) - noon_local
    ) / pd.Timedelta(hours=-1)
    expected = 12 - _equation_of_time_hours(days.index) + np.asarray(offset)
    if longitude is not None:
        expected = expected - longitude / 15
    residual = pd.Series(midpoint.to_numpy() - expected, index=days.index)
    us_season = pd.Series(
        [bool(day.tz_localize("America/New_York").dst()) for day in noon_local],
        index=days.index,
    )
    problems = []
    inside, outside = residual[us_season], residual[~us_season]
    if len(inside) >= MIN_DAYS and len(outside) >= MIN_DAYS:
        shift = inside.median() - outside.median()
        if abs(shift) > TOLERANCE_HOURS:
            problems.append(
                f"Radiation midpoint, relative to local solar noon in {zone}, is "
                f"{shift:+.1f} h different from mid-March to early November than "
                "in winter."
            )
    if longitude is not None:
        level = residual.median()
        if abs(level - RADIATION_LABEL_HOURS) > TOLERANCE_HOURS:
            problems.append(
                f"Radiation midpoint is {level:+.1f} h from local solar noon in "
                f"{zone} (expected {RADIATION_LABEL_HOURS:+.1f} h)."
            )
    return problems


def read_weather(path: Path) -> tuple[pd.DatetimeIndex, pd.Series]:
    """Timestamps and solar radiation of a thermostat or bill weather file."""
    frame = pd.read_csv(
        path, usecols=["timestamp", "solar_radiation_w_m2"], parse_dates=["timestamp"]
    )
    return pd.DatetimeIndex(frame.timestamp), frame.solar_radiation_w_m2


def check_house(house_id: int) -> dict[Path, list[str]]:
    """Problems found in each of the house's timestamped files."""
    zone = house_timezone(house_id)
    found: dict[Path, list[str]] = {}
    for path in thermostat_csv_files(house_id):
        times = pd.read_csv(path, usecols=["timestamp"], parse_dates=["timestamp"])
        found[path] = dst_problems(times.timestamp, zone)
    for path in (thermostat_weather_path(house_id), bill_weather_path(house_id)):
        if path.is_file():
            times, radiation = read_weather(path)
            found[path] = dst_problems(times, zone) + solar_problems(
                times, radiation, zone
            )
    return found


def main(arguments: list[str]) -> int:
    houses = [int(a) for a in arguments] or load_survey().index.tolist()
    failed = 0
    for house in houses:
        for path, problems in check_house(house).items():
            if problems:
                failed += 1
                print(f"{path}:")
                for problem in problems:
                    print(f"  - {problem}")
    print(f"{failed} file(s) with problems." if failed else "No problems found.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
