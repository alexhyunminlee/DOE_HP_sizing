"""One house's thermostat data as a single 5-minute heat-supply series.

``load_house(house_id)`` reads every thermostat CSV of a house, finds the
heating unit each thermostat controls (``data/equipment/equipment.csv``), and
returns one series for the whole house. ``COLUMNS`` describes its columns.

How thermostats and units are combined:

- **One thermostat per unit.** The unit's runtime is that thermostat's heating
  runtime, ``heat_stage_1_sec``, which includes any stage 2 time.
- **Several thermostats on one unit** (zones on a shared furnace). The furnace
  runs while any zone calls. ecobee logs how many seconds each zone called in
  an interval, not when, so the union of the calls isn't known. The longest
  call is used: a lower bound, exact when the calls overlap. The sum of the
  calls, capped at the interval length, is the upper bound
  (``runtime_upper_secs`` in ``HouseData.unit_series``).
- **Several units.** Their heat supplies are summed.
- **Indoor temperature** is each thermostat's own sensor,
  ``thermostat_temp_f``, not ``indoor_temp_f``, which is ecobee's average over
  the sensors in the active comfort setting, remote sensors included. Files
  without ``thermostat_temp_f`` (houses with no remote sensors) use
  ``indoor_temp_f``. With several thermostats, indoor temperature and heating
  setpoint are the mean over the thermostats.
- **Weather** (outdoor temperature, wind speed, solar radiation) is the
  house's hourly ERA5 file, ``data/weather/thermostat/house_#####.csv``,
  interpolated to the 5-minute timestamps. It is blank outside the file's
  coverage.
- **Missing data.** A house-level value is blank in any interval where a
  thermostat it depends on has no reading.

Heat supplied by a gas furnace in each interval:

1. **On-delay.** The first ``on_delay`` seconds of each cycle deliver no heat.
   A cycle starts in an interval with runtime if the furnace wasn't heating at
   the start of the interval (``system_mode``) or the previous interval had no
   runtime. The delay is taken once per cycle, and carries into the next
   interval when a cycle starts near the end of one.
2. **Stage.** Time on high fire is the thermostat's stage 2 time, where the
   thermostat controls the staging, plus the first ``high_fire_start_secs`` of
   each cycle, for furnaces that always start on high fire. The rest is low
   fire. Where the furnace picks its own stage or modulates, the split isn't
   logged, so heat is reported twice: ``heat_supplied_low_fire_kw`` counts
   that time at low fire and ``heat_supplied_high_fire_kw`` at high fire. For
   every other unit the two series are the same.
3. **Output.** Each stage's rated output is adjusted for the house's elevation
   (``utils.equipment.load_equipment``).

House 00023's electric heat is metered, so its measured power is used as is
(``_metered_unit_series``).
"""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from utils.equipment import house_equipment
from utils.style import (
    DENSE_LINE_WIDTH,
    EXCLUDED_COLOR,
    HEAT_COLORS,
    INDOOR_TEMP_COLOR,
    MARKER_ALPHA,
    MARKER_SIZE,
    OUTDOOR_TEMP_COLOR,
    PANEL_HEIGHT,
    SETPOINT_COLOR,
    SPAN_COLOR,
    SQUARE,
    WIDTH,
)
from utils.utils import (
    BTUH_TO_KW,
    fahrenheit_to_celsius,
    load_thermostat_weather,
    project_root,
    thermostat_dir,
)

TIMESTEP = pd.Timedelta(minutes=5)
TIMESTEP_SECS = TIMESTEP.total_seconds()
INTERVALS_PER_DAY = int(pd.Timedelta(days=1) / TIMESTEP)
# Used where equipment.csv has no on-delay: the median on-delay in
# equipment.csv.
DEFAULT_ON_DELAY_SECS = 35.0
HEATING_MODES = ("heatStage1On", "heatStage2On")
HEATING_SETTINGS = ("heat", "auto")
# Staging where the thermostat doesn't log the firing rate.
UNLOGGED_STAGING = ("furnace", "modulating")
WINTER_MONTHS = (12, 1, 2)
# Columns taken from the house's ERA5 weather file.
WEATHER_COLUMNS = ("outdoor_temp_c", "wind_speed_ms", "solar_radiation_w_m2")

