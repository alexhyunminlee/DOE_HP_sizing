"""Climate zones, state outlines, and house locations, from ``data/geo/``.

- ``ClimateZoneDataFiles.zip``: PNNL county climate zones (``ClimateZones.shp``),
  one polygon per county with its 2015 and 2021 IECC zone (``IECC15``,
  ``IECC21``), moisture regime, and Building America climate region.
- ``cb_2023_us_state_20m.zip``: Census 2023 cartographic boundary states, 1:20M.
- ``2023_Gaz_place_national.zip`` and ``2023_Gaz_cousubs_national.zip``: Census
  2023 Gazetteer of places and county subdivisions, with each one's internal
  point (``INTPTLAT``, ``INTPTLONG``).

A house is located at the internal point of the gazetteer entry for its survey
city and state (``survey.city``, ``survey.state``): the place whose name,
without its legal suffix ("city", "town", "village", "CDP", ...) and any
"(balance)", is the city (ignoring case),
or, if there is none, the county subdivision with that name. ``GAZETTEER_NAMES`` gives the
full gazetteer name for houses whose city matches neither.
"""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

from utils.utils import load_survey, project_root

GEO_DIR = project_root() / "data" / "geo"
CLIMATE_ZONES = GEO_DIR / "ClimateZoneDataFiles.zip"
STATES = GEO_DIR / "cb_2023_us_state_20m.zip"
GAZETTEER_FILES = (
    GEO_DIR / "2023_Gaz_place_national.zip",
    GEO_DIR / "2023_Gaz_cousubs_national.zip",
)

# States and territories outside the contiguous United States.
NON_CONTIGUOUS = ("Alaska", "Hawaii", "Puerto Rico")
NON_CONTIGUOUS_USPS = ("AK", "HI", "PR")

# Legal suffixes of gazetteer names, longest first.
_SUFFIXES = (
    "metropolitan government",
    "charter township",
    "township",
    "borough",
    "village",
    "city",
    "town",
    "CDP",
)

# Full gazetteer name of houses whose survey city matches no gazetteer entry.
GAZETTEER_NAMES = {
    21: "Pittsburgh city",
    29: "Boise City city",
    36: "Shelby charter township",
    48: "Nashville-Davidson metropolitan government (balance)",
}


def load_climate_zones(contiguous: bool = True) -> gpd.GeoDataFrame:
    """PNNL county climate zones; the contiguous United States by default."""
    zones = gpd.read_file(f"zip://{CLIMATE_ZONES}!ClimateZones.shp")
    if contiguous:
        zones = zones.loc[~zones.State.isin(NON_CONTIGUOUS)]
    return zones


def load_states(contiguous: bool = True) -> gpd.GeoDataFrame:
    """Census state outlines; the contiguous United States by default."""
    states = gpd.read_file(f"zip://{STATES}")
    if contiguous:
        states = states.loc[~states.STUSPS.isin(NON_CONTIGUOUS_USPS)]
    return states


def load_gazetteer() -> pd.DataFrame:
    """Places, then county subdivisions, one row per entry.

    Columns ``USPS``, ``NAME``, ``latitude``, ``longitude``, ``kind``
    (``place`` or ``county_subdivision``), and ``base_name`` (``NAME`` without
    its legal suffix and any "(balance)").
    """
    frames = []
    for kind, path in zip(
        ("place", "county_subdivision"), GAZETTEER_FILES, strict=True
    ):
        frame = pd.read_csv(path, sep="\t", dtype=str)
        frame.columns = frame.columns.str.strip()
        frame = frame[["USPS", "NAME", "INTPTLAT", "INTPTLONG"]]
        frames.append(frame.assign(kind=kind))
    gazetteer = pd.concat(frames, ignore_index=True)
    gazetteer["latitude"] = gazetteer.pop("INTPTLAT").astype(float)
    gazetteer["longitude"] = gazetteer.pop("INTPTLONG").astype(float)
    suffix = "|".join(_SUFFIXES)
    gazetteer["base_name"] = gazetteer.NAME.str.replace(
        rf" ({suffix})( \(balance\))?$", "", regex=True
    )
    return gazetteer


def house_locations() -> gpd.GeoDataFrame:
    """Each survey house's gazetteer point, indexed by house_id.

    Columns ``gazetteer_name``, ``latitude``, ``longitude``, and point
    geometry (EPSG:4269). A place is used before a county subdivision. Raises
    ValueError if a city matches no entry, or more than one entry of the same
    kind.
    """
    survey = load_survey()
    gazetteer = load_gazetteer()
    rows = {}
    for house_id, house in survey.iterrows():
        in_state = gazetteer.loc[gazetteer.USPS.eq(house["survey.state"])]
        if house_id in GAZETTEER_NAMES:
            match = in_state.loc[in_state.NAME.eq(GAZETTEER_NAMES[house_id])]
        else:
            match = in_state.loc[
                in_state.base_name.str.casefold().eq(
                    house["survey.city"].strip().casefold()
                )
            ]
        if match.empty:
            message = f"House {house_id}: city not in the gazetteer."
            raise ValueError(message)
        match = match.loc[match.kind.eq(match.kind.iloc[0])]
        if len(match) > 1:
            message = f"House {house_id}: {len(match)} gazetteer entries match."
            raise ValueError(message)
        first = match.iloc[0]
        rows[house_id] = {
            "gazetteer_name": first.NAME,
            "latitude": first.latitude,
            "longitude": first.longitude,
        }
    locations = pd.DataFrame.from_dict(rows, orient="index").rename_axis("house_id")
    return gpd.GeoDataFrame(
        locations,
        geometry=gpd.points_from_xy(locations.longitude, locations.latitude),
        crs="EPSG:4269",
    )


def house_climate_zones() -> pd.DataFrame:
    """Each house's county climate zone at its location, indexed by house_id.

    Columns ``iecc_2015`` and ``iecc_2021`` (zone number) and
    ``moisture_2021`` (A, B, or C).
    """
    zones = load_climate_zones()
    joined = gpd.sjoin(house_locations(), zones, how="left", predicate="within")
    return pd.DataFrame(
        {
            "iecc_2015": joined.IECC15.astype("Int64"),
            "iecc_2021": joined.IECC21.astype("Int64"),
            "moisture_2021": joined.Moisture21,
        }
    )
