# House data anomalies

Equipment, control, and data-quality issues in each house's data, and how to
handle them. Read a house's entry before analyzing it.

- House numbers match `data/metadata/survey.csv`.
- "Thermostat N" means `data/thermostat/house_#####/data_thermostat_N.csv`.
- Equipment specs are in `data/equipment/equipment.csv`.
- Times are local, as in the data files.

## Applies to every house

- **Timestamps** are unique, except at the November fall-back (01:00–01:55,
  e.g. 2024-11-03): both copies of that hour are real readings, and they're
  interleaved in the files, so they can't be told apart.
- **No personal information.** There are no motion, occupancy, room-name, or
  schedule-name columns.
- **Remote sensors** are numbered `remote_sensor_1_temp_f`, …. Some read
  far outside room temperature (houses 30 and 48). Many are blank for part
  of the record, because sensors were added or removed partway through.
- **Coverage.** Some exports cover two winters with the months between missing,
  which shows up as one gap of 150–300 days.
- **Stage runtime.** `heat_stage_1_sec` counts all heating time, including time
  on stage 2: every row with 300 s of stage 2 also has 300 s of stage 1. Low-fire
  time is `heat_stage_1_sec - heat_stage_2_sec`. Cooling stages work the same
  way.
- **Unlogged stages.** These two-stage furnaces have thermostats that log a
  single heating stage: houses 4, 5, 12, 13, 16, 35, 37, 43, 50, 52, 58, 69, and
  70. House 26's furnace modulates, also with a single-stage thermostat.
  - The files don't show the firing rate. Heat delivered is between all runtime
    at low fire and all at high fire. High fire is 50–55% above low fire (house
    16: 33%; house 26: twice the minimum rate).
- **Equipment specs.** `equipment.csv` has each unit's rated values and
  manufacturer on-delay (`on_delay`). Their sources, and the units whose
  values couldn't be verified, are in `context/equipment_specs.md`. Output at
  altitude is computed by `utils/equipment.py`.
- **Indoor temperature.** `indoor_temp_f` is the ecobee's current temperature,
  the value it controls on: the average of the sensors assigned to the current
  comfort setting. `thermostat_temp_f` is the thermostat's own sensor.
  The analysis uses `indoor_temp_f`.
  - The two can differ by several degrees (houses 13, 61, 67).
  - When the schedule switches comfort settings, the set of sensors averaged
    can change, so `indoor_temp_f` can step up or down while no sensor does.
  - House 4: on evenings in January 2024, from about 20:30–21:30 the reading
    equals remote sensor 2 alone, 3–5 °F below the other sensors.
  - House 42: on 16 winter mornings and nights, the reading dipped 1–5 °F
    during long heat calls while the thermostat's own sensor rose.
- **Fan runtime.** `fan_sec` records the thermostat's fan call, not a
  measurement of the blower.
  - These 23 thermostats show the fan on in fewer than half of their
    full-heat intervals, most of them almost never: houses 2, 5, 8, 10,
    12, 20 (thermostat 2), 21, 24, 26, 32, 36, 43, 45, 48, 52, 55, 56, 61, 67
    (thermostat 1), 68, 70, 72, and 73.
- **Pre-heating above setpoint.** ecobee's Smart Recovery starts heating early
  so the house reaches the next scheduled setpoint on time. `heat_setpoint_f`
  still shows the current setpoint while it does.
  - During recovery, the target is the upcoming setpoint, not the logged one.
    No correction is applied to the data.
  - 40 of 83 thermostats spend at least 3% of their full-heat intervals with
    indoor more than 1 °F above setpoint. For each of them, the setpoint rises
    within the next 3 hours in 85–100% of those intervals.
  - Share of full-heat intervals more than 1 °F above setpoint ("17-2" means
    house 17, thermostat 2):

    | Thermostat | Share | Thermostat | Share | Thermostat | Share | Thermostat | Share |
    | ---------- | ----- | ---------- | ----- | ---------- | ----- | ---------- | ----- |
    | 60         | 56%   | 27         | 22%   | 16         | 15%   | 57         | 6.9%  |
    | 55         | 52%   | 51-2       | 21%   | 65         | 13%   | 72         | 6.5%  |
    | 29         | 50%   | 49         | 19%   | 42         | 11%   | 56         | 6.2%  |
    | 17-2       | 44%   | 43         | 18%   | 62         | 9.7%  | 21         | 5.4%  |
    | 33         | 36%   | 69         | 19%   | 17-1       | 8.8%  | 46         | 5.2%  |
    | 47         | 34%   | 73         | 17%   | 34         | 7.8%  | 26         | 4.9%  |
    | 3          | 33%   | 24         | 17%   | 22-2       | 7.6%  | 39         | 4.5%  |
    | 10         | 31%   | 4          | 17%   | 48         | 7.6%  | 22-1       | 3.9%  |
    | 67-1       | 28%   | 11         | 16%   | 59         | 7.0%  | 36         | 3.2%  |
    | 14         | 22%   | 50-3       | 15%   | 67-2       | 7.0%  | 18         | 3.0%  |
