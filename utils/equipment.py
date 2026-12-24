"""Heating equipment specs and output capacity adjusted for altitude.

``data/equipment/equipment.csv`` holds rated (nameplate) values only. The output a
furnace delivers at a house's elevation is computed here, at analysis time, from
the manufacturer's altitude rule. Each rule and its source is documented in
``context/altitude_derating.md``.

Gas ratings are certified for elevations up to 2,000 ft, so every rule returns
1.0 at or below 2,000 ft.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Literal

import pandas as pd

from utils.utils import load_survey, project_root

RATED_UP_TO_FT = 2000.0

# ``heating_type`` values that burn gas and get an altitude rule.
FUEL_FIRED_HEATING_TYPES = ("natural_gas_furnace", "propane_furnace")

Method = Literal["linear", "natural", "manifold"]


@dataclass(frozen=True)
class DerateRule:
    """How one manufacturer/model family loses input at altitude.

    - ``linear``: input falls ``pct_per_1000_ft`` percent for each 1,000 ft
      above sea level.
    - ``natural``: no adjustment is made; input falls only because gas and air
      are less dense at altitude (see ``natural_derate_factor``).
    - ``manifold``: the installer lowers the manifold pressure by altitude band;
      input scales with the square root of the pressure, on top of the natural
      derate.

    Above ``max_elevation_ft`` the documented rule no longer applies (a kit or
    orifice change is required) and the default rule is used instead.
    """

    name: str
    manufacturers: tuple[str, ...]
    model_pattern: str
    method: Method
    source: str
    pct_per_1000_ft: float = 0.0
    max_elevation_ft: float | None = None
    # For "manifold": input size (e.g. "110") -> ((band upper limit ft, in. w.c.), ...).
    manifold_in_wc: dict[str, tuple[tuple[float, float], ...]] = field(
        default_factory=dict
    )
    sea_level_manifold_in_wc: float = 3.5

    def matches(self, manufacturer: str, model_number: str) -> bool:
        brand = manufacturer.strip().lower()
        return brand in self.manufacturers and bool(
            re.match(self.model_pattern, model_number.strip(), re.IGNORECASE)
        )


_LENNOX_ML180_BANDS = {
    "030": ((4500, 3.2), (7500, 3.0)),
    "045": ((4500, 3.2), (7500, 3.0)),
    "070": ((4500, 3.2), (7500, 2.8)),
    "090": ((4500, 3.2), (7500, 2.7)),
    "110": ((4500, 3.5), (7500, 3.0)),
    "135": ((4500, 3.5), (7500, 2.9)),
}

DEFAULT_RULE = DerateRule(
    name="nfpa54_4pct",
    manufacturers=(),
    model_pattern=r".*",
    method="linear",
    pct_per_1000_ft=4.0,
    source="National Fuel Gas Code (NFPA 54 / ANSI Z223.1) rule as cited in "
    "Carrier, Payne, Trane, and York literature",
)

DERATE_RULES: tuple[DerateRule, ...] = (
    DerateRule(
        name="carrier_59sc5_2pct",
        manufacturers=("carrier",),
        model_pattern=r"59SC5",
        method="linear",
        pct_per_1000_ft=2.0,
        source="Carrier 59SC5B Installation Instructions, Adjustments (p. 54)",
    ),
    DerateRule(
        name="trane_uh1_dh1_4pct",
        manufacturers=("trane", "american standard"),
        model_pattern=r"[AT][UD]H1",
        method="linear",
        pct_per_1000_ft=4.0,
        source="Trane/American Standard Installer's Guide 18-CD29D1-9, "
        "High Altitude Derate (p. 34)",
    ),
    DerateRule(
        name="payne_pg8m_4pct",
        manufacturers=("payne",),
        model_pattern=r"PG8M",
        method="linear",
        pct_per_1000_ft=4.0,
        source="Payne PG8M product specification sheet (SS-PG8M), ratings footnote",
    ),
    DerateRule(
        name="york_pcg6_4pct",
        manufacturers=("york",),
        model_pattern=r"PCG6",
        method="linear",
        pct_per_1000_ft=4.0,
        source="York PCG6 installation manual 5285473-UIM-E-1217, Table 9 note",
    ),
    DerateRule(
        name="rheem_r96v_4pct",
        manufacturers=("rheem",),
        model_pattern=r"R96V",
        method="linear",
        pct_per_1000_ft=4.0,
        source="Rheem product manager in ACHR News (2017-11-27); "
        "R96V installation manual not read",
    ),
    DerateRule(
        name="lennox_ml180_manifold",
        manufacturers=("lennox",),
        model_pattern=r"ML180",
        method="manifold",
        max_elevation_ft=7500,
        manifold_in_wc=_LENNOX_ML180_BANDS,
        source="Lennox ML180UHE(K) and ML180UHVK installation instructions "
        "(2025), manifold pressure tables",
    ),
    DerateRule(
        name="lennox_g60uh_natural",
        manufacturers=("lennox",),
        model_pattern=r"G60UH",
        method="natural",
        max_elevation_ft=7500,
        source="Lennox G60UH installation instructions 506176-01, Table 13",
    ),
    DerateRule(
        name="goodman_gpg_natural",
        manufacturers=("goodman", "daikin", "amana"),
        model_pattern=r"[AG]PG1[34]",
        method="natural",
        max_elevation_ft=7000,
        source="Goodman A/GPG13 M-series installation instructions, "
        "High Altitude Derate (p. 6)",
    ),
)


def pressure_ratio(elevation_ft: float) -> float:
    """Standard-atmosphere pressure at ``elevation_ft`` relative to sea level."""
    return (1 - 6.8756e-6 * elevation_ft) ** 5.2559


def natural_derate_factor(elevation_ft: float) -> float:
    """Input at altitude relative to sea level with no adjustment made.

    At a fixed orifice and manifold pressure, the mass of gas through the
    orifice scales with the square root of gas density, and so does the heat
    input. Gas density scales with local air pressure.
    """
    return math.sqrt(pressure_ratio(elevation_ft))


def derate_rule(manufacturer: str, model_number: str) -> DerateRule:
    """The altitude rule for a manufacturer and model, or the default rule."""
    for rule in DERATE_RULES:
        if rule.matches(manufacturer, model_number):
            return rule
    return DEFAULT_RULE


def _manifold_factor(rule: DerateRule, model_number: str, elevation_ft: float) -> float:
    size = re.search(r"ML180\w{2}(\d{3})", model_number.upper())
    if size is None or size.group(1) not in rule.manifold_in_wc:
        message = f"No manifold table for input size in {model_number!r}."
        raise ValueError(message)
    for upper_ft, pressure in rule.manifold_in_wc[size.group(1)]:
        if elevation_ft <= upper_ft:
            return math.sqrt(
                pressure / rule.sea_level_manifold_in_wc
            ) * natural_derate_factor(elevation_ft)
    message = f"{elevation_ft} ft is outside the manifold table for {model_number!r}."
    raise ValueError(message)


def altitude_derate_factor(
    manufacturer: str, model_number: str, elevation_ft: float
) -> float:
    """Fraction of rated input (and output) delivered at ``elevation_ft``.

    Returns 1.0 at or below 2,000 ft. Above a rule's documented range, the
    default 4%-per-1,000-ft rule is used.
    """
    if elevation_ft <= RATED_UP_TO_FT:
        return 1.0
    rule = derate_rule(manufacturer, model_number)
    if rule.max_elevation_ft is not None and elevation_ft > rule.max_elevation_ft:
        rule = DEFAULT_RULE
    if rule.method == "linear":
        return 1 - rule.pct_per_1000_ft / 100 * elevation_ft / 1000
    if rule.method == "natural":
        return natural_derate_factor(elevation_ft)
    return _manifold_factor(rule, model_number, elevation_ft)


def adjusted_output_btuh(
    output_btuh: float, manufacturer: str, model_number: str, elevation_ft: float
) -> float:
    """Rated output scaled to the house's elevation."""
    return output_btuh * altitude_derate_factor(
        manufacturer, model_number, elevation_ft
    )


