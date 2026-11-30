# Altitude derating of gas furnace output

Gas furnaces deliver less heat at altitude. `data/equipment/equipment.csv`
stores the sea-level ratings only. `utils/equipment.py` computes the output at
each house's elevation (`data/metadata/elevation.csv`) at analysis time, using
the rule each manufacturer gives for that model. This file records those rules
and their sources.

## Why output falls at altitude

- **Ratings.** Gas input ratings are certified for elevations up to 2,000 ft.
  Every rule below leaves the rating unchanged at or below 2,000 ft.
- **Natural derate.** At a fixed orifice and manifold pressure, the mass of
  gas through the orifice scales with the square root of gas density, and so
  does the heat input. Gas density scales with local air pressure, so with no
  adjustment, input falls with altitude:

  `factor = sqrt(p / p0)`, with `p / p0 = (1 − 6.8756e-6 × h)^5.2559`
  (standard atmosphere, `h` in ft).

  That's about 4% at 2,400 ft and about 10.5% at 6,000 ft. A Rheem product
  manager calls this the "natural derate" (ACHR News, 2017).
- **Code derate.** The National Fuel Gas Code (NFPA 54 / ANSI Z223.1), as
  cited by Carrier, Payne, Trane, and York, reduces input 4% per 1,000 ft
  above sea level once above 2,000 ft. Installers do this with orifice or
  manifold-pressure changes, and the natural derate is part of it.
- **Efficiency.** It is roughly unchanged at altitude, so output falls by the
  same factor as input. The same factor is applied to low and high fire.

## Rules by manufacturer and model

`utils/equipment.py` matches the manufacturer and the start of the model
number in this order, and uses the default rule if nothing matches. Each rule
applies only above 2,000 ft. Above its documented range (where a kit is
required), the default rule is used.

| Rule (`derate_rule`)    | Applies to                                       | Method                                                    | Range       | Source |
| ----------------------- | ------------------------------------------------ | --------------------------------------------------------- | ----------- | ------ |
| `carrier_59sc5_2pct`    | Carrier 59SC5                                    | 2% per 1,000 ft above sea level                           | —           | A1     |
| `trane_uh1_dh1_4pct`    | Trane / American Standard AUH1, TUH1, ADH1, TDH1 | 4% per 1,000 ft above sea level                           | —           | A2     |
| `payne_pg8m_4pct`       | Payne PG8M                                       | 4% per 1,000 ft above sea level                           | —           | A3     |
| `york_pcg6_4pct`        | York PCG6                                        | 4% per 1,000 ft above sea level                           | —           | A4     |
| `rheem_r96v_4pct`       | Rheem R96V                                       | 4% per 1,000 ft (base assumed sea level; manual not read) | —           | A5     |
| `lennox_ml180_manifold` | Lennox ML180                                     | Manifold pressure by altitude band, plus natural derate   | to 7,500 ft | A6     |
| `lennox_g60uh_natural`  | Lennox G60UH                                     | No adjustment: natural derate only                        | to 7,500 ft | A7     |
| `goodman_gpg_natural`   | Goodman / Daikin / Amana GPG13, GPG14 packaged   | No adjustment: natural derate only                        | to 7,000 ft | A8     |
| `nfpa54_4pct` (default) | everything else                                  | 4% per 1,000 ft above sea level                           | —           | A9     |

What each source says:

- **A1, Carrier 59SC5B installation instructions (p. 54):** "The gas input
  rate on rating plate is for installations at altitudes up to 2000 ft.
  (609.6M). In the USA., the input rating for altitudes above 2000 ft.
  (609.6M) must be reduced by 2 percent for each 1000 ft. (304.8M) above sea
  level."
  - Other Carrier condensing manuals say the same 2% (59SC2D). Carrier's
    product data sheets carry a generic 4% footnote, but the installation
    manual governs the installation.
