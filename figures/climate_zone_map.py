"""Map of the 2021 IECC climate zones with each house's location marked.

Saves ``output/figures/climate_zone_map.png``. Run with
``just climate-zone-map``. Text is in Times New Roman. Base-map tiles are
downloaded from Esri when the script runs.

The contiguous United States in Web Mercator (EPSG:3857), counties merged by
their 2021 IECC zone number (``IECC21``), with thin white state borders, over
the Esri World Light Gray Canvas base map. Each house is a pin at its survey
city (``utils.location.house_locations``); houses in the same city share a
pin. Cities in ``CITY_LABELS`` are grey dots with labels placed where they
cover the fewest pins. The legend is in added space east of the map.

The caption is for this map and ``climate_zone_pie.png`` side by side in one
figure.
"""

from __future__ import annotations

import contextily
import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib import patheffects
from matplotlib.patches import Patch
from matplotlib.transforms import Bbox

from utils.location import (
    house_climate_zones,
    house_locations,
    load_climate_zones,
    load_states,
)
from utils.style import (
    CLIMATE_ZONE_COLORS,
    MAP_LABEL_COLOR,
    PAPER_FONT,
    PIN_COLOR,
    PIN_SIZE,
    TICK_SIZE,
    apply_style,
)
from utils.utils import project_root, save_caption

OUTPUT = project_root() / "output" / "figures" / "climate_zone_map.png"
MAP_CRS = "EPSG:3857"
FIGURE_SIZE = (16, 7)
PIN_HEIGHT_FRACTION = 0.035  # stem length, as a fraction of the map's height
STATE_BORDER_WIDTH = 0.6
LEGEND_ROOM_FRACTION = 0.17  # added east of the map, as a fraction of its width
# Esri Light Gray Canvas base (land, water, borders, and country and water
# labels), under the zones.
BASEMAP = contextily.providers.Esri.WorldGrayCanvas
BASEMAP_ZOOM = 5  # tile zoom level
ATTRIBUTION_SIZE = 10

# Map labels: (text, latitude, longitude), drawn over the zones.
CITY_LABELS = (
    ("Vancouver", 49.28, -123.12),
    ("Seattle", 47.61, -122.33),
    ("San Francisco", 37.77, -122.42),
    ("Los Angeles", 34.05, -118.24),
    ("Denver", 39.74, -104.99),
    ("Dallas", 32.78, -96.80),
    ("Houston", 29.76, -95.37),
    ("St. Louis", 38.63, -90.20),
    ("Chicago", 41.88, -87.63),
    ("Detroit", 42.33, -83.05),
    ("Toronto", 43.65, -79.38),
    ("Ottawa", 45.42, -75.70),
    ("Boston", 42.36, -71.06),
    ("New York", 40.71, -74.01),
    ("Philadelphia", 39.95, -75.17),
    ("Washington", 38.91, -77.04),
    ("Atlanta", 33.75, -84.39),
    ("Miami", 25.76, -80.19),
    ("Monterrey", 25.69, -100.32),
)
COUNTRY_LABELS = (("U N I T E D   S T A T E S", 37.4, -97.6),)
MAP_LABEL_SIZE = 16  # city labels
COUNTRY_LABEL_SIZE = 18
HALO_WIDTH = 3  # white outline of the labels
CITY_DOT_SIZE = 25  # marker area (points²) at each labelled city
# Candidate city-label positions: (dx, dy) in points from the city on a grid
# with LABEL_STEP spacing out to LABEL_REACH, nearest first, below before
# beside before above. The label is aligned on the side facing the city.
LABEL_STEP = 3
LABEL_REACH = 24


def _alignment(offset: int, low: str, middle: str, high: str) -> str:
    return low if offset > 0 else high if offset < 0 else middle


LABEL_OFFSETS = tuple(
    (
        dx,
        dy,
        _alignment(dx, "left", "center", "right"),
        _alignment(dy, "bottom", "center", "top"),
    )
    for dx, dy in sorted(
        (
            (dx, dy)
            for dx in range(-LABEL_REACH, LABEL_REACH + 1, LABEL_STEP)
            for dy in range(-LABEL_REACH, LABEL_REACH + 1, LABEL_STEP)
            if (dx, dy) != (0, 0)
        ),
        key=lambda offset: (offset[0] ** 2 + offset[1] ** 2, offset[1], abs(offset[0])),
    )
)
LABEL_PAD = 2  # points kept clear around pins


def _overlap(box: Bbox, others: list[Bbox]) -> float:
    """Total area (display units) that ``box`` shares with ``others``."""
    area = 0.0
    for other in others:
        width = min(box.x1, other.x1) - max(box.x0, other.x0)
        height = min(box.y1, other.y1) - max(box.y0, other.y0)
        if width > 0 and height > 0:
            area += width * height
    return area


