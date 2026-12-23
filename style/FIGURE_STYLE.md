# Figure style

Every figure in this repo follows this standard. `utils/style.py` implements
it: call `apply_style()` before plotting, and take sizes, colors, and helpers
from that module instead of writing values by hand.

## Size and export

| Figure                                     | Size (inches)                   |
| ------------------------------------------ | ------------------------------- |
| x–y scatter, with or without a fitted line | 10 × 10 (`SQUARE`)              |
| Two x–y scatters side by side              | 20 × 10 (`SQUARE_PAIR`)         |
| Histogram, line plot, time series          | 10 × 6 (`WIDE`)                 |
| Design-load fit                            | 12 × 8 (`DESIGN_FIT`)           |
| Thermostat data selection                  | 12 × 8 (`DATA_SELECTION`)       |
| Bill balance point                         | 15 × 9 (`BILL_FIT`)             |
| Stacked panels                             | 10 wide, 5 per panel            |
| One horizontal bar per item                | 10 wide, 0.75 per bar, plus 2.5 |

Image files are saved at 300 dpi with `bbox_inches="tight"`. The PDF
reports embed figures as vector graphics.

## Text

- Font: Times. TeX Gyre Termes (in `style/fonts/`), then Times New Roman. Math in
  STIX.
- Sizes: axis labels 30 pt, tick labels 25 pt, titles 30 pt, histogram
  statistics boxes 25 pt, everything else (legends, other statistics boxes,
  labels on marks) 20 pt.
- Axis labels: quantity, then unit in parentheses, in sentence case, e.g.
  `Heat supply (kW)`. At most about 25 characters on a 6-inch axis and 45 on
  a 10-inch axis.
- Titles only where a report has to name what the figure shows, such as the
  house number.
- Text is black. Color identifies marks, not text.
- A label on top of data sits on a white backing at alpha 0.8
  (`LABEL_BACKING`).

## Axes

- No top or right spine, except for a secondary y-axis.
- Grid on both axes at alpha 0.3, behind the data. On a categorical axis, grid
  only the value axis.
- When both axes show the same quantity: equal aspect, equal limits from 0,
  and a black dashed 1:1 line.
- Dates: one tick per day, labeled `Jan 20`, with minor ticks at noon.

## Marks

| Mark                                     | Style                                             |
| ---------------------------------------- | ------------------------------------------------- |
| Scatter points                           | size 50, alpha 0.6                                |
| Points left out of a fit                 | grey, hollow                                      |
| Lines                                    | width 2; width 1 for 5-minute series              |
| Fitted line                              | red, width 2                                      |
| Second piece of the same fit             | red, dotted                                       |
| Prediction or confidence band            | color of its line, alpha 0.2                      |
| Reference lines (1:1, thresholds)        | black, dashed, width 2                            |
| Interval at one x value                  | vertical line with caps, width 4, alpha 0.7       |
| Bars and histogram bins                  | alpha 0.7, black edge                             |
| One highlighted value                    | marker size 150, black edge                       |
| Statistics (fit equation, R², n, counts) | 20 pt in a wheat box, alpha 0.8, in a free corner |

## Colors

Matplotlib named colors, and hex codes for the funnel. Series take colors in
this order: blue, orange, red, purple, seagreen.

| Color        | Use                                                                                            |
| ------------ | ---------------------------------------------------------------------------------------------- |
| blue         | Primary data: points a fit uses, indoor temperature                                            |
| orange       | Second series: low-fire heat supply (or both series when they are identical), design condition |
| red          | Fitted lines, medians, heating setpoint                                                        |
| purple       | Fourth series: high-fire heat supply                                                           |
| seagreen     | Outdoor temperature                                                                            |
| black        | Reference lines, outlines, outlier crosses                                                     |
| grey         | Data left out of a fit                                                                         |
| lightskyblue | Histogram bins                                                                                 |
| wheat        | Statistics boxes, box-plot boxes                                                               |
| lightgrey    | Shaded time spans                                                                              |
| mistyrose    | Night windows                                                                                  |
| #e6b209      | Funnel bars; connectors in the same color at alpha 0.5                                         |
| #2a3f5f      | Funnel stage labels                                                                            |

Colors in the same figure differ by at least ΔE 8 (OKLab × 100) under
simulated protanopia, deuteranopia, and tritanopia. Seagreen and grey fall
below that, so they never mark two series in the same figure.

## Legends

- 20 pt, framed, inside the axes in a corner free of data. When no corner is
  free, below the axes, centered.
- Only with two or more series. A single series is named by its axis label or
  title.

## Plot types

- **Histogram** (`plot_histogram`): 15 bins spanning the data's range, bar
  heights in counts, y label `Count`, no title. Above the bars, a horizontal
  box plot: wheat box from Q1 to Q3, red median, black whiskers to the
  furthest values within 1.5 IQR, black crosses beyond. A statistics box
  lists count, mean, median, Q1, Q3, and outliers, one per line, in the upper
  corner where it clears the bars with the least added height (the side away
  from the median when both are equal): at the top of the axes when the box
  plot leaves that corner free, otherwise below the box plot.