- **Longest full-on runs.** These furnaces ran without a break for 9 hours or
  more, and the runs aren't in "Time windows to exclude":
  - house 44: 22.5 h at about 14 °F;
  - house 42: 15 h at about 4 °F;
  - house 72: 13 h at about −15 °F;
  - house 52: 11.6 h at about 10 °F;
  - house 49: 9 h at about −7 °F.

## Time windows to exclude

There are three kinds of window:

1. **Heating failures.** Heat was called for hours while indoor temperature
   fell, in weather where the same furnace otherwise runs well below full.
   Exclude these windows when estimating heat delivered or fitting a model.
2. **Unrepresentative indoor readings.** One sensor fell 7 °F or more within 2.5
   hours while the furnace ran. Exclude these windows from anything that uses
   indoor temperature.
3. **Envelope upgrades.** The house's envelope changed during the window. Analyze
   the data before and after it separately, and don't use the data inside it.

"From" is the first reading to drop; "To" is the first reading to keep. The same
windows are in the exclusion columns of
`data/metadata/design_load_settings.csv`, which `utils.thermostat.load_house()`
uses to set its `exclude_heat` and `exclude_indoor` flags, and
`utils/periods.py` to split a record at an envelope upgrade.

### Heating failures

| House | Thermostat | From             | To               | Outdoor  | What the data show                                                                                                                                   |
| ----- | ---------- | ---------------- | ---------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | 1          | 2024-12-02 01:30 | 2024-12-02 11:15 | 15–25 °F | Continuous heat call; every sensor fell (thermostat 62.1 → 54.2 °F). Indoor rose again from 11:15.                                                   |
| 31    | 1          | 2025-02-19 14:00 | 2025-02-20 12:00 | 3–20 °F  | Furnace on 95–100% of every hour for 17 hours; indoor fell from 70.0 to 63.5 °F. On every other cold day it runs well below full.                    |
| 68    | 1          | 2025-03-23 13:00 | 2025-03-24 10:15 | 35–42 °F | Smaller temperature rise per cycle from 12:00, then a continuous call from 13:45; indoor fell 68.0 → 64.8 °F. Thermostat offline 12 hours overnight. |
| 69    | 1          | 2023-12-18 11:45 | 2023-12-18 15:30 | 45–51 °F | Continuous heat call; thermostat sensor fell 68.2 → 64.9 °F. Indoor rose again from 15:30.                                                           |

- In houses 1, 68, and 69, the thermostat was offline shortly before indoor
  temperature began to rise again.
- Details are in each house's entry.

### Envelope upgrades

| House | From             | To               |
| ----- | ---------------- | ---------------- |
| 69    | 2023-04-20 00:00 | 2024-03-25 00:00 |

### Unrepresentative indoor readings

| House | Thermostat | From             | To               | What the data show                                                                                                                   |
| ----- | ---------- | ---------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 4     | 1          | 2024-12-09 11:30 | 2024-12-09 15:30 | Thermostat sensor dropped 7 °F within 30 minutes and stayed near 60 °F, while both remote sensors warmed 3–4 °F.                     |
| 4     | 1          | 2025-02-13 08:00 | 2025-02-13 10:30 | Thermostat sensor fell from 72.3 to 55.3 °F in 2.5 hours while the remote sensors held steady.                                       |
| 71    | 1          | 2024-01-08 08:00 | 2024-01-08 10:00 | Remote sensor 1 fell 16 °F in 80 minutes and the thermostat 4 °F, with the furnace flat out; both recovered within about 45 minutes. |

