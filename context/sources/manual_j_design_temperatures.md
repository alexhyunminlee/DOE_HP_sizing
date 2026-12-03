# Manual J design temperatures

Design temperatures for residential heating load calculations under ACCA
Manual J, 8th Edition, and their values in
`data/metadata/design_load_settings.csv`.

## Sources

1. **ACCA guide.** Air Conditioning Contractors of America (ACCA). _Outdoor
   Design Conditions Guide_. Arlington, VA: ACCA, 2014.
   <https://higherlogicdownload.s3.amazonaws.com/ACCA/c6b38bda-2e04-4f93-bd51-7a80525ad936/UploadedImages/Outdoor-Design-Conditions-1.pdf>.
   Accessed 2026-12-02. A stand-alone copy of the outdoor design conditions
   tables of ACCA _Manual J: Residential Load Calculation_, 8th Edition:
   Table 1A (United States and Canada) and Table 1B (microclimates), with the
   Manual J requirements that refer to them.
2. **IECC.** International Energy Conservation Code, Section R302, Design
   conditions, as adopted in Washington Administrative Code 51-11R-30200.
   <https://lawfilesext.leg.wa.gov/Law/WAC/WAC%20%2051%20%20TITLE/WAC%20%2051%20-%2011R%20CHAPTER/WAC%20%2051%20-%2011R-30200.htm>.
   Accessed 2026-12-02.

## Indoor design temperature

- Manual J: "The indoor design condition shall be: Heating 70°F; Cooling 75
  db °F and 45%, 50% or 55% RH; unless superseded by code." (ACCA guide, p. 1,
  Ref. 1)
- IECC R302.1: heating at most 72 °F (22 °C), cooling at least 75 °F (24 °C).

`design_indoor_temp_f` is 70 °F for every house.

## Outdoor design temperature

- Manual J: "The outdoor design conditions shall be equal to the values in
  Table 1A (exactly), unless superseded by code." (ACCA guide, p. 1, Ref. 1)
  "Do not add a 'safety factor' to the Table 1A design conditions." (Ref. 3)
- Table 1A lists weather stations by state, each with its elevation,
  latitude, "Heating 99% Outdoor Dry Bulb" temperature, and cooling
  conditions.

`design_outdoor_temp_f` is the Heating 99% Outdoor Dry Bulb temperature of
the Table 1A station in `design_outdoor_station`, a station in or near the
house's city in `data/metadata/survey.csv`. `design_outdoor_station` gives the
Table 1A state heading and the station name as printed, as `State: Station`.

The stations and their Table 1A values (Page is the guide's printed page
number):