- **Histogram without a box plot** (`plot_plain_histogram`, used by
  `figures/metadata_histograms.py`): bins spanning the data's range, bar
  heights in counts, y axis to 1.3 times the tallest bar, y label `Count`, no
  title. A statistics box lists count, mean, median, Q1, and Q3, one per line,
  in the upper corner on the side away from the median, with its text aligned
  to that side. `figures/metadata_histograms.py` sets the font to Times New
  Roman (`PAPER_FONT`).
- **Pie chart** (`plot_pie`, used by `figures/heating_equipment.py`): one
  wedge per category, clockwise from the top, largest first, in the series
  color order at alpha 0.7 with black edges. A framed legend right of the
  pie gives each category's count and percentage at 25 pt.
- **Climate-zone map** (`figures/climate_zone_map.py`): the contiguous United
  States in Web Mercator, counties merged by 2021 IECC zone and filled with
  `CLIMATE_ZONE_COLORS` (zone 1 #d59dbb, 2 #cc6667, 3 #cc8869, 4 #f6f484,
  5 #accc6f, 6 #679bca, 7 #a869ca), white state borders 0.6 wide. Each house
  city is a pin: a black stem (width 2) rising from the location to a #c82f10
  circle (size 120, black edge). Under the zones is the Esri World Light Gray
  Canvas base map (zoom 5), with its attribution at 10 pt in the lower left.
  Selected cities are dimgrey dots (size 25, white edge) labelled at 16 pt,
  and "UNITED STATES" is letter-spaced at 18 pt; labels are dimgrey with a
  white halo (width 3), each city label placed beside its dot where it covers
  the fewest pins. A framed legend of the zones at 25 pt sits in space added
  east of the map. No axes; Times New Roman.
- **Climate-zone pie** (`figures/climate_zone_pie.py`): `SQUARE`, one wedge
  per zone counterclockwise from the top in zone order, filled with
  `CLIMATE_ZONE_COLORS` without edges. Zone names outside the wedges at 32 pt
  and house counts inside at 30 pt, black. Times New Roman.
- **Funnel** (`figures/participant_progress.py`): one centered horizontal bar
  per stage, width proportional to its count, in #e6b209 without an edge,
  joined to the next bar by a trapezoid in the same color at alpha 0.5. Each
  count is written in the bar, 25 pt, black; stage names are the y tick
  labels in #2a3f5f. No axes, grid, or frame.
- **Design-load fit** (`figures/thermostat_design_load_fit.py`): its own text
  and marks, set by the `DESIGN_FIT_*` constants. Times New Roman; axis
  labels, tick labels, and title 35 pt. tab:blue points, size 30, opaque. Red
  1R1C line (width 2) and 95% prediction band (alpha 0.2) across the whole x
  range. At the design ΔT, a darkorange interval with caps (width 5, alpha
  0.75), a darkorange dashed line (width 3) from the x axis to its lower end,
  and a 30 pt darkorange label `Design ΔT = …°C` halfway up that line, on its
  left. No grid, legend, or statistics box. y from 0 to the first tick at or
  above the highest point and the interval's upper end; `tight_layout` pad 2.
- **Bill design load** (`plot_bill_design_load` in `utils/bill_design_load.py`):
  two panels with the same axis limits, titled "Analytical" and "Bayesian
  bootstrap". Both show the fitted billing periods, the periods left out (grey,
  hollow), the 1R1C line, and an orange interval at the design ΔT. The
  prediction band is on the analytical panel only. Legends below the axes.
- **Thermostat data selection** (`figures/thermostat_data_selection.py`): its
  own text and marks, set by the `DATA_SELECTION_*` constants. Times New Roman;
  y label and tick labels 34 pt, legend 30 pt. Heating setpoint in crimson and
  indoor temperature in mediumblue, width 3. Fitted night segments shaded
  lightpink at alpha 0.7. x ticks at 00:00 and 12:00 (`%H:%M`), rotated 30°;
  y ticks to one decimal, at most 8 intervals. Two-column legend below the
  axes, opaque frame. No grid.
- **Bill balance point** (`figures/bill_threshold_fit.py`): its own text and
  marks, set by the `BILL_FIT_*` constants. Times New Roman; axis labels and
  title 35 pt, tick labels 30 pt. Blue points, size 100, alpha 0.6. A red dashed
  line (width 6) at τ*, labelled `τ* = …°C` at 40 pt in red, rotated 90°, just
  left of the line and centred at 0.8 of the y-axis top. A green line (width 6)
  at the mean of the periods at or below τ*, and an orange linear fit (width 6)
  from τ* to the highest ΔT. No grid or legend; `tight_layout` pad 2; saved
  with 0.5 in padding.
- **Bar chart of counts** (`plot_counts`): one vertical bar per category in
  lightskyblue, each labeled with its count; grid on the value axis only.
- **Scatter with a fit**: blue points, red fitted line, and the fit equation,
  R², and n in a statistics box (`stats_box`), not in the legend.
