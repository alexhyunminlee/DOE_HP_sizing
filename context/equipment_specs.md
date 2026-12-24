# Equipment specs: sources

Where each value in `data/equipment/equipment.csv` comes from, and how well a
source supports it. It covers the rated values only. Output at altitude is
computed at analysis time by `utils/equipment.py`; the rules and sources for
that are in `context/altitude_derating.md`.

## Where the values come from

- **Rated values.** Each unit's manufacturer, model number, input and output by
  stage, and rated AFUE are the house's recorded equipment specs, checked
  against manufacturer product data, installation manuals, and distributor
  listings (retrieved 2026-11-30). Where a source clearly disagreed, the
  source's value is used.
- **On-delay.** Most `on_delay` values are brand defaults, not model-specific:
  Carrier/Bryant/Payne/ICP family 35 s, Trane/American Standard 20 s,
  Rheem/Ruud 33 s, Goodman/Daikin 25 s, Lennox family 38 s, York family 21 s. Houses 3
  (GE, 29 s), 14 (Nordyne, 45 s), 74 (Carrier, 45 s), and 75 (Heat
  Controller, 29 s) have their own values. House 54 (Nordyne) has none; the analysis uses 35 s.

## What `equipment.csv` holds

Only source information: the thermostat-to-equipment mapping, manufacturer,
equipment type, model number, staging, rated input and output by stage, rated
AFUE, on-delay, and the high-fire start time. Nothing derived is stored there.
Calculated efficiency and altitude-adjusted output are computed when needed.
Elevation is `elevation_ft` in `data/metadata/survey.csv`.

- **Stages.** `stage_1_*` is the single stage, or low fire on a two-stage
  furnace. `stage_2_*` is high fire.
- **Modulating furnaces.** The furnaces of houses 26 and 74 modulate. Their
  stage 1 columns hold the minimum rate and stage 2 the maximum, and
  `furnace_stages` is `modulating`.
- **Rated values only.** All capacities are sea-level ratings (valid to
  2,000 ft).

## Status of each unit

- **confirmed:** a source gives these values for this model, or for the same
  size in the same series.
- **partly:** a source confirms some values; the rest are the recorded specs,
  not verified.
- **unverified:** no source found; the values are the recorded specs.

Input and output are BTU/h, listed as low/high for two-stage units. Sources
are listed below the table.

