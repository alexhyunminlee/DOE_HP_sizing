# House data anomalies

Equipment, control, and data-quality issues found while preparing each house's
thermostat data. Read a house's entry before analyzing it.

- House numbers match `data/metadata/survey.csv`.
- "Thermostat N" means `data/thermostat/house_#####/data_thermostat_N.csv`.
- Equipment specs are in `data/equipment/equipment.csv`.

Status (2026-11-29): all houses are processed except house 74, which has no
smart thermostat.

## Open questions

- **House 22:** the thermostat readings don't behave like two independent units
  serving two zones. The equipment count (two units) is as confirmed; the
  question is which spaces each unit actually heats.
- **House 13:** the same kind of one-sided pattern, weaker.
- **House 17:** thermostat 2 almost never calls for heat, and its space is
  warmed mostly while thermostat 1's furnace runs.
- **Houses 50 and 58:** two-stage furnaces whose thermostats log only stage 1.
  The rule that picks low or high fire isn't known.
- **House 72:** the data show the heating equipment changed between the two
  winters (see entry). `equipment.csv` holds one set of specs per thermostat,
  so the period before 2024-08-01 isn't represented.
- **Houses 24 and 45:** equipment specs were never confirmed; the MATLAB values
  are kept.
- **Fuel:** one house heats with propane, but which one is unknown. Every
  furnace is recorded as `natural_gas_furnace`.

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
  on stage 2. `heat_stage_2_sec` never exceeds it in any file checked. Low-fire
  time is `heat_stage_1_sec - heat_stage_2_sec`.
- **Default heater startup.** Where the MATLAB script set the startup to 0 s,
  `equipment.csv` uses the 35 s default: houses 2, 3, 32, 35, 36, 37, 41, 47,
  50, 53, 63, 66, 68.
- **Indoor temperature.** `indoor_temp_f` is the ecobee's current temperature,
  the value it controls on. It's usually an average of the sensors chosen for
  the current comfort setting. `thermostat_temp_f` is the thermostat's own
  sensor. The two can differ by several degrees (houses 13, 45, 61, 67). For
  houses 33, 41, 43, and 46, the MATLAB scripts averaged further with the
  thermostat or remote sensors, so results computed from these files will
  differ slightly.
- **Pre-heating above setpoint.** ecobee's Smart Recovery starts heating early
  so the house reaches the next scheduled setpoint on time. `heat_setpoint_f`
  still shows the current setpoint while it does.
  - So the furnace often runs while indoor is above `heat_setpoint_f`. Among the
    thermostats with at least 3% of their full-heat intervals more than 1 °F
    above setpoint, the setpoint rises within the next 3 hours in 85–100% of
    those intervals.
  - 40 of 83 thermostats spend at least 3% of their full-heat intervals more
    than 1 °F above setpoint.
  - Highest: house 60 (56%), 55 (52%), 29 (50%), 17 thermostat 2 (44%), 33
    (36%), 47 (34%), 3 (33%), 10 (31%), 67 thermostat 1 (28%).
  - During recovery, the target is the upcoming setpoint, not the logged one.
- **Furnace at capacity in the coldest weather.** These furnaces ran flat out
  for 9 hours or more:
  - house 44: 22.5 h at about 14 °F;
  - house 42: 15 h at about 4 °F;
  - house 72: 13 h at about −15 °F;
  - house 31: 12.8 h at about 10 °F, losing 5.8 °F;
  - house 52: 11.6 h at about 10 °F;
  - house 49: 9 h at about −7 °F.

  House 4 lost 1–1.5 °F over about 3 hours on several January 2024 evenings
  at 2–5 °F outdoors. In stretches like these, heat delivered is a lower bound
  on the load, not the load itself.
