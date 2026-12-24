# DOE HP sizing

Research data and Quarto notebooks for heat pump sizing. The data are
thermostat logs, utility bills, heating equipment, and Manual J results of
individual houses, stored as CSVs under `data/`. The notebooks under
`notebooks/` explore them and estimate each house's heating design load. This is not a
Python package; it is a small, self-contained repo for holding data and
rendering a few reports.

The only tools you install yourself are `git`, `uv`, and `just`. Everything
else is pinned in `uv.lock` and installed into the repo's `.venv` by
`just setup`: Python 3.12, every Python package, and Quarto, which includes
the Typst engine that makes the PDFs. Nothing uses a Python, Quarto, or LaTeX
installed elsewhere on your computer. The PDF font, TeX Gyre Termes, is
committed under `style/fonts/`.

## Citing this work

If you want to cite this repository or the dataset, please cite this preprint:
<https://arxiv.org/abs/2609.07619>.

## Setup

You only do this once. Pick your operating system, open a terminal, and paste
each block in order. If a command asks for your password or to confirm, say
yes.

### Mac

Open **Terminal** (press `Cmd + Space`, type `Terminal`, press Enter).

```sh
# 1. Install Homebrew, a tool that installs other tools
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 2. Install the tools this repo uses
brew install git uv just

# 3. Download this repo and move into it
git clone https://github.com/alexhyunminlee/DOE_HP_sizing.git
cd DOE_HP_sizing

# 4. Set up the environment
just setup
```

### Windows

Open **PowerShell** (press the Windows key, type `PowerShell`, press Enter).

```powershell
# 1. Install the tools this repo uses
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
winget install --id Casey.Just -e
```

Close PowerShell and open it again so the new tools are found, then:

```powershell
# 2. Download this repo and move into it
git clone https://github.com/alexhyunminlee/DOE_HP_sizing.git
cd DOE_HP_sizing

# 3. Set up the environment
just setup
```

The commands in this repo use Unix-style shell syntax. Git for Windows (step 1)
includes a shell that understands it, and `just` finds and uses it
automatically, so the recipes work from PowerShell.

### Linux (Ubuntu / Debian)

```sh
# 1. Install the tools this repo uses
sudo apt update && sudo apt install -y git curl
curl -LsSf https://astral.sh/uv/install.sh | sh
curl --proto '=https' --tlsv1.2 -sSf https://just.systems/install.sh | bash -s -- --to ~/.local/bin
```

Close the terminal and open a new one so the new tools are found, then:

```sh
# 2. Download this repo and move into it
git clone https://github.com/alexhyunminlee/DOE_HP_sizing.git
cd DOE_HP_sizing

# 3. Set up the environment
just setup
```

## Viewing the results

After setup, from inside the `DOE_HP_sizing` folder (there is nothing to
activate first; the `just` commands use the project's environment on their
own):

```sh
just thermostat-eda 1
```

This builds the thermostat report for house `00001` and saves it as
`output/house_00001/house_00001_eda.pdf`. The terminal prints the location when
it finishes.
Double-click the PDF to open it.

Swap `1` for any other house number that has a folder under `data/thermostat/`.

To estimate the heating design load for a house:

```sh
just thermostat-design-load 1
```

This saves `output/house_00001/house_00001_design_load.pdf`. House 00069,
whose envelope was upgraded during its record, gets one report before the upgrade
(`house_00069_design_load_before.pdf`) and one after (`…_after.pdf`).

To build a report for every house at once, give `all` instead of a number. It
takes about 10 minutes, prints one line per house, and keeps each house's
Quarto log under `output/logs/`:

```sh
just thermostat-design-load all
```

Besides each house's report, this combines the reports rendered in that run
into one PDF, `output/all_houses_design_load.pdf`, with a bookmark for each
house. It opens with a summary of those houses
(`notebooks/thermostat/design_load_summary.qmd`, also saved as
`output/all_houses_design_load_summary.pdf`): a histogram of the fits' R², the
share of houses whose design ΔT lies within their fitted nights
(interpolated) or beyond them (extrapolated), a chart of each extrapolated
house's fitted and design ΔT, and a results table by house.
`just thermostat-eda all` works the same way and writes
`output/all_houses_eda.pdf`, without a summary.

The design-load command takes two options after the house number or `all`:

```sh
just thermostat-design-load all --exclude-anomalies --exclude-small-samples
```

- `--exclude-anomalies` leaves the exclusion windows in
  `data/metadata/design_load_settings.csv` out of the nightly averages.
  Without it, they are kept.
- `--exclude-small-samples` excludes houses with fewer than 30 nights fitted
  (nights left by the runtime filter). Their reports give no design load, and the
  summary leaves them out of its results and lists them.

Each report states which options it was run with.

To plot the R² of every house's design-load fit on its own (Figure 1 of the
summary):

```sh
just thermostat-design-load-r-squared
```

This saves `output/figures/thermostat_design_load_r_squared.png` and takes the same two
options.

To plot one house's nightly heat supply against ΔT, with the 1R1C fit, its 95%
prediction band, and the prediction interval at the design ΔT:

```sh
just thermostat-design-load-fit <house_id>
```

This saves `output/figures/thermostat_design_load_fit.png` and takes
`--exclude-anomalies`. Houses whose heat series differ show the low-fire series.

For house 00069, this command and the next two also need `--period before` or
`--period after`.

To plot two days of one house's heating setpoint and indoor temperature, with
the night segments kept for the 1R1C fit shaded:

```sh
just thermostat-data-selection <house_id>
just thermostat-data-selection <house_id> --start YYYY-MM-DD   # from noon that day
```

This saves `output/figures/thermostat_data_selection.png`, which covers 51 hours
from noon, averaged over 15 minutes. Without `--start`, it starts at the noon
before the first kept night that is followed by another kept night (low-fire
series where the heat series differ).

To plot one house's monthly bill heat supply against ΔT, split at the balance
point τ* (the mean below it, a linear fit above it; `utils/bill.py`):

```sh
just bill-threshold-fit <house_id>
```

This saves `output/figures/bill_threshold_fit.png`.

To plot histograms of the houses' construction year and conditioned floor area
(m²) from `data/metadata/survey.csv`:

```sh
just metadata-histograms
```

This saves `output/figures/construction_year_histogram.png` and
`output/figures/floor_area_histogram.png`.

To plot a histogram of each house's rated heating output (kW, summed over its
units at their highest rate) and a pie chart of the houses' heating types,
from `data/equipment/equipment.csv`:

```sh
just heating-equipment
```

This saves `output/figures/heating_output_histogram.png` and
`output/figures/heating_type_pie.png`.

To map the 2021 IECC climate zones of the contiguous United States with each
house's city marked:

```sh
just climate-zone-map
```

This saves `output/figures/climate_zone_map.png`. It downloads the Esri base-map
tiles, so it needs a network connection.

To plot the number of houses in each IECC climate zone (the zone of the county
at each house's city):

```sh
just climate-zone-pie               # 2021 IECC zones
just climate-zone-pie --iecc 2015   # 2015 IECC zones
```

This saves `output/figures/climate_zone_pie.png`.

To plot the number of participants at each stage of the study:

```sh
just participant-progress
```

This saves `output/figures/participant_progress.png`. Its "Data received" count
is the houses with thermostat data and/or a processed bill (`data.csv`); the
other stages are counts set in `figures/participant_progress.py`.

To save all of the figures above at once, with their captions:

```sh
just render-figures
```

This saves 11 PNGs and `captions.tex` to `output/figures/`. The single-house
figures show house 6 (thermostat data selection), 1 (design-load fit), and 27
(bill balance point), set in the `Justfile`.

`captions.tex` defines one LaTeX command per figure of the paper, named after its
PNG: `participant_progress.png` has `\ParticipantProgressCaption`. Two figures
have two PNGs side by side and one caption, named after the left one:

- `\ClimateZoneMapCaption`: `climate_zone_map.png` and `climate_zone_pie.png`
- `\FloorAreaHistogramCaption`: `floor_area_histogram.png` and
  `construction_year_histogram.png`

The caption text is in the scripts in `figures/`, and running a script on its own
updates its caption too. To use them in `main.tex`:

```latex
\input{figures/captions.tex}  % in the preamble

\begin{figure*}
  \centering
  \includegraphics[width=0.69\textwidth]{figures/climate_zone_map.png}
  \includegraphics[width=0.29\textwidth]{figures/climate_zone_pie.png}
  \caption{\ClimateZoneMapCaption}
\end{figure*}
```

To plot the metadata of all houses (floor area, construction year, elevation,
floors, states, heating equipment, and design-load settings):

```sh
just metadata-analysis
```

This saves `output/metadata_analysis.pdf`.

To explore one house's utility bills against thermostat temperatures:

```sh
just bill-eda 1
```

This saves `output/house_00001/house_00001_bill_eda.pdf`. House 00069's report
has one section before its envelope upgrade and one after.

To estimate one house's heating design load from its utility bills:

```sh
just bill-design-load 1
```

This saves `output/house_00001/house_00001_bill_design_load.pdf` (house 00069:
`…_bill_design_load_before.pdf` and `…_after.pdf`). It takes two options after the
house number:

- `--exclude-small-samples` gives no design load to a house with less than a year
  of bills (fewer than 360 billed days).
- `--shifted-dates` uses `start_date` and `end_date`, as `just bill-eda` does, in
  the 12 houses with `date_raw`. Without it, their periods come from the source
  dates in `date_raw`.

The report states which options it was run with.

If you come back later and the repo has changed, run `git pull` inside the
folder to get the latest version, then `just setup` again.

## Data

All data are plain CSVs in `data/`, except the map files in `data/geo/`. Known equipment and data anomalies are
recorded house by house in [`data/anomalies.md`](data/anomalies.md). Read a
house's entry before analyzing it.

Every timestamp and date in `data/` is local clock time with daylight saving
in the house's time zone (`timezone` in `data/metadata/survey.csv`). To list
the thermostat and weather files that don't follow it:

```sh
just check-clocks        # every house
just check-clocks 64     # one house
```

For each daylight-saving change inside a record, it reports readings in the
skipped spring hour and a fall hour that isn't repeated. For hourly weather, it
reports a change in the time of the daily solar-radiation midpoint between the
daylight-saving season and winter (`utils/clock.py`).

### `data/metadata/survey.csv`

One row per house (75 houses) with the homeowner survey responses, the
elevation of each house's city, and its time zone. The `house_id` is a zero-padded five-digit
string (for example `00001`) and is the key that links to the thermostat
folders below. Columns from the survey are prefixed `survey.`:

| Column                               | Meaning                                                                                                                                                                         |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `house_id`                           | Zero-padded five-digit house ID                                                                                                                                                 |
| `survey.city`, `survey.state`        | Location of the house                                                                                                                                                           |
| `elevation_ft`                       | Elevation of the city in `survey.city` and `survey.state`, ft, from GeoNames (Open-Meteo geocoding API). Used to adjust furnace output for altitude (see `utils/equipment.py`). |
| `timezone`                           | IANA time zone of the house's location, for example `America/Chicago`                                                                                                           |
| `survey.conditioned_floor_area_sqft` | Conditioned floor area reported by the homeowner, ft²                                                                                                                           |
| `survey.original_construction_year`  | Year the house was built                                                                                                                                                        |
| `survey.n_floors`                    | Number of floors (`1`, `1.5`, `2`, or `3`)                                                                                                                                      |
| `survey.house_type`                  | Housing type, for example `Single Family Detached`; `Unknown` if not reported                                                                                                   |

### `data/metadata/design_load_settings.csv`

One row per house: how its nightly data are extracted for the design-load fit,
the design condition the fit is extrapolated to, and any time windows to leave
out of analysis.

| Column                             | Meaning                                                                                                                                                                                                                               |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `house_id`                         | Zero-padded five-digit house ID                                                                                                                                                                                                       |
| `method`                           | `setback` (the house lowers its setpoint at night; 60 houses) or `constant_setpoint` (it doesn't; 14 houses, including the metered house 00023). Blank for house 00074, which has no thermostat                                       |
| `window_start`, `window_end`       | The night window, local time (`HH:MM`), set per house to cover its night schedule. A window that ends earlier in the day than it starts runs past midnight. Blank for house 00074                                                     |
| `design_indoor_temp_f`             | Indoor design temperature, °F: 70 °F, the Manual J heating value                                                                                                                                                                      |
| `design_outdoor_temp_f`            | Outdoor design temperature, °F: the Manual J Table 1A 99% heating dry-bulb temperature of the station in `design_outdoor_station`                                                                                                     |
| `design_outdoor_station`           | Manual J Table 1A weather station in or near the house's city, as `State: Station` (Table 1A state heading and station name as printed). Source and station values: `context/sources/manual_j_design_temperatures.md`                 |
| `exclusion_start`, `exclusion_end` | Time windows to leave out of analysis, local time (`YYYY-MM-DD HH:MM`). `exclusion_start` is the first reading to drop, `exclusion_end` the first to keep. Empty if the house has none                                                |
| `exclusion_reason`                 | `heating_failure` (heat was called but little arrived, so heat supplied is overstated), `indoor_unrepresentative` (indoor reading not valid), or `envelope_upgrade` (the house before and after the window is analyzed as two houses) |

A house with more than one window lists them separated by `;`, in the same
order in all three exclusion columns. The evidence for each window is under
"Time windows to exclude" in `data/anomalies.md`.
`utils.thermostat.load_house()` flags these windows in its `exclude_heat` and
`exclude_indoor` columns, and `just thermostat-design-load` leaves them out
with `--exclude-anomalies`. Data inside an `envelope_upgrade` window are never used
in a fit, with or without that option: `utils/periods.py` splits the record into
"before" and "after", and only nights and billing periods entirely inside one of
them are fitted.

### `data/thermostat/house_<house_id>/`

One folder per house, named with the same zero-padded ID
(`data/thermostat/house_00001/`). Each folder holds one CSV per thermostat,
`data_thermostat_<n>.csv` (most houses have one; a few have two or three).
Readings are at a 5-minute timestep. Every house except `00074` (no smart
thermostat) has data. House `00023` is a measured electric-resistance record
rather than an ecobee export; see `data/anomalies.md`.

Column names are `snake_case` with the unit at the end. Not every file has
every column: a column is absent when the house's thermostat didn't record it.
The "Files" column counts the 83 ecobee files (all but house 00023) that have
each column.

The definitions below follow ecobee's developer API documentation. Quoted
phrases are ecobee's own definitions. ecobee doesn't document its data-download
CSV column by column, so each column is matched to an API field by name and
content. Statements marked "in these data" come from checking the files, not
from ecobee.

Timing, per ecobee:

- Times are thermostat time, the house's local time, with daylight saving
  applied (`timezone` in `data/metadata/survey.csv`).
- Each row is a 5-minute interval, and a reading is "the value at the start of
  the interval and is not an average".
- Runtime columns (`*_sec`) are seconds of operation during the interval, from
  0 to 300.

Core columns:

| Column                     | ecobee API field                | Unit       | Files | What it is                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------- | ------------------------------- | ---------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `timestamp`                | date and time                   | local time | 83    | Start of the 5-minute interval, `YYYY-MM-DD HH:MM:SS`, in thermostat (local) time with daylight saving. At the November fall-back, 01:00–01:55 appears twice; both copies are real readings.                                                                                                                                                                                                                                                |
| `system_setting`           | `hvacMode`                      | text       | 83    | "The Mode the system was in": the thermostat's HVAC mode setting, `heat`, `cool`, `auto`, or `off`. ecobee also defines `auxHeatOnly`; it doesn't occur here.                                                                                                                                                                                                                                                                               |
| `system_mode`              | `zoneHvacMode`                  | text       | 83    | What the equipment was doing at the start of the interval: `heatStage1On`, `heatStage2On`, `heatOff`, `compressorCoolStage1On`, `compressorCoolStage2On`, or `compressorCoolOff`. ecobee lists the `heatStage` values as auxiliary heat, its term for gas, electric, or boiler heat; its heat pump, third-stage, and economizer values don't occur here.                                                                                    |
| `heat_setpoint_f`          | `zoneHeatTemp`                  | °F         | 83    | "The set heat temperature": the heating setpoint in effect, from the schedule or a hold. In these data it still shows the current setpoint while Smart Recovery pre-heats for the next one, and it doesn't include `dm_offset`.                                                                                                                                                                                                             |
| `cool_setpoint_f`          | `zoneCoolTemp`                  | °F         | 80    | "The set cool temperature": the cooling setpoint in effect.                                                                                                                                                                                                                                                                                                                                                                                 |
| `indoor_temp_f`            | `zoneAveTemp`                   | °F         | 83    | "The recorded average temperature" (the export's "Current Temp"), which the thermostat controls on. Each comfort setting has its own list of sensors, which "are used for temperature averaging within that climate". It can include the thermostat and any remote sensors. When the schedule changes comfort settings, this value can step when no sensor does. Houses 00007 and 00008 had remote sensors that have no column in the file. |
| `indoor_humidity_pct`      | `zoneHumidity`                  | %RH        | 83    | "The average humidity." In these data it equals `thermostat_humidity_pct` in every row where both exist.                                                                                                                                                                                                                                                                                                                                    |
| `thermostat_temp_f`        | thermostat's temperature sensor | °F         | 81    | The thermostat's own built-in temperature sensor. It can differ from `indoor_temp_f` by several degrees when other sensors are averaged in, or when the thermostat sits near a heat source.                                                                                                                                                                                                                                                 |
| `thermostat_humidity_pct`  | thermostat's humidity sensor    | %RH        | 81    | The thermostat's own humidity sensor.                                                                                                                                                                                                                                                                                                                                                                                                       |
| `remote_sensor_<n>_temp_f` | remote sensor's temperature     | °F         | 62    | Temperature from remote room sensor `n`. Sensors are identified by number only. Blank when the sensor wasn't reporting. A few read far outside room temperature; see `data/anomalies.md`.                                                                                                                                                                                                                                                   |
| `outdoor_temp_f`           | `outdoorTemp`                   | °F         | 83    | "The outdoor temperature", from ecobee's weather data for "the thermostat's location", not a sensor at the house. In these data it updates about 30 times a day and repeats between updates.                                                                                                                                                                                                                                                |
| `wind_speed_kmh`           | `wind`                          | km/h       | 82    | "The wind speed." In these data it is 0 or blank in every row of every file, so it carries no information.                                                                                                                                                                                                                                                                                                                                  |
| `heat_stage_1_sec`         | `auxHeat1`                      | s, 0–300   | 83    | "The auxiliary heat runtime": furnace runtime. It counts all heating time, including time on stage 2, so it's total furnace runtime. In these data, every row with 300 s of stage 2 also has 300 s here. On a two-stage furnace, low-fire time is `heat_stage_1_sec - heat_stage_2_sec`.                                                                                                                                                    |
| `heat_stage_2_sec`         | `auxHeat2`                      | s, 0–300   | 12    | "The auxiliary 2nd stage heat runtime": seconds on high fire. Only in two-stage houses whose thermostats control the staging.                                                                                                                                                                                                                                                                                                               |
| `cool_stage_1_sec`         | `compCool1`                     | s, 0–300   | 82    | "The compressor cool runtime": seconds of air conditioning, including any time on stage 2.                                                                                                                                                                                                                                                                                                                                                  |
| `cool_stage_2_sec`         | `compCool2`                     | s, 0–300   | 5     | "The compressor 2nd stage cool runtime."                                                                                                                                                                                                                                                                                                                                                                                                    |
| `fan_sec`                  | `fan`                           | s, 0–300   | 83    | "The fan runtime": seconds the thermostat ran the fan. If the thermostat isn't set to control the fan during heating, the blower is "controlled by furnace" (ecobee's `fanControlRequired` setting). The thermostat then logs little or no fan time while heating, as 23 thermostats here do (see `data/anomalies.md`). The fan can also run on briefly after a cycle (ecobee's "dissipation time").                                        |

Because a reading is taken at the start of the interval, `system_mode` and the
runtime columns can disagree within a row:

- a `heatOff` row has some heat runtime when a cycle started during the
  interval;
- a `heatStage1On` row has less than 300 s when a cycle ended during it.

Use the runtime columns for amounts.

Optional columns, present only when the thermostat or its equipment has them:

| Column                    | ecobee API field    | Unit          | Files | What it is                                                                                                                                                                                                                                                                              |
| ------------------------- | ------------------- | ------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `humidity_setpoint_pct`   | `desiredHumidity`   | %RH           | 12    | "The desired humidity set point." In these data the humidifier never runs while it's 0.                                                                                                                                                                                                 |
| `humidifier_sec`          | `humidifier`        | s, 0–300      | 12    | "The humidifier runtime."                                                                                                                                                                                                                                                               |
| `air_quality`             | not documented      | index         | 23    | Air-quality score from the thermostat's air-quality sensor. ecobee's developer documentation doesn't define it or its scale. In these data typical values are around 100.                                                                                                               |
| `air_quality_accuracy`    | not documented      | 0–4           | 23    | The accuracy level the sensor reports for its air-quality readings. Not defined in ecobee's documentation. In these data it's 4 in 93% of rows.                                                                                                                                         |
| `voc_ppm`                 | not documented      | as exported   | 23    | Volatile organic compounds. The export labels it ppm, but in these data the values (median about 1,500, up to 1,000,000) look more like ppb. The unit isn't verified.                                                                                                                   |
| `co2_ppm`                 | `co2` sensor        | ppm           | 23    | Carbon dioxide from the thermostat's sensor; ecobee documents CO₂ sensors in ppm. In these data it never goes below exactly 400.                                                                                                                                                        |
| `air_pressure`            | not documented      | Pa (inferred) | 31    | Barometric pressure at the thermostat. ecobee doesn't document the unit; the values (about 78,000–105,000) fit pascals.                                                                                                                                                                 |
| `dm_offset`               | `dmOffset`          | °F            | 1     | House 00014 only. "The Demand Management temperature adjustment value the thermostat applied to the desired temperature"; Demand Management is ecobee's interface for utilities. In these data it's 0 to −3.4 °F (0 where no adjustment applied) and not included in `heat_setpoint_f`. |
| `dehumidify_setpoint_pct` | `desiredDehumidity` | %RH           | 1     | House 00027 only. "The desired dehumidification set point."                                                                                                                                                                                                                             |
| `dehumidifier_sec`        | `dehumidifier`      | s, 0–300      | 1     | House 00027 only. "The dehumidifier runtime."                                                                                                                                                                                                                                           |

ecobee sources:
[GET Runtime Report](https://www.ecobee.com/home/developer/api/documentation/v1/operations/get-runtime-report.shtml)
(report columns, timing),
[RuntimeReport](https://www.ecobee.com/home/developer/api/documentation/v1/objects/RuntimeReport.shtml),
[RuntimeSensorMetadata](https://www.ecobee.com/home/developer/api/documentation/v1/objects/RuntimeSensorMetadata.shtml)
(sensor units),
[Runtime](https://www.ecobee.com/home/developer/api/documentation/v1/objects/Runtime.shtml)
(humidity setpoints),
[Climate](https://www.ecobee.com/home/developer/api/documentation/v1/objects/Climate.shtml)
(sensor averaging),
[Settings](https://www.ecobee.com/home/developer/api/documentation/v1/objects/Settings.shtml)
(fan control, dissipation time), and
[Weather](https://www.ecobee.com/home/developer/api/documentation/v1/objects/Weather.shtml).
The air-quality and air-pressure fields aren't in ecobee's documentation.

House 00023 is a measured electric-resistance record with its own columns:

| Column               | Unit       | What it is                                                                   |
| -------------------- | ---------- | ---------------------------------------------------------------------------- |
| `timestamp`          | local time | Date and time labeling the 5-minute interval.                                |
| `heat_supplied_kw`   | kW         | Measured electric power to the resistance heater, all of which becomes heat. |
| `heat_supplied_btuh` | BTU/h      | The same, converted: `heat_supplied_kw / 0.000293071`.                       |
| `indoor_temp_f`      | °F         | Indoor temperature from the record.                                          |
| `thermostat_temp_f`  | °F         | A copy of `indoor_temp_f`; the record has only one temperature.              |
| `heat_setpoint_c`    | °C         | Heating setpoint as recorded.                                                |
| `heat_setpoint_f`    | °F         | The same setpoint converted to °F.                                           |

To add a house, create `data/thermostat/house_<id>/` and drop its CSVs in. The
large-file check in the pre-commit hooks is turned off for `data/`, so files of
this size commit fine.

### `data/equipment/equipment.csv`

One row per house and thermostat, giving the heating equipment that thermostat
controls. Thermostats that share a furnace share an `equipment_id`.

The file holds source information only: the thermostat-to-equipment mapping
and the manufacturer's rated (sea-level) values.

- **Derived values are computed at analysis time.** Output adjusted for the
  house's elevation comes from `utils.equipment.load_equipment()` or
  `adjusted_output_btuh()`, using each manufacturer's altitude rule.
- **Where the values come from.** Each unit's values and their sources are in
  `context/equipment_specs.md`. The altitude rules are in
  `context/altitude_derating.md`.

| Column                                      | Meaning                                                                                                                            |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `house_id`, `thermostat_id`                 | House number and thermostat number (`data_thermostat_<n>.csv`); thermostat number blank for house 00074 (no thermostat data)       |
| `equipment_id`                              | Heating unit number within the house                                                                                               |
| `heating_type`                              | `natural_gas_furnace`, `propane_furnace` (house 00059), or `electric_resistance`                                                   |
| `equipment_type`                            | `gas_furnace` or `packaged_gas_electric` (a rooftop or ground unit with gas heat and air conditioning)                             |
| `manufacturer`, `model_number`              | Brand and model number                                                                                                             |
| `furnace_stages`                            | `1`, `2`, or `modulating`                                                                                                          |
| `stage_1_input_btuh`, `stage_1_output_btuh` | Rated gas input and heating output, BTU/h, of the single stage, or of low fire on a two-stage furnace (minimum rate if modulating) |
| `stage_2_input_btuh`, `stage_2_output_btuh` | Rated gas input and heating output, BTU/h, of high fire (maximum rate if modulating); blank for single-stage                       |
| `rated_afue`                                | Rated annual fuel utilization efficiency, as a fraction (0.80 = 80%)                                                               |
| `on_delay`                                  | Seconds from the call for heat until the burner delivers heat (manufacturer's on-delay)                                            |
| `high_fire_start_secs`                      | Seconds the furnace runs on high fire at the start of every cycle, whatever stage is called (houses 00005, 00028, and 00066), s    |

Many two-stage furnaces pick their own stage: their thermostats log a single
heating stage. `data/anomalies.md` lists them.

### `data/manual_j/`

Results of ACCA Manual J load calculations (79) and energy audits (4): 83
reports for 71 houses. Houses 00025, 00054, 00060, and 00073 have none; 11
houses have more than one. Two files, each with one row per report in the same
order:

- `metadata.csv`: what kind of report it is, and who did it, how, and with what
  software.
- `design_loads.csv`: design conditions, heating and cooling loads, and sensible
  heat ratio.

`house_id` (zero-padded, five digits) and `manual_j_id` (the report's number
within the house, counting from 1) are the first two columns of each file and
identify the report.

- **Values are as printed in the report,** including the design temperatures,
  which can differ from `design_load_settings.csv`. A load part printed on several
  lines is the sum. A blank means the report doesn't print the value.
- **Energy audits** give loads before and after proposed upgrades; these are the
  loads before.

"Reports" is the number of reports, of 83, with a value.

`metadata.csv`:

| Column             | Reports | Meaning                                                                                                                                                              |
| ------------------ | ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `report_type`      | 83      | `manual_j` or `energy_audit` (houses 00028, 00029, and 00069)                                                                                                        |
| `assessment_mode`  | 83      | `remote` (44; calculated without visiting the house) or `in_person` (39)                                                                                             |
| `assessor_id`      | 83      | Number standing for the company or person that did the calculation                                                                                                   |
| `software`         | 83      | `cool_calc` (54), `right_suite_universal` (14), `ess_load_analyzer` (5), `energygauge` (3), `conduit_tech` (2), `snugg_pro` (2), `neat` (2), or `right_j_mobile` (1) |
| `manual_j_edition` | 72      | Manual J edition the report names: `7` or `8`                                                                                                                        |
| `weather_station`  | 76      | Weather station of the design conditions                                                                                                                             |

`design_loads.csv`:

| Column                                                                                                                                                          | Reports | Meaning                                                                                                                                                               |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `heating_design_outdoor_temp_f`, `heating_design_indoor_temp_f`                                                                                                 | 81      | Heating design temperatures, °F                                                                                                                                       |
| `cooling_design_outdoor_temp_f`, `cooling_design_indoor_temp_f`                                                                                                 | 81      | Cooling design temperatures, °F                                                                                                                                       |
| `cooling_design_indoor_rh_pct`                                                                                                                                  | 74      | Indoor relative humidity for cooling, %                                                                                                                               |
| `cooling_design_grains`                                                                                                                                         | 79      | Outdoor minus indoor humidity at the cooling design condition, grains of water per lb of dry air                                                                      |
| `cooling_daily_range`                                                                                                                                           | 79      | Class of the daily outdoor temperature swing: `medium` or `high`                                                                                                      |
| `heating_load_btuh`                                                                                                                                             | 83      | Heating load, BTU/h. Where a report prints the parts below, they add up to it                                                                                         |
| `heating_wall_btuh`, `heating_window_btuh`, `heating_door_btuh`, `heating_ceiling_btuh`, `heating_floor_btuh`, `heating_infiltration_btuh`, `heating_duct_btuh` | 76      | Parts of the heating load, BTU/h. Walls include below-grade walls, and windows include skylights. In NEAT reports, floors are the foundation, basement walls included |
| `heating_ventilation_btuh`                                                                                                                                      | 74      | Mechanical ventilation part of the heating load, BTU/h                                                                                                                |
| `heating_humidification_btuh`, `heating_piping_btuh`                                                                                                            | 71      | Winter humidification and hot-water piping parts of the heating load, BTU/h                                                                                           |
| `cooling_sensible_btuh`                                                                                                                                         | 83      | Sensible cooling load, BTU/h; in Right-Suite reports, before `rate_swing_multiplier`                                                                                  |
| `cooling_latent_btuh`                                                                                                                                           | 83      | Latent cooling load, BTU/h                                                                                                                                            |
| `cooling_total_btuh`                                                                                                                                            | 80      | Total cooling load, BTU/h: sensible (times `rate_swing_multiplier` in Right-Suite reports) plus latent                                                                |
| `rate_swing_multiplier`                                                                                                                                         | 14      | Factor Right-Suite applies to the sensible load to size equipment                                                                                                     |
| `sensible_heat_ratio`                                                                                                                                           | 70      | Sensible ÷ (sensible + latent), without the multiplier                                                                                                                |

### `data/utility_bill/house_<house_id>/`

One folder per house, same `house_id` as the thermostat folders. Each folder
holds that house's gas-bill CSV as `data.csv`, with one row per billing
period. The columns:

| Column                                                        | Meaning                                                                 |
| ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `start_date`, `end_date`                                      | Inclusive first and last local calendar day of the period               |
| `date_raw`                                                    | Source row's date, in houses with periods placed by fit                 |
| `usage_raw`                                                   | Source row's use, without a unit, in houses whose source states no unit |
| `consumption_therms`, `consumption_ccf`, or `consumption_mcf` | Billed use in the original unit                                         |
| `consumption_propane_gallons`                                 | House 00059 only: propane used, in gallons (see below)                  |
| `consumption_btu`                                             | The same use converted to BTU                                           |

BTU per unit: therms 100,000; ccf 103,700; mcf 1,037,000; propane gallons
91,452 (EIA heat content of propane).

House 00059 heats with propane, delivered to a tank. Each row runs from the
day after one delivery to the next delivery. `consumption_propane_gallons` is
the previous delivery's ending tank-gauge percentage minus this delivery's
beginning percentage, times 5.2914 gallons per percentage point (the mean,
over the 22 deliveries in the source records, of gallons delivered per
percentage point filled). See `data/anomalies.md`.

House 00075's source gives one value per month: average use per day, in ccf.
Its `consumption_ccf` is that value times the number of days in the period.

The sources of houses 00004, 00008, 00011, 00033, 00036, 00047, 00053, 00055,
00065, 00070, and 00075 don't state the unit of billed use (house 00075's
`CCf` is a daily average). In those houses the unit of `consumption_<unit>` is
inferred and `usage_raw` holds the use as the source gives it (house 00065:
the sum of the source's daily values over the period).
`context/bill_units.md` gives the basis for each house's unit.

The sources of houses 00013, 00030, 00045, 00048, 00050, 00051, 00052, 00054,
00056, 00060, 00070, and 00075 give no meter-read date: each row has a month
label or a bill date. Their periods are the placement of the billed use that
best fits the house's thermostat-modelled furnace input, or its heating degree
days where the thermostat covers three periods or fewer.
`context/bill_periods.md` gives the fits and each house's periods.

### `data/weather/thermostat/` and `data/weather/utility_bill/`

Hourly ERA5 reanalysis weather (from the Oikolab weather API) at each house's
location, one file per house, named `house_<house_id>.csv`:

- `data/weather/thermostat/` covers the house's whole thermostat record.
  House 00002's file has gaps outside the record.
  Every house with thermostat data has a file (all but 00074).
- `data/weather/utility_bill/` covers the house's billing periods. Every house
  with a `data/utility_bill/` folder has a file.

Both folders have the same columns. The files contain no location information.

| Column                                                              | Unit       | Meaning                                                                                                                                                            |
| ------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `timestamp`                                                         | local time | Hour, in local clock time with daylight saving, like the thermostat files. The November fall-back hour appears twice, and the March spring-forward hour is missing |
| `outdoor_temp_c`                                                    | °C         | Air temperature                                                                                                                                                    |
| `relative_humidity_frac`                                            | 0–1        | Relative humidity                                                                                                                                                  |
| `wind_speed_ms`                                                     | m/s        | Wind speed                                                                                                                                                         |
| `wind_u_10m_ms`, `wind_v_10m_ms`                                    | m/s        | Eastward and northward wind components at 10 m                                                                                                                     |
| `solar_radiation_w_m2`                                              | W/m²       | Surface solar radiation                                                                                                                                            |
| `soil_temp_level_1_c`, `soil_temp_level_2_c`, `soil_temp_level_3_c` | °C         | Soil temperature in ERA5's top three soil layers (0–7, 7–28, and 28–100 cm deep)                                                                                   |

Each `data/weather/thermostat/` file's temperature tracks its house's ecobee
outdoor temperature closely (hourly correlation 0.96 or more, median 0.99),
with no time shift.

### `data/geo/`

Map files, as published. `utils/location.py` reads them.

| File                            | Source                                                                                                                                                     | Contents                                                                                                                                                                                                             |
| ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ClimateZoneDataFiles.zip`      | PNNL, [Guide to Determining Climate Zone by County: Data Files](https://basc.pnnl.gov/guide-determining-climate-zone-county-data-files) (PNNL-33270, 2022) | `ClimateZones.shp`: one polygon per county (NAD83), with its 2015 and 2021 IECC zone number (`IECC15`, `IECC21`), moisture regime (`Moisture15`, `Moisture21`), and Building America climate region (`BA15`, `BA21`) |
| `cb_2023_us_state_20m.zip`      | US Census Bureau, [2023 cartographic boundary files](https://www2.census.gov/geo/tiger/GENZ2023/shp/), states at 1:20,000,000                              | State outlines                                                                                                                                                                                                       |
| `2023_Gaz_place_national.zip`   | US Census Bureau, [2023 Gazetteer files](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/), places                                | Every incorporated place and census-designated place, with its internal point (`INTPTLAT`, `INTPTLONG`)                                                                                                              |
| `2023_Gaz_cousubs_national.zip` | US Census Bureau, [2023 Gazetteer files](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/), county subdivisions                   | Every county subdivision (townships and others), with its internal point                                                                                                                                             |

Each house is located at the gazetteer internal point of its survey city
(`house_locations` in `utils/location.py`), so houses in the same city share a
location. House 00021 is placed at Pittsburgh, PA.

## Notebooks

Quarto notebooks (`.qmd`) live under `notebooks/`. Rendering runs the Python in
each one and writes a PDF under `output/` (gitignored). Rendering always
re-executes the code, so new data show up without editing the notebooks.

| Notebook                                       | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `notebooks/thermostat/eda.qmd`                 | Thermostat exploration for one house. Converts temperatures to °C, computes heat-stage runtime fraction per interval, and plots about four days of heat setpoint vs. indoor temperature to show nighttime setback patterns, with the house's night window shaded.                                                                                                                                                                              |
| `notebooks/thermostat/design_load.qmd`         | Heating design load for one house. Combines all of the house's thermostats and heating units into one 5-minute series and checks it (equipment, indoor reading, how the data were combined, the two heat-supply series, the coldest four days), extracts one segment per night, fits the 1R1C model to the nightly averages, and extrapolates to the design condition with a 95% prediction interval, for each heat-supply series (see below). |
| `notebooks/thermostat/design_load_summary.qmd` | Summary of the houses in one `just thermostat-design-load all` run, placed first in the combined PDF: R² histogram, interpolated and extrapolated houses, and results by house.                                                                                                                                                                                                                                                                |
| `notebooks/metadata_analysis.qmd`              | Metadata of all houses: histograms of conditioned floor area, construction year, elevation, rated heating output, AFUE, and design outdoor temperature; bar charts of floors and furnace staging; houses per state; rated heating output against floor area.                                                                                                                                                                                   |
| `notebooks/bill/eda.qmd`                       | Utility-bill exploration for one house. Joins each billing period to the mean thermostat indoor temperature (or 70 °F if `data_thermostat_1.csv` is missing) and ERA5 `outdoor_temp_c` from `data/weather/utility_bill/`, finds the $\Delta T$ threshold that splits baseload from heating months, and plots monthly average heat supply against $\Delta T$.                                                                                   |
| `notebooks/bill/design_load.qmd`               | Heating design load for one house from its utility bills. Fits the 1R1C model to the billing periods above the $\Delta T$ threshold, and plots the 95% prediction interval and the 95% Bayesian bootstrap confidence interval at the design condition side by side (see below).                                                                                                                                                                |

The per-house thermostat and bill notebooks read the house number from the
`HOUSE_ID` environment variable (set for you by `just thermostat-eda <id>`,
`just thermostat-design-load <id>`, `just bill-eda <id>`, and
`just bill-design-load <id>`). The design-load
summary reads the houses of the run from `HOUSE_IDS`. The design-load notebooks read their
options from `EXCLUDE_ANOMALIES` (thermostat only), `EXCLUDE_SMALL_SAMPLES`, and
`SHIFTED_DATES` (bills only; `1` turns an option on), and a house's period from `PERIOD` (`before` or
`after`, for house 00069). The thermostat EDA shows each
thermostat CSV on its own page; the design-load notebook combines them.

### One series per house

`utils.thermostat.load_house(house_id)` reads every thermostat of a house and
the equipment each one controls (`equipment.csv`), and returns one 5-minute
series for the whole house: two heat-supply series, indoor, setpoint, and
outdoor temperature, wind, and solar radiation from the house's ERA5 file, and
flags. The rules:

- **Thermostats sharing a unit** (zones on one furnace): the unit's runtime in
  each interval is the longest of the zones' calls. ecobee logs seconds per
  interval, not when, so this is a lower bound; the sum of the calls, capped at
  300 s, is the upper bound. Over house 00050's record they differ by 1.2%
  (750 h against 759 h of furnace runtime).
- **Several units:** their heat supplies are summed.
- **Indoor temperature** is `indoor_temp_f`, ecobee's average over the comfort
  setting's sensors, which the thermostat controls on. With several thermostats
  it's the mean of their averages, and so is the setpoint. The report shows how
  far each thermostat's own sensor reads from ecobee's average in winter.
- **Weather** (outdoor temperature, wind speed, solar radiation) is the
  house's hourly ERA5 file in `data/weather/thermostat/`, interpolated to the
  5-minute timestamps. It's blank outside the file's coverage.
- **On-delay:** taken once at the start of each heating cycle, not in every
  interval with runtime. A cycle starts in an interval with runtime if the
  furnace wasn't heating at its start (`system_mode`) or the previous interval
  had no runtime.
- **Two heat-supply series:** high-fire time is the thermostat's stage 2 time
  where it controls staging, plus `high_fire_start_secs` at each cycle start.
  Where the furnace picks its own stage or modulates, the firing rate isn't
  logged, so heat is reported twice: `heat_supplied_low_fire_kw` counts that
  runtime at low fire and `heat_supplied_high_fire_kw` at high fire. For every
  other unit the two are the same. The analysis is run on both.
- **Output** is each stage's rated output adjusted for elevation.
- **House 00023** (electric resistance) is a metered record: heat supplied is
  the measured power in both series, with no on-delay or staging.
- **Missing data:** a value is blank in any interval where a thermostat it
  depends on has no reading. The repeated hour at the November fall-back is
  dropped, because its two sets of readings are interleaved in the files.

The module docstring in `utils/thermostat.py` has the details, and `COLUMNS`
there defines every column.

### Design load

`utils/design_load.py` estimates each house's design load from nightly
averages, using the house's method, night window, and design temperatures in
`data/metadata/design_load_settings.csv`:

- **Periods.** A house with an `envelope_upgrade` window is fitted once before it
  and once after.
- **Nights.** Intervals missing heat, indoor, or outdoor temperature are left
  out, and with `--exclude-anomalies` so are intervals inside an exclusion
  window. Then one segment is cut per night:
  - **Setback houses:** from the first interval at or after the window start
    with the heater off, to the first interval after the window end.
  - **Constant-setpoint houses:** from the interval before the first heating
    cycle in the window starts to the interval in which the last one starts,
    so whole cycles are covered.
- **Dropped nights.** Nights under 5 h (setback houses) or 3 h (constant-setpoint
  houses) are dropped (`MIN_INTERVALS`), and so are nights with a thermostat set
  to `off` or `cool` (`system_setting`) for 1 h or more
  (`HEATING_OFF_INTERVALS`).
- **One point per night.** Each night's segment is averaged into one point.
- **Runtime filter.** Nights whose average heating runtime fraction is 5% or
  less are not fitted (`MIN_RUNTIME_FRAC`).
- **Fit.** Heat supply = UA × ΔT − internal gains, where ΔT is the
  indoor-outdoor temperature difference, by least squares with both
  coefficients non-negative, on the nights left by the runtime filter. No
  outliers are removed.
- **Design load.** The fit at the design ΔT, with a 95% prediction interval
  (`t(0.975, n − 2) × sqrt(MSE × (1 + 1/n + (ΔT − mean)² / Sxx))`).
- **Both series.** The fit is run on the low-fire and the high-fire heat
  series.
- **Small samples.** With `--exclude-small-samples`, a house with fewer than 30
  nights fitted (`MIN_FITTED_NIGHTS` in `utils/design_load.py`) gets no design
  load.

### Design load from utility bills

`utils/bill_design_load.py` estimates each house's design load from its billing
periods, using the design temperatures in
`data/metadata/design_load_settings.csv`:

- **Billing periods.** `start_date` to `end_date`, except in houses with
  `date_raw`. There, each period runs from the previous source date to the day
  before its own: for month labels, the calendar month before the label (house
  00056: the labelled month). With `--shifted-dates`, `start_date` to `end_date`
  in every house. Periods not covered by the house's weather file are left out. House 00069 is fitted once before its envelope upgrade and once
  after.
- **Balance point.** Periods whose mean ΔT is above τ* are fitted. τ* is the
  period mean ΔT that minimizes the RMSE of a constant mean at or below it and a
  linear fit above it (`utils.bill.find_optimal_threshold`, also used by
  `notebooks/bill/eda.qmd`).
- **Heat supply.** `consumption_btu` × equipment efficiency, divided by the
  period's hours. Efficiency is the mean of the rated AFUE and rated output ÷
  rated input (`utils.equipment.equipment_efficiency`). House 00003 has no rated
  AFUE, so its efficiency is rated output ÷ rated input.
- **ΔT.** Mean indoor temperature minus hourly outdoor temperature, with each
  hour floored at zero, averaged over the period. Indoor temperature is the mean
  of `indoor_temp_f` in `data_thermostat_1.csv`, or 70 °F without a thermostat.
- **Fit.** Heat supply = UA × ΔT − internal gains, by least squares with both
  coefficients non-negative.
- **95% prediction interval.** The same formula as for the thermostat data.
- **95% confidence interval.** Bayesian bootstrap: 10,000 refits
  (`BOOTSTRAP_SAMPLES`), each with Dirichlet(1, …, 1) weights on the fitted
  periods. The interval is the 2.5th to 97.5th percentile of the refits' heat
  supply at the design ΔT.
- **Small samples.** With `--exclude-small-samples`, a house whose billing
  periods cover fewer than 360 days (12 months of 30 days, `MIN_BILLED_DAYS`)
  gets no design load.

## For contributors

These commands are for developing the notebooks. The report commands above
are the only ones meant for people viewing results.

| Command                      | What it does                                                           |
| ---------------------------- | ---------------------------------------------------------------------- |
| `just`                       | List all commands                                                      |
| `just render`                | Build the notebooks that need no house number into `output/notebooks/` |
| `just render-one <file.qmd>` | Build one notebook                                                     |
| `just preview`               | Live preview that rebuilds when a notebook changes                     |
| `just check`                 | Format and lint everything (also runs on `git commit`)                 |
| `just check-clocks [house]`  | List thermostat and weather files that don't follow the local clock    |
| `just clean`                 | Delete built reports and caches                                        |

`just render` builds the notebooks listed under `render` in `_quarto.yml`
(`notebooks/metadata_analysis.qmd`). It skips the thermostat and bill notebooks
because they need a house number. To add an analysis that needs no house
number, create a new `.qmd` under `notebooks/`, add it to that list, and run
`just render`. File paths inside notebooks are relative to the repo root, so
`Path("data") / ...` works from any subfolder.

`just check` fixes files in place. If it reports a failure because it changed
something, run it again to confirm the tree is clean.

### Layout

| Path                         | Purpose                                                                                                                                         |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `data/metadata/`             | Homeowner survey responses and per-house design-load settings.                                                                                  |
| `data/equipment/`            | Heating equipment specs per house and thermostat.                                                                                               |
| `data/manual_j/`             | Manual J and energy-audit results: metadata and loads.                                                                                          |
| `data/thermostat/`           | Per-house thermostat CSVs, one folder per `house_id`.                                                                                           |
| `data/utility_bill/`         | Per-house gas-bill CSVs, one folder per `house_id`.                                                                                             |
| `data/weather/thermostat/`   | Hourly ERA5 weather per house, one file per `house_id`.                                                                                         |
| `data/weather/utility_bill/` | Hourly ERA5 weather over each house's billing periods, one file per `house_id`.                                                                 |
| `data/geo/`                  | Climate-zone, state-outline, and gazetteer files for maps.                                                                                      |
| `context/`                   | Research notes with sources: equipment specs, altitude rules, bill periods, bill units, and Manual J design temperatures (`context/sources/`).  |
| `utils/`                     | Python helpers for the notebooks and figures (loading and combining data, design-load fits, altitude derate, maps, style, merging report PDFs). |
| `notebooks/`                 | Quarto notebooks.                                                                                                                               |
| `figures/`                   | Scripts that save single figures and their captions to `output/figures/`.                                                                       |
| `output/`                    | Built reports. Not committed.                                                                                                                   |
| `Justfile`                   | The `just` commands listed above.                                                                                                               |
| `style/`                     | The figure standard (`FIGURE_STYLE.md`, implemented in `utils/style.py`) and TeX Gyre Termes, the font used in every PDF and figure.            |
| `pyproject.toml`             | Python version and dependencies, including Quarto.                                                                                              |
| `uv.lock`                    | Exact dependency versions. Commit changes to it.                                                                                                |
| `_quarto.yml`                | Quarto project settings.                                                                                                                        |
| `.pre-commit-config.yaml`    | Formatting and lint hooks run by `just check` and on commit.                                                                                    |