def load_elevation() -> pd.Series:
    """Elevation of each house's city in feet, indexed by integer house_id.

    From the ``elevation_ft`` column of ``data/metadata/survey.csv``.
    """
    return load_survey().elevation_ft


def load_equipment() -> pd.DataFrame:
    """equipment.csv with elevation, the altitude rule, and adjusted outputs.

    Adds ``elevation_ft``, ``derate_rule``, ``derate_factor``,
    ``stage_1_adjusted_output_btuh``, and ``stage_2_adjusted_output_btuh``.
    Electric-resistance rows get no factor.
    """
    path = project_root() / "data" / "equipment" / "equipment.csv"
    equipment = pd.read_csv(path)
    equipment["elevation_ft"] = equipment.house_id.map(load_elevation())
    gas = equipment.heating_type.isin(FUEL_FIRED_HEATING_TYPES)
    equipment["derate_rule"] = pd.Series(pd.NA, index=equipment.index, dtype="string")
    equipment["derate_factor"] = float("nan")
    for i, row in equipment[gas].iterrows():
        equipment.loc[i, "derate_rule"] = derate_rule(
            row.manufacturer, row.model_number
        ).name
        equipment.loc[i, "derate_factor"] = altitude_derate_factor(
            row.manufacturer, row.model_number, row.elevation_ft
        )
    for stage in ("stage_1", "stage_2"):
        equipment[f"{stage}_adjusted_output_btuh"] = (
            equipment[f"{stage}_output_btuh"] * equipment.derate_factor
        )
    return equipment


def equipment_efficiency(house_id: int) -> float:
    """Heat delivered per unit of fuel energy for one house's equipment.

    For each fuel-fired unit, the mean of its rated AFUE and its rated output
    divided by its rated input, with outputs and inputs summed over the firing
    stages. A unit without a rated AFUE (house 00003) gets output divided by
    input. A house with several units gets their mean, weighted by rated input.
    Raises ValueError if the house has no fuel-fired unit.
    """
    units = house_equipment(house_id).drop_duplicates("equipment_id")
    units = units.loc[units.heating_type.isin(FUEL_FIRED_HEATING_TYPES)]
    if units.empty:
        message = f"House {house_id:05d} has no fuel-fired heating equipment."
        raise ValueError(message)
    outputs = units[["stage_1_output_btuh", "stage_2_output_btuh"]].sum(axis=1)
    inputs = units[["stage_1_input_btuh", "stage_2_input_btuh"]].sum(axis=1)
    ratio = outputs / inputs
    efficiency = (units["rated_afue"].fillna(ratio) + ratio) / 2
    return float((efficiency * inputs).sum() / inputs.sum())


def house_equipment(house_id: int) -> pd.DataFrame:
    """``load_equipment()`` rows for one house: one per thermostat.

    Raises ValueError if the house has no row in ``equipment.csv``.
    """
    equipment = load_equipment()
    rows = equipment.loc[equipment.house_id.eq(house_id)].reset_index(drop=True)
    if rows.empty:
        message = f"House {house_id:05d} has no row in data/equipment/equipment.csv."
        raise ValueError(message)
    return rows