# The two heat-supply series: name -> column of the combined series.
HEAT_SERIES = {
    "low fire": "heat_supplied_low_fire_kw",
    "high fire": "heat_supplied_high_fire_kw",
}
HEAT_LABELS = {"low fire": "Low-fire series", "high fire": "High-fire series"}

# Column of the combined series -> (unit, meaning).
COLUMNS: dict[str, tuple[str, str]] = {
    "heat_supplied_low_fire_kw": (
        "kW",
        (
            "Heat delivered by all units, averaged over the interval; time on an "
            "unlogged stage counted at low fire"
        ),
    ),
    "heat_supplied_high_fire_kw": (
        "kW",
        "The same, with time on an unlogged stage counted at high fire",
    ),
    "runtime_frac": (
        "0–1",
        "Furnace runtime as a share of the interval, averaged over the units",
    ),
    "indoor_temp_c": (
        "°C",
        "Thermostat's own sensor; the mean over thermostats if there are several",
    ),
    "heat_setpoint_c": ("°C", "Heating setpoint; the mean over thermostats"),
    "outdoor_temp_c": (
        "°C",
        "ERA5 outdoor temperature, interpolated from hourly values",
    ),
    "wind_speed_ms": ("m/s", "ERA5 wind speed, interpolated from hourly values"),
    "solar_radiation_w_m2": (
        "W/m²",
        "ERA5 surface solar radiation, interpolated from hourly values",
    ),
    "cooling_runtime_frac": (
        "0–1",
        "Share of the interval with air conditioning (longest call)",
    ),
    "heating_enabled": ("yes/no", "Every thermostat set to heat or auto"),
    "exclude_heat": (
        "yes/no",
        "Inside a heating-failure window (data/metadata/design_load_settings.csv)",
    ),
    "exclude_indoor": (
        "yes/no",
        "Inside a window with unrepresentative indoor readings",
    ),
}

STAGING_LABELS = {
    "single": "Single-stage",
    "thermostat": "Two-stage, staged by thermostat",
    "furnace": "Two-stage, staged by furnace",
    "modulating": "Modulating",
    "measured": "Electric, metered",
}


@dataclass(frozen=True)
class HouseData:
    """The combined series for one house, and how it was built.

    - ``data``: the 5-minute series, indexed by local timestamp (see
      ``COLUMNS``).
    - ``units``: one row per heating unit, with the thermostats that control
      it, how it stages, its outputs at the house's elevation, and the
      on-delay used.
    - ``thermostats``: one row per thermostat, with its unit, the indoor
      column used, whether it has remote sensors, and how far its own sensor
      reads from ecobee's sensor average in winter.
    - ``unit_series``: per unit, the runtime, cycle starts, and heat behind
      ``data``, keyed by ``equipment_id``.
    - ``notes``: data gaps and defaults applied, as sentences.
    """

    house_id: int
    data: pd.DataFrame
    units: pd.DataFrame
    thermostats: pd.DataFrame
    unit_series: dict[int, pd.DataFrame]
    notes: tuple[str, ...]

    @property
    def stage_unlogged(self) -> bool:
        """Whether the low- and high-fire series can differ."""
        return bool(self.units.staging.isin(UNLOGGED_STAGING).any())

    @property
    def metered(self) -> bool:
        return bool(self.units.staging.eq("measured").all())


def read_thermostat(house_id: int, thermostat_id: int) -> pd.DataFrame:
    """One thermostat CSV, indexed by its local timestamp.

    The repeated hour at the November fall-back is dropped. Its two sets of
    readings share timestamps and are interleaved in the files, so they can't
    be told apart. The number of rows dropped is in
    ``frame.attrs["repeated_hour_rows"]``.
    """
    path = thermostat_dir(house_id) / f"data_thermostat_{thermostat_id}.csv"
    frame = pd.read_csv(path, parse_dates=["timestamp"])
    repeated = frame["timestamp"].duplicated(keep=False)
    frame = frame.loc[~repeated].set_index("timestamp").sort_index()
    frame.attrs["repeated_hour_rows"] = int(repeated.sum())
    return frame