In the two house 4 windows, the furnace ran 97% and 95% of the time, and
`indoor_temp_f` was below the setpoint in 94% and 100% of the readings.

### What these windows cover, and what isn't excluded

The windows come from looking for long heat calls: stretches of 2 hours or
more with heat on at least 90% of the time while the house cooled, and
stretches of 4 hours or more fully on in weather where the furnace is usually
on at most half the time. Shorter events, and events with the heat off, aren't
covered.

These events are **not** excluded:

- **Deep cold,** with runtime in line with the furnace's usual runtime at that
  outdoor temperature:
  - house 42 (2024-01-14 afternoon, 2024-01-15, 2025-01-21);
  - house 52 (2025-01-22 to 01-23);
  - house 71 (2024-01-17, 2024-01-21);
  - house 72 (2024-01-13 to 01-15).
- **Setback recoveries,** where the house warmed several degrees:
  - houses 28 (2024-02-19), 59 (2025-02-20), 60 (2025-01-23 and 2024-12-04),
    and 72 (2024-03-24);
  - house 22, several winter mornings when its setpoint rose 2–3 °F.
- **Shifts in the sensor average,** where the thermostat's own sensor rose while
  `indoor_temp_f` fell:
  - house 4 (2024-01-14 to 01-16, evenings);
  - house 19 (2024-01-14, at −4 °F);
  - house 42 (16 mornings and nights in 2024–2025);
  - house 52 (2025-01-08);
  - house 8 (a single dip at 2025-01-22 08:00).
- **Short dips.** The sensors fell 1–3 °F within roughly an hour
  while the furnace ran, then recovered under continued heat:
  - house 31, 2025-01-16 06:30–08:00, at 20 °F;
  - house 49, 2024-02-28 08:30–09:30, at 16 °F, on stage 2;
  - house 71, 2024-03-01 12:40–14:40, at 42 °F: the thermostat sensor fell
    1 °F during a 2-hour call, and the remote sensor didn't.

## Equipment in the data

Across every house with an ecobee export (all but 23 and 74):

- No heat pump columns.
- Only standard furnace and AC system modes.
- No single-stage equipment whose thermostat logs stage 2.
- Twelve two-stage furnaces log stage 2 (table below). Thirteen others, and
  house 26's modulating furnace, don't (see "Unlogged stages").

Share of heating time on stage 2, for the two-stage houses that log it:

| House         | 6   | 8  | 9    | 25  | 28   | 36   | 44   | 47 | 49  | 55  | 66  | 72   |
| ------------- | --- | -- | ---- | --- | ---- | ---- | ---- | -- | --- | --- | --- | ---- |
| Stage 2 share | 23% | 9% | 1.2% | 13% | 1.7% | 1.0% | 1.2% | 6% | 11% | 14% | 22% | 20%† |

† 5% in January–March 2024 and 38% in January–March 2025; see the house 72 entry.

## Shared-furnace test for multi-thermostat houses

For each thermostat, the test compares how fast its temperature rises while it
heats, with and without another thermostat heating at the same time. It's a
regression on 5-minute steps, November–March, controlling for indoor–outdoor
temperature difference and hour of day.

In every house below, the files' clocks line up exactly (identical outdoor
temperature feed at zero lag).

| House | Thermostats | `equipment.csv`              | Test result                                                                                  |
| ----- | ----------- | ---------------------------- | -------------------------------------------------------------------------------------------- |
| 13    | 2           | separate, identical units    | zone 1 warms slower when zone 2 heats; zone 2 doesn't when zone 1 heats                      |
| 17    | 2           | separate, 53,000 and 72,000  | zone 2 has no sustained calls without zone 1                                                 |
| 20    | 2           | separate, 48,700 each        | neither zone warms slower                                                                    |
| 22    | 2           | separate, 72,000 each        | zone 1 cools while zone 2 calls; zone 2 warms faster when both call                          |
| 50    | 3           | one shared two-stage furnace | every zone warms slower when another heats                                                   |
| 51    | 2           | separate, 70,000 and 58,000  | neither zone warms slower                                                                    |
| 67    | 2           | one shared furnace           | both zones warm slower when the other heats                                                  |
| 71    | 3           | 1 and 2 shared, 3 separate   | zones 1 and 2 warm slower when the other heats; −10% to +8% between zone 3 and the other two |

