# House data anomalies

Equipment, control, and data-quality issues found while preparing each house's
thermostat data. Read a house's entry before analyzing it.

- House numbers match `data/metadata/survey.csv`.
- "Thermostat N" means `data/thermostat/house_#####/data_thermostat_N.csv`.
- Equipment specs are in `data/equipment/equipment.csv`.
- Times are local, as in the data files.

Status (updated 2026-11-30): all houses are processed except house 74, which
has no smart thermostat.

## Open questions

- **House 22:** the thermostats don't behave like two independent units, each
  heating its own zone (see "Shared-furnace test" and the entry). The
  equipment count (two units) is as confirmed; the question is which spaces
  each unit actually heats.
- **House 13:** a weaker, one-sided version of the same pattern.
- **House 17:** thermostat 2 almost never calls for heat, and its space is
  warmed mostly while thermostat 1's furnace runs.
- **Furnaces that pick their own stage.** These two-stage furnaces have
  thermostats that log a single heating stage: houses 4, 5, 12, 13, 16, 35,
  37, 43, 50, 52, 58, 69, and 70. House 26's furnace modulates, also with a
  single-stage thermostat.
  - Something other than the thermostat picks the firing rate: the furnace's
    own control, or house 50's zone panel. Its rule isn't known, so runtime
    can't be split between low and high fire.
  - Heat delivered can only be bracketed between all runtime at low fire and
    all at high fire. High fire is typically 50–65% above low fire; see
    `equipment.csv`.
  - Twelve other two-stage furnaces do log stage 2 (see "Equipment checks
    that came back clean").
- **House 72: what changed in December 2024.** The thermostat's staging and the
  effect of stage 2 both changed in early December 2024, not at the
  2024-08-01 cutoff in the MATLAB script. The data can't say whether the
  furnace was replaced, repaired, or rewired. Whole-day runtime doesn't
  support stage 2 delivering 93,000 BTU/h against 60,000 on stage 1. See the
  entry.
- **Fuel:** one house heats with propane, but which one is unknown. Every
  furnace is recorded as `natural_gas_furnace`. The utility bill data may
  settle it.

## Applies to every house

- **Duplicate rows removed.** Each ecobee export covers one month, so days where
  two exports overlap appeared twice, identical in every column. The first copy
  is kept.
- **DST hour kept.** Rows that share a timestamp but differ (01:00–01:55 at the
  November fall-back, e.g. 2024-11-03) are real readings, so timestamps aren't
  unique on those days.
- **Personal information dropped.** Motion and occupancy columns, room names,
  and `Program Mode` (schedule names that reveal when people are home) are
  removed. So there's no schedule information beyond the setpoints.
- **Remote sensors** are numbered `remote_sensor_1_temp_f`, … in the raw
  file's column order. Some sit in unconditioned spaces (clear cases: houses 30
  and 48). Many are blank for part of the record, because sensors were added or
  removed partway through.
- **Coverage.** Some exports cover two winters with the months between missing,
  which shows up as one gap of 150–300 days. That's not data loss within a
  heating season.
- **Stage runtime.** `heat_stage_1_sec` counts all heating time, including time
  on stage 2: every row with 300 s of stage 2 also has 300 s of stage 1. Low-fire
  time is `heat_stage_1_sec - heat_stage_2_sec`. Cooling stages work the same
  way.
- **Equipment specs.** `equipment.csv` now holds rated values from the
  equipment spec workbook, checked online unit by unit.
  - This includes the manufacturer on-delay (`on_delay`), which replaces the
    MATLAB scripts' heater startup times.
  - Sources, corrections, and unverified units are in
    `context/equipment_specs.md`.
  - Output at altitude is computed by `utils/equipment.py`.
- **Indoor temperature.** `indoor_temp_f` is the ecobee's current temperature,
  the value it controls on: the average of the sensors assigned to the current
  comfort setting. `thermostat_temp_f` is the thermostat's own sensor.
  `utils.thermostat.load_house()` uses `thermostat_temp_f`, so sensor switches
  between comfort settings don't affect it, but a warm thermostat sensor does.
  - The two can differ by several degrees (houses 13, 45, 61, 67).
  - When the schedule switches comfort settings, the set of sensors averaged
    can change, so `indoor_temp_f` can step up or down while no sensor does.
  - House 4: on evenings in January 2024, from about 20:30–21:30 the reading
    equals remote sensor 2 alone, 3–5 °F below the other sensors.
  - House 42: on 16 winter mornings and nights, the reading dipped 1–5 °F
    during long heat calls while the thermostat's own sensor rose.
  - For houses 33, 41, 43, and 46, the MATLAB scripts averaged further with
    the thermostat or remote sensors, so results computed from these files will
    differ slightly.
- **Fan runtime.** `fan_sec` records the thermostat's fan call, not a
  measurement of the blower.
  - These 23 thermostats show the fan on in fewer than half of their
    full-heat intervals, most of them almost never, probably because the
    furnace runs its own blower when it heats: houses 2, 5, 8, 10,
    12, 20 (thermostat 2), 21, 24, 26, 32, 36, 43, 45, 48, 52, 55, 56, 61, 67
    (thermostat 1), 68, 70, 72, and 73.
  - There, `fan_sec` says nothing about whether the blower ran.