EXCLUSION_COLUMNS = {
    "exclusion_start": "start",
    "exclusion_end": "end",
    "exclusion_reason": "reason",
}


def exclusion_windows(house_id: int) -> pd.DataFrame:
    """The house's exclusion windows, from ``data/metadata/design_load_settings.csv``.

    One row per window: ``start`` is the first reading to drop, ``end`` the
    first to keep, and ``reason`` is ``heating_failure`` or
    ``indoor_unrepresentative``. Empty if the house has none.
    """
    path = project_root() / "data" / "metadata" / "design_load_settings.csv"
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    cells = table.loc[table.house_id.astype(int).eq(house_id), list(EXCLUSION_COLUMNS)]
    values = {
        name: [
            part.strip() for cell in cells[column] if cell for part in cell.split(";")
        ]
        for column, name in EXCLUSION_COLUMNS.items()
    }
    if len({len(parts) for parts in values.values()}) > 1:
        message = (
            f"House {house_id:05d}: the exclusion columns of {path.name} list "
            "different numbers of windows."
        )
        raise ValueError(message)
    windows = pd.DataFrame(values, columns=list(EXCLUSION_COLUMNS.values()))
    windows["start"] = pd.to_datetime(windows["start"])
    windows["end"] = pd.to_datetime(windows["end"])
    return windows


def indoor_column(frame: pd.DataFrame) -> str:
    """The thermostat's own sensor, or ``indoor_temp_f`` if the file lacks it."""
    return (
        "thermostat_temp_f" if "thermostat_temp_f" in frame.columns else "indoor_temp_f"
    )


def _has_remote_sensors(frame: pd.DataFrame) -> bool:
    remote = [c for c in frame.columns if c.startswith("remote_sensor_")]
    return bool(remote) and bool(frame[remote].notna().any().any())


def _previous[T: (pd.Series, pd.DataFrame)](values: T) -> T:
    """Each row's value one timestep earlier; NaN if that interval is missing."""
    shifted = values.reindex(values.index - TIMESTEP)
    shifted.index = values.index
    return shifted


def _column(
    frames: dict[int, pd.DataFrame], column: str, index: pd.DatetimeIndex
) -> pd.DataFrame:
    """One column from each thermostat, aligned on ``index``.

    A thermostat whose file lacks the column contributes an all-NaN column.
    """
    return pd.DataFrame(
        {
            thermostat_id: (
                frame[column].reindex(index)
                if column in frame.columns
                else pd.Series(np.nan, index=index)
            )
            for thermostat_id, frame in frames.items()
        },
        index=index,
    )


def _cycle_seconds(
    runtime: pd.Series,
    start: pd.Series,
    on_delay_secs: float,
    high_fire_start_secs: float,
) -> tuple[pd.Series, pd.Series]:
    """Seconds of heat delivered after the on-delay, and those in the high-fire start.

    A cycle is a run of consecutive intervals with runtime. The on-delay and
    the high-fire start are counted from the start of each cycle that begins
    inside the data. A cycle already running when the data resume after a gap
    gets neither.
    """
    running = runtime.gt(0)
    continuing = running & ~start & _previous(runtime).gt(0)
    cycle = (~continuing).cumsum()
    starts_here = start.groupby(cycle).transform("first").astype(float)
    elapsed = runtime.where(running, 0.0).groupby(cycle).cumsum()
    delivered = (elapsed - on_delay_secs * starts_here).clip(lower=0)
    high_start = delivered.clip(upper=high_fire_start_secs) * starts_here

    def per_interval(cumulative: pd.Series) -> pd.Series:
        previous = cumulative.groupby(cycle).shift(fill_value=0.0)
        return (cumulative - previous).where(runtime.notna())

    return per_interval(delivered), per_interval(high_start)


def _staging(unit: pd.Series, frames: list[pd.DataFrame]) -> str:
    if unit.heating_type == "electric_resistance":
        return "measured"
    stages = str(unit.furnace_stages)
    if stages == "modulating":
        return "modulating"
    if stages == "2":
        logged = all("heat_stage_2_sec" in frame.columns for frame in frames)
        return "thermostat" if logged else "furnace"
    return "single"


