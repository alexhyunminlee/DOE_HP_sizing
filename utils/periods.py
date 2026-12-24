"""Houses analyzed separately before and after an envelope upgrade.

An ``envelope_upgrade`` window in the exclusion columns of
``data/metadata/design_load_settings.csv`` splits a house's record in two:
"before" is everything up to the window and "after" everything from its end.
Each period is analyzed on its own, and data inside the window are never used. A
house without such a window is one period, its whole record, with the name "".

Run as a script, it prints the house number and name of every "before" and
"after" period, one per line, for the ``just`` recipes.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

import pandas as pd

from utils.thermostat import exclusion_windows
from utils.utils import project_root

UPGRADE = "envelope_upgrade"
ONE_DAY = pd.Timedelta(days=1)


@dataclass(frozen=True)
class Period:
    """Part of a house's record.

    ``start`` is the first reading in it and ``end`` the first reading after it;
    None where the period runs to that end of the record.
    """

    house_id: int
    name: str = ""
    start: pd.Timestamp | None = None
    end: pd.Timestamp | None = None

    @property
    def label(self) -> str:
        """The zero-padded house number, e.g. "00001" or "00069 (before)"."""
        return f"{self.house_id:05d}" + (f" ({self.name})" if self.name else "")

    def describe(self) -> str:
        """The time covered, e.g. "before 2023-04-20" or "from 2024-03-25"."""
        parts = []
        if self.start is not None:
            parts.append(f"from {self.start:%Y-%m-%d}")
        if self.end is not None:
            parts.append(f"before {self.end:%Y-%m-%d}")
        return " and ".join(parts) or "the whole record"

    def _inside(self, first: pd.Series, after_last: pd.Series) -> pd.Series:
        """Whether spans from ``first`` up to ``after_last`` lie in the period."""
        inside = pd.Series(True, index=first.index)
        if self.start is not None:
            inside &= first >= self.start
        if self.end is not None:
            inside &= after_last <= self.end
        return inside

    def clip(self, data: pd.DataFrame) -> pd.DataFrame:
        """The rows of ``data``, indexed by local timestamp, in the period."""
        times = data.index.to_series().reset_index(drop=True)
        # A reading at ``end`` is outside, so its span ends just after it.
        return data.loc[self._inside(times, times + pd.Timedelta(1)).to_numpy()]

    def clip_bill(self, bill: pd.DataFrame) -> pd.DataFrame:
        """The billing periods that lie entirely in the period."""
        first = pd.to_datetime(bill["start_date"])
        after_last = pd.to_datetime(bill["end_date"]) + ONE_DAY
        return bill.loc[self._inside(first, after_last)]

    def clip_windows(self, windows: pd.DataFrame) -> pd.DataFrame:
        """The exclusion windows that lie in the period."""
        return windows.loc[self._inside(windows["start"], windows["end"])]


def house_periods(house_id: int) -> list[Period]:
    """The "before" and "after" of a house with an upgrade, else its whole record.

    Raises ValueError if the house has more than one ``envelope_upgrade`` window.
    """
    windows = exclusion_windows(house_id)
    upgrades = windows.loc[windows["reason"].eq(UPGRADE)]
    if upgrades.empty:
        return [Period(house_id)]
    if len(upgrades) > 1:
        message = f"House {house_id} has more than one {UPGRADE} window."
        raise ValueError(message)
    upgrade = upgrades.iloc[0]
    return [
        Period(house_id, "before", end=upgrade["start"]),
        Period(house_id, "after", start=upgrade["end"]),
    ]


def house_period(house_id: int, name: str = "") -> Period:
    """One period of a house, by name ("" for a house without an upgrade).

    Raises ValueError if the house has no period of that name, so a house with
    an upgrade is never analyzed as one.
    """
    periods = {period.name: period for period in house_periods(house_id)}
    if name in periods:
        return periods[name]
    if "" in periods:
        message = f"House {house_id} has no separate periods."
    else:
        message = f"House {house_id} needs a period: {' or '.join(periods)}."
    raise ValueError(message)


def take_option(arguments: list[str], name: str) -> tuple[str, list[str]]:
    """The value after ``name`` in ``arguments`` ("" if absent), and the rest."""
    if name not in arguments:
        return "", arguments
    position = arguments.index(name)
    value = arguments[position + 1 : position + 2]
    if not value:
        sys.exit(f"{name} needs a value.")
    return value[0], arguments[:position] + arguments[position + 2 :]


def main() -> None:
    path = project_root() / "data" / "metadata" / "design_load_settings.csv"
    for house_id in pd.read_csv(path)["house_id"]:
        for period in house_periods(int(house_id)):
            if period.name:
                print(period.house_id, period.name)


if __name__ == "__main__":
    main()