### The two-furnace houses side by side

The same houses without the regression. Each number is a zone's average warming
rate in °F/h, measured by its own thermostat sensor.

- **Which intervals count:** steady ones, where each thermostat is fully on or
  fully off for both this and the previous 5 minutes.
- **When:** November–March, at 15–45 °F outdoors.

| House | Zone 1 heating: alone → with zone 2 | Zone 2 heating: alone → with zone 1 | Zone 1 idle: neither heating → zone 2 heating | Zone 2 idle: neither heating → zone 1 heating |
| ----- | ----------------------------------- | ----------------------------------- | --------------------------------------------- | --------------------------------------------- |
| 51    | 4.0 → 6.2                           | 4.3 → 5.7                           | −1.6 → −0.5                                   | −1.0 → 0.0                                    |
| 13    | 5.7 → 2.3                           | 3.6 → 3.4                           | −0.3 → −1.9                                   | −0.3 → −0.5                                   |
| 22    | 1.6 → −3.3                          | 0.1 → 3.8                           | −2.4 → −3.0                                   | −1.5 → +1.0                                   |
| 17    | 8.0 → no data                       | never heats alone                   | no data                                       | −1.2 → +2.6                                   |

- House 22's figures cover 6 hours (zone 2 alone) and 10 hours (both).
- In house 17, 72% of thermostat 2's heating intervals overlap thermostat 1's.

The rates in the house entries are from the regression.

## By house

### House 1

- **Heating failure, 2024-12-02 01:30–11:15** (exclude):
  - The overnight setpoint was 65 °F, and the heat was off from 22:30 while the
    house drifted down to it. At 01:30 the thermostat started calling, and from
    01:55 the call was continuous.
  - Over the next six hours, at 15–20 °F outdoors, every sensor fell:
    - thermostat 62.1 → 54.2 °F;
    - `indoor_temp_f` 64.5 → 55.4 °F;
    - the three remote sensors by 3–8 °F.

    The scheduled setpoint rose to 68 °F at 05:00. At that outdoor temperature,
    this furnace normally runs about a third of the time and is rarely on for
    a full hour.
  - At 07:50 the system was switched off. The thermostat was offline 08:20–08:40
    and 10:15–11:10. It logged about 12 minutes of heat at 08:45–08:55 while
    set to off.
  - Heat came back on at 11:15. The house warmed from 56.3 to 59.8 °F in
    30 minutes and to 66.4 °F by 12:30.

### House 4

- **`indoor_temp_f` dips on evenings in January 2024:**
  - On 2024-01-14 to 01-16, at 2–6 °F outdoors, `indoor_temp_f` fell about
    2 °F during 2–3-hour evening heat calls.
  - Every individual sensor rose: the thermostat 0.4–3.0 °F, the remote sensors
    0.8–4.9 °F.
  - From about 20:30–21:30, `indoor_temp_f` equals remote sensor 2 alone.
- **Thermostat sensor drop, 2024-12-09 11:30–15:30** (exclude from
  indoor-temperature analysis):
  - The thermostat's own sensor dropped from 69.2 to 62.2 °F within 30 minutes
    and stayed at 59–61 °F.
  - Meanwhile, both remote sensors warmed 3–4 °F (69.2 → 72.0 and
    66.1 → 70.5 °F) at about 50 °F outdoors.
  - The furnace ran 97% of the time. `indoor_temp_f` was between about 60 and
    68 °F.
  - At 15:30 the thermostat sensor was back at 68 °F.
- **Thermostat sensor drop, 2025-02-13 08:00–10:30** (exclude from
  indoor-temperature analysis):
  - The thermostat sensor fell from 72.3 to 55.3 °F while the remote sensors
    held at 66–70 °F, at about 22 °F outdoors.
  - It was back to 64.8 °F by 10:30 and 68.5 °F by 11:30.

### House 5

- **Two-stage furnace** (Johnson Controls TM9Y, 50,000 / 77,000 BTU/h output).
  The thermostat logs one stage.
- **High-fire start.** Per the equipment specs, the furnace runs on high fire
  for 20 s after the on-delay at every start, whatever stage is called.
  `equipment.csv` has `high_fire_start_secs` 20.

### House 7

