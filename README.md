# DOE HP sizing

Research data and Quarto notebooks for heat pump sizing. The data are
thermostat logs from individual houses, stored as CSVs under `data/`. The
notebooks under `notebooks/` do exploratory analysis on them. This is not a
Python package; it is a small, self-contained repo for holding data and
rendering a few reports.

The only tools you install yourself are `git`, `uv`, and `just`. Everything
else is pinned in `uv.lock` and installed into the repo's `.venv` by
`just setup`: Python 3.12, every Python package, and Quarto, which includes
the Typst engine that makes the PDFs. Nothing uses a Python, Quarto, or LaTeX
installed elsewhere on your computer. The PDF font, TeX Gyre Termes, is
committed under `fonts/`.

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

This saves `output/house_00001/house_00001_design_load.pdf`.

To explore one house's utility bills against thermostat temperatures:

```sh
just bill-eda 1
```

This saves `output/house_00001/house_00001_bill_eda.pdf`.

If you come back later and the repo has changed, run `git pull` inside the
folder to get the latest version, then `just setup` again.

## Data

All data are plain CSVs in `data/`. Known equipment and data anomalies are
recorded house by house in [`data/anomalies.md`](data/anomalies.md). Read a
house's entry before analyzing it.

### `data/metadata/survey.csv`

One row per house (74 houses) with the homeowner survey responses. The
`house_id` is a zero-padded five-digit string (for example `00001`) and is the
key that links to the thermostat folders below. Every other column is prefixed
`survey.` to mark its source:

| Column                               | Meaning                                                                       |
| ------------------------------------ | ----------------------------------------------------------------------------- |
| `house_id`                           | Zero-padded five-digit house ID                                               |
| `survey.city`, `survey.state`        | Location of the house                                                         |
| `survey.conditioned_floor_area_sqft` | Conditioned floor area reported by the homeowner, ft²                         |
| `survey.original_construction_year`  | Year the house was built                                                      |
| `survey.n_floors`                    | Number of floors (`1`, `1.5`, `2`, or `3`)                                    |
| `survey.house_type`                  | Housing type, for example `Single Family Detached`; `Unknown` if not reported |

### `data/metadata/elevation.csv`

One row per house with the elevation used to adjust furnace output for
altitude (see `utils/equipment.py`).

