# Bill units not stated in the source

For the houses below, the source bill file gives billed use without a unit.
The column is named `net_amount`, `Usage`, `Units of usage`, `Units Used`, or
(house 00075) `CCf` with values that are a daily average. Nothing else in the
file names a unit. The unit in the `consumption_<unit>` column of
`data/utility_bill/house_<house_id>/data.csv` is inferred, on the basis given
for each house. `usage_raw` holds each row's use as the source gives it, with
no unit.

## Checks

- **Furnace check:** billed use ÷ furnace gas input modelled from the house's
  thermostat (as in `context/bill_periods.md`), in heating periods. Therms and
  ccf differ by 3.7%, so this check separates them from Mcf (a factor of 10)
  but not from each other.
- **Degree-day check:** where the bills and the thermostat don't overlap, the
  same ratio from the slopes of use per day against heating degree days.
- **Utility billing unit:** the unit the house's gas utility bills in.
- **Whole numbers:** meter reads in ccf are whole numbers; therms converted
  with a heat-content factor are generally fractional.

## Houses

| House | Source column                                                         | Unit used | Basis                                                                                                                                                                                                                            |
| ----- | --------------------------------------------------------------------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 00004 | `net_amount`                                                          | mcf       | Consumers Energy (Michigan) bills residential gas in Mcf. As Mcf, billed gas per hour of heat call in 4 heating bills is 69,131–82,142 BTU/h, between the furnace's rated inputs of 57,000 and 88,000 BTU/h.                     |
| 00036 | `net_amount`                                                          | mcf       | Same export layout as house 00004; Michigan. Furnace check on 3 bills: 1.03–1.08 as Mcf, 0.10 as therms. Degree-day check: 0.97 as Mcf, 0.09 as therms.                                                                          |
| 00065 | `net_amount` (daily values; `usage_raw` is their sum over the period) | mcf       | Same export layout as house 00004; Michigan. No thermostat overlap. Degree-day check: 0.95 as Mcf, 0.09 as therms.                                                                                                               |
| 00070 | `Usage`                                                               | therms    | In 19 of 24 rows the value is a whole number times a factor of 1.027–1.056, with three decimals (e.g. 99.168 = 96 × 1.033): whole ccf times a therm factor.                                                                      |
| 00008 | `Units of usage` (Spire)                                              | ccf       | Spire's eastern Missouri notice: "Natural gas bills will now be calculated using Hundred (100) cubic feet, known as Ccf, instead of Therms". All values are whole numbers. Furnace check: 1.00.                                  |
| 00011 | `Units of usage` (Spire)                                              | ccf       | As house 00008. All values are whole numbers. Furnace check: 1.03.                                                                                                                                                               |
| 00033 | `Units of usage` (Spire)                                              | ccf       | As house 00008. All values are whole numbers. Furnace check: 1.18. Another file in the house's source records has the same values under the heading `Therms`.                                                                    |
| 00053 | `Units of usage` (Spire Alabama)                                      | ccf       | Spire Alabama's sample bill: "Monthly usage measured in Ccf". All values are whole numbers. Furnace check: 1.56.                                                                                                                 |
| 00047 | `Units Used`                                                          | therms    | The unit is the heading (`Therms`) of the hand-made bill summary in the house's source records. 95 of 100 values are fractional (one decimal). Only one bill overlaps the thermostat.                                            |
| 00055 | `Units Used`                                                          | therms    | As house 00047 (same export layout). 90 of 99 values are fractional. Furnace check on 12 bills: 1.15.                                                                                                                            |
| 00075 | `CCf`                                                                 | ccf       | The values are average ccf per day: as monthly ccf, the furnace check gives 0.03–0.04, and as Mcf about 0.3. `consumption_ccf` is `usage_raw` times the days in the period; with that, the furnace check on 12 bills gives 1.24. |