- **Remote sensors not in the file.** The house had two more remote sensors than
  the file's three, one of them reporting through the whole 2024–25 heating
  season.

### House 8

- **Remote sensor not in the file:** one that reported for about a year.

### House 12

- Two-stage furnace (Carrier 59TP6, 38,000 / 58,000 BTU/h output), but the
  thermostat logs one stage.

### House 13

- **Two separate, identical furnaces,** one per thermostat (confirmed). Each is
  a two-stage Bosch BGH96M080B3B (49,000 / 76,000 BTU/h output). Neither
  thermostat logs stage 2.
- **Zone 1:** heating alone, it warms about 5.7 °F/h. When zone 2 is also
  heating flat out, that drops to about 2.1 °F/h. The drop holds in steady
  periods with no setpoint change. While zone 1 is idle, it cools about
  1.9 °F/h when zone 2 heats, against 0.2 °F/h otherwise.
- **Zone 2:** it warms 3.6 °F/h alone and 3.3 °F/h with zone 1 heating.
- **Thermostat 2's own sensor reads above `indoor_temp_f`:** by about 4.3 °F in
  winter, with the 95th percentile of the difference at 8.4 °F.

### House 14

- Single-stage, per the equipment specs (Nordyne FG6RC, 92,000 BTU/h output).
- **Demand Management adjustments** (`dm_offset`, see the README) on 16 days in
  January–February 2024, most often 16:00–20:00. `heat_setpoint_f` doesn't
  include them.

### House 17

- Record covers three months only (2023-12-01 to 2024-03-01).
- **Thermostat 2 almost never calls for heat:** 0.29 h/day over 91 winter days,
  on a 72,000 BTU/h furnace. Its space stays at or above setpoint 91% of the
  time (mean 69.8 °F against a mean setpoint of 66.1 °F).
- **Idle zone 2.** While zone 2 is idle, it warms about 2.3 °F/h when
  zone 1's furnace runs, against cooling 0.5 °F/h otherwise.
- **When zone 2 does heat,** it warms about 19 °F/h. All its sustained calls
  happened while zone 1 was also heating.
- Neither thermostat has remote-sensor data.

### House 18

- The file has no `cool_setpoint_f`.
- Record covers 15 days only (2025-02-16 to 2025-03-03).

### House 22

- Two separate units of the same model and capacity (72,000 BTU/h).
- **What the data show:**
  - While thermostat 1's unit runs, zone 1 warms about 2.2 °F/h, and an idle
    zone 2 about 1.6 °F/h.
  - While only thermostat 2 calls, zone 2 warms about 0.25 °F/h.
  - While thermostat 2 calls, zone 1 cools: about 2.7 °F/h when idle, and
    3–4 °F/h even while its own unit runs flat out.
  - When both call, zone 2 warms about 3.8 °F/h.
  - These hold in steady periods with no setpoint changes, and the two files'
    clocks line up.
- Thermostat 2 heats 0.5 h/day in winter, and its space stays at or above
  setpoint 90% of the time.
- Both thermostats log cool stage 2.

### House 23

- **Electric resistance heat,** measured directly, not an ecobee export. Its
  file has its own 7 columns (see the README); heat supplied is the measured
  power.
- Record covers 8 days only (2024-11-27 to 2024-12-05).
- **No outdoor temperature in the record.** The analysis uses ERA5 weather
  (`data/weather/thermostat/house_00023.csv`), in local time like the record.

### House 26

- **Modulating furnace** (Goodman GMVM97). It fires anywhere from
  38,800 to 77,600 BTU/h output, with a single-stage thermostat.
  - `equipment.csv` stores the minimum rate as stage 1 and the maximum as
    stage 2, with `furnace_stages` set to `modulating`.
  - The firing rate isn't logged, so heat delivered can only be bracketed.

### House 27

- Has a dehumidifier (`dehumidify_setpoint_pct`, `dehumidifier_sec`; see the
  README).

### House 28

- **Two-stage, 47,040 / 68,000 BTU/h output** (49,000 / 70,000 input).
- **High-fire start.** Per the equipment specs, the furnace runs on high fire
  for 20 s after the on-delay, whatever stage the thermostat calls for. The
  thermostat doesn't log this, so it has to be modeled from cycle starts.
  `equipment.csv` has `on_delay` 33 and `high_fire_start_secs` 20.