- **Pre-heating above setpoint.** ecobee's Smart Recovery starts heating early
  so the house reaches the next scheduled setpoint on time. `heat_setpoint_f`
  still shows the current setpoint while it does.
  - So the furnace often runs while indoor is above `heat_setpoint_f`.
  - During recovery, the target is the upcoming setpoint, not the logged one.
    No correction is applied to the data.
  - 40 of 83 thermostats spend at least 3% of their full-heat intervals with
    indoor more than 1 °F above setpoint. For each of them, the setpoint rises
    within the next 3 hours in 85–100% of those intervals. That's what marks
    them as pre-heating.
  - Share of full-heat intervals more than 1 °F above setpoint ("17-2" means
    house 17, thermostat 2):

    | Thermostat | Share | Thermostat | Share | Thermostat | Share | Thermostat | Share |
    | ---------- | ----- | ---------- | ----- | ---------- | ----- | ---------- | ----- |
    | 60         | 56%   | 27         | 22%   | 16         | 15%   | 57         | 6.9%  |
    | 55         | 52%   | 51-2       | 21%   | 65         | 13%   | 72         | 6.5%  |
    | 29         | 50%   | 49         | 19%   | 42         | 11%   | 56         | 6.2%  |
    | 17-2       | 44%   | 43         | 18%   | 62         | 9.7%  | 21         | 5.4%  |
    | 33         | 36%   | 69         | 18%   | 17-1       | 8.8%  | 46         | 5.2%  |
    | 47         | 34%   | 73         | 17%   | 34         | 7.8%  | 26         | 4.9%  |
    | 3          | 33%   | 24         | 17%   | 22-2       | 7.6%  | 39         | 4.5%  |
    | 10         | 31%   | 4          | 17%   | 48         | 7.6%  | 22-1       | 3.9%  |
    | 67-1       | 28%   | 11         | 16%   | 59         | 7.0%  | 36         | 3.2%  |
    | 14         | 22%   | 50-3       | 15%   | 67-2       | 7.0%  | 18         | 3.0%  |
- **Furnace at capacity in the coldest weather.** These furnaces ran flat out
  for 9 hours or more, in weather where long full-on runs are normal for that
  house:
  - house 44: 22.5 h at about 14 °F;
  - house 42: 15 h at about 4 °F;
  - house 72: 13 h at about −15 °F;
  - house 52: 11.6 h at about 10 °F;
  - house 49: 9 h at about −7 °F.

  In stretches like these, heat delivered is a lower bound on the load, not the
  load itself.

  Houses 31 and 4 were listed here before. House 31's run was reduced output
  (see "Time windows to exclude"). House 4's evenings were the sensor switch
  described under "Indoor temperature".

## Time windows to exclude

There are two kinds of window:

1. **Heating failures.** Heat was called for hours, but little or no heat
   arrived (in house 31, much less than usual). Runtime × capacity overstates
   heat delivered, so exclude these windows when estimating heat delivered or
   fitting a model.
2. **Unrepresentative indoor readings.** Heat was delivered normally, but the
   indoor temperature was driven by something local: a sensor chilled by cold
   air, or cold air coming in. Exclude these windows from anything that uses
   indoor temperature.

"From" is the first reading to drop; "To" is the first reading to keep. The
same windows are in `data/metadata/exclusion_windows.csv`, which
`utils.thermostat.load_house()` uses to set its `exclude_heat` and
`exclude_indoor` flags.

### Heating failures

| House | Thermostat | From             | To               | Outdoor  | What the data show                                                                                                           |
| ----- | ---------- | ---------------- | ---------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1     | 1          | 2024-12-02 01:30 | 2024-12-02 11:15 | 15–25 °F | Continuous heat call; every sensor fell (thermostat 62.1 → 54.2 °F). Heating worked again from 11:15.                        |
| 31    | 1          | 2025-02-19 14:00 | 2025-02-20 12:00 | 3–20 °F  | Furnace flat out for 17 hours; indoor sagged from 70.0 to 63.5 °F. On every other cold day it runs well below full.          |
| 68    | 1          | 2025-03-23 13:00 | 2025-03-24 10:15 | 35–42 °F | Cycles weakened, then a call from 13:45 that never ended; indoor fell 68.0 → 64.8 °F. Thermostat offline 12 hours overnight. |
| 69    | 1          | 2023-12-18 11:45 | 2023-12-18 15:30 | 45–51 °F | Continuous heat call; thermostat sensor fell 68.2 → 64.9 °F. Heating worked again from 15:30.                                |

- In none of the four do the setpoints explain the call.
- In houses 1, 68, and 69, the thermostat went offline shortly before heating
  came back. That fits the furnace's power being switched off and on to reset
  it, since a thermostat usually draws its power from the furnace.
- Details are in each house's entry.

### Unrepresentative indoor readings

