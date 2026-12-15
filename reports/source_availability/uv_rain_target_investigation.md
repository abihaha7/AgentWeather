# UV Index and rain-probability target investigation

Investigation period: 2023-01-01 through 2025-12-31
Location: London, United Kingdom (51.5072, -0.1276)
Timezone: UTC

Machine-readable evidence: [uv_rain_target_investigation.json](./uv_rain_target_investigation.json)

## UV Index

### Archived forecast candidates

Open-Meteo Historical Forecast data are archived numerical weather forecasts, not observations or reanalysis. Its documentation describes UV Index in the daily variables section, while sampled hourly `uv_index` requests also returned values. I queried both `hourly=uv_index` and `daily=uv_index_max` on the 15th of January, April, July, and October in each of 2023, 2024, and 2025 (12 dates per model selection). These were point probes, not a full-period download.

| Model selection | Sample requests | Results |
|---|---:|---|
| Best Match (default) | 12 | All HTTP 200; 24 hourly timestamps and 24 non-null hourly values per date; one non-null daily maximum per date. |
| UKMO Seamless | 12 | All HTTP 200; 24 hourly timestamps and 24 non-null hourly values per date; one non-null daily maximum per date. |
| ECMWF IFS HRES (`ecmwf_ifs`) | 12 | HTTP 200, but all 288 sampled hourly values and all 12 daily maxima were null; UV unit metadata was `undefined`. |

For Best Match and UKMO, the reported UV units field was blank (UV Index is dimensionless). Responses returned a grid location near London and GMT/UTC timestamps, but no selected underlying model identity. The API's successful samples do not establish availability or completeness for every date in 2023–2025. The general historical forecast archive is documented from 2022 onward, but the start of UV-variable coverage is unknown.

The hourly response succeeding despite UV Index being listed only as a daily variable in the Historical Forecast documentation is an unresolved support/documentation discrepancy. Do not treat the sampled hourly series as a validated hourly target. Daily maxima are a more clearly documented cadence, but still lack a full-period completeness audit and stable model provenance. A one-date `uv_index_clear_sky_max` request was null with undefined unit metadata and is not recommended.

**Recommendation:** Best Match and UKMO Seamless are suitable only as explicitly labelled archived-forecast references for later comparison, after full coverage is established. No archived forecast series is approved as a historical target. A daily UV maximum could be investigated further if daily target cadence is acceptable; hourly UV remains unverified.

### Observed UV sources

The official UK-AIR site for Reading University Atmospheric Observatory (UKA00578) identifies a Bentham DM150 spectroradiometer measuring spectral UV irradiance. Its site metadata lists Total Ultraviolet radiation from 1993-01-01 with no end date shown. Reading is 56.3 km from the project coordinate; UK-AIR describes London as approximately 60 km east of Reading. Reading data must not be relabelled as London observations.

The UK-AIR UV form offers “Single Day UV Index Data” and “Daily Maximum UV data,” says the earliest form data are from 2005-01-01, and limits a request to less than one year. Its year selector includes 2023–2025. In principle, the requested period would need at least four sub-year requests, but chunked retrieval was not tested because a one-day 2024-06-15 submission produced a preview/options page rather than measurement values. Actual record dates, units/cadence of the returned index, missingness, and full-period completeness therefore remain unknown. The underlying irradiance measurement is also distinct from a UV Index value calculated from that measurement.

UK-AIR reports that UKHSA operates ten broadband UV monitoring stations, but the reviewed material did not identify a London-local station or its historical data. Therefore, no London-local observed UV source is confirmed; this is not proof that none exists.

**Observed-source decision:** Reading is a possible separate regional reference, not a London-local target. Do not combine it with Open-Meteo archived forecasts or call either one observed London UV.

## Rain probability from ERA5 precipitation

Calculations use the approved canonical file [london_era5_hourly_2023_2025.csv](../../data/historical/weather/london_era5_hourly_2023_2025.csv), whose SHA-256 matches its metadata. It has 26,304 continuous UTC hourly rows from 2023-01-01 00:00 through 2025-12-31 23:00, no duplicate timestamps, no missing precipitation, no non-finite or negative precipitation values, and precipitation in mm reported to one decimal place. There are 21,255 recorded zero hours (80.81%); the smallest positive value is 0.1 mm.

The two definitions produce the same results because the extract contains no positive value below 0.1 mm:

| Candidate event definition | 2023 events / hours (frequency) | 2024 events / hours (frequency) | 2025 events / hours (frequency) | Total events / hours (frequency) |
|---|---:|---:|---:|---:|
| `precipitation > 0 mm` | 1,813 / 8,760 (20.70%) | 1,886 / 8,784 (21.47%) | 1,350 / 8,760 (15.41%) | 5,049 / 26,304 (19.19%) |
| `precipitation >= 0.1 mm` | 1,813 / 8,760 (20.70%) | 1,886 / 8,784 (21.47%) | 1,350 / 8,760 (15.41%) | 5,049 / 26,304 (19.19%) |

### Monthly distribution

Each cell gives event hours and frequency. Both thresholds have identical counts and frequencies in every month.