def add_labels(axis, pins: gpd.GeoDataFrame, stem: float, legend) -> None:
    """Write the country label, and a dot and label for each city.

    The country label is centred on its point. Each city label is tried at the
    offsets in ``LABEL_OFFSETS`` around its point and kept at the one that
    overlaps the least area of pins, city dots, the legend, and labels
    already placed
    (the first such offset on ties).
    """
    figure = axis.figure
    figure.canvas.draw()  # applies the equal aspect before measuring
    renderer = figure.canvas.get_renderer()
    to_display = axis.transData.transform
    pin_radius = ((PIN_SIZE**0.5) / 2 + LABEL_PAD) * figure.dpi / 72
    obstacles = [legend.get_window_extent(renderer)]
    for point in pins.geometry:
        (x_base, y_base), (_, y_head) = to_display(
            [(point.x, point.y), (point.x, point.y + stem)]
        )
        obstacles.append(
            Bbox(
                [
                    [x_base - pin_radius, y_base - pin_radius],
                    [x_base + pin_radius, y_head + pin_radius],
                ]
            )
        )
    axis_box = axis.get_window_extent(renderer)
    halo = [patheffects.withStroke(linewidth=HALO_WIDTH, foreground="white")]
    style = {
        "color": MAP_LABEL_COLOR,
        "path_effects": halo,
        "zorder": 3,
    }

    def points(labels):
        names, latitudes, longitudes = zip(*labels, strict=True)
        projected = gpd.GeoSeries(
            gpd.points_from_xy(longitudes, latitudes), crs="EPSG:4326"
        ).to_crs(MAP_CRS)
        return zip(names, projected, strict=True)

    for name, point in points(COUNTRY_LABELS):
        text = axis.text(
            point.x,
            point.y,
            name,
            fontsize=COUNTRY_LABEL_SIZE,
            horizontalalignment="center",
            verticalalignment="center",
            **style,
        )
        obstacles.append(text.get_window_extent(renderer))

    cities = list(points(CITY_LABELS))
    axis.scatter(
        [point.x for _, point in cities],
        [point.y for _, point in cities],
        s=CITY_DOT_SIZE,
        color=MAP_LABEL_COLOR,
        edgecolor="white",
        linewidth=0.8,
        zorder=3.5,  # above the labels' halos
    )
    dot_radius = ((CITY_DOT_SIZE**0.5) / 2 + LABEL_PAD) * figure.dpi / 72
    dots = []
    for _, point in cities:
        x, y = to_display((point.x, point.y))
        dots.append(
            Bbox([[x - dot_radius, y - dot_radius], [x + dot_radius, y + dot_radius]])
        )

    for index, (name, point) in enumerate(cities):
        others = obstacles + dots[:index] + dots[index + 1 :]
        best = None
        for dx, dy, horizontal, vertical in LABEL_OFFSETS:
            text = axis.annotate(
                name,
                (point.x, point.y),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=MAP_LABEL_SIZE,
                horizontalalignment=horizontal,
                verticalalignment=vertical,
                **style,
            )
            box = text.get_window_extent(renderer)
            outside = box.width * box.height - _overlap(box, [axis_box])
            score = _overlap(box, others) + outside
            if best is None or score < best[0]:
                if best is not None:
                    best[1].remove()
                best = (score, text, box)
            else:
                text.remove()
            if score == 0:
                break
        obstacles.append(best[2])


def main() -> None:
    zones = load_climate_zones().to_crs(MAP_CRS)
    zones = zones.dissolve(by="IECC21").reset_index()
    states = load_states().to_crs(MAP_CRS)
    houses = house_locations().to_crs(MAP_CRS)
    pins = houses.drop_duplicates("gazetteer_name")

    apply_style()
    matplotlib.rcParams["font.family"] = PAPER_FONT
    figure, axis = plt.subplots(figsize=FIGURE_SIZE)
    for zone, color in CLIMATE_ZONE_COLORS.items():
        zones.loc[zones.IECC21.eq(zone)].plot(ax=axis, color=color, linewidth=0)
    states.boundary.plot(ax=axis, color="white", linewidth=STATE_BORDER_WIDTH)

    # Room east of the map for the legend.
    x_low, x_high = axis.get_xlim()
    axis.set_xlim(x_low, x_high + (x_high - x_low) * LEGEND_ROOM_FRACTION)
    contextily.add_basemap(
        axis,
        crs=MAP_CRS,
        source=BASEMAP,
        attribution=BASEMAP.attribution,
        attribution_size=ATTRIBUTION_SIZE,
        zoom=BASEMAP_ZOOM,
        zorder=0,
    )
    y_low, y_high = axis.get_ylim()
    stem = (y_high - y_low) * PIN_HEIGHT_FRACTION
    for point in pins.geometry:
        axis.plot(
            [point.x, point.x],
            [point.y, point.y + stem],
            color="black",
            linewidth=2,
            zorder=4,
            solid_capstyle="round",
        )
    axis.scatter(
        pins.geometry.x,
        pins.geometry.y + stem,
        s=PIN_SIZE,
        color=PIN_COLOR,
        edgecolor="black",
        linewidth=1,
        zorder=5,
    )
    legend = axis.legend(
        handles=[
            Patch(facecolor=color, label=f"Zone {zone}")
            for zone, color in CLIMATE_ZONE_COLORS.items()
        ],
        loc="lower right",
        fontsize=TICK_SIZE,
    )
    axis.set_axis_off()
    figure.tight_layout()

    add_labels(axis, pins, stem, legend)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT)
    plt.close(figure)
    save_caption(
        OUTPUT,
        f"The {len(houses)} participating houses span five United States climate "
        "zones. The majority are in zone five, a cold climate.",
    )

    per_zone = house_climate_zones().iecc_2021.value_counts().sort_index()
    print(
        f"{len(houses)} houses at {len(pins)} pins. Houses per zone: "
        + ", ".join(f"{zone}: {n}" for zone, n in per_zone.items())
    )
    print(f"Saved {OUTPUT.relative_to(project_root())}")


if __name__ == "__main__":
    main()