- **A2, Trane/American Standard Installer's Guide 18-CD29D1-9, High Altitude
  Derate (p. 34):** "Input ratings (BTUH) of these furnaces are based on sea
  level operation and should not be changed at elevations up to 2,000 ft. If
  the installation is 2,000 ft. or above, the furnace input rate (BTUH) shall
  be reduced 4% for each 1,000 ft. above sea level."
  - The guide covers *UH1B080A9421B and *UH1C100A9481A, the models in houses
    15 and 7.
  - It adds that installations above 4,000 ft may need a pressure-switch kit.
- **A3, Payne PG8M spec sheet, ratings footnote (quoted through a search
  result; the sheet's text is an image):** "For elevations above 2000 ft (610
  M), reduce ratings 4 percent for each 1000 ft (305 M) above sea level." It
  cites NFPA 54/ANSI Z223.1, Table F.1(d).
- **A4, York PCG6 installation manual 5285473-UIM-E-1217, Table 9 note:**
  "Heating capacity valid for elevations up to 2000 feet above sea level. For
  elevations above 2,000 feet, rated capacity should be reduced by 4% for
  each 1,000 feet above sea level."
- **A5, ACHR News, "Furnaces Must Be Modified for High-Altitude
  Applications" (2017-11-27):**
  - A Rheem product manager says most Rheem furnaces, including the R96V,
    need a 4% derate per 1,000 ft when installed above 2,000 ft, and the
    R97V/R98V need 2%.
  - The R96V installation manual couldn't be retrieved (the copies found
    were over the size limit, blocked, or refused). Counting from sea level
    follows the NFPA 54 rule Rheem's manuals reference. Verify this against
    the manual.
- **A6, Lennox ML180UHE(K) installation instructions 508541-01, Table 17, and
  ML180UHVK installation instructions 508547-01, Table 21 (both 2025):**
  - Natural-gas manifold pressure (in. w.c.) by altitude band:

    | Input size | 0–2,000 ft | 2,001–4,500 ft | 4,501–7,500 ft |
    | ---------- | ---------- | -------------- | -------------- |
    | 030, 045   | 3.5        | 3.2            | 3.0            |
    | 070        | 3.5        | 3.2            | 2.8            |
    | 090        | 3.5        | 3.2            | 2.7            |
    | 110        | 3.5        | 3.5            | 3.0            |
    | 135        | 3.5        | 3.5            | 2.9            |

  - Above 7,500 ft an orifice kit is required.
  - Input scales with the square root of manifold pressure, times the natural
    derate.
  - These are the current (K) revisions. House 41's older ML180UH110P60C-06
    is assumed to use the same gas settings.
- **A7, Lennox G60UH installation instructions 506176-01, Table 13:**
  - High-fire manifold pressure is 3.5 in. w.c. (low fire 1.7) "at all
    altitudes" from 0 to 7,500 ft.
  - "All models use the factory installed pressure switch from 0−7500 feet."
    A conversion kit is needed only above 7,500 ft.
  - So input falls by the natural derate only.
- **A8, Goodman A/GPG13 M-series installation instructions, High Altitude
  Derate (p. 6):**
  - "The gas/electric units naturally derate with altitude. Do not attempt to
    increase the firing rate by changing orifices or increasing the manifold
    pressure."
  - "Up to 7,000 feet, no changes are required."
  - House 64's GPG14 is assumed to follow the same GPG13/GPG14 M-series
    instructions.