| House | Model                                       | Input          | Output         | AFUE  | Status     | Notes                                                                                                                                                                                                                 | Source   |
| ----- | ------------------------------------------- | -------------- | -------------- | ----- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| 1     | ICP T9MPX060F12A2                           | 60,000         | 58,000         | 0.95  | unverified | Model not found.                                                                                                                                                                                                      |          |
| 2     | Trane TUE100A960K0                          | 100,000        | 80,000         | 0.80  | partly     | TUE is Trane's 80% single-stage line; its successor TUE1B100 is listed at 79,000 output.                                                                                                                              | S35      |
| 3     | GE BLU100C942B0                             | 100,000        | 80,000         | —     | unverified | Model not found; not GE's current NF numbering. Probably a Trane-built GE unit (Trane-style suffix). No rated AFUE.                                                                                                   |          |
| 4     | Lennox ML296UH090XV48C-58                   | 57,000/88,000  | 55,000/84,000  | 0.96  | partly     | High fire and AFUE confirmed. Low fire matches the EL296UH090 sibling.                                                                                                                                                | S7       |
| 5     | Johnson Controls TM9Y080B12MP11A            | 52,000/80,000  | 50,000/77,000  | 0.96  | confirmed  | Two-stage. Runs on high fire for 20 s after the on-delay at every start.                                                                                                                                              | S34      |
| 6     | American Standard AUH2C100A9V4VAC           | 65,000/100,000 | 62,855/96,700  | 0.967 | confirmed  |                                                                                                                                                                                                                       | S9       |
| 7     | Trane TUH1C100A9481AA                       | 97,000         | 92,150         | 0.95  | partly     | Output and AFUE confirmed. Input not seen; 92,150 / 0.95 = 97,000.                                                                                                                                                    | S8       |
| 8     | Carrier 58TP0A070V17--16                    | 43,500/66,000  | 35,000/53,000  | 0.80  | confirmed  | Same ratings as the 58TP0B 070.                                                                                                                                                                                       | S12      |
| 9     | Bryant 926TC60080V21                        | 52,000/80,000  | 51,000/78,000  | 0.96  | partly     | Two-stage, up to 96.7% AFUE. The 080 row of the product data was not read.                                                                                                                                            | S17      |
| 10    | Carrier 59SC5B060E171114                    | 60,000         | 58,000         | 0.965 | partly     | Input and output confirmed. AFUE for the 060 size not seen.                                                                                                                                                           | S16      |
| 11    | Lennox G40UH-48B-090-15                     | 88,000         | 72,100         | 0.80  | partly     | AFUE confirmed. Output matches the G50UHi-48B-090 sibling.                                                                                                                                                            | S28      |
| 12    | Carrier 59TP6B060V17--14                    | 39,000/60,000  | 38,000/58,000  | 0.963 | confirmed  |                                                                                                                                                                                                                       | S1       |
| 13    | Bosch BGH96M080B3B (2 units)                | 52,000/80,000  | 49,000/76,000  | 0.96  | confirmed  | Two-stage. Two identical units, one per thermostat.                                                                                                                                                                   | S2       |
| 14    | Nordyne FG6RC-100C-16B                      | 100,000        | 92,000         | 0.921 | confirmed  |                                                                                                                                                                                                                       | S43      |
| 15    | American Standard AUH1B080A9421CB           | 77,000         | 73,000         | 0.95  | partly     | Model is covered by Trane guide 18-CD29D1-9 (*UH1B080A9421B). Ratings not seen.                                                                                                                                       | S48      |
| 16    | Goodman GDH80703AXCB                        | 52,500/70,000  | 42,000/56,000  | 0.80  | confirmed  | Two-stage. Low fire is 75% of high fire per Goodman (the 0804 size lists 60,000/48,000 low).                                                                                                                          | S40      |
| 17    | Lennox ML180UH070E36B-55                    | 66,000         | 53,000         | 0.80  | confirmed  | Thermostat 1.                                                                                                                                                                                                         | S25      |
| 17    | Lennox ML180UH090E60C-54                    | 88,000         | 72,000         | 0.80  | confirmed  | Thermostat 2.                                                                                                                                                                                                         | S25      |
| 18    | Lennox 80G1UH070AE12-54                     | 66,000         | 53,000         | 0.80  | partly     | 80G1 is sold under Lennox's Ducane brand. The AirEase equivalent lists 54,000 output, against 53,000 here.                                                                                                            | S29      |
| 19    | Bryant 310AV066135ACJA                      | 132,000        | 107,000        | 0.80  | partly     | Input confirmed (listed as 310AAV066135). Output matches the Carrier 58STA135 on the same platform.                                                                                                                   | S20, S15 |
| 20    | American Standard S8X1B060M4PSCAA (2 units) | 60,000         | 48,700         | 0.80  | confirmed  | Two identical units.                                                                                                                                                                                                  | S38      |
| 21    | Trane TUC120B960A0                          | 120,000        | 112,000        | 0.921 | confirmed  | TUC is Trane's XE90 condensing line (92.1%); a TUC120 is listed at 112,000 output. Moderate confidence (third-party source).                                                                                          | S36      |
| 22    | Carrier 58PHA090-16 (2 units)               | 88,000         | 72,000         | 0.80  | confirmed  |                                                                                                                                                                                                                       | S13      |
| 24    | Payne PG95SAS52060B                         | 60,000         | 58,000         | 0.95  | confirmed  |                                                                                                                                                                                                                       | S18      |
| 25    | Allied Air A80US2V060A12X-03                | 39,000/60,000  | 32,000/47,000  | 0.80  | unverified | Model not found.                                                                                                                                                                                                      |          |
| 26    | Goodman GMVM970804CNBA                      | 40,000–80,000  | 38,800–77,600  | 0.97  | confirmed  | Modulating: 38,800 output at minimum fire to 77,600 at full fire.                                                                                                                                                     | S4       |
| 27    | Armstrong Air G1D91AU075D12B-1A             | 75,000         | 68,250         | 0.91  | partly     | Matches a third-party spec table (no manufacturer copy found). The output is exactly 91% of input.                                                                                                                    |          |
| 28    | Rheem R96VA0702317MSA                       | 49,000/70,000  | 47,040/68,000  | 0.96  | partly     | High fire confirmed. Low-fire input from the R96TA sibling; low-fire output is 0.96 × low-fire input, a calculation rather than a rating. Runs on high fire for 20 s after the on-delay at every start.               | S11      |
| 29    | Payne PG8MAA036070                          | 66,000         | 54,000         | 0.80  | confirmed  |                                                                                                                                                                                                                       | S19      |
| 30    | Carrier 58MCB100-16                         | 100,000        | 93,000         | 0.93  | partly     | Series confirmed (the 060 size matches). The 100 row was not seen.                                                                                                                                                    | S14      |
| 31    | ICP N9MPD100J20A2                           | 100,000        | 93,000         | 0.921 | partly     | Input confirmed.                                                                                                                                                                                                      | S21      |
| 32    | Trane TUD100C945J0                          | 100,000        | 79,000         | 0.80  | partly     | TUD is Trane's 80% line.                                                                                                                                                                                              |          |
| 33    | ICP GNJ125N20C1                             | 125,000        | 99,000         | 0.80  | unverified | Model not found.                                                                                                                                                                                                      |          |
| 34    | Bryant 310AAV024070AAJA                     | 66,000         | 53,000         | 0.80  | confirmed  |                                                                                                                                                                                                                       | S20      |
| 35    | Bryant 926TA42060V17A-B                     | 39,000/60,000  | 38,000/58,000  | 0.963 | confirmed  | Same ratings as the Carrier 59TP6 and Payne PG95XAT 060 sizes.                                                                                                                                                        | S1, S18  |
| 36    | Lennox EL296UH110XE60C-01                   | 72,000/110,000 | 70,000/106,000 | 0.96  | confirmed  |                                                                                                                                                                                                                       | S26      |
| 37    | Carrier 59TP6A100E211220                    | 65,000/100,000 | 63,000/96,000  | 0.96  | confirmed  | Two-stage, 65,000 low-fire input. Low-fire output 63,000 is moderate confidence.                                                                                                                                      | S1       |
| 38    | ICP N8MSN0701412A3                          | 66,000         | 54,000         | 0.80  | confirmed  | Output per the ICP sheet (upflow).                                                                                                                                                                                    | S24      |
| 39    | Carrier 58STA135---10116                    | 132,000        | 107,000        | 0.80  | confirmed  |                                                                                                                                                                                                                       | S15      |
| 40    | ICP N9MSB1002114A1                          | 100,000        | 93,000         | 0.921 | confirmed  | The N9MSB series is 92.1%; its 100 size is 93,000 output.                                                                                                                                                             | S22      |
| 41    | Lennox ML180UH110P60C-06                    | 110,000        | 89,000         | 0.80  | confirmed  | Current ML180 110 sheets list 89,700–90,000.                                                                                                                                                                          | S25      |
| 42    | Rheem R95TC0601317MSA                       | 56,000         | 54,000         | 0.95  | confirmed  |                                                                                                                                                                                                                       | S10      |
| 43    | Carrier 59TP6A120E241222                    | 78,000/120,000 | 76,000/117,000 | 0.965 | confirmed  |                                                                                                                                                                                                                       | S1       |
| 44    | Trane TUD2B060A9V3VBB                       | 39,000/60,000  | 31,200/48,000  | 0.80  | confirmed  |                                                                                                                                                                                                                       | S37      |
| 45    | ICP N9MSB0801716B2                          | 80,000         | 75,000         | 0.921 | confirmed  |                                                                                                                                                                                                                       | S22      |
| 46    | BDP 395CAV042091AEJA                        | 88,000         | 71,000         | 0.80  | confirmed  |                                                                                                                                                                                                                       | S5       |
| 47    | Carrier 59TP6B080V171116                    | 52,000/80,000  | 50,000/78,000  | 0.962 | confirmed  |                                                                                                                                                                                                                       | S1       |
| 48    | Daikin GPG1448080M41CA                      | 80,000         | 64,000         | 0.81  | confirmed  | Packaged gas/electric unit.                                                                                                                                                                                           | S41      |
| 49    | Lennox EL296UH070XV36B-07                   | 43,000/66,000  | 41,000/62,000  | 0.96  | partly     | The EL296UH070XE36B sibling lists 42,000/64,000 output, against 41,000/62,000 here.                                                                                                                                   | S26      |
| 50    | Carrier 58CVA070---15112                    | 43,500/66,000  | 35,000/54,000  | 0.80  | confirmed  | One shared furnace for thermostats 1–3.                                                                                                                                                                               | S6       |
| 51    | ICP N9MPD075F12A2                           | 75,000         | 70,000         | 0.921 | partly     | Thermostat 1. Input confirmed.                                                                                                                                                                                        | S21      |
| 51    | ICP G9MXE0601714A1                          | 60,000         | 58,000         | 0.96  | confirmed  | Thermostat 2.                                                                                                                                                                                                         | S23      |
| 52    | Trane TUD2C100A9V5VBA                       | 65,000/100,000 | 52,000/80,000  | 0.80  | confirmed  | Low-fire output per sibling models.                                                                                                                                                                                   | S39      |
| 53    | American Standard AUD080C936H4              | 80,000         | 64,000         | 0.80  | partly     | Output is 0.8 × input, a calculation rather than a rating; consistent with 80% Trane/American Standard units of this size.                                                                                            |          |
| 54    | Nordyne FG7SC072D24B                        | 72,000         | 66,000         | 0.921 | confirmed  | No on-delay on record; the analysis uses 35 s.                                                                                                                                                                        | S44      |
| 55    | Daikin GM9C961004CNAB                       | 70,000/100,000 | 67,200/96,000  | 0.961 | confirmed  |                                                                                                                                                                                                                       | S42      |
| 56    | Ruud 80PS10EDR01                            | 100,000        | 80,000         | 0.80  | partly     | Input confirmed: "10" in an 80PS model number is 100,000 BTU/h, natural gas. Output is 0.80 × input.                                                                                                                  | S50      |
| 57    | Ruud 80PS10ECR01                            | 100,000        | 80,000         | 0.80  | partly     | Input confirmed: "10" in an 80PS model number is 100,000 BTU/h, natural gas. Output is 0.80 × input.                                                                                                                  | S50      |
| 58    | Payne PG95XAT42060BAAA                      | 39,000/60,000  | 38,000/58,000  | 0.96  | confirmed  |                                                                                                                                                                                                                       | S18      |
| 59    | Rheem R92PA1151524M8A                       | 112,000        | 104,160        | 0.92  | partly     | Input and AFUE confirmed. Output is 0.93 × input, a calculation rather than a rating; a Ruud sibling of the same size suggests about 103,000.                                                                         | S47      |
| 60    | Trane TUC080C942B7                          | 80,000         | 74,000         | 0.921 | partly     | TUC is Trane's XE90 line (92.1%).                                                                                                                                                                                     | S36      |
| 61    | Lennox EL195DF070P48B-01                    | 66,000         | 64,000         | 0.95  | confirmed  |                                                                                                                                                                                                                       | S30      |
| 62    | Carrier 59SC2C060S17--16                    | 60,000         | 56,000         | 0.921 | confirmed  | AFUE per Carrier.                                                                                                                                                                                                     | S16      |
| 63    | Lennox G43UF-36B-070-06                     | 66,000         | 62,000         | 0.921 | confirmed  |                                                                                                                                                                                                                       | S31      |
| 64    | Goodman GPG1425060M41BA                     | 60,000         | 48,000         | 0.81  | confirmed  | Packaged gas/electric unit.                                                                                                                                                                                           | S41      |
| 65    | Carrier 58MCB060---12108                    | 60,000         | 56,000         | 0.923 | partly     | Input and output confirmed. AFUE not seen.                                                                                                                                                                            | S14      |
| 66    | York PCG6B601252X1B                         | 82,000/125,000 | 66,000/101,000 | 0.81  | confirmed  | Packaged gas/electric unit. York's table gives 82/125 MBH input and 66/101 MBH output. Runs on high fire for 10 s after the on-delay at every start; a jumper can also stage up on a timer (see `data/anomalies.md`). | S45      |
| 67    | Trane TUD1C080A9H41BC                       | 80,000         | 63,000         | 0.80  | partly     | One shared furnace. Trane lists the same-size TUD1C080A9601A at 64,000 output, against 63,000 here.                                                                                                                   |          |
| 68    | Daikin AM9S960603BNAB                       | 60,000         | 57,660         | 0.961 | confirmed  |                                                                                                                                                                                                                       | S3       |
| 69    | Lennox G60UH-48C-110-06                     | 75,000/110,000 | 60,000/90,000  | 0.80  | confirmed  | Low-fire output per Lennox service literature; low-fire input not verified.                                                                                                                                           | S27      |
| 70    | Payne PG95XAT42060BAAA                      | 39,000/60,000  | 38,000/58,000  | 0.96  | confirmed  |                                                                                                                                                                                                                       | S18      |
| 71    | Trane S8X1B060M4PSCAAF1 (2 units)           | 60,000         | 48,700         | 0.80  | confirmed  | Unit 1 serves thermostats 1 and 2; unit 2 serves thermostat 3.                                                                                                                                                        | S38      |
| 72    | Trane TUX100R948V2                          | 65,000/100,000 | 60,000/93,000  | 0.93  | unverified | Model not found (Trane two-stage condensing line).                                                                                                                                                                    |          |
| 73    | Ducane 96G1UH070BE12                        | 66,000         | 64,000         | 0.96  | partly     | Listings give 63,000–63,900 output, against 64,000 here.                                                                                                                                                              | S32      |
| 74    | Carrier 59MN7A080V17--14                    | 32,000–80,000  | 31,000–78,000  | 0.974 | partly     | Modulating: 31,000 output at minimum fire to 78,000 at full fire. Output and AFUE confirmed; input not listed in the source.                                                                                          | S49      |
| 75    | Heat Controller GHI125DH                    | 125,000        | 100,000        | 0.80  | unverified | Model not found.                                                                                                                                                                                                      |          |