| Month | Hours | `> 0 mm` events (frequency) | `>= 0.1 mm` events (frequency) |
|---|---:|---:|---:|
| 2023-01 | 744 | 116 (15.59%) | 116 (15.59%) |
| 2023-02 | 672 | 42 (6.25%) | 42 (6.25%) |
| 2023-03 | 744 | 296 (39.78%) | 296 (39.78%) |
| 2023-04 | 720 | 193 (26.81%) | 193 (26.81%) |
| 2023-05 | 744 | 103 (13.84%) | 103 (13.84%) |
| 2023-06 | 720 | 76 (10.56%) | 76 (10.56%) |
| 2023-07 | 744 | 188 (25.27%) | 188 (25.27%) |
| 2023-08 | 744 | 155 (20.83%) | 155 (20.83%) |
| 2023-09 | 720 | 100 (13.89%) | 100 (13.89%) |
| 2023-10 | 744 | 192 (25.81%) | 192 (25.81%) |
| 2023-11 | 720 | 180 (25.00%) | 180 (25.00%) |
| 2023-12 | 744 | 172 (23.12%) | 172 (23.12%) |
| 2024-01 | 744 | 85 (11.42%) | 85 (11.42%) |
| 2024-02 | 696 | 220 (31.61%) | 220 (31.61%) |
| 2024-03 | 744 | 202 (27.15%) | 202 (27.15%) |
| 2024-04 | 720 | 204 (28.33%) | 204 (28.33%) |
| 2024-05 | 744 | 203 (27.28%) | 203 (27.28%) |
| 2024-06 | 720 | 109 (15.14%) | 109 (15.14%) |
| 2024-07 | 744 | 184 (24.73%) | 184 (24.73%) |
| 2024-08 | 744 | 77 (10.35%) | 77 (10.35%) |
| 2024-09 | 720 | 237 (32.92%) | 237 (32.92%) |
| 2024-10 | 744 | 143 (19.22%) | 143 (19.22%) |
| 2024-11 | 720 | 102 (14.17%) | 102 (14.17%) |
| 2024-12 | 744 | 120 (16.13%) | 120 (16.13%) |
| 2025-01 | 744 | 137 (18.41%) | 137 (18.41%) |
| 2025-02 | 672 | 137 (20.39%) | 137 (20.39%) |
| 2025-03 | 744 | 77 (10.35%) | 77 (10.35%) |
| 2025-04 | 720 | 68 (9.44%) | 68 (9.44%) |
| 2025-05 | 744 | 101 (13.58%) | 101 (13.58%) |
| 2025-06 | 720 | 93 (12.92%) | 93 (12.92%) |
| 2025-07 | 744 | 162 (21.77%) | 162 (21.77%) |
| 2025-08 | 744 | 84 (11.29%) | 84 (11.29%) |
| 2025-09 | 720 | 100 (13.89%) | 100 (13.89%) |
| 2025-10 | 744 | 112 (15.05%) | 112 (15.05%) |
| 2025-11 | 720 | 172 (23.89%) | 172 (23.89%) |
| 2025-12 | 744 | 107 (14.38%) | 107 (14.38%) |

### Threshold and forecast-horizon recommendation

- `> 0 mm` means any positive amount reported by the ERA5 product. `>= 0.1 mm` defines a clear wet-hour threshold. These are currently observationally indistinguishable in this file because values are rounded/reported to 0.1 mm and no amount falls between zero and 0.1 mm.
- **Provisional recommendation:** carry `>= 0.1 mm` forward as the candidate definition because it is explicit at the source's reported precision. This is not a final threshold decision or approval to generate production labels. Reported precision is not a claim about physical gauge precision; ERA5 precipitation is gridded reanalysis and a recorded zero is not proof of no trace precipitation at a point.
- **Exactly 24-hour lead:** for forecast origin `t`, label the precipitation event at `t+24`. Across the 26,280 valid origins with a full 24-hour lead available, 5,040 are positive (19.18%) for either threshold.
- **At least one wet hour in the next 24 hours:** for origin `t`, label positive if any hourly value from `t+1` through `t+24` meets the threshold. This yields 16,120 positive windows of 26,280 (61.34%) for either threshold. By forecast-origin year, the rates are 64.27% (2023), 65.52% (2024), and 54.20% (2025).

These are different targets: an event at one exact lead hour versus at least one event in a 24-hour interval. The latter uses overlapping windows. Neither label is actual gauge truth, and archived forecast precipitation probability was not used to define truth.

## Target decision table

| Target | Historical training target | Archived forecast reference | Actual observation | Derived label |
|---|---|---|---|---|
| UV Index | Not approved; full-period London-local coverage and hourly cadence are unverified. A daily maximum could be studied if that cadence is approved. | Best Match and UKMO returned sampled values; retain as archived forecasts only and validate full coverage/model provenance before evaluation. ECMWF IFS HRES samples were null. | Reading spectral irradiance is an observation about 56 km away, not London UV Index. | None created. |
| Rain probability | A later probability model could be trained on an ERA5-derived event, after approval of the threshold and forecast horizon. | Archived forecast probability is not used as event truth. | ERA5 precipitation is reanalysis, not a rain-gauge observation. | `>= 0.1 mm` per hour is provisionally recommended; no production labels created or approved. |

## Validation and remaining decisions

The UV investigation did not download a full UV time series. The approved ERA5 and AURN datasets were not modified. No production ingestion, feature, or model code was changed. Since this step records source-analysis calculations only and introduces no reusable label-generation code, no new unit-test module was added. The existing offline suite and JSON consistency checks are run for this report.

Still requiring approval: whether UV should be a daily maximum or hourly target; whether to pursue Reading as a separate non-London reference; the rain event comparator (`>= 0.1 mm` remains provisional); and whether the rain forecast target is one exact 24-hour lead or any wet hour in the next 24-hour window.