- **Probable no-heat episodes** (heat called for hours while the house cooled,
  in mild enough weather that capacity doesn't explain it): house 1
  (2024-12-02), house 68 (2025-03-23), house 69 (2023-12-18). Exclude these
  windows when estimating heat delivered; see the entries.

### Equipment checks that came back clean

Every house with an ecobee export (all but 23 and 74) was scanned on
2026-11-29:

- No aux heat or heat pump columns, so no heat pumps.
- Only standard furnace and AC system modes.
- No single-stage equipment whose thermostat logs stage 2.
- Every two-stage furnace except houses 50 and 58 logs stage 2.

Share of heating time on stage 2, for the two-stage houses that log it:

| House         | 6   | 8  | 9    | 25  | 28   | 36   | 44   | 47 | 49  | 55  | 66  | 72   |
| ------------- | --- | -- | ---- | --- | ---- | ---- | ---- | -- | --- | --- | --- | ---- |
| Stage 2 share | 23% | 9% | 1.5% | 13% | 1.7% | 1.0% | 1.2% | 6% | 11% | 14% | 22% | 20%† |

† 5% in January–March 2024 and 38% in January–March 2025; see the house 72
entry.

### Shared-furnace test for multi-thermostat houses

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
| 13    | 2           | separate, 76,000 each        | one-sided: zone 1 slows, zone 2 doesn't (see entry) |
| 17    | 2           | separate, 53,000 and 72,000  | zone 2 rarely heats on its own (see entry)          |
| 20    | 2           | separate, 48,700 each        | consistent with separate                            |
| 22    | 2           | separate, 72,000 each        | fits neither pattern (see entry)                    |
| 50    | 3           | one shared two-stage furnace | consistent with shared                              |
| 51    | 2           | separate, 70,000 and 58,000  | consistent with separate                            |
| 67    | 2           | one shared furnace           | consistent with shared                              |
| 71    | 3           | 1 and 2 shared, 3 separate   | consistent with that split                          |

## By house

### House 1

- **Probable no-heat episode, 2024-12-02.** From about 01:30 to 08:00, heat was
  called continuously at 15–19 °F outdoors with the blower running, and indoor
  fell from 64.5 to 55.4 °F.
  - The system was then switched off. When heating resumed at about 11:30, the
    house warmed from 57.7 to 67.2 °F in about 1.5 hours.
  - It looks like a furnace lockout cleared by a reset. Exclude 01:30–11:30
    when estimating heat delivered.

### House 4

- **At capacity in deep cold.** On several evenings, 2024-01-14 to 01-16, at
  2–5 °F outdoors, the furnace (84,000 BTU/h) ran flat out for about 3 hours
  and indoor still fell 1–1.5 °F.
- **Sensor glitch, 2024-12-09 12:00–16:00.** `indoor_temp_f` jumped between
  about 60 and 72 °F within an hour while heating at about 50 °F outdoors. It
  looks like a sensor or averaging glitch, not the equipment.

### House 6

- MATLAB had stage 1 (96,700 BTU/h) larger than stage 2 (62,855). Swapped in
  `equipment.csv`: stage 1 is 62,855 and stage 2 is 96,700.
- One 31-day gap.

### House 7

- Two remote-sensor columns were dropped by decision even though they weren't
  empty. One covered the whole 2024–25 heating season (42,795 of 135,648 raw
  rows); the other covered about three weeks. Three remote sensors remain.

### House 8

- MATLAB had the stages reversed (53,000 / 35,000). Swapped: stage 1 is 35,000
  and stage 2 is 53,000.
- One remote-sensor column was dropped by decision even though it had about a
  year of readings (33,141 of 53,856 raw rows).

### House 12

- MATLAB set a 20 s heater startup, but this house's loader didn't apply it.
  `equipment.csv` has 20 s.

### House 13

- Recorded as two separate 76,000 BTU/h furnaces, because the MATLAB script
  summed them.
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

- Older MATLAB script variant with a single capacity; recorded as single-stage.
  House 28 used the same variant and turned out to be two-stage. House 14's
  thermostat has no stage 2 column, so the data can't confirm either way.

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

### House 24

- Equipment specs were never confirmed. The MATLAB values are kept:
  58,000 BTU/h, 35 s.

### House 25

- MATLAB had the stages reversed (47,000 / 32,000). Swapped: stage 1 is 32,000
  and stage 2 is 47,000.

### House 28

- **Two-stage, 49,000 / 68,000 BTU/h.** MATLAB treated it as single-stage
  68,000, through the older single-capacity script variant, which overstates
  heat during low-fire time.
- **High-fire start.** Per the equipment specs, the furnace runs on high fire
  for 20 s after the on-delay, whatever stage the thermostat calls for. The
  thermostat doesn't log this, so it has to be modeled from cycle starts.
  `equipment.csv` has `heater_startup_secs` 33 (an estimate) and
  `high_fire_start_secs` 20.
- The thermostat logs real stage 2 calls: 183 intervals, 1.7% of heating time.

### House 30

- **Two remote sensors are probably in unconditioned spaces.** Remote sensor 1
  reads 14–134 °F, with about 22,000 readings outside 40–100 °F. Remote sensor
  3 reads 30–98 °F. Both keep generic names.

### House 31

- **At capacity overnight, 2025-02-19 to 02-20.** Outdoor fell to about 3 °F.
  The furnace (93,000 BTU/h) ran flat out for 12.8 hours from 18:20, and indoor
  sagged from 69 to about 64 °F against a 70 °F setpoint. It recovered as the
  outdoor temperature rose.
- It's a large house (3,873 ft²). Below 10 °F outdoors, the furnace averages
  58% runtime. In stretches like this, heat delivered is a lower bound on the
  load.

### House 32

- Data are from 2020 (2020-02-06 to 2020-03-22). Most other houses are
  2023–2025.
- The raw export has no thermostat sensor columns, so `thermostat_temp_f` and
  `thermostat_humidity_pct` are missing.

### House 39

- Record covers 21 days (2025-01-21 to 2025-02-10), and 43% of the rows are
  blank.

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
- Equipment specs were never confirmed. The MATLAB values are kept:
  75,000 BTU/h, 35 s.

### House 48

- **Two remote sensors are probably in poorly conditioned spaces.** Remote
  sensor 4 tracks outdoor temperature (r = 0.98, 15–118 °F). Remote sensor 6
  reads 33–99 °F (r = 0.89 with outdoor). Both keep generic names.

### House 49

- Remote sensors 2 and 3 were empty in every row and were dropped. One remote
  sensor remains.

### House 50

- **Three thermostats, one two-stage furnace (36,000 / 54,000 BTU/h)** behind a
  zone panel. `equipment_id` is 1 for all three.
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
    whole-house UA is about 450 BTU/h·°F if all runtime is low fire and about
    690 if all is high fire.
  - Two or more zones call at once in 14% of heating intervals, and zone panels
    often stage up then.

### House 58

- **Two-stage, 38,000 / 58,000 BTU/h.** The MATLAB values (single-stage 58,000)
  had a typo.
- **Stage 2 not logged.** The thermostat logs only stage 1 (the raw export has
  no stage 2 column). The furnace or its controls pick the stage, so runtime
  can't be split between low and high fire.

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

- **Probable no-heat episode, 2025-03-23.** Heat was called almost continuously
  from about 14:00 to 21:55 at about 40 °F outdoors, and indoor fell from 68.0
  to 65.0 °F.
  - The thermostat's readings then went blank for 12 hours. They came back at
    10:00 the next morning reading 61.5 °F.
  - Once the system was switched back to heat, the house warmed to 67.7 °F
    within about an hour and heated normally afterwards.
  - This 100,000 BTU/h furnace normally runs under 20% of the time even below
    20 °F, so capacity doesn't explain it. Exclude 2025-03-23 14:00 to
    2025-03-24 11:00.
- **Large furnace for the load:** about 18% runtime below 20 °F outdoors, and
  21% over the coldest five days (around 5 °F).
- **`fan_sec` undercounts blower time while heating** (mean 102 s per full-heat
  interval, against 300 s in most houses). The furnace probably runs its own
  blower.

### House 69

- The raw export has no cool stage 1 runtime column, so `cool_stage_1_sec` is
  missing.
- **Probable no-heat episode, 2023-12-18.** Heat was called from about 12:00 to
  15:30 at 48–50 °F outdoors with the blower running, and indoor fell from 68.1
  to 65.6 °F against a 70 °F setpoint. Heating worked normally right after
  (68.8 to 70.4 °F by 16:30). Exclude 12:00–15:30.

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

### House 72

- **The heating equipment changed between the two winters.** The MATLAB script
  used only the stage 1 capacity before 2024-08-01. The thermostat data back
  that up:
  - **Stage 2 added no heat before the change.** In January–March 2024,
    intervals on stage 2 warmed the house no faster than stage-1-only
    intervals; slower in 4 of 5 outdoor-temperature bins (for example 1.5 vs
    2.0 °F/h at 20–30 °F). In January–March 2025, stage 2 warms faster than
    stage 1 in every bin (3.5 vs 2.8 °F/h at 20–30 °F).
  - **Stage 2's share of heating time** went from 5% (January–March 2024) to
    38% (January–March 2025).
  - **Stage 1 alone also warms 20–80% faster after the change** at the same
    outdoor temperature (2.8 vs 2.0 °F/h at 20–30 °F).
  - The 13-hour flat-out run at about −15 °F on 2024-01-14 used no stage 2 at
    all.
- **Interpretation.** Before August 2024, the thermostat was set up for two
  stages, but the furnace behaved like a single-stage unit, apparently with
  less output than the current low fire. After the change, it's a real
  two-stage furnace.
- **`equipment.csv` has only the current specs** (60,000 / 93,000 BTU/h), so
  the earlier furnace isn't represented. Its capacity is unknown, and the
  60,000 BTU/h the MATLAB script assumed may be too high.
- The record has no heating between April and October 2024, so the date of the
  change can't be pinned down from these data.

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
- any open question, also listed under "Open questions".

This file is tracked in git. Use house, thermostat, and sensor numbers only:
never room labels, people's names, folder names, or schedule details.