| House | Thermostat | From             | To               | What the data show                                                                                                                                                     |
| ----- | ---------- | ---------------- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 4     | 1          | 2024-12-09 11:30 | 2024-12-09 15:30 | Thermostat sensor dropped 7 °F within 30 minutes and stayed near 60 °F, while both remote sensors warmed 3–4 °F.                                                       |
| 4     | 1          | 2025-02-13 08:00 | 2025-02-13 10:30 | Thermostat sensor fell from 72.3 to 55.3 °F in 2.5 hours while the remote sensors held steady.                                                                         |
| 71    | 1          | 2024-01-08 08:00 | 2024-01-08 10:00 | Remote sensor 1 fell 16 °F in 80 minutes and the thermostat 4 °F, with the furnace flat out; both recovered within about 45 minutes. Looks like a door or window open. |

In both house 4 windows, the furnace ran flat out because the chilled
thermostat reading pulled the average below setpoint.

### How the windows were found

Every thermostat with an ecobee export was scanned on 2026-11-30:

- **Scan 1:** every stretch of at least 2 hours with heat on at least 90% of
  the time, during which `indoor_temp_f` or `thermostat_temp_f` fell at least
  1.5 °F.
- **Scan 2:** every stretch of at least 4 hours fully on, in weather where that
  furnace normally runs at most half the time and is rarely on for a full hour.
- Each candidate was then read at 5-minute resolution, sensor by sensor.

These candidates were checked and **not** excluded:

- **Deep cold,** in line with how hard that furnace normally runs:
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
- **Short dips, cause unclear.** The sensors fell 1–3 °F within roughly an hour
  while the furnace ran, then recovered under continued heat:
  - house 31, 2025-01-16 06:30–08:00, at 20 °F;
  - house 49, 2024-02-28 08:30–09:30, at 16 °F, on stage 2;
  - house 71, 2024-03-01 12:40–14:40, at 42 °F: the thermostat sensor fell
    1 °F during a 2-hour call, and the remote sensor didn't.

The scans only find problems during long heat calls. A failure the occupants
noticed and handled quickly, or an open window while the heat was off, wouldn't
show up.

## Equipment checks that came back clean

Every house with an ecobee export (all but 23 and 74) was scanned on
2026-11-29:

- No aux heat or heat pump columns, so no heat pumps.
- Only standard furnace and AC system modes.
- No single-stage equipment whose thermostat logs stage 2.
- Twelve two-stage furnaces log stage 2 (table below). Thirteen others, and
  house 26's modulating furnace, don't (see "Open questions").

Share of heating time on stage 2, for the two-stage houses that log it:

| House         | 6   | 8  | 9    | 25  | 28   | 36   | 44   | 47 | 49  | 55  | 66  | 72   |
| ------------- | --- | -- | ---- | --- | ---- | ---- | ---- | -- | --- | --- | --- | ---- |
| Stage 2 share | 23% | 9% | 1.5% | 13% | 1.7% | 1.0% | 1.2% | 6% | 11% | 14% | 22% | 20%† |

† 5% in January–March 2024 and 38% in January–March 2025. The change came in
early December 2024; see the house 72 entry.

## Shared-furnace test for multi-thermostat houses

For each thermostat, the test compares how fast its temperature rises while it
heats, with and without another thermostat heating at the same time. It's a
regression on 5-minute steps, November–March, controlling for indoor–outdoor
temperature difference and hour of day.

- **One furnace shared through zone dampers:** the air splits between the
  calling zones, so each zone warms slower when another zone also calls.
- **Separate furnaces:** no slowdown. If anything, a zone warms slightly faster,
  because heat moves between zones.

In every house below, the files' clocks line up exactly (identical outdoor
temperature feed at zero lag).

| House | Thermostats | `equipment.csv`              | Test result                                         |
| ----- | ----------- | ---------------------------- | --------------------------------------------------- |
| 13    | 2           | separate, identical units    | one-sided: zone 1 slows, zone 2 doesn't (see entry) |
| 17    | 2           | separate, 53,000 and 72,000  | zone 2 rarely heats on its own (see entry)          |
| 20    | 2           | separate, 48,700 each        | consistent with separate                            |
| 22    | 2           | separate, 72,000 each        | fits neither pattern (see entry)                    |
| 50    | 3           | one shared two-stage furnace | consistent with shared                              |
| 51    | 2           | separate, 70,000 and 58,000  | consistent with separate                            |
| 67    | 2           | one shared furnace           | consistent with shared                              |
| 71    | 3           | 1 and 2 shared, 3 separate   | consistent with that split                          |

### The two-furnace houses side by side

A simpler view of the same data, without the regression. Each number is a
zone's average warming rate in °F/h, measured by its own thermostat sensor.

- **Which intervals count:** steady ones, where each thermostat is fully on or
  fully off for both this and the previous 5 minutes.
- **When:** November–March, at 15–45 °F outdoors.
- **Reference:** house 51, which behaves like two separate furnaces.

| House          | Zone 1 heating: alone → with zone 2 | Zone 2 heating: alone → with zone 1 | Zone 1 idle: neither heating → zone 2 heating | Zone 2 idle: neither heating → zone 1 heating |
| -------------- | ----------------------------------- | ----------------------------------- | --------------------------------------------- | --------------------------------------------- |
| 51 (reference) | 4.0 → 6.2                           | 4.3 → 5.7                           | −1.6 → −0.5                                   | −1.0 → 0.0                                    |
| 13             | 5.7 → 2.3                           | 3.6 → 3.4                           | −0.3 → −1.9                                   | −0.3 → −0.5                                   |
| 22             | 1.6 → −3.3                          | 0.1 → 3.8                           | −2.4 → −3.0                                   | −1.5 → +1.0                                   |
| 17             | 8.0 → no data                       | never heats alone                   | no data                                       | −1.2 → +2.6                                   |

