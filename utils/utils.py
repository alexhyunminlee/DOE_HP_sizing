"""Helpers shared by the notebooks."""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

# Unit conversions.
BTUH_TO_KW = 0.000293071
KW_TO_BTUH = 1 / BTUH_TO_KW
SQFT_TO_M2 = 0.09290304


def first_complete_window(
    data: pd.DataFrame,
    duration: pd.Timedelta,
    step: pd.Timedelta,
    columns: list[str],
) -> pd.DataFrame | None:
    """Earliest slice spanning `duration` with no missing readings.

    Every `step` from the slice's first timestamp through one step before
    `duration` has elapsed must be present, and `columns` must be non-null
    there. Duplicate timestamps are ignored. Returns None when no slice
    qualifies, including when `duration` is shorter than one `step`.
    """
    if data.empty or duration < step:
        return None
    readings = int(duration // step)
    deduped = data.loc[~data.index.duplicated(keep="first")].sort_index()
    if len(deduped) < readings:
        return None
    index = deduped.index
    span = (readings - 1) * step
    starts = index[: len(index) - readings + 1]
    ends = index[readings - 1 :]
    span_ok = (ends - starts) == span
    filled = deduped[columns].notna().all(axis=1)
    filled_windows = filled.rolling(readings).sum().eq(readings).to_numpy()
    complete = np.asarray(span_ok) & filled_windows[readings - 1 :]
    if not complete.any():
        return None
    start = int(complete.argmax())
    return deduped.iloc[start : start + readings]


def contiguous_blocks(
    index: pd.DatetimeIndex, step: pd.Timedelta
) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Start and end of each run of timestamps spaced no more than `step` apart.

    The end of a block is extended by one step so a shaded span covers the
    last interval.
    """
    if index.empty:
        return []
    gaps = index.to_series().diff().fillna(pd.Timedelta(0))
    block_ids = (gaps > step).cumsum()
    return [
        (block.index[0], block.index[-1] + step)
        for _, block in index.to_series().groupby(block_ids)
    ]


def project_root() -> Path:
    """Directory that contains pyproject.toml.

    Quarto sometimes executes a notebook from the notebook's own folder, so
    this checks the working directory, QUARTO_PROJECT_DIR, and their parents.
    """
    starts = [Path.cwd()]
    if project_dir := os.environ.get("QUARTO_PROJECT_DIR"):
        starts.append(Path(project_dir))
    for start in starts:
        for candidate in [start, *start.parents]:
            if (candidate / "pyproject.toml").is_file():
                return candidate
    message = "Could not find the project root (pyproject.toml)."
    raise FileNotFoundError(message)


def load_survey() -> pd.DataFrame:
    """``data/metadata/survey.csv``, indexed by integer house_id."""
    return pd.read_csv(project_root() / "data" / "metadata" / "survey.csv").set_index(
        "house_id"
    )


def fahrenheit_to_celsius[T: (float, pd.Series)](temperature_f: T) -> T:
    return (temperature_f - 32) * 5 / 9


def celsius_to_fahrenheit[T: (float, pd.Series)](temperature_c: T) -> T:
    return temperature_c * 9 / 5 + 32


def thermostat_dir(house_id: int) -> Path:
    return project_root() / "data" / "thermostat" / f"house_{house_id:05d}"


def thermostat_csv_files(house_id: int) -> list[Path]:
    return sorted(
        path for path in thermostat_dir(house_id).glob("*.csv") if path.is_file()
    )


def utility_bill_dir(house_id: int) -> Path:
    return project_root() / "data" / "utility_bill" / f"house_{house_id:05d}"


def utility_bill_csv_files(house_id: int) -> list[Path]:
    return sorted(
        path for path in utility_bill_dir(house_id).glob("*.csv") if path.is_file()
    )


def bill_weather_path(house_id: int) -> Path:
    return (
        project_root()
        / "data"
        / "weather"
        / "utility_bill"
        / f"house_{house_id:05d}.csv"
    )


def load_bill_weather(house_id: int) -> pd.Series:
    """Hourly outdoor temperature (°C) from ``data/weather/utility_bill/house_#####.csv``.

    Indexed by local timestamp, with daylight saving; both copies of the
    November fall-back hour are kept.
    """
    path = bill_weather_path(house_id)
    if not path.is_file():
        message = f"No weather file at {path}"
        raise FileNotFoundError(message)
    weather = pd.read_csv(
        path, usecols=["timestamp", "outdoor_temp_c"], parse_dates=["timestamp"]
    )
    outdoor = pd.to_numeric(weather["outdoor_temp_c"], errors="coerce")
    series = pd.Series(
        outdoor.to_numpy(),
        index=pd.DatetimeIndex(weather.timestamp),
        name="outdoor_temp_c",
    )
    return series.dropna().sort_index()


def thermostat_weather_path(house_id: int) -> Path:
    return (
        project_root() / "data" / "weather" / "thermostat" / f"house_{house_id:05d}.csv"
    )


def load_thermostat_weather(house_id: int) -> pd.DataFrame | None:
    """Hourly ERA5 weather from ``data/weather/thermostat/house_#####.csv``.

    Indexed by local timestamp, with daylight saving, like the thermostat
    files. Both copies of the November fall-back hour are dropped, as in the
    thermostat data. Returns None if the house has no weather file.
    """
    path = thermostat_weather_path(house_id)
    if not path.is_file():
        return None
    weather = pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp")
    return weather.loc[~weather.index.duplicated(keep=False)].sort_index()


def load_utility_bill(path: Path) -> pd.DataFrame:
    """One utility-bill CSV, with billing dates parsed."""
    bill = pd.read_csv(path, parse_dates=["start_date", "end_date"])
    if "consumption_btu" not in bill.columns:
        message = f"{path.name} has no consumption_btu column."
        raise ValueError(message)
    return bill.sort_values("end_date").reset_index(drop=True)


def load_thermostat(path: Path, timestep_secs: float) -> pd.DataFrame:
    """One thermostat CSV, with temperatures in Celsius and a runtime fraction.

    The runtime fraction is seconds the heat stage ran divided by the length of
    one timestep. A column the file lacks is blank.
    """
    columns = [
        "timestamp",
        "indoor_temp_f",
        "outdoor_temp_f",
        "heat_setpoint_f",
        "heat_stage_1_sec",
    ]
    thermostat = pd.read_csv(path, parse_dates=["timestamp"]).reindex(columns=columns)
    return pd.DataFrame(
        {
            "indoor_temp_c": fahrenheit_to_celsius(
                thermostat["indoor_temp_f"]
            ).to_numpy(),
            "outdoor_temp_c": fahrenheit_to_celsius(
                thermostat["outdoor_temp_f"]
            ).to_numpy(),
            "heat_setpoint_c": fahrenheit_to_celsius(
                thermostat["heat_setpoint_f"]
            ).to_numpy(),
            "runtime_fraction": (
                thermostat["heat_stage_1_sec"] / timestep_secs
            ).to_numpy(),
        },
        index=pd.DatetimeIndex(thermostat["timestamp"], name="timestamp"),
    )


def save_caption(figure_path: Path, caption: str) -> None:
    r"""Save a figure's caption as a LaTeX command in ``captions.tex`` beside it.

    The command is named after the file: ``climate_zone_map.png`` gives
    ``\ClimateZoneMapCaption``. ``caption`` is LaTeX, so ``%``, ``&``, ``#``,
    and ``_`` in text need a backslash. The file has one line per figure; the
    figure's old line is replaced.
    """
    command = figure_path.stem.title().replace("_", "") + "Caption"
    if not re.fullmatch("[A-Za-z]+", command):
        raise ValueError(f"LaTeX command names have only letters: {command}")
    if re.search(r"(?<!\\)%", caption):
        raise ValueError(f"write % as \\% in the caption of {figure_path.name}")
    path = figure_path.with_name("captions.tex")
    old = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    start = rf"\newcommand{{\{command}}}"
    lines = [line for line in old if not line.startswith(start)]
    lines.append(f"{start}{{{' '.join(caption.split())}}}")
    path.write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")
    print(f"Saved the caption \\{command} in {path.relative_to(project_root())}")


def markdown_table(
    rows: list[list[str]],
    header: list[str],
    caption: str | None = None,
    label: str | None = None,
    widths: list[int] | None = None,
    align: str | None = None,
) -> str:
    """Pipe-delimited table for printing into a Quarto document.

    Typst output drops the caption unless the table also has a unique label,
    e.g. "tbl-fit-1".

    - ``widths``: relative column widths, e.g. ``[1, 4, 2]``. Without them,
      a table with long rows gets equal-width columns.
    - ``align``: one letter per column, ``l``, ``c``, or ``r``, e.g. ``"lcr"``.
    """
    widths = widths or [1] * len(header)
    align = align or "d" * len(header)
    separators = []
    for width, side in zip(widths, align, strict=True):
        dashes = "-" * (3 * width)
        separators.append(
            {"l": f":{dashes}", "r": f"{dashes}:", "c": f":{dashes}:"}.get(side, dashes)
        )
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separators) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    if caption:
        lines.extend(["", f": {caption}" + (f" {{#{label}}}" if label else "")])
    return "\n".join(lines)


def r_squared(predicted: np.ndarray, observed: np.ndarray) -> float:
    residual_sum = float(np.sum((observed - predicted) ** 2))
    total_sum = float(np.sum((observed - observed.mean()) ** 2))
    return 1 - residual_sum / total_sum