def _units(rows: pd.DataFrame, frames: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """One row per heating unit, from the house's equipment.csv rows."""
    records = []
    for equipment_id, group in rows.groupby("equipment_id", sort=True):
        unit = group.iloc[0]
        thermostats = tuple(int(t) for t in group.thermostat_id)
        staging = _staging(unit, [frames[t] for t in thermostats])
        stage_1 = unit.stage_1_adjusted_output_btuh
        stage_2 = unit.stage_2_adjusted_output_btuh
        on_delay = unit.on_delay
        if pd.isna(on_delay) and staging != "measured":
            on_delay = DEFAULT_ON_DELAY_SECS
        records.append(
            {
                "equipment_id": int(equipment_id),
                "thermostats": thermostats,
                "heating_type": unit.heating_type,
                "manufacturer": unit.manufacturer,
                "model_number": unit.model_number,
                "staging": staging,
                "stage_1_output_btuh": unit.stage_1_output_btuh,
                "stage_2_output_btuh": unit.stage_2_output_btuh,
                "elevation_ft": unit.elevation_ft,
                "derate_rule": unit.derate_rule,
                "derate_factor": unit.derate_factor,
                "stage_1_adjusted_output_btuh": stage_1,
                # Single-stage units fire at their one rate throughout.
                "stage_2_adjusted_output_btuh": (
                    stage_1 if pd.isna(stage_2) else stage_2
                ),
                "on_delay_secs": float(on_delay),
                "on_delay_from_specs": bool(pd.notna(unit.on_delay)),
                "high_fire_start_secs": (
                    float(unit.high_fire_start_secs)
                    if pd.notna(unit.high_fire_start_secs)
                    else 0.0
                ),
            }
        )
    return pd.DataFrame(records)


def _thermostats(rows: pd.DataFrame, frames: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """One row per thermostat: its unit, indoor column, and sensor offset."""
    records = []
    for row in rows.itertuples():
        frame = frames[int(row.thermostat_id)]
        column = indoor_column(frame)
        offset = np.nan
        if column == "thermostat_temp_f" and "indoor_temp_f" in frame.columns:
            winter = frame.index.month.isin(WINTER_MONTHS)
            difference = frame["thermostat_temp_f"] - frame["indoor_temp_f"]
            offset = float(difference.loc[winter].mean())
        records.append(
            {
                "thermostat_id": int(row.thermostat_id),
                "equipment_id": int(row.equipment_id),
                "indoor_column": column,
                "remote_sensors": _has_remote_sensors(frame),
                "winter_offset_f": offset,
            }
        )
    return pd.DataFrame(records)


def _metered_unit_series(
    unit: pd.Series, frames: dict[int, pd.DataFrame], index: pd.DatetimeIndex
) -> pd.DataFrame:
    """Heat from a metered electric unit: the measured power, in both series.

    Only house 00023 has one. All of its power becomes heat, so there is no
    on-delay or staging to model.
    """
    own = {t: frames[t] for t in unit.thermostats}
    measured = _column(own, "heat_supplied_kw", index).sum(axis=1, min_count=len(own))
    return pd.DataFrame(
        {"heat_low_fire_kw": measured, "heat_high_fire_kw": measured}, index=index
    )


def _unit_series(
    unit: pd.Series, frames: dict[int, pd.DataFrame], index: pd.DatetimeIndex
) -> pd.DataFrame:
    """Runtime, cycle starts, and heat delivered by one gas unit in each interval."""
    own = {t: frames[t] for t in unit.thermostats}
    calls = _column(own, "heat_stage_1_sec", index)
    complete = calls.notna().all(axis=1)
    runtime = calls.max(axis=1).where(complete)
    upper = calls.sum(axis=1).clip(upper=TIMESTEP_SECS).where(complete)
    zones_calling = calls.gt(0).sum(axis=1).where(complete)

    # Heating at the start of the interval: from system_mode, or, where that
    # is blank, from whether the thermostat was calling in the previous one.
    modes = _column(own, "system_mode", index)
    heating = modes.isin(HEATING_MODES) | (modes.isna() & _previous(calls).gt(0))
    heating_at_start = heating.any(axis=1)
    start = runtime.gt(0) & (~heating_at_start | _previous(runtime).eq(0))

    delivered, high_start = _cycle_seconds(
        runtime, start, unit.on_delay_secs, unit.high_fire_start_secs
    )
    stage_2 = 0.0
    if unit.staging == "thermostat":
        stage_2 = _column(own, "heat_stage_2_sec", index).max(axis=1).fillna(0.0)
    if unit.staging == "single":
        high = pd.Series(0.0, index=index).where(delivered.notna())
    else:
        high = np.minimum(high_start + stage_2, delivered)
    low = delivered - high

    to_kw = BTUH_TO_KW / TIMESTEP_SECS
    low_btuh = unit.stage_1_adjusted_output_btuh
    high_btuh = unit.stage_2_adjusted_output_btuh
    low_fire = (high * high_btuh + low * low_btuh) * to_kw
    if unit.staging in UNLOGGED_STAGING:
        high_fire = delivered * high_btuh * to_kw
    else:
        high_fire = low_fire
    return pd.DataFrame(
        {
            "runtime_secs": runtime,
            "runtime_upper_secs": upper,
            "zones_calling": zones_calling,
            "cycle_start": start,
            "delivered_secs": delivered,
            "high_fire_secs": high,
            "heat_low_fire_kw": low_fire,
            "heat_high_fire_kw": high_fire,
        },
        index=index,
    )


def _weather(house_id: int, index: pd.DatetimeIndex) -> tuple[pd.DataFrame, str]:
    """ERA5 weather on the thermostat timestamps, and a note on its coverage."""
    columns = list(WEATHER_COLUMNS)
    hourly = load_thermostat_weather(house_id)
    if hourly is None:
        return pd.DataFrame(np.nan, index=index, columns=columns), (
            f"House {house_id:05d} has no weather file in `data/weather/thermostat/`, "
            "so outdoor temperature, wind speed, and solar radiation are blank."
        )
    hourly = hourly.reindex(columns=columns)
    combined = hourly.reindex(hourly.index.union(index))
    # Between two hourly values there are 11 five-minute timestamps.
    filled = combined.interpolate(method="time", limit=11, limit_area="inside")
    weather = filled.reindex(index)
    covered = weather["outdoor_temp_c"].notna().mean()
    first, last = hourly.index.min(), hourly.index.max()
    note = (
        "Outdoor temperature, wind speed, and solar radiation are hourly ERA5 "
        f"weather (`data/weather/thermostat/house_{house_id:05d}.csv`), "
        "interpolated to the 5-minute timestamps."
    )
    if covered < 0.995:
        note += (
            f" The file covers {first:%Y-%m-%d} to {last:%Y-%m-%d}, {covered:.0%} "
            "of the thermostat record; outside it they are blank, so those "
            "intervals can't be used."
        )
    return weather, note


def _flag_windows(
    index: pd.DatetimeIndex, windows: pd.DataFrame, reason: str
) -> pd.Series:
    flag = pd.Series(False, index=index)
    for window in windows.loc[windows.reason.eq(reason)].itertuples():
        flag |= (index >= window.start) & (index < window.end)
    return flag


def _mean_if_complete(values: pd.DataFrame) -> pd.Series:
    return values.mean(axis=1).where(values.notna().all(axis=1))


def load_house(house_id: int) -> HouseData:
    """Every thermostat and heating unit of one house, as one 5-minute series.

    Raises ValueError if the house has no row in ``equipment.csv``.
    """
    rows = house_equipment(house_id)
    frames = {int(t): read_thermostat(house_id, int(t)) for t in rows.thermostat_id}
    index = frames[min(frames)].index
    for frame in frames.values():
        index = index.union(frame.index)
    index.name = "timestamp"

    units = _units(rows, frames)
    thermostats = _thermostats(rows, frames)
    unit_series = {
        int(unit.equipment_id): (
            _metered_unit_series(unit, frames, index)
            if unit.staging == "measured"
            else _unit_series(unit, frames, index)
        )
        for _, unit in units.iterrows()
    }

    def summed(column: str) -> pd.Series:
        values = pd.DataFrame({u: s[column] for u, s in unit_series.items()})
        return values.sum(axis=1, min_count=len(unit_series))

    gas = [u for u, s in unit_series.items() if "runtime_secs" in s.columns]
    runtime_frac = pd.Series(np.nan, index=index)
    if gas:
        runtime = pd.DataFrame({u: unit_series[u]["runtime_secs"] for u in gas})
        runtime_frac = runtime.sum(axis=1, min_count=len(gas)) / (
            TIMESTEP_SECS * len(gas)
        )

    indoor_f = pd.DataFrame(
        {
            t: (
                frames[t][column].reindex(index)
                if column in frames[t].columns
                else pd.Series(np.nan, index=index)
            )
            for t, column in zip(
                thermostats.thermostat_id, thermostats.indoor_column, strict=True
            )
        },
        index=index,
    )
    settings = _column(frames, "system_setting", index)
    heating_enabled = pd.Series(
        settings.isin(HEATING_SETTINGS).all(axis=1), dtype="boolean"
    ).mask(settings.isna().any(axis=1))
    cooling = _column(frames, "cool_stage_1_sec", index).max(axis=1) / TIMESTEP_SECS
    weather, weather_note = _weather(house_id, index)
    notes = [weather_note]
    windows = exclusion_windows(house_id)

    data = pd.DataFrame(
        {
            "heat_supplied_low_fire_kw": summed("heat_low_fire_kw"),
            "heat_supplied_high_fire_kw": summed("heat_high_fire_kw"),
            "runtime_frac": runtime_frac,
            "indoor_temp_c": fahrenheit_to_celsius(_mean_if_complete(indoor_f)),
            "heat_setpoint_c": fahrenheit_to_celsius(
                _mean_if_complete(_column(frames, "heat_setpoint_f", index))
            ),
            "outdoor_temp_c": weather["outdoor_temp_c"],
            "wind_speed_ms": weather["wind_speed_ms"],
            "solar_radiation_w_m2": weather["solar_radiation_w_m2"],
            "cooling_runtime_frac": cooling,
            "heating_enabled": heating_enabled,
            "exclude_heat": _flag_windows(index, windows, "heating_failure"),
            "exclude_indoor": _flag_windows(index, windows, "indoor_unrepresentative"),
        },
        index=index,
    )

    repeated = max(frame.attrs["repeated_hour_rows"] for frame in frames.values())
    if repeated:
        notes.append(
            f"The repeated hour at each November fall-back is dropped ({repeated} "
            "rows per thermostat): its two sets of readings share timestamps and "
            "can't be told apart."
        )
    for unit in units.itertuples():
        if unit.staging != "measured" and not unit.on_delay_from_specs:
            notes.append(
                f"Unit {unit.equipment_id} has no on-delay in `equipment.csv`, so "
                f"{DEFAULT_ON_DELAY_SECS:.0f} s is used."
            )
    return HouseData(
        house_id=house_id,
        data=data,
        units=units,
        thermostats=thermostats,
        unit_series=unit_series,
        notes=tuple(notes),
    )


def _thermostat_list(thermostats: tuple[int, ...]) -> str:
    numbers = [str(t) for t in thermostats]
    if len(numbers) == 1:
        return f"thermostat {numbers[0]}"
    if len(numbers) == 2:
        return f"thermostats {numbers[0]} and {numbers[1]}"
    return f"thermostats {', '.join(numbers[:-1])}, and {numbers[-1]}"


def describe_combination(house: HouseData) -> list[str]:
    """Markdown bullets stating how this house's series was built."""
    units = house.units
    lines = []
    for unit in units.itertuples():
        who = _thermostat_list(unit.thermostats)
        if unit.staging == "measured":
            lines.append(
                f"**Unit {unit.equipment_id}** is electric resistance heat, metered "
                "directly: heat supplied is the measured power, with no on-delay or "
                "staging to model."
            )
        elif len(unit.thermostats) == 1:
            lines.append(
                f"**Unit {unit.equipment_id}** is controlled by {who} alone. Its "
                "runtime is that thermostat's heating runtime."
            )
        else:
            lines.append(
                f"**Unit {unit.equipment_id}** is shared by {who}. It runs while any "
                "of them calls, so its runtime in each interval is the longest of "
                "their calls. That's exact when the calls overlap and a lower bound "
                "otherwise; the sum of the calls, capped at 300 s, is the upper "
                "bound."
            )
        if unit.high_fire_start_secs > 0:
            lines.append(
                f"Unit {unit.equipment_id} always runs on high fire for the first "
                f"{unit.high_fire_start_secs:.0f} s after its on-delay."
            )
    if len(units) > 1:
        lines.append(f"House heat supplied is the sum over the {len(units)} units.")
    if len(house.thermostats) > 1:
        lines.append(
            f"Indoor temperature and heating setpoint are the mean of the "
            f"{len(house.thermostats)} thermostats. An interval where any "
            "thermostat has no reading is left blank."
        )
    gas = units.loc[units.staging.ne("measured")]
    if not gas.empty:
        delays = ", ".join(
            f"{d:.0f} s" for d in gas.on_delay_secs.drop_duplicates().sort_values()
        )
        lines.append(
            f"The on-delay ({delays}) is taken once at the start of each heating "
            "cycle, not in every interval with runtime."
        )
        elevation = gas.elevation_ft.iloc[0]
        if gas.derate_factor.eq(1).all():
            lines.append(
                f"At {elevation:,.0f} ft, output is the rating (no altitude derate "
                "at or below 2,000 ft)."
            )
        else:
            factors = "; ".join(
                f"unit {unit.equipment_id} delivers {unit.derate_factor:.1%} of its "
                f"rated output, by rule `{unit.derate_rule}`"
                for unit in gas.itertuples()
            )
            lines.append(
                f"At {elevation:,.0f} ft, {factors} (see "
                "`context/altitude_derating.md`)."
            )
    lines.extend(house.notes)
    return lines


def _btuh(value: float) -> str:
    return f"{value:,.0f} BTU/h"


def heat_series_rule(unit: pd.Series) -> tuple[str, str]:
    """How one unit's runtime is valued in the low- and high-fire series."""
    low = unit.stage_1_adjusted_output_btuh
    high = unit.stage_2_adjusted_output_btuh
    if unit.staging == "measured":
        return "Measured power", "Measured power"
    if unit.staging == "single":
        return _btuh(low), _btuh(low)
    if unit.staging == "thermostat":
        logged = f"Logged stage 1 at {_btuh(low)}, stage 2 at {_btuh(high)}"
        return logged, logged
    start = ""
    if unit.high_fire_start_secs > 0:
        start = f" (high fire for the first {unit.high_fire_start_secs:.0f} s)"
    return f"All at low fire, {_btuh(low)}{start}", f"All at high fire, {_btuh(high)}"


def coldest_window(
    data: pd.DataFrame, days: int = 4, min_complete: float = 0.9
) -> tuple[pd.Timestamp, pd.Timestamp, bool]:
    """Start and end of the coldest ``days``-day stretch with nearly complete data.

    Each day must have heat supplied, indoor, and outdoor temperature in at
    least ``min_complete`` of its intervals. If no stretch qualifies, returns
    the first ``days`` days of the record. The flag says which it is.
    """
    needed = [*HEAT_SERIES.values(), "indoor_temp_c", "outdoor_temp_c"]
    complete = data[needed].notna().all(axis=1)
    daily_complete = complete.resample("D").sum() / INTERVALS_PER_DAY
    daily_outdoor = data["outdoor_temp_c"].resample("D").mean()
    usable = daily_complete.rolling(days).min().ge(min_complete)
    outdoor = daily_outdoor.rolling(days).mean().loc[usable]
    if outdoor.dropna().empty:
        start = data.index[0].normalize()
        return start, start + pd.Timedelta(days=days), False
    start = outdoor.idxmin() - pd.Timedelta(days=days - 1)
    return start, start + pd.Timedelta(days=days), True


def _series_identical(data: pd.DataFrame) -> bool:
    low, high = (data[column] for column in HEAT_SERIES.values())
    return bool(np.allclose(low, high, equal_nan=True))


def plot_window(
    data: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
    segments: pd.DataFrame | None = None,
    title: str | None = None,
) -> Figure:
    """Both heat-supply series above indoor, setpoint, and outdoor temperature.

    ``segments`` (with ``start``, ``end``, and ``dropped`` columns, as from
    ``utils.design_load.nightly_averages``) are shaded: complete nights in
    light grey, nights too short to use hatched.
    """
    window = data.loc[(data.index >= start) & (data.index < end)]
    figure, (heat_axis, temp_axis) = plt.subplots(
        2, 1, figsize=(WIDTH, 2 * PANEL_HEIGHT), sharex=True
    )
    if title:
        heat_axis.set_title(title)
    if segments is not None and not segments.empty:
        shown = segments.loc[(segments["end"] >= start) & (segments["start"] < end)]
        for row in shown.itertuples():
            used = row.dropped == ""
            for axis in (heat_axis, temp_axis):
                axis.axvspan(
                    row.start,
                    row.end,
                    facecolor=SPAN_COLOR if used else "none",
                    edgecolor=EXCLUDED_COLOR,
                    hatch=None if used else "//",
                    alpha=0.5,
                    linewidth=0,
                    zorder=0,
                )
    if _series_identical(window):
        heat_axis.step(
            window.index,
            window[HEAT_SERIES["low fire"]],
            where="post",
            color=HEAT_COLORS["low fire"],
            linewidth=DENSE_LINE_WIDTH,
        )
    else:
        for name, column in reversed(HEAT_SERIES.items()):
            heat_axis.step(
                window.index,
                window[column],
                where="post",
                color=HEAT_COLORS[name],
                linewidth=DENSE_LINE_WIDTH,
                label=HEAT_LABELS[name],
            )
        heat_axis.legend(loc="upper right")
    heat_axis.set_ylabel("Heat (kW)")
    heat_axis.set_ylim(bottom=0)

    temp_axis.plot(
        window.index,
        window["heat_setpoint_c"],
        color=SETPOINT_COLOR,
        label="Heating setpoint",
    )
    temp_axis.plot(
        window.index,
        window["indoor_temp_c"],
        color=INDOOR_TEMP_COLOR,
        label="Indoor",
    )
    temp_axis.plot(
        window.index,
        window["outdoor_temp_c"],
        color=OUTDOOR_TEMP_COLOR,
        label="Outdoor",
    )
    temp_axis.set_ylabel("Temperature (°C)")
    temp_axis.xaxis.set_major_locator(mdates.DayLocator())
    temp_axis.xaxis.set_minor_locator(mdates.HourLocator(byhour=12))
    temp_axis.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    temp_axis.set_xlim(start, end)
    temp_axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    figure.tight_layout()
    return figure


def daily_means(data: pd.DataFrame, min_complete: float = 0.9) -> pd.DataFrame:
    """Daily mean heat supplied (both series) and indoor-outdoor difference."""
    needed = [*HEAT_SERIES.values(), "indoor_temp_c", "outdoor_temp_c"]
    complete = data[needed].notna().all(axis=1)
    rows = data.loc[complete, needed]
    daily = rows.resample("D").mean()
    share = complete.resample("D").sum() / INTERVALS_PER_DAY
    daily = daily.loc[share.ge(min_complete)].dropna()
    daily["delta_temp_c"] = daily["indoor_temp_c"] - daily["outdoor_temp_c"]
    return daily


def plot_daily(daily: pd.DataFrame, title: str | None = None) -> Figure:
    """Daily mean heat supplied against daily mean indoor-outdoor difference."""
    figure, axis = plt.subplots(figsize=SQUARE)
    if title:
        axis.set_title(title)
    if _series_identical(daily):
        axis.scatter(
            daily["delta_temp_c"],
            daily[HEAT_SERIES["low fire"]],
            s=MARKER_SIZE,
            color=HEAT_COLORS["low fire"],
            alpha=MARKER_ALPHA,
        )
    else:
        for name, column in reversed(HEAT_SERIES.items()):
            axis.scatter(
                daily["delta_temp_c"],
                daily[column],
                s=MARKER_SIZE,
                color=HEAT_COLORS[name],
                alpha=MARKER_ALPHA,
                label=HEAT_LABELS[name],
            )
        axis.legend(loc="upper left")
    axis.set_xlabel("Daily mean indoor-outdoor ΔT (°C)")
    axis.set_ylabel("Daily mean heat supplied (kW)")
    axis.set_ylim(bottom=0)
    figure.tight_layout()
    return figure