- **With separate furnaces (house 51),** both zones heating together warm each
  zone faster than heating alone. An idle zone cools more slowly when the
  other zone heats. Heat spreads between zones.
- **House 13:** unit 2 running slows zone 1's warming from 5.7 to 2.3 °F/h. It
  also makes an idle zone 1 cool six times faster. Unit 1 has no such effect
  on zone 2.
- **House 22:**
  - Unit 2's call alone barely warms its own zone (0.1 °F/h, against 1.0 °F/h
    from unit 1 alone).
  - While unit 2 runs, zone 1 cools even with its own unit flat out.
  - Unit 2's own zone warms well only when both call. These figures rest on
    6 hours (zone 2 alone) and 10 hours (both) of data.
- **House 17:** in these conditions, thermostat 2 never has a steady call of
  its own (overall, 72% of its heating intervals overlap thermostat 1's). Its
  space warms 2.6 °F/h from unit 1's heat alone.

These numbers differ a little from the ones in the house entries, which come
from the regression. The pattern is the same.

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
  - It looks like a furnace lockout cleared by a reset.

### House 4

- **The January 2024 evening dips are a sensor switch, not a heat shortfall.**
  - On 2024-01-14 to 01-16, at 2–6 °F outdoors, `indoor_temp_f` fell about
    2 °F during 2–3-hour evening heat calls.
  - Every individual sensor rose: the thermostat 0.4–3.0 °F, the remote sensors
    0.8–4.9 °F.
  - From about 20:30–21:30, the reading equals remote sensor 2 alone, so the
    evening comfort setting averages fewer sensors.
  - These evenings were listed before as the furnace (84,000 BTU/h) at
    capacity. They aren't evidence of that.
- **Thermostat sensor chilled, 2024-12-09 11:30–15:30** (exclude from
  indoor-temperature analysis):
  - The thermostat's own sensor dropped from 69.2 to 62.2 °F within 30 minutes
    and stayed at 59–61 °F.
  - Meanwhile, both remote sensors warmed 3–4 °F (69.2 → 72.0 and
    66.1 → 70.5 °F) at about 50 °F outdoors.
  - The furnace ran flat out the whole time, because the low thermostat
    reading pulled the average below setpoint. `indoor_temp_f` swung between
    about 60 and 68 °F.
  - At 15:30 the thermostat sensor was back at 68 °F. Heat was delivered
    normally.
- **The same again, 2025-02-13 08:00–10:30:**
  - The thermostat sensor fell from 72.3 to 55.3 °F while the remote sensors
    held at 66–70 °F, at about 22 °F outdoors.
  - It was back to 64.8 °F by 10:30 and 68.5 °F by 11:30.
- Both look like cold air reaching the thermostat, for example from a nearby
  door or window, rather than an equipment problem.

### House 5

- **Two-stage furnace that picks its own stage** (Johnson Controls TM9Y,
  50,000 / 77,000 BTU/h output). The thermostat logs one stage.
- **High-fire start.** Per the equipment specs, the furnace runs on high fire
  for 20 s after the on-delay at every start, whatever stage is called.
  `equipment.csv` has `high_fire_start_secs` 20.

### House 6

- MATLAB had stage 1 (96,700 BTU/h) larger than stage 2 (62,855). Swapped in
  `equipment.csv`: stage 1 is 62,855 and stage 2 is 96,700.
- One 31-day gap.

### House 7

- Two remote-sensor columns were dropped by decision even though they weren't
  empty. One covered the whole 2024–25 heating season (42,795 of 135,648 raw
  rows); the other covered about three weeks. Three remote sensors remain.
- `indoor_temp_f` may still include the dropped sensors in its average.

### House 8

- MATLAB had the stages reversed (53,000 / 35,000). Swapped: stage 1 is 35,000
  and stage 2 is 53,000.
- One remote-sensor column was dropped by decision even though it had about a
  year of readings (33,141 of 53,856 raw rows). `indoor_temp_f` may still
  include it in its average.

### House 12

- Two-stage furnace (Carrier 59TP6, 38,000 / 58,000 BTU/h output), but the
  thermostat logs one stage, so the furnace picks the stage.

### House 13

- **Two separate, identical furnaces,** one per thermostat (confirmed). Each is
  a two-stage Bosch BGH96M080B3B (49,000 / 76,000 BTU/h output).
  - The equipment workbook lists the model once.
  - Neither thermostat logs stage 2, so each furnace picks its own stage.
- **Zone 1:** heating alone, it warms about 5.7 °F/h. When zone 2 is also
  heating flat out, that drops to about 2.1 °F/h. The drop holds in steady
  periods with no setpoint change. While zone 1 is idle, it cools about
  1.9 °F/h when zone 2 heats, against 0.2 °F/h otherwise.
- **Zone 2:** unaffected by zone 1 (3.6 vs 3.3 °F/h).
- **Interpretation.** This isn't the two-way slowdown of a shared furnace, but
  it isn't independence either. Zone 2's unit may draw its return air from zone
  1's space, or the zones may share part of the duct system. Whole-house heat
  (both units summed) is unaffected; per-zone analysis would be.
- **Thermostat 2's own sensor reads warm:** about 4.3 °F above `indoor_temp_f`
  in winter, with the 95th percentile of the difference at 8.4 °F.

### House 14

- Single-stage, per the equipment specs (Nordyne FG6RC, 92,000 BTU/h output).
- `dm_offset` is kept (see the README). It's non-zero on 16 days in
  January–February 2024, most often 16:00–20:00. `heat_setpoint_f` doesn't
  include it.

### House 17

- Record covers three months only (2023-12-01 to 2024-03-01).
- **Thermostat 2 almost never calls for heat:** 0.29 h/day over 91 winter days,
  on a 72,000 BTU/h furnace. Its space stays at or above setpoint 91% of the
  time (mean 69.8 °F against a mean setpoint of 66.1 °F).
- **Zone 1 warms zone 2.** While zone 2 is idle, it warms about 2.3 °F/h when
  zone 1's furnace runs, against cooling 0.5 °F/h otherwise.
- **When zone 2 does heat,** it warms about 19 °F/h, which points to a small
  space. All its sustained calls happened while zone 1 was also heating.
- Remote-sensor columns that were blank in every row were dropped, so neither
  thermostat has remote sensors.

### House 18

- The raw export has no cool setpoint, so `cool_setpoint_f` is missing.
- Record covers 15 days only (2025-02-16 to 2025-03-03).

### House 22

- Two separate units of the same model and capacity (72,000 BTU/h), as
  confirmed. The MATLAB script had treated them as one shared furnace.
- **What the data show:**
  - Thermostat 1's unit warms both zones: zone 1 about 2.2 °F/h, and an idle
    zone 2 about 1.6 °F/h.
  - Thermostat 2's call alone barely warms zone 2 (about 0.25 °F/h).
  - While thermostat 2 calls, zone 1 cools fast: about 2.7 °F/h when idle, and
    3–4 °F/h even while its own unit runs flat out.
  - When both call, zone 2 warms about 3.8 °F/h.
  - These hold in steady periods with no setpoint changes, and the two files'
    clocks line up.
- **Interpretation.** Unit 2's heat doesn't seem to reach thermostat 2's space
  directly, and its operation pulls heat away from zone 1. Possible causes: a
  return in zone 1, shared ductwork, or thermostat 2 sitting in a space served
  by unit 1. Summing the two units for whole-house heat is unaffected;
  per-zone analysis would be.
- Thermostat 2 heats only 0.5 h/day in winter, and its space stays at or above
  setpoint 90% of the time.
- Both thermostats log cool stage 2 (kept).

### House 23

- **Electric resistance heat,** measured directly. There's no ecobee export;
  the measured file was converted by a script in `dev/`. The output has 7
  columns.
- **`Fan_kW` dropped:** it was exactly 0.563 × `Heat_kW` in every row, so it
  isn't a separate measurement.
- **Timestamps kept as recorded (local time).** The MATLAB script's +5 h shift
  would misalign them with the weather data. The setpoint was recorded in °C
  and is converted to °F.
- Record covers 8 days only (2024-11-27 to 2024-12-05).
- **No outdoor temperature in the record.** It comes from the hourly ERA5 file
  the MATLAB analysis used, converted by a script in `dev/` to
  `data/utility_bill/house_00023/weather_data.csv` with its location column
  removed. Both files are in local time (the weather file's UTC offset is
  −5 h, which is standard time in late November).

### House 25

- MATLAB had the stages reversed (47,000 / 32,000). Swapped: stage 1 is 32,000
  and stage 2 is 47,000.

### House 26

- **Modulating furnace** (Goodman GMVM97). It fires anywhere from
  38,800 to 77,600 BTU/h output, with a single-stage thermostat.
  - `equipment.csv` stores the minimum rate as stage 1 and the maximum as
    stage 2, with `furnace_stages` set to `modulating`.
  - The firing rate isn't logged, so heat delivered can only be bracketed.

### House 27

- `dehumidify_setpoint_pct` and `dehumidifier_sec` are kept (see the README).

### House 28

- **Two-stage, 47,040 / 68,000 BTU/h output** (49,000 / 70,000 input). MATLAB
  treated it as single-stage 68,000, through the older single-capacity script
  variant, which overstates heat during low-fire time.
- **High-fire start.** Per the equipment specs, the furnace runs on high fire
  for 20 s after the on-delay, whatever stage the thermostat calls for. The
  thermostat doesn't log this, so it has to be modeled from cycle starts.
  `equipment.csv` has `on_delay` 33 and `high_fire_start_secs` 20.
- At 5,397 ft, output is about 78% of rating (see
  `context/altitude_derating.md`).
- The thermostat logs real stage 2 calls: 183 intervals, 1.7% of heating time.

### House 30

- **Two remote sensors are probably in unconditioned spaces.** Remote sensor 1
  reads 14–134 °F, with about 22,000 readings outside 40–100 °F. Remote sensor
  3 reads 30–98 °F. Both keep generic names.

### House 31

- Large house (3,873 ft²) with a 93,000 BTU/h furnace and no remote sensors.
- **Reduced heat output, 2025-02-19 14:00 to 2025-02-20 12:00** (exclude):
  - From 14:00, at about 20 °F, the furnace ran 74–100% of every hour, against
    about 37% normally at that temperature. From 19:00 until noon the next
    day, it ran 95–100% of every hour.
  - Indoor sagged from 70.0 to 63.5 °F by 07:00, as outdoor fell to 3 °F,
    against a constant 70 °F setpoint. It recovered to 70 °F by noon as
    outdoor rose to 15 °F.
- **That isn't capacity.** On every other cold day in the record, this furnace
  runs well below full:
  - 60% of the time at 0–5 °F outdoors;
  - never a full hour below 15 °F (243 hours);
  - 59% of the day on 2025-01-21, at about 1 °F.

  The day before the episode (2025-02-18) averaged 47% runtime at 9 °F.
- **Interpretation.** The furnace apparently delivered much less heat than usual
  for about 22 hours; the cause is unknown. Runtime × capacity overstates heat
  delivered in this window. It was listed before as the furnace at capacity,
  which it wasn't.
- **Possibly related, not excluded:** on 2025-01-16 06:30–08:00, at 20 °F, the
  house fell 1.8 °F while heating flat out. It recovered under full heat by
  09:30.

### House 32

- Data are from 2020 (2020-02-06 to 2020-03-22). Most other houses are
  2023–2025.
- The raw export has no thermostat sensor columns, so `thermostat_temp_f` and
  `thermostat_humidity_pct` are missing.

### House 39

- Record covers 21 days (2025-01-21 to 2025-02-10), and 43% of the rows are
  blank.

### House 42

- **The sensor average often dips during long heat calls.** On 16 winter
  mornings and nights in 2024–2025, `indoor_temp_f` dipped 1–5 °F during
  multi-hour calls while the thermostat's own sensor rose. Treat
  `indoor_temp_f` as the average of whichever sensors the schedule uses, not
  a single house temperature.

### House 44

- **Two-stage (31,200 / 48,000 BTU/h), but stage 2 is rarely used:** 1.2% of
  heating time.
- **Low fire runs flat out in cold weather without staging up.**
  - Below 25 °F outdoors, it runs 81% of the time while stage 2 runs 0.5%.
  - Longest stretch: 22.5 h on low fire without a break, starting 2024-01-14
    15:20 at about 14 °F outdoors, with zero stage 2.
  - Indoor temperature stayed 0.1–2.1 °F below the 71 °F setpoint the whole
    time.
- **Interpretation.** The thermostat's stage-2 trigger is probably set wider
  than that ~2 °F shortfall, so the furnace sits on low fire.
- **Modeling.** Low fire roughly meets the load near 15 °F. In those stretches,
  heat delivered is a lower bound on the load, not the load itself.
- Cool stage 2 is kept.

### House 45

- **The thermostat's own sensor spikes**, as high as 80 °F for single readings
  while the setpoint is 70 °F, and `indoor_temp_f` follows it. There are 343
  changes of more than 5 °F in 5 minutes, and 1,030 rows where the two differ
  by more than 5 °F. One possible cause is a heat source near the thermostat.
- 25% of the rows are blank, mostly short dropouts in December 2024 and January
  2025.

### House 48

- **Two remote sensors are probably in poorly conditioned spaces.** Remote
  sensor 4 tracks outdoor temperature (r = 0.98, 15–118 °F). Remote sensor 6
  reads 33–99 °F (r = 0.89 with outdoor). Both keep generic names.

### House 49

- Remote sensors 2 and 3 were empty in every row and were dropped. One remote
  sensor remains.

### House 50

- **Three thermostats, one two-stage furnace** behind a zone panel.
  `equipment_id` is 1 for all three.
  - The furnace is a Carrier 58CVA070, 35,000 / 54,000 BTU/h output.
  - Carrier's rating for low fire is 35,000. The CSV had 36,000 from the plan,
    so the UA estimates below were computed with that.
- **The shared-furnace test confirms sharing.**
  - Every zone warms much slower when another zone heats at the same time:
    44–50% slower for zone 1, 23% (with zone 1) and 103% (with zone 3) for
    zone 2, and 36–51% for zone 3.
  - All six pairs exclude zero, and the pattern holds in steady-setpoint
    periods.
- **Zone sizes.** Zone 3 does most of the heating (516 h, against 220 h for
  zone 2 and 96 h for zone 1). Zone 1 warms about 14 °F/h and cycles in about
  5-minute runs, which points to a small zone.
- **Stage 2 not logged.** None of the thermostats logs it, so the zone panel or
  the furnace picks the stage.
- **Modeling notes:**
  - Furnace runtime is the union of the three calls in each interval. The
    per-interval maximum is a close lower bound (13.5 h vs at most 13.7 h on
    the coldest day). Summing the three would overcount (16.2 h).
  - The stage is the main uncertainty. On the coldest 10 days, the implied
    whole-house UA is about 450 BTU/h·°F if all runtime is low fire (about 440
    with the 35,000 rating) and about 690 if all is high fire.
  - Two or more zones call at once in 14% of heating intervals, and zone panels
    often stage up then.

### House 58

- **Two-stage, 38,000 / 58,000 BTU/h.** The MATLAB values (single-stage 58,000)
  had a typo.
- **Stage 2 not logged.** The thermostat logs only stage 1 (the raw export has
  no stage 2 column). The furnace or its controls pick the stage, so runtime
  can't be split between low and high fire. Heat delivered is between 38,000
  and 58,000 BTU/h of runtime.

### House 61

- **The thermostat's own sensor reads warm:** about 7.3 °F above
  `indoor_temp_f` in winter, 7.6 °F while heating, with the 95th percentile of
  the difference at 9.6 °F.
- The temperature the thermostat controls on comes from the other sensors, so
  the thermostat is probably near a heat source. Use `indoor_temp_f`, not
  `thermostat_temp_f`, for this house.

### House 65

- **Incomplete exports.** The record starts 2024-12-25 21:15, so December 2024
  has only about six days.
- **February 2025 is almost entirely missing:** one 27-day gap, from 2025-02-01
  23:00 to 2025-02-28 23:00.
- Both are left as they are. Usable data: January and March 2025 (17,877 rows).

### House 66

- **Packaged gas/electric unit, two-stage** (York PCG6, 66,000 / 101,000
  BTU/h output). The thermostat logs stage 2.
- **High-fire start.** Per the equipment specs, it runs on high fire for 10 s
  after the on-delay at every start. `equipment.csv` has
  `high_fire_start_secs` 10.
- **Timer stage-up.** The unit's control has a jumper that can stage up to
  high fire 10, 15, or 20 minutes into a low-fire call. The factory setting
  isn't known.
  - York's instructions say to set it OFF when a two-stage thermostat is
    used, and this one is two-stage.
  - If it was left on, some high-fire time isn't logged as stage 2.
- **Elevation is approximate** (city level, about 5,290 ft), and output at
  that elevation is about 79% of rating.

### House 67

- **Two thermostats on one furnace** (63,000 BTU/h, single-stage). The
  shared-furnace test agrees strongly: zone 1's warming more than vanishes when
  zone 2 also heats (−156%), and zone 2's drops 73%.
- Neither raw export has a cool setpoint, so `cool_setpoint_f` is missing from
  both outputs.
- **Thermostat 1's own sensor reads warm,** especially while heating: +3.3 °F
  above `indoor_temp_f` on average in winter, +6 °F while heating, and up to
  about 13 °F during long runs (86 °F against 73 °F on 2024-01-16).
- **Thermostat 1 pre-heats a lot.** 28% of its full-heat intervals have indoor
  more than 1 °F above the logged setpoint, ahead of scheduled increases.
- **Thermostat 2 rarely calls for heat:** 0.5 h/day in December–February. Its
  space stays at or above setpoint 85% of the time.
- **Summer:** about 1,000 thermostat 2 readings above 90 °F (up to 96 °F) in
  June–August 2024, mostly June, while cooling barely ran. Thermostat 1 read
  84–92 °F at the same times. This doesn't affect heating analysis.

### House 68

- **Heating failure, 2025-03-23 13:00 to 2025-03-24 10:15** (exclude):
  - Morning cycles were normal: each 10-minute burn raised the temperature
    1.4–1.5 °F (08:30, 10:05). The 12:00 cycle raised it only 0.9 °F, and the
    13:05 cycle 0.5 °F, although it was getting warmer outdoors (27 → 40 °F).
  - From 13:45 the call never ended, apart from 16:15–16:45, when the setpoint
    was briefly lowered to 65.8 °F. Indoor fell from 68.0 to 64.8 °F by
    21:55, at 37–42 °F outdoors. At that temperature, this furnace normally
    runs about 9% of the time.
  - The thermostat then went offline for 12 hours (22:00 to 09:55). It came
    back at 10:00 with the system set to off, reading 61.5 °F.
  - It was switched to heat at 10:15. The house warmed to 65.9 °F by 10:40 and
    heated normally afterwards.
- **Large furnace for the load:** about 18% runtime below 20 °F outdoors, and
  21% over the coldest five days (around 5 °F). The furnace is a Daikin
  AM9S96, 60,000 input / 57,660 BTU/h output. The MATLAB-era CSV had 100,000.
- **`fan_sec` is low while heating** (mean 102 s per full-heat interval), as in
  22 other thermostats (see "Fan runtime").

### House 69

- The raw export has no cool stage 1 runtime column, so `cool_stage_1_sec` is
  missing.
- **Heating failure, 2023-12-18 11:45–15:30** (exclude):
  - The morning was normal: the heat cycled and held 68–70 °F.
  - From 11:45 the call was continuous, against a 70 °F setpoint, at 45–51 °F
    outdoors. At that temperature, this furnace normally runs about 7% of the
    time.
  - The thermostat sensor fell from 68.2 to 64.9 °F by 14:40 and stayed there.
    Remote sensor 1 fell from 69.5 to 67.8 °F.
  - The thermostat was offline 15:20–15:25. From 15:30, heating worked: 65.5 to
    68.9 °F in 35 minutes.

### House 70

- Data are from 2020 (2020-02-20 to 2020-03-22, 32 days), like house 32.
- The raw export has no wind speed or thermostat sensor columns, so
  `wind_speed_kmh`, `thermostat_temp_f`, and `thermostat_humidity_pct` are
  missing.

### House 71

- **Three thermostats.** Thermostats 1 and 2 share furnace 1; thermostat 3 has
  furnace 2. Both are 48,700 BTU/h (confirmed).
- The shared-furnace test agrees:
  - Thermostats 1 and 2 each slow down when the other heats (−54% and −12%).
  - Thermostat 3 and the other two don't affect each other (−10% to +8%).
- **Cold air, 2024-01-08 08:00–10:00** (exclude from indoor-temperature
  analysis):
  - At 30–35 °F outdoors, remote sensor 1 fell from 66.6 to 50.6 °F in 80
    minutes, and the thermostat from 66.9 to 62.6 °F, while the furnace ran
    flat out.
  - Both were back to about 67 °F by 10:00.
  - A door or window left open would do this. Heat delivered isn't affected.

### House 72

- **Where the date comes from.** The MATLAB script ignores stage 2 before
  2024-08-01, with no comment saying why. The thermostat data show a change,
  but in early December 2024, not August.
- **Staging changed.**
  - Through November 2024, there's no fixed timing. Stage 2 came on right away
    when a cycle started 3–5 °F below setpoint; otherwise, if at all, it
    usually came 30–100 minutes in.
  - Its share of heating time was 1–8% per month in January–April 2024, 29% in
    October 2024 (many cycles starting well below setpoint), and 2% in
    November 2024.
  - 2024-12-04 to 12-10 is a transition: stage 2 came on mostly 30–45 minutes
    in.
  - From 2024-12-11, the thermostat stages up 20 minutes into almost every
    longer cycle. In January–March 2025, stage 2 is 38% of heating time.
- **What stage 2 does changed.** These compare intervals at the same point in
  a heating cycle (20–80 minutes in), at 10–40 °F outdoors:
  - Through October 2024, stage 2 intervals warmed the house about as fast as
    stage 1 intervals, or slower: February 2024 1.7 vs 2.3 °F/h, March 1.8 vs
    2.4, April 2.3 vs 2.1, October 1.6 vs 2.3.
  - From December 2024, stage 2 warms 0.8–1.2 °F/h faster: December 2.8 vs
    2.0, January 2025 3.2 vs 2.2, February 3.4 vs 2.2.
  - November 2024 has too few stage 2 intervals to tell.
- **Stage 1 didn't change.** At the same point in the cycle, stage-1-only
  intervals warm the house 1.9–2.5 °F/h in every month of both winters with
  enough data.
  - An earlier version of this entry said stage 1 warms 20–80% faster after
    the change. That compared different points in the cycle and doesn't hold.
- **Total runtime didn't change.** At the same indoor–outdoor temperature
  difference, the furnace runs the same share of the day before and after:
  50% vs 51% at a 45 °F difference.
  - That's despite about 37% of heating time being on stage 2 after December
    2024.
  - If stage 2 delivered 93,000 BTU/h against 60,000 on stage 1, the house
    would need about 17% less runtime. It doesn't.
  - The house didn't get leakier: with the heat off at night, it cools at the
    same rate or slightly slower after.
- **What the data can't tell.** Whether the furnace was replaced. Several
  explanations fit:
  - The thermostat's stage 2 call didn't reach the furnace, or its second
    stage didn't work, until a service visit in early December 2024 that also
    changed the thermostat's staging settings.
  - A replacement at that time. Unchanged stage-1 warming argues against a new
    furnace with a different low fire, but doesn't rule out a replacement.

  The unchanged total runtime is unexplained either way. The gas bills could
  help: if stage 2 really fires at 93,000 BTU/h, gas use per hour of runtime
  should rise with the share of stage 2.
- **`equipment.csv` has one set of specs** (60,000 / 93,000 BTU/h, as
  approved).
  - The MATLAB rule (all runtime counted at stage 1 before 2024-08-01) has the
    wrong date: October–November 2024 behave like the first winter.
  - How much stage 2 adds after December 2024 is uncertain (see total runtime
    above).
- The 13-hour flat-out run at about −15 °F on 2024-01-14 used no stage 2 at
  all.

### House 73

- The remote sensors report for only about 19% of the record (81% blank).

### House 74

- No smart thermostat, so there's no thermostat data. Left out: no output
  files and no equipment row.

## Adding an entry

When something unusual turns up, add or extend the `### House N` entry, in
house order. Each entry covers:

- what's unusual;
- the evidence (numbers, dates);
- what was done to the data or to `equipment.csv`;
- any open question, also listed under "Open questions";
- any time window to exclude, also listed under "Time windows to exclude" and
  added to `data/metadata/exclusion_windows.csv`.

This file is tracked in git. Use house, thermostat, and sensor numbers only:
never room labels, people's names, folder names, or schedule details.