| Table 1A state       | Station                           | Elevation (ft) | Latitude (°N) | 99% heating (°F) | Page | Cities in `survey.csv`                      |
| -------------------- | --------------------------------- | -------------: | ------------: | ---------------: | ---: | ------------------------------------------- |
| Alabama              | Tuscaloosa Municipal AP           |            187 |            33 |               25 |    3 | Northport, AL                               |
| Arizona              | Davis-Monthan AFB                 |          2,654 |            32 |               36 |    4 | Tucson, AZ                                  |
| California           | March AFB (Riverside DD)          |          1,516 |            34 |               37 |    6 | Moreno Valley, CA                           |
| California           | Sacramento, Mather AP/AFB         |             95 |            39 |               32 |    7 | Sacramento, CA                              |
| Colorado             | Colorado Springs Municipal AP     |          6,171 |            39 |                6 |    7 | Colorado Springs, CO                        |
| Colorado             | Denver, Centennial AP             |          5,883 |            40 |                4 |    7 | Littleton, CO                               |
| Colorado             | Fort Collins AWOS                 |          5,016 |            40 |                6 |    7 | Berthoud, CO                                |
| Delaware             | Wilmington, New Castle Co. AP     |             79 |            40 |               16 |    8 | Wilmington, DE                              |
| District of Columbia | Ronald Reagan AP                  |             66 |            39 |               20 |    8 | Rockville, MD                               |
| Georgia              | Marietta, Dobbins AFB             |          1,068 |            34 |               26 |   10 | Marietta, GA                                |
| Idaho                | Boise Air Terminal                |          2,867 |            44 |               11 |   10 | Boise, ID                                   |
| Illinois             | Belleville, Scott AFB             |            453 |            38 |               10 |   10 | Edwardsville, IL                            |
| Illinois             | Champaign, Urbana                 |            754 |            40 |                2 |   11 | Urbana, IL                                  |
| Illinois             | Elgin                             |            700 |            42 |               -2 |   11 | Algonquin, IL; Pingree Grove, IL            |
| Illinois             | Waukegan                          |            727 |            42 |               -3 |   11 | Mundelein, IL                               |
| Indiana              | Bloomington (Columbus DD)         |            846 |            39 |                5 |   11 | Bloomington, IN                             |
| Indiana              | Fort Wayne IAP                    |            827 |            41 |                4 |   11 | Fort Wayne, IN                              |
| Indiana              | Indianapolis IAP                  |            807 |            40 |                6 |   11 | Carmel, IN; Indianapolis, IN; Westfield, IN |
| Indiana              | Lafayette, Purdue Univ AP         |            636 |            40 |                4 |   12 | Lafayette, IN; West Lafayette, IN           |
| Indiana              | South Bend, Michiana Regional AP  |            774 |            42 |                5 |   12 | Elkhart, IN                                 |
| Iowa                 | Cedar Rapids Municipal AP         |            873 |            42 |               -4 |   12 | Cedar Rapids, IA                            |
| Iowa                 | Davenport Municipal AP            |            850 |            42 |                1 |   12 | Davenport, IA                               |
| Michigan             | Adrian                            |            798 |            41 |                3 |   15 | Petersburg, MI                              |
| Michigan             | Detroit Metropolitan AP           |            663 |            42 |                7 |   15 | Dearborn, MI; Livonia, MI; Taylor, MI       |
| Michigan             | Grosse Isle AP                    |            577 |            42 |               10 |   15 | Trenton, MI                                 |
| Michigan             | Lansing, Capital City AP          |            873 |            43 |                3 |   16 | Mason, MI                                   |
| Michigan             | Mount Pleasant                    |            755 |            43 |                4 |   16 | Mount Pleasant, MI                          |
| Michigan             | Selfridge ANGB                    |            581 |            43 |                7 |   16 | Shelby Township, MI                         |
| Minnesota            | Minneapolis-St Paul IAP           |            837 |            45 |               -8 |   17 | Bloomington, MN                             |
| Missouri             | St. Louis CO                      |            580 |            38 |                8 |   18 | Columbia, IL                                |
| Missouri             | St. Louis, Lambert IAP            |            709 |            39 |               10 |   18 | Bridgeton, MO; Florissant, MO               |
| Missouri             | St. Louis, Spirit Of St. Louis AP |            463 |            39 |               11 |   18 | O'Fallon, MO                                |
| Montana              | Helena Regional AP                |          3,868 |            47 |               -8 |   18 | Helena, MT                                  |
| New Mexico           | Albuquerque IAP                   |          5,315 |            35 |               21 |   20 | Rio Rancho, NM                              |
| North Carolina       | Durham                            |            427 |            36 |               20 |   21 | Chapel Hill, NC                             |
| North Carolina       | Greensboro, Piedmont Triad IAP    |            886 |            36 |               22 |   22 | Greensboro, NC                              |
| Ohio                 | Akron-Canton Regional AP          |          1,237 |            41 |                7 |   22 | Akron, OH                                   |
| Ohio                 | Lima                              |            975 |            40 |                4 |   22 | Lima, OH                                    |
| Ohio                 | Youngstown Regional AP            |          1,188 |            41 |                7 |   23 | Boardman, OH                                |
| Pennsylvania         | Allentown, Lehigh Valley IAP      |            384 |            41 |               12 |   24 | Hellertown, PA                              |
| Pennsylvania         | Middletown, Harrisburg IAP        |            312 |            40 |               15 |   24 | Annville, PA                                |
| Pennsylvania         | Philadelphia IAP                  |             30 |            40 |               17 |   24 | Westville, NJ                               |
| Pennsylvania         | Pittsburgh, Allegheny Co. AP      |          1,273 |            40 |               10 |   24 | Mount Washington, PA                        |
| South Carolina       | Charleston IAP                    |             49 |            33 |               30 |   25 | Charleston, SC                              |
| Tennessee            | Nashville IAP                     |            604 |            36 |               18 |   26 | Nashville, TN                               |
| Texas                | Camp Mabry                        |            659 |            30 |               31 |   26 | Austin, TX                                  |
| Texas                | Dallas, Love Field                |            489 |            33 |               27 |   26 | Richardson, TX                              |
| Texas                | Fort Worth, Alliance AP           |            741 |            33 |               27 |   26 | Fort Worth, TX                              |
| Texas                | Houston, D.W. Hooks Memorial AP   |            151 |            30 |               34 |   26 | Conroe, TX                                  |
| Texas                | Houston, William P. Hobby AP      |             46 |            30 |               36 |   26 | Houston, TX                                 |
| Texas                | Mckinney Municipal AP             |            577 |            33 |               27 |   27 | Allen, TX                                   |
| Texas                | San Antonio IAP                   |            810 |            30 |               32 |   27 | San Antonio, TX                             |
| Virginia             | Leesburg Executive AP             |            390 |            39 |               18 |   28 | Ashburn, VA                                 |
| Wisconsin            | Madison, Dane Co. Regional AP     |            866 |            43 |               -3 |   30 | Madison, WI                                 |
| Wisconsin            | Waukesha                          |            911 |            43 |               -5 |   30 | Wauwatosa, WI                               |