House 23 has electric resistance heat, so it has no rated equipment. House 74
has no thermostat data; its `thermostat_id` is blank.

## Sources

Retrieved 2026-11-30. "Listing" means a distributor or retailer page, not the
manufacturer.

- S1: Carrier 59TP6A product data, <https://www.manualslib.com/manual/947880/Carrier-59tp6a.html>; Carrier 59TP6C-02PD, <https://www.shareddocs.com/hvac/docs/1009/Public/05/59TP6C-02PD.pdf>
- S2: Bosch BGH96 technical specifications, <https://budgetheating.com/v/vspfiles/downloadables/Bosch%20BGH96%20Technical%20Specifications.pdf>
- S3: Amana AC9S960603BN listing (same platform as AM9S960603BN), <https://cx1cimm2-b2b1.unilogcorp.com/amana-ac9s960603bn-1041864>
- S4: Goodman GMVM970804CN listing, <https://acwholesalers.com/Goodman-GMVM970804CN/p26609.html>
- S5: Bryant 395CAV specifications, <https://www.manualslib.com/manual/22371/Bryant-395cav.html>
- S6: Carrier 58CV product data, <https://www.shareddocs.com/hvac/docs/1009/Public/0C/58CV-7PD.pdf>; Carrier 58CTA specification, <https://www.hvac.com/wp-content/uploads/2018/10/carrier_58CTA_specification.pdf>
- S7: Lennox ML296UHV spec sheet, <https://www.lennox.com/dA/17d5636cca/1903.pdf>; Lennox EL296UHV spec sheet, <https://www.lennox.com/dA/b5bc57f1c2/ehb_el296uhv_2407.pdf>
- S8: Trane XR95 TUH1C100A9481A listing, <https://www.abt.com/Trane-XR95-Series-Premium-Single-Stage-Gas-Heating-Furnace-TUH1C100A9481A/p/45835.html>
- S9: American Standard AUH2 spec sheet, <https://wizard.youngsupply.com/files/23-8783.pdf>
- S10: Rheem R95TC0601317MSA listing, <https://www.pacesupply.com/Product/RUUR95TC0601317MSA>
- S11: Rheem R96VA 70,000 listing, <https://surpluscityliquidators.com/products/70-000-btu-two-stage-multi-position-ecm-variable-speed-gas-furnace-96-afue-115-60-1-cfm-1965>; Rheem R96TA0702317MSA data, <https://bim.rheem.com/item/residential-split-gas-furnace/r96t-classic-plus-series-gas-furnace/r96ta0702317msa>
- S12: Carrier 58TP0B product data, <https://www.shareddocs.com/hvac/docs/1009/Public/0E/58TP0B-01PD.pdf>
- S13: Carrier 58PHA specification, <https://www.hvac.com/wp-content/uploads/2018/10/carrier_58PHA_specification.pdf>
- S14: Carrier 58MCB product data, <https://www.shareddocs.com/hvac/docs/1009/Public/0D/58MCB-3PD.pdf>
- S15: Carrier 58ST product data, <https://www.shareddocs.com/hvac/docs/1009/Public/05/58ST-7PD.pdf>
- S16: Carrier 59SC2C-03PD, <https://www.shareddocs.com/hvac/docs/1009/Public/02/59SC2C-03PD.pdf>; Carrier 59SC5B-06PD, <https://www.shareddocs.com/hvac/docs/1009/Public/01/59SC5B-06PD.pdf>
- S17: Bryant 926TC product data, <https://www.shareddocs.com/hvac/docs/1009/Public/02/PDS926TC-04.pdf>
- S18: Payne PG95XAT spec sheet, <https://www.shareddocs.com/hvac/docs/1009/Public/00/SS-PG95XAT-05.pdf>; Payne PG95SAS manual, <https://inspectapedia.com/heat/Payne-pg95sas-Furnace-Manual.pdf>
- S19: Payne PG8M spec sheet, <https://www.shareddocs.com/hvac/docs/1009/Public/08/SS-PG8M-10.pdf>
- S20: Bryant 310AAV product data, <https://www.manualslib.com/manual/457873/Bryant-310aav.html>
- S21: ICP N9MPD specification, <https://surpluscityliquidators.com/cdn/shop/files/ICP--N9MPD.PDF>
- S22: ICP N9MSB spec sheet, <https://www.shareddocs.com/hvac/docs/1011/Public/03/44071441304.pdf>
- S23: ICP G9MXE spec sheet, <https://www.shareddocs.com/hvac/docs/1011/Public/0D/44071431205.pdf>
- S24: ICP N8MSN spec sheet, <https://www.shareddocs.com/hvac/docs/1011/Public/03/44131140206.pdf>
- S25: Lennox ML180UHE spec sheet, <https://www.lennox.com/dA/c656da1f2e/ehb_ml180uhe_2407.pdf>; Lennox ML180UHV spec sheet, <https://www.lennox.com/dA/0bf827340d/1909.pdf>
- S26: Lennox EL296 unit information, <https://www.lennox.com/dA/c39fdebb9d/1246k.pdf>
- S27: Lennox G60UH service manual, <https://manualmachine.com/lennox/g60uh24a045/22647514-service-manual>
- S28: Lennox G50UHi specifications (G40/G50 sibling), <https://www.manualslib.com/manual/1108364/Lennox-G50uhi.html?page=2>
- S29: AirEase A80UH1D070A12 listing, <https://cx1cimm2-b2b1.unilogcorp.com/airease-a80uh1d070a12-1001844>
- S30: Lennox EL195DF service literature, <https://manualmachine.com/lennox/el195df/20972972-user-manual>
- S31: Lennox G43UF specifications, <https://www.manualsdir.com/manuals/169212/lennox-hearth-g43uf.html?page=5>
- S32: Ducane 96G1UH070BE12 listings, <https://www.famous-supply.com/Product/3554756> and <https://www.capitolgroupinc.com/ducane-96g1uh070be12k-596267>
- S34: York TM9Y technical guide, <https://manualmachine.com/york/tm9y/2116414-technical-guide>
- S35: Trane XB80 TUE1B100A9361A listing, <https://www.abt.com/Trane-XB80-Series-Single-Stage-Gas-Heating-Furnace-TUE1B100A9361A/p/45821.html>
- S36: Trane XE90 specifications (third party), <https://www.hunker.com/13415836/trane-xe90-specifications/>
- S37: Trane XV80 TUD2B060A9V3VB listing, <https://www.abt.com/Trane-XV80-Series-Two-Stage-Gas-Heating-Furnace-TUD2B060A9V3VB/p/51820.html>
- S38: American Standard S8X1B060M4PSCA listing, <https://www.ferguson.com/product/american-standard-hvac-s8x1-80%25-afue---60%2C000-btu---multi-position---direct-drive---furnace-as8x1b060m4psca/9406418.html>
- S39: American Standard AUD2C100ACV52A listing, <https://www.crescentparts.com/Product/AUD2C100ACV52A>; Trane XV80 TUD100R9V5K listing, <https://www.abt.com/Trane-XV80-Series-Two-Stage-Gas-Heating-Furnace-TUD100R9V5K/p/45804.html>
- S40: Goodman GDH8 spec sheet, <https://www.rsandrews.com/documents/brands/SS-DGMH8.pdf>; Goodman GDH80804BN listing, <https://www.powerequipmentdirect.com/Goodman-GDH80804BN/p26198.html>
- S41: Goodman GPG14M technical specifications, <https://www.budgetheating.com/content/files/downloadables/gpg14m%20package%20unit%20technical%20specifications.pdf>
- S42: Goodman GC9C96 spec sheet, <https://cdn.shopify.com/s/files/1/0366/6162/4969/files/Goodman_GC9C96_Spec_Sheet.pdf>
- S43: Nordyne FG6RC specifications in the Rheem literature archive (files.rheem.com/LiteratureArchive). The search returned several archive PDFs for the FG6RC, and the exact file holding the table wasn't recorded; <https://files.rheem.com/LiteratureArchive/813b.pdf> was the first.
- S44: Frigidaire FG7SC-072D-24B listing, <https://www.ecmdi.com/frigidaire-fg7sa-series-gas-furnace-92-afue-1-stage-72k-btu-fg7sc072d24b>
- S45: York PCG6 installation manual 5285473-UIM-E-1217, Table 9, <https://www.manualslib.com/manual/1357250/York-Pcg6b42.html>
- S47: Rheem R92PA1151524MSA listing, <https://test1api.wolseleyexpress.com/en/RHER92PA1151524MSA>
- S48: Trane/American Standard Installer's Guide 18-CD29D1-9 (AUH1/ADH1), <https://inspectapedia.com/heat/American-Standard-AUH1-ADH1-Trane-Series-Furnace-Installation-Manual.pdf>
- S49: Carrier 59MN7A product data, catalog no. 59MN7A---08PD, <https://www.shareddocs.com/hvac/docs/1009/Public/03/59MN7A-08PD.pdf>
- S50: Rheem 80PS parts list, Form No. 92-42805-80PS, 23 June 2014, model number explanation, <http://www.rheempartslists.net/92-42805-80PS.pdf>

When editing this file, use house, thermostat, and unit numbers only. Never
write people's names, the private house keys, or addresses here.
