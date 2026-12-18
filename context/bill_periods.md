# Billing periods placed by fit

Bill analysis compares each billed amount with the weather and thermostat data
of the days it was used, so it needs each period's first and last day: the
days between two meter reads. For the houses below, the source has no column
named or described as a meter-read date: the source dates each row with the
1st of a month or with a bill date. Their `start_date` and `end_date` in
`data/utility_bill/house_<house_id>/data.csv` are the placement of the billed
use that best fits the house's heating. `date_raw` holds each row's source
date: `YYYY-MM` where the source gives the 1st of a month, `YYYY-MM-DD` for
bill dates.

## Fits

- **Thermostat fit:** R² of a straight line through billed use per day and
  furnace gas input per day modelled from the house's thermostat. The modelled
  input is heat-call runtime less each cycle's on-delay, times the stage's
  rated output, times rated input ÷ output (`utils.thermostat.load_house`,
  `data/equipment/equipment.csv`). Only periods the thermostat covers on at
  least 90% of their days count.
- **Weather fit:** R² of a straight line through billed use per day and the
  period's mean daily heating degree days (65 °F base, from `outdoor_temp_c`
  in `data/weather/utility_bill/house_<house_id>.csv`).

The placement with the highest thermostat fit is used. Where the thermostat
covers three periods or fewer, the weather fit decides.

## Placements compared

- **Month labels:** the calendar month of the label and the month before it,
  each moved by whole days.
- **Sources with a billing-days column** (houses 00045, 00048, 00050, 00054):
  contiguous periods of those lengths, with the newest ending a whole number of
  days before or after the newest source date.

## Houses

| House | Source date column                 | Source dates   | Periods                                                                                                                     | Decided by                                                         |
| ----- | ---------------------------------- | -------------- | --------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 00013 | `Period`                           | 1st of a month | The calendar month before the label                                                                                         | Thermostat (only the labelled month and the month before compared) |
| 00030 | `Date`                             | 1st of a month | 8th of the month before the label to the 7th of the labelled month                                                          | Thermostat                                                         |
| 00045 | `Date` (`Bill Date` in the export) | Bill dates     | Contiguous periods of `Billing Days` days, each ending 7–12 days before its bill date                                       | Weather (the thermostat covers 3 bills in part)                    |
| 00048 | `Date` (`Bill Date` in the export) | Bill dates     | Contiguous periods of `Billing Days` days, each ending 2–8 days before its bill date                                        | Thermostat                                                         |
| 00050 | `Month`                            | 1st of a month | Contiguous periods of `Billing Days` days, each ending 14–17 days before its label                                          | Thermostat                                                         |
| 00051 | `ReadDate`                         | 1st of a month | 10th of the month before the label to the 9th of the labelled month                                                         | Weather (the thermostat covers 3 bills)                            |
| 00052 | `Period`                           | 1st of a month | 4th of the month before the label to the 3rd of the labelled month                                                          | Thermostat                                                         |
| 00054 | `Date`                             | 1st of a month | Contiguous periods of `Billing Days` days, each ending 14–18 days after its label                                           | Weather (no thermostat overlap)                                    |
| 00056 | `Date`                             | 1st of a month | The labelled month moved 3 days earlier (label 2022-03: 2022-02-26 to 2022-03-28)                                           | Thermostat                                                         |
| 00060 | `Date`                             | 1st of a month | 6th of the month before the label to the 5th of the labelled month                                                          | Weather (no thermostat overlap)                                    |
| 00070 | `Month`                            | 1st of a month | 11th of the month before the label to the 10th of the labelled month                                                        | Weather (no thermostat overlap)                                    |
| 00075 | `Dates`                            | 1st of a month | The month before the label moved 12 days earlier, ending 13 days before the label (label 2025-02: 2024-12-20 to 2025-01-19) | Thermostat                                                         |
