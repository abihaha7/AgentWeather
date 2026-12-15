## A. AQI

### Official method and thresholds

The UK Government describes the DAQI as a short-term health communication index for five pollutants. For a location, the index is the **highest pollutant sub-index**, not an average of pollutant concentrations or sub-indices. Thresholds are in Âµg/mÂ³:

| Pollutant | Averaging period | DAQI level 1 through level 10 concentration bands |
|---|---|---|
| PM2.5 | Historical daily mean; current-day latest running 24-hour mean | 0â€“11; 12â€“23; 24â€“35; 36â€“41; 42â€“47; 48â€“53; 54â€“58; 59â€“64; 65â€“70; â‰¥71 |
| PM10 | Historical daily mean; current-day latest running 24-hour mean | 0â€“16; 17â€“33; 34â€“50; 51â€“58; 59â€“66; 67â€“75; 76â€“83; 84â€“91; 92â€“100; â‰¥101 |
| NO2 | Hourly mean | 0â€“67; 68â€“134; 135â€“200; 201â€“267; 268â€“334; 335â€“400; 401â€“467; 468â€“534; 535â€“600; â‰¥601 |
| O3 | Running 8-hour mean | 0â€“33; 34â€“66; 67â€“100; 101â€“120; 121â€“140; 141â€“160; 161â€“187; 188â€“213; 214â€“240; â‰¥241 |
| SO2 | 15-minute mean | 0â€“88; 89â€“177; 178â€“266; 267â€“354; 355â€“443; 444â€“532; 533â€“710; 711â€“887; 888â€“1,064; â‰¥1,065 |

The reviewed UK guidance establishes the periods, bands, and maximum-sub-index rule but does **not** state an explicit minimum capture rule for missing pollutant windows. A missing pollutant cannot safely be treated as zero or silently omitted, since the maximum could then be understated. The conservative audit support check therefore required every pollutant's complete window and returned no composite value otherwise. That is a proposed audit rule, not a quoted official DAQI data-capture standard.

### Coverage and hourly feasibility

The existing UK-AIR legacy export contains **1,096/1,096 daily Greater London DAQI values** for 2023â€“2025 (365/366/365 annually), with no missing or duplicate dates. It has no measurement quality/ratification flag. This is a separate **regional daily index**; it must not be repeated across hourly rows or described as station-level AQI.

For an illustrative hourly-aligned *custom DAQI-style index* at Bloomsbury, the strict support rule used the latest 24 hourly PM2.5 and PM10 values, latest hourly NO2, latest eight-hour O3 window, and a 15-minute SO2 mean at the hourly endpoint. Negative O3 samples invalidate affected windows and are not clipped.

- Strict complete-window support: **19,945/26,304 hourly slots (75.825%)**.
- The first 23 slots lack a full 24-hour history; other unsupported slots result from pollutant gaps or negative O3 values.
- A sensitivity requiring at least 18/24 PM values and 6/8 O3 values yields 20,368/26,304 (77.4331%). This is not adopted: LondonAir's general 75% capture rule for its longer averages has not been established as the UK DAQI missing-data rule.
- The result is a support mask only. No official hourly AQI series was generated.

The existing AURN series can support pollutant-specific *partial* sub-index calculations when the relevant window is valid. However, the five-pollutant composite cannot be called complete for the full period; SO2 is the limiting series, and PM/O3 rolling windows also have material gaps. Greater London daily DAQI remains the strongest fully covered official AQI candidate. CAMS European air-quality reanalysis extends only through 2024 in the inspected catalogue and has no AQI variable; it is not a station observation substitute.

### LondonAir alternative retrieval test

LondonAir documents that pollutant measurements are stored as 15-minute means, longer means are computed when at least 75% capture is achieved, downloadable CSVs include site/species/time/value/units and provisional-or-ratified status, and 15-minute/hourly values are period-start while rolling 8/24-hour values are period-end.

I queried the Camden-Bloomsbury site code **BL0** separately for each of PM2.5 (`PM25m`), PM10 (`PM10m`), NO2 (`NO2m`), O3 (`O3m`), and SO2 (`SO2m`), using one calendar year at a time:

| Request year | Export result per pollutant | Numeric data and quality evidence |
|---|---|---|
| 2023 | 34,944 rows per pollutant; last row 2023-12-30 23:45 despite a 31 December request end | PM2.5 21,924; PM10 22,120; NO2 21,984; O3 21,480; SO2 19,468 numeric values. Values end by 2023-08-21 00:45; each file has 8,636 R and 26,308 P row flags. |
| 2024 | No CSV link; the service returned â€œno dataâ€ for each of the five full-year species requests | The response does not establish whether this is an archive gap or a service/query limitation. |
| 2025 | 34,944 rows per pollutant; last row 2025-12-30 23:45 despite a 31 December request end | PM2.5 26,944; PM10 26,876; NO2 26,752; O3 26,808; SO2 26,628 numeric values. Values begin 2025-03-25 00:00; every row is marked P (provisional). |

The longest blank runs are 12,668 quarter-hour slots from 2023-08-21 01:00 through 2023-12-30 23:45, and 7,968 slots from 2025-01-01 00:00 through 2025-03-24 23:45. The two exports omit the final requested calendar day; the service did not explain this boundary. Responses were inspected in memory only, not saved or used to fill the distinct CLL2 AURN series. These results do not make BL0 a full-period alternative.

**Recommendation:** retain daily Greater London DAQI as a separate candidate target, and keep station pollutant series distinct. If an hourly AQI-like output is still required, explicitly approve the name, pollutant windows, capture rule, negative-value policy, station identity, and behavior when a pollutant is missing. Do not claim that result is the official regional DAQI.