- At 5,351 ft, output is about 79% of rating (see
  `context/altitude_derating.md`).
- The thermostat logs real stage 2 calls: 183 intervals, 1.7% of heating time.

### House 30

- **Two remote sensors read far outside room temperature.** Remote sensor 1
  reads 14–134 °F, with about 22,000 readings outside 40–100 °F. Remote sensor
  3 reads 30–98 °F.

### House 31

- Large house (3,873 ft²) with a 93,000 BTU/h furnace and no remote sensors.
- **Heating failure, 2025-02-19 14:00 to 2025-02-20 12:00** (exclude):
  - From 14:00, at about 20 °F, the furnace ran 74–100% of every hour, against
    about 37% normally at that temperature. From 19:00 until noon the next
    day, it ran 95–100% of every hour.
  - Indoor fell from 70.0 to 63.5 °F by 07:00, as outdoor fell to 3 °F,
    against a constant 70 °F setpoint. It recovered to 70 °F by noon as
    outdoor rose to 15 °F.
- **Other cold days.** In the rest of the record, this furnace ran:
  - 60% of the time at 0–5 °F outdoors;
  - never for a full hour below 15 °F (243 hours);
  - 59% of the day on 2025-01-21, at about 1 °F.

  The day before the episode (2025-02-18) averaged 47% runtime at 9 °F.
- **Not excluded:** on 2025-01-16 06:30–08:00, at 20 °F, the house fell 1.8 °F
  while heating flat out. It recovered under full heat by 09:30.

### House 32

- Data are from 2020 (2020-02-06 to 2020-03-22). Most other houses are
  2023–2025.
- The file has no thermostat-sensor columns (`thermostat_temp_f`,
  `thermostat_humidity_pct`) and no remote sensors.

### House 39

- Record covers 21 days (2025-01-21 to 2025-02-10), and 43% of the rows are
  blank.

### House 42

- **`indoor_temp_f` dips during long heat calls.** On 16 winter
  mornings and nights in 2024–2025, `indoor_temp_f` dipped 1–5 °F during
  multi-hour calls while the thermostat's own sensor rose.

### House 44

- **Two-stage (31,200 / 48,000 BTU/h).** Stage 2 is 1.2% of heating time.
- **Low fire in cold weather:**
  - Below 25 °F outdoors, it runs 81% of the time while stage 2 runs 0.5%.
  - Longest stretch: 22.5 h on low fire without a break, starting 2024-01-14
    15:20 at about 14 °F outdoors, with zero stage 2.
  - Indoor temperature stayed 0.1–2.1 °F below the 71 °F setpoint the whole
    time.
- Logs cool stage 2.

### House 48

- **Two remote sensors follow outdoor temperature.** Remote sensor 4 reads
  15–118 °F (r = 0.98 with outdoor), and remote sensor 6 reads 33–99 °F
  (r = 0.89).

### House 50

- **Three thermostats, one two-stage furnace** behind a zone panel.
  `equipment_id` is 1 for all three.
  - The furnace is a Carrier 58CVA070, 35,000 / 54,000 BTU/h output.
- **Shared-furnace test:**
  - Every zone warms slower when another zone heats at the same time:
    44–50% slower for zone 1, 23% (with zone 1) and 103% (with zone 3) for
    zone 2, and 36–51% for zone 3.
  - All six pairs exclude zero, and the pattern holds in steady-setpoint
    periods.
- **Runtime by zone.** Zone 3 calls the most (516 h, against 220 h for
  zone 2 and 96 h for zone 1). Zone 1 warms about 14 °F/h and cycles in about
  5-minute runs.
- **Stage 2 not logged.** None of the thermostats logs it.
- **Furnace runtime** is the union of the three calls in each interval. On the
  coldest day, the per-interval maximum gives 13.5 h, the upper bound is 13.7 h,
  and the sum of the three is 16.2 h.
- Two or more zones call at once in 14% of heating intervals.

### House 58

- **Two-stage, 38,000 / 58,000 BTU/h.**
- **Stage 2 not logged.** The thermostat logs only stage 1 (the file has no
  stage 2 column). Heat delivered is between 38,000 and 58,000 BTU/h of runtime.

### House 59

- **Propane, not natural gas.** The bill data are propane deliveries to a
  tank (22 deliveries, 2018-01-15 to 2025-01-14), and `equipment.csv` lists
  the furnace as `propane_furnace`.