- **A9, default:** the National Fuel Gas Code rule as quoted in A2–A4 and in
  Carrier product data ("reduce ratings 4 percent for each 1000 ft above sea
  level"). NFPA 54 itself was not read.

## Houses above 2,000 ft

| House | Unit                       | Elevation (ft) | Rule                    | Factor | Workbook factor |
| ----- | -------------------------- | -------------- | ----------------------- | ------ | --------------- |
| 10    | Carrier 59SC5B060          | 5,030          | `carrier_59sc5_2pct`    | 0.899  | 0.879           |
| 15    | American Standard AUH1B080 | 3,996          | `trane_uh1_dh1_4pct`    | 0.840  | 0.920           |
| 28    | Rheem R96VA070             | 5,397          | `rheem_r96v_4pct`       | 0.784  | 0.864           |
| 29    | Payne PG8MAA036070         | 2,703          | `payne_pg8m_4pct`       | 0.892  | 0.972           |
| 41    | Lennox ML180UH110          | 6,035          | `lennox_ml180_manifold` | 0.828  | 0.839           |
| 64    | Goodman GPG1425060         | 2,389          | `goodman_gpg_natural`   | 0.957  | 0.984           |
| 66    | York PCG6B601252           | ~5,290         | `york_pcg6_4pct`        | 0.788  | 0.868           |
| 69    | Lennox G60UH-48C-110       | 6,035          | `lennox_g60uh_natural`  | 0.895  | 0.839           |

The workbook factor is `1 − 0.04 × (elevation − 2,000) / 1,000`. It counts
from 2,000 ft instead of sea level, and it applies 4% to every model. That
understates the derate for the 4% models and overstates it for the Carrier
59SC5 and the units that aren't adjusted.

All other houses are at or below 2,000 ft, so their factor is 1.0.

## Limitations

- **Installation.** The factor assumes the installer followed the
  manufacturer's instructions. A unit left unadjusted where a derate is
  required fires at about the natural derate instead.
- **Local gas.** Some utilities at altitude supply gas with a lower heating
  value. Whether an orifice change is needed then depends on the local gas.
- **House 66's elevation is approximate** (city level), so its factor is
  uncertain by about ±2%.
- **House 28's rule is unconfirmed.** The R96V's base elevation (sea level or
  2,000 ft) is assumed, not read from its manual.

## Using it

```python
from utils.equipment import adjusted_output_btuh, load_equipment

equipment = (
    load_equipment()
)  # adds elevation_ft, derate_rule, derate_factor, *_adjusted_output_btuh
adjusted_output_btuh(68000, "Rheem", "R96VA0702317MSA", 5397)  # 53,320 BTU/h
```

## Sources

Retrieved 2026-11-30.

- A1: Carrier 59SC5B Installation, Start-up, Operating and Service and Maintenance Instructions, <https://www.shareddocs.com/hvac/docs/1009/Public/04/59SC5B-05SI.pdf>
- A2: Trane/American Standard Installer's Guide 18-CD29D1-9 (*UH1/*DH1), <https://inspectapedia.com/heat/American-Standard-AUH1-ADH1-Trane-Series-Furnace-Installation-Manual.pdf>
- A3: Payne PG8M product specifications, <https://www.shareddocs.com/hvac/docs/1009/Public/08/SS-PG8M-10.pdf> (footnote quoted through a search result for the copy at <https://doxrepo.mrcool.com/ARX/MRCOOL-SS-PG8M-01.pdf>)
- A4: York PCG6 installation manual 5285473-UIM-E-1217, <https://www.manualslib.com/manual/1357250/York-Pcg6b42.html> (viewer page 11)
- A5: J. R. Turpin, "Furnaces Must Be Modified for High-Altitude Applications," ACHR News, 2017-11-27, <https://www.achrnews.com/articles/136057-furnaces-must-be-modified-for-high-altitude-applications>
- A6: Lennox ML180UHE(K) installation instructions 508541-01, <https://www.lennox.com/dA/ffe399214a/508541-01.pdf>; Lennox ML180UHVK installation instructions 508547-01, <https://www.lennox.com/dA/cdffa6e639/508547-01.pdf>
- A7: Lennox G60UH installation instructions 506176-01, <https://www.lennox.com/literature/Lennox_G60UH_IOM.pdf>
- A8: Goodman A/GPG13 M-series installation instructions, <https://s3.amazonaws.com/s3.supplyhouse.com/product_files/Goodman%20-%20GPG1330070M41%20-%20Install%20Instructions.pdf>
- A9: Carrier 59TP6A product data, ratings footnote, <https://www.manualslib.com/manual/947880/Carrier-59tp6a.html>