| Column             | Meaning                                                                                                                                                                |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `house_id`         | Zero-padded five-digit house ID                                                                                                                                        |
| `elevation_ft`     | Elevation of the house, ft                                                                                                                                             |
| `elevation_source` | `equipment_specs` (from the equipment spec workbook) or `city_approximate` (the city's approximate elevation, for houses 00003, 00012, 00023, 00063, 00066, and 00074) |

### `data/thermostat/house_<house_id>/`

One folder per house, named with the same zero-padded ID
(`data/thermostat/house_00001/`). Each folder holds one CSV per thermostat,
`data_thermostat_<n>.csv` (most houses have one; a few have two or three).
Readings are at a 5-minute timestep. Every house except `00074` (no smart
thermostat) has data. House `00023` is a measured electric-resistance record
rather than an ecobee export; see `data/anomalies.md`.

Column names are `snake_case` with the unit at the end. Not every file has
every column: a column is absent when the house's raw export didn't have it.
The "Files" column counts the 83 ecobee files (all but house 00023) that have
each column.

The definitions below follow ecobee's developer API documentation. Quoted
phrases are ecobee's own definitions. ecobee doesn't document its data-download
CSV column by column, so each column is matched to an API field by name and
content. Statements marked "in these data" come from checking the files, not
from ecobee.

Timing, per ecobee:

- Times are thermostat time, the house's local time, with daylight saving
  applied.
- Each row is a 5-minute interval, and a reading is "the value at the start of
  the interval and is not an average".
- Runtime columns (`*_sec`) are seconds of operation during the interval, from
  0 to 300.

Core columns:

| Column                     | ecobee API field                | Unit       | Files | What it is                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| -------------------------- | ------------------------------- | ---------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `timestamp`                | date and time                   | local time | 83    | Start of the 5-minute interval, `YYYY-MM-DD HH:MM:SS`, in thermostat (local) time with daylight saving. At the November fall-back, 01:00–01:55 appears twice; both copies are real readings.                                                                                                                                                                                                                                                  |
| `system_setting`           | `hvacMode`                      | text       | 83    | "The Mode the system was in": the thermostat's HVAC mode setting, `heat`, `cool`, `auto`, or `off`. ecobee also defines `auxHeatOnly`; it doesn't occur here.                                                                                                                                                                                                                                                                                 |
| `system_mode`              | `zoneHvacMode`                  | text       | 83    | What the equipment was doing at the start of the interval: `heatStage1On`, `heatStage2On`, `heatOff`, `compressorCoolStage1On`, `compressorCoolStage2On`, or `compressorCoolOff`. ecobee lists the `heatStage` values as auxiliary heat, its term for gas, electric, or boiler heat; its heat pump, third-stage, and economizer values don't occur here.                                                                                      |
| `heat_setpoint_f`          | `zoneHeatTemp`                  | °F         | 83    | "The set heat temperature": the heating setpoint in effect, from the schedule or a hold. In these data it still shows the current setpoint while Smart Recovery pre-heats for the next one, and it doesn't include `dm_offset`.                                                                                                                                                                                                               |
| `cool_setpoint_f`          | `zoneCoolTemp`                  | °F         | 80    | "The set cool temperature": the cooling setpoint in effect.                                                                                                                                                                                                                                                                                                                                                                                   |
| `indoor_temp_f`            | `zoneAveTemp`                   | °F         | 83    | "The recorded average temperature" (the export's "Current Temp"), which the thermostat controls on. Each comfort setting has its own list of sensors, which "are used for temperature averaging within that climate". It can include the thermostat and any remote sensors. When the schedule changes comfort settings, this value can step when no sensor does. In houses 00007 and 00008 it may include sensors whose columns were dropped. |
| `indoor_humidity_pct`      | `zoneHumidity`                  | %RH        | 83    | "The average humidity." In these data it equals `thermostat_humidity_pct` in every row where both exist.                                                                                                                                                                                                                                                                                                                                      |
| `thermostat_temp_f`        | thermostat's temperature sensor | °F         | 81    | The thermostat's own built-in temperature sensor. It can differ from `indoor_temp_f` by several degrees when other sensors are averaged in, or when the thermostat sits near a heat source.                                                                                                                                                                                                                                                   |
| `thermostat_humidity_pct`  | thermostat's humidity sensor    | %RH        | 81    | The thermostat's own humidity sensor.                                                                                                                                                                                                                                                                                                                                                                                                         |
| `remote_sensor_<n>_temp_f` | remote sensor's temperature     | °F         | 62    | Temperature from remote room sensor `n`, numbered in the raw export's column order. Room names are removed. Blank when the sensor wasn't reporting. A few sensors sit in unconditioned spaces; see `data/anomalies.md`.                                                                                                                                                                                                                       |
| `outdoor_temp_f`           | `outdoorTemp`                   | °F         | 83    | "The outdoor temperature", from ecobee's weather data for "the thermostat's location", not a sensor at the house. In these data it updates about 30 times a day and repeats between updates.                                                                                                                                                                                                                                                  |
| `wind_speed_kmh`           | `wind`                          | km/h       | 82    | "The wind speed." In these data it is 0 or blank in every row of every file, so it carries no information.                                                                                                                                                                                                                                                                                                                                    |
| `heat_stage_1_sec`         | `auxHeat1`                      | s, 0–300   | 83    | "The auxiliary heat runtime": furnace runtime. It counts all heating time, including time on stage 2, so it's total furnace runtime. In these data, every row with 300 s of stage 2 also has 300 s here. On a two-stage furnace, low-fire time is `heat_stage_1_sec - heat_stage_2_sec`.                                                                                                                                                      |
| `heat_stage_2_sec`         | `auxHeat2`                      | s, 0–300   | 12    | "The auxiliary 2nd stage heat runtime": seconds on high fire. Only in two-stage houses whose thermostats control the staging.                                                                                                                                                                                                                                                                                                                 |
| `cool_stage_1_sec`         | `compCool1`                     | s, 0–300   | 82    | "The compressor cool runtime": seconds of air conditioning, including any time on stage 2.                                                                                                                                                                                                                                                                                                                                                    |
| `cool_stage_2_sec`         | `compCool2`                     | s, 0–300   | 5     | "The compressor 2nd stage cool runtime."                                                                                                                                                                                                                                                                                                                                                                                                      |
| `fan_sec`                  | `fan`                           | s, 0–300   | 83    | "The fan runtime": seconds the thermostat ran the fan. If the thermostat isn't set to control the fan during heating, the blower is "controlled by furnace" (ecobee's `fanControlRequired` setting). The thermostat then logs little or no fan time while heating, as 23 thermostats here do (see `data/anomalies.md`). The fan can also run on briefly after a cycle (ecobee's "dissipation time").                                          |

Because a reading is taken at the start of the interval, `system_mode` and the
runtime columns can disagree within a row:

- a `heatOff` row has some heat runtime when a cycle started during the
  interval;
- a `heatStage1On` row has less than 300 s when a cycle ended during it.

Use the runtime columns for amounts.

Optional columns, present only when the thermostat or its equipment has them:

| Column                    | ecobee API field    | Unit          | Files | What it is                                                                                                                                                                                                                                                                                                                    |
| ------------------------- | ------------------- | ------------- | ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `humidity_setpoint_pct`   | `desiredHumidity`   | %RH           | 12    | "The desired humidity set point." In these data the humidifier never runs while it's 0.                                                                                                                                                                                                                                       |
| `humidifier_sec`          | `humidifier`        | s, 0–300      | 12    | "The humidifier runtime."                                                                                                                                                                                                                                                                                                     |
| `air_quality`             | not documented      | index         | 23    | Air-quality score from the thermostat's air-quality sensor. ecobee's developer documentation doesn't define it or its scale. In these data typical values are around 100.                                                                                                                                                     |
| `air_quality_accuracy`    | not documented      | 0–4           | 23    | The accuracy level the sensor reports for its air-quality readings. Not defined in ecobee's documentation. In these data it's 4 in 93% of rows.                                                                                                                                                                               |
| `voc_ppm`                 | not documented      | as exported   | 23    | Volatile organic compounds. The export labels it ppm, but in these data the values (median about 1,500, up to 1,000,000) look more like ppb. The unit isn't verified.                                                                                                                                                         |
| `co2_ppm`                 | `co2` sensor        | ppm           | 23    | Carbon dioxide from the thermostat's sensor; ecobee documents CO₂ sensors in ppm. In these data it never goes below exactly 400.                                                                                                                                                                                              |
| `air_pressure`            | not documented      | Pa (inferred) | 31    | Barometric pressure at the thermostat. ecobee doesn't document the unit; the values (about 78,000–105,000) fit pascals.                                                                                                                                                                                                       |
| `dm_offset`               | `dmOffset`          | °F            | 1     | House 00014 only. "The Demand Management temperature adjustment value the thermostat applied to the desired temperature"; Demand Management is ecobee's interface for utilities. In these data it's 0 to −3.4 °F, blank in the raw export where no adjustment applied (filled with 0), and not included in `heat_setpoint_f`. |
| `dehumidify_setpoint_pct` | `desiredDehumidity` | %RH           | 1     | House 00027 only. "The desired dehumidification set point."                                                                                                                                                                                                                                                                   |
| `dehumidifier_sec`        | `dehumidifier`      | s, 0–300      | 1     | House 00027 only. "The dehumidifier runtime."                                                                                                                                                                                                                                                                                 |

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
- **Where the values come from.** Sources and the online check of every unit
  are in `context/equipment_specs.md`. The altitude rules are in
  `context/altitude_derating.md`.

| Column                                      | Meaning                                                                                                                            |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `house_id`, `thermostat_id`                 | House number and thermostat number (`data_thermostat_<n>.csv`)                                                                     |
| `equipment_id`                              | Heating unit number within the house                                                                                               |
| `heating_type`                              | `natural_gas_furnace` or `electric_resistance`                                                                                     |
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

### `data/utility_bill/house_<house_id>/`

One folder per house, same `house_id` as the thermostat folders. Each folder
holds that house's gas-bill CSV as `data.csv`, with one row per billing
period, and hourly outdoor weather as `weather_data.csv` (ERA5
`temperature (degC)`):

| Column                                    | Meaning                                    |
| ----------------------------------------- | ------------------------------------------ |
| `start_date`, `end_date`                  | Inclusive first and last day of the period |
| `consumption_therms` or `consumption_ccf` | Billed use in the original unit            |
| `consumption_btu`                         | The same use converted to BTU              |

## Notebooks

Quarto notebooks (`.qmd`) live under `notebooks/`. Rendering runs the Python in
each one and writes HTML to `output/` (gitignored). Rendering always
re-executes the code, so new data show up without editing the notebooks.

| Notebook                               | What it does                                                                                                                                                                                                                                                                                                                                                   |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `notebooks/eda.qmd`                    | Generic summary of every CSV directly inside `data/`: shape, column types, missing values, numeric summary, and histograms.                                                                                                                                                                                                                                    |
| `notebooks/thermostat/eda.qmd`         | Thermostat exploration for one house. Converts temperatures to °C, computes heat-stage runtime fraction per interval, and plots about four days of heat setpoint vs. indoor temperature to show nighttime setback patterns.                                                                                                                                    |
| `notebooks/thermostat/design_load.qmd` | Heating design load for one house. Extracts each nighttime setback and recovery period, averages by day, fits a 1R1C model once by non-negative least squares, and extrapolates to design conditions with a 95% prediction interval.                                                                                                                           |
| `notebooks/bill/eda.qmd`               | Utility-bill exploration for one house. Joins each billing period to the mean thermostat indoor temperature (or 70 °F if `data_thermostat_1.csv` is missing) and ERA5 outdoor `temperature (degC)` from `weather_data.csv`, finds the $\Delta T$ threshold that splits baseload from heating months, and plots monthly average heat supply against $\Delta T$. |

The thermostat and bill notebooks read the house number from the `HOUSE_ID`
environment variable (set for you by `just thermostat-eda <id>`,
`just thermostat-design-load <id>`, and `just bill-eda <id>`) and process every
CSV in that house's folder, each on its own page.

## For contributors

These commands are for developing the notebooks. The report commands above
are the only ones meant for people viewing results.

| Command                      | What it does                                           |
| ---------------------------- | ------------------------------------------------------ |
| `just`                       | List all commands                                      |
| `just render`                | Build the general data-summary report into `output/`   |
| `just render-one <file.qmd>` | Build one notebook                                     |
| `just preview`               | Live preview that rebuilds when a notebook changes     |
| `just check`                 | Format and lint everything (also runs on `git commit`) |
| `just clean`                 | Delete built reports and caches                        |

`just render` skips the thermostat and bill notebooks because they need a house
number.
To add an analysis, create a new `.qmd` under `notebooks/` and run
`just render`. File paths inside notebooks are relative to the repo root, so
`Path("data") / ...` works from any subfolder.

`just check` fixes files in place. If it reports a failure because it changed
something, run it again to confirm the tree is clean.

### Layout

| Path                      | Purpose                                                           |
| ------------------------- | ----------------------------------------------------------------- |
| `data/metadata/`          | Homeowner survey responses and elevation (one row per house).     |
| `data/equipment/`         | Heating equipment specs per house and thermostat.                 |
| `data/thermostat/`        | Per-house thermostat CSVs, one folder per `house_id`.             |
| `data/utility_bill/`      | Per-house gas-bill CSVs, one folder per `house_id`.               |
| `context/`                | Research notes with sources: equipment specs, altitude rules.     |
| `utils/`                  | Python helpers for the notebooks (loading data, altitude derate). |
| `notebooks/`              | Quarto notebooks.                                                 |
| `output/`                 | Built reports. Not committed.                                     |
| `Justfile`                | The `just` commands listed above.                                 |
| `fonts/`                  | TeX Gyre Termes, the font used in every PDF and figure.           |
| `pyproject.toml`          | Python version and dependencies, including Quarto.                |
| `uv.lock`                 | Exact dependency versions. Commit changes to it.                  |
| `_quarto.yml`             | Quarto project settings.                                          |
| `.pre-commit-config.yaml` | Formatting and lint hooks run by `just check` and on commit.      |