- **How the bill use is measured:**
  - Use is the drop in the tank gauge between deliveries, read in whole
    percentage points (one reading of 45.5), not a meter reading.
  - Gallons delivered per percentage point filled range from 4.88 to 5.74
    over the 22 deliveries (mean 5.29, the factor used in `data.csv`).
  - Periods run 28–281 days (median 90); 19 of the 21 are longer than 40
    days, and the six longest (183–281 days) each span a summer.
  - The thermostat record (2024-12-01 to 2025-03-01) covers half of one
    period.

### House 61

- **The thermostat's own sensor reads above `indoor_temp_f`:** by about 7.3 °F
  in winter and 7.6 °F while heating, with the 95th percentile of
  the difference at 9.6 °F.

### House 65

- **Incomplete exports.** The record starts 2024-12-25 21:15, so December 2024
  has only about six days.
- **February 2025 is almost entirely missing:** one 27-day gap, from 2025-02-01
  23:00 to 2025-02-28 23:00.
- Usable data: January and March 2025 (17,877 rows).

### House 66

- **Packaged gas/electric unit, two-stage** (York PCG6, 66,000 / 101,000
  BTU/h output). The thermostat logs stage 2.
- **High-fire start.** Per the equipment specs, it runs on high fire for 10 s
  after the on-delay at every start. `equipment.csv` has `high_fire_start_secs`
  10.
- **Timer stage-up.** The unit's control has a jumper that can stage up to
  high fire 10, 15, or 20 minutes into a low-fire call. This unit's setting
  isn't known.
  - York's instructions say to set it OFF when a two-stage thermostat is
    used, and this one is two-stage.
- At 5,282 ft, output is about 79% of rating (see
  `context/altitude_derating.md`).

### House 67

- **Two thermostats on one furnace** (63,000 BTU/h, single-stage). In the
  shared-furnace test, zone 1's warming rate changes by −156% when zone 2 also
  heats, and zone 2's by −73% when zone 1 does.
- Neither file has `cool_setpoint_f`.
- **Thermostat 1's own sensor reads above `indoor_temp_f`:** by 3.3 °F on
  average in winter, 6 °F while heating, and up to about 13 °F during long runs
  (86 °F against 73 °F on 2024-01-16).
- **Thermostat 1 pre-heating:** 28% of its full-heat intervals have indoor
  more than 1 °F above the logged setpoint, ahead of scheduled increases.
- **Thermostat 2 rarely calls for heat:** 0.5 h/day in December–February. Its
  space stays at or above setpoint 85% of the time.
- **Summer:** about 1,000 thermostat 2 readings above 90 °F (up to 96 °F) in
  June–August 2024, mostly June, while cooling barely ran. Thermostat 1 read
  84–92 °F at the same times.

### House 68

- **Heating failure, 2025-03-23 13:00 to 2025-03-24 10:15** (exclude):
  - In the morning, each 10-minute burn raised the temperature 1.4–1.5 °F (08:30,
    10:05). The 12:00 cycle raised it 0.9 °F, and the 13:05 cycle 0.5 °F, as
    outdoor rose from 27 to 40 °F.
  - From 13:45 the call never ended, apart from 16:15–16:45, when the setpoint
    was briefly lowered to 65.8 °F. Indoor fell from 68.0 to 64.8 °F by
    21:55, at 37–42 °F outdoors. At that temperature, this furnace normally
    runs about 9% of the time.
  - The thermostat then went offline for 12 hours (22:00 to 09:55). It came
    back at 10:00 with the system set to off, reading 61.5 °F.
  - It was switched to heat at 10:15. The house warmed to 65.9 °F by 10:40.
- **Runtime in cold weather:** about 18% below 20 °F outdoors, and
  21% over the coldest five days (around 5 °F). The furnace is a Daikin
  AM9S96, 60,000 input / 57,660 BTU/h output.
- **`fan_sec` is low while heating** (mean 102 s per full-heat interval), as in
  22 other thermostats (see "Fan runtime").

### House 69

- **Envelope upgraded during the record, 2023-04-20 to 2024-03-24** (exclude).
  Analyze the house before and after the upgrade separately:
  - before: the thermostat and bill records up to 2023-04-19. In
    `data/manual_j/`, `manual_j_id` 1 describes this house.
  - after: the records from 2024-03-25, described by `manual_j_id` 2.
  - The data in between aren't used: the envelope changed more than once in that
    time.
- The file has no `cool_stage_1_sec`.
- **Heating failure, 2023-12-18 11:45–15:30** (exclude):
  - In the morning, the heat cycled and indoor stayed at 68–70 °F.
  - From 11:45 the call was continuous, against a 70 °F setpoint, at 45–51 °F
    outdoors. At that temperature, this furnace normally runs about 7% of the
    time.
  - The thermostat sensor fell from 68.2 to 64.9 °F by 14:40 and stayed there.
    Remote sensor 1 fell from 69.5 to 67.8 °F.
  - The thermostat was offline 15:20–15:25. From 15:30, indoor rose from
    65.5 to 68.9 °F in 35 minutes.
  - It is during the upgrade, so neither period includes it.

### House 70

- Data are from 2020 (2020-02-20 to 2020-03-22, 32 days), like house 32.
- The file has no `wind_speed_kmh`, `thermostat_temp_f`, or
  `thermostat_humidity_pct`, and no remote sensors.

### House 71

- **Three thermostats.** Thermostats 1 and 2 share furnace 1; thermostat 3 has
  furnace 2. Both are 48,700 BTU/h (confirmed).
- Shared-furnace test, change in warming rate when the other zone also heats:
  - thermostats 1 and 2: −54% and −12%;
  - thermostat 3 and the other two: −10% to +8%.
- **Sudden drop, 2024-01-08 08:00–10:00** (exclude from indoor-temperature
  analysis):
  - At 30–35 °F outdoors, remote sensor 1 fell from 66.6 to 50.6 °F in 80
    minutes, and the thermostat from 66.9 to 62.6 °F, while the furnace ran
    flat out.
  - Both were back to about 67 °F by 10:00.

### House 72

- **Staging changed in early December 2024.**
  - Through November 2024, stage 2 came on right away when a cycle started
    3–5 °F below setpoint; otherwise, if at all, it usually came 30–100 minutes
    in.
  - Its share of heating time was 1–8% per month in January–April 2024, 29% in
    October 2024 (many cycles starting well below setpoint), and 2% in
    November 2024.
  - 2024-12-04 to 12-10 is a transition: stage 2 came on mostly 30–45 minutes
    in.
  - From 2024-12-11, the thermostat stages up 20 minutes into almost every
    longer cycle. In January–March 2025, stage 2 is 38% of heating time.
- **Warming rate by stage.** These compare intervals at the same point in
  a heating cycle (20–80 minutes in), at 10–40 °F outdoors:
  - stage 2 vs stage 1 through October 2024: February 1.7 vs 2.3 °F/h, March 1.8
    vs 2.4, April 2.3 vs 2.1, October 1.6 vs 2.3;
  - from December 2024: December 2.8 vs 2.0, January 2025 3.2 vs 2.2, February
    3.4 vs 2.2;
  - stage-1-only intervals: 1.9–2.5 °F/h in every month of both winters with
    enough data.
- **Total runtime.** At a 45 °F indoor–outdoor difference, the furnace runs 50%
  of the day before December 2024 and 51% after. About 37% of heating time after
  is on stage 2.
- **Overnight cooling.** With the heat off at night, the house cools at the same
  rate or slightly slower after December 2024.
- **`equipment.csv` has one set of specs** (60,000 / 93,000 BTU/h) for the
  whole record.
- The 13-hour flat-out run at about −15 °F on 2024-01-14 used no stage 2 at
  all.

### House 73

- The remote sensors report for only about 19% of the record (81% blank).

### House 74

- No smart thermostat: no thermostat data, thermostat weather file, or night
  window. The utility-bill analysis assumes an indoor temperature of 70 °F.

## Adding an entry

When something unusual turns up, add or extend the `### House N` entry, in
house order. Record what the data show, not what may have caused it.
Each entry covers:

- what's unusual, with numbers and dates;
- how to handle it in analysis;
- any time window to exclude, also listed under "Time windows to exclude" and
  added to the exclusion columns of `data/metadata/design_load_settings.csv`.

This file is tracked in git. Use house, thermostat, and sensor numbers only:
never room labels, people's names, folder names, or schedule details.
