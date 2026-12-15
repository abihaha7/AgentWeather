# AgentWeather — Historical Source Decisions

Report generated: `2026-11-09T09:36:49.098431+00:00`.

> The following Step 3A.2 investigation is retained as historical evidence. The newer Step 3A.3 decision table at the end of this file supersedes its earlier recommendations.

## ERA5 Historical Weather

Official Open-Meteo documentation identifies ERA5 hourly reanalysis from 1940 to present. The requested 2023-01-01–2025-12-31 period falls within that documented coverage. The complete period was not downloaded; the first and last days were checked independently with `models=era5`, UTC timestamps, Celsius, mm, and km/h. UV Index was not included in the ERA5 query.

| Variable | API unit | Sample completeness |
|---|---|---|
| temperature_2m | °C | 0, 0 missing values in each tested 24-hour boundary sample |
| precipitation | mm | 0, 0 missing values in each tested 24-hour boundary sample |
| relative_humidity_2m | % | 0, 0 missing values in each tested 24-hour boundary sample |
| wind_speed_10m | km/h | 0, 0 missing values in each tested 24-hour boundary sample |
| wind_direction_10m | ° | 0, 0 missing values in each tested 24-hour boundary sample |

Boundary samples confirm that the five requested variables are returned with expected units and no missing values on those sample days. This verifies endpoints only, not every timestamp in the three-year range. ERA5 is gridded reanalysis, not an independent London station observation.

## Historical Forecast API: UV and precipitation probability

Variables were requested one at a time. Archived forecast values remain forecasts, are not station observations, and must not be used as if they were observed rainfall. A 200 response is not counted as usable when every value is null.

| Date | Variable | Model request | HTTP | Timestamps | Missing | API unit | Date returned |
|---|---|---|---:|---:|---:|---|---|
| 2023-01-01 | uv_index | Best Match default (`default`) | 200 | 24 | 0 |  | True |
| 2023-01-01 | uv_index | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | undefined | True |
| 2023-01-01 | uv_index | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 0 |  | True |
| 2023-01-01 | precipitation_probability | Best Match default (`default`) | 200 | 24 | 24 | % | True |
| 2023-01-01 | precipitation_probability | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | % | True |
| 2023-01-01 | precipitation_probability | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 24 | % | True |
| 2023-06-15 | uv_index | Best Match default (`default`) | 200 | 24 | 0 |  | True |
| 2023-06-15 | uv_index | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | undefined | True |
| 2023-06-15 | uv_index | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 0 |  | True |
| 2023-06-15 | precipitation_probability | Best Match default (`default`) | 200 | 24 | 24 | % | True |
| 2023-06-15 | precipitation_probability | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | % | True |
| 2023-06-15 | precipitation_probability | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 24 | % | True |
| 2024-06-15 | uv_index | Best Match default (`default`) | 200 | 24 | 0 |  | True |
| 2024-06-15 | uv_index | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | undefined | True |
| 2024-06-15 | uv_index | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 0 |  | True |
| 2024-06-15 | uv_index | ECMWF IFS 0.25 degree (`ecmwf_ifs025`) | 200 | 24 | 24 | undefined | True |
| 2024-06-15 | precipitation_probability | Best Match default (`default`) | 200 | 24 | 0 | % | True |
| 2024-06-15 | precipitation_probability | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 0 | % | True |
| 2024-06-15 | precipitation_probability | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 24 | % | True |
| 2024-06-15 | precipitation_probability | ECMWF IFS 0.25 degree (`ecmwf_ifs025`) | 200 | 24 | 0 | % | True |
| 2025-06-15 | uv_index | Best Match default (`default`) | 200 | 24 | 0 |  | True |
| 2025-06-15 | uv_index | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 24 | undefined | True |
| 2025-06-15 | uv_index | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 0 |  | True |
| 2025-06-15 | uv_index | ECMWF IFS 0.25 degree (`ecmwf_ifs025`) | 200 | 24 | 24 | undefined | True |
| 2025-06-15 | precipitation_probability | Best Match default (`default`) | 200 | 24 | 0 | % | True |
| 2025-06-15 | precipitation_probability | ECMWF IFS HRES 9 km (`ecmwf_ifs`) | 200 | 24 | 0 | % | True |
| 2025-06-15 | precipitation_probability | UKMO seamless (UKMO Global/UKV) (`ukmo_seamless`) | 200 | 24 | 24 | % | True |
| 2025-06-15 | precipitation_probability | ECMWF IFS 0.25 degree (`ecmwf_ifs025`) | 200 | 24 | 0 | % | True |

Model documentation references:

- IFS HRES (`ecmwf_ifs`): documented hourly 9 km coverage from 2017-01-01.
- UKMO Global/UKV (`ukmo_seamless`): documented model coverage from 2022-03-01; seamless does not identify the contributing component.
- IFS 0.25° (`ecmwf_ifs025`): documented 3-hourly archive from 2024-02-03, so it was tested only for 2024/2025 dates.
- Default Best Match was tested without a `models` parameter; its actual selected model is not returned in the response.

API responses do not include selected model identity. Some supported model/date combinations return null arrays. Do not fill nulls with zero. Archived precipitation probability values represent archived forecast output, not historical observed rain.

**Rain-probability recommendation:** train a probabilistic event model against a clearly defined rain-occurrence label derived from historical precipitation (candidate event: matching-hour precipitation > 0.1 mm, matching the Open-Meteo documented probability definition). This threshold and hour alignment must be explicitly adopted before implementation. ERA5-derived labels remain reanalysis labels; validate against independent rain gauges when possible. Evaluate probability calibration and Brier score. Do not treat archived forecast probabilities as labels.

## Direct CAMS European air-quality reanalysis

Official [Copernicus ADS catalogue metadata](https://ads.atmosphere.copernicus.eu/api/catalogue/v1/collections/cams-europe-air-quality-reanalyses) identifies dataset `cams-europe-air-quality-reanalyses` and describes an ensemble median of eleven assimilation systems, at 0.1° (about 10 km), hourly, monthly NetCDF files. Its catalogue extent currently reports `[['2013-01-01T00:00:00+00:00', '2024-12-31T00:00:00+00:00']]`. The [download form](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/cams-europe-air-quality-reanalyses/form_ec9a314b5d8debb20e1f203037b85a74fcfd56bdfab19893c345957b2d5491dc.json) lists interim/validated reanalysis, model, level, year, month, and pollutant variables. It offers no spatial area/bbox selector (`supports_spatial_subset_parameter=False`), so a London grid-cell subset would require retrieving the selected Europe monthly file(s) and subsetting locally; no dataset data were downloaded.

The pollutant form includes PM2.5, PM10, NO2, O3 and SO2 (along with additional species), but no AQI variable. AQI must be derived under a documented index definition or sourced from independently validated observations; it must not be silently substituted for a pollutant.

### Access status

- CDS API client installed: `False`
- ECMWF data-stores client installed: `False`
- Credentials configured (presence only; no secrets read): `False`
- Dataset terms accepted: **not verified**
- Direct London-area sample downloaded: **no**

Official [CDS API instructions](https://cds.climate.copernicus.eu/how-to-api) require a Copernicus account, personal access token configured in the user's home `.cdsapirc` (or supported API credential configuration), an installed CDS API client (currently documented as `cdsapi>=0.7.7`), and manual acceptance of the dataset terms on its download page. None of the client or credential configuration is present in this project environment. Per instruction, authentication/download testing stopped here. Credentials must be configured by the user and must not be placed in source code or reports.

The Copernicus dataset is a named CAMS reanalysis product. The prior Open-Meteo Air Quality API request returned complete requested dates/fields but only coordinates, timezone, elevation, and generation time—no product/model identity. Its `domains=cams_europe` parameter selects a geographic/model domain, not proof that the returned historical values are the same ADS/ECMWF reanalysis files. Treat the two as distinct sources until a direct comparison or provider confirmation establishes equivalence.

There is a coverage metadata discrepancy to resolve: the dataset page/form offers year 2025, while the catalogue extent currently ends at 2024-12-31. The three-year CAMS coverage must not be assumed complete until the provider's current catalogue/download form clarifies 2025 availability.

## Source decision table

| Output | Recommended source | Data kind | Confirmed coverage | Unit | Missing-data concerns | Remaining uncertainty | Training target recommendation |
|---|---|---|---|---|---|---|---|
| AQI | Direct CAMS European reanalysis pollutant fields, then calculate an explicitly defined European AQI; CAMS does not offer a native AQI field in its dataset form. | Reanalysis-derived index, not station observation | CAMS dataset form lists 2013-2025; the current catalogue temporal extent ends 2024-12-31. This is a metadata discrepancy to resolve before selecting 2025. | AQI index (derived; not a native CAMS variable) | No direct CAMS download was performed. Open-Meteo sample had all six fields, but its exact product is unconfirmed. | AQI formula, required pollutant averaging windows, and 2025 catalogue extent need confirmation. | Do not train as a direct CAMS AQI field. Derive a labeled index from validated pollutant concentrations with a documented formula, or use station-derived AQI where available; retain source and derivation metadata. |
| Temperature | Open-Meteo Historical Weather API, ERA5 | Reanalysis | ERA5 documented from 1940 to present; sample checks at 2023-01-01 and 2025-12-31. | °C | Boundary sample missing counts: [0, 0]. No missing values in the tested samples. | Only boundary-day samples were checked, not every timestamp. | Suitable consistent gridded training target for 2023-2025 after full backfill quality checks; not station truth. |
| Precipitation amount | Open-Meteo Historical Weather API, ERA5 | Reanalysis | ERA5 documented from 1940 to present; sample checks at 2023-01-01 and 2025-12-31. | mm per hour (preceding-hour accumulation) | Boundary sample missing counts: [0, 0]. No missing values in the tested samples. | Only boundary-day samples were checked; reanalysis precipitation is not a rain-gauge observation. | Use as a consistently sourced gridded precipitation target; compare with station gauges if independent observed truth is needed. |
| Rain probability | ERA5 precipitation converted to a defined binary rain-occurrence label; do not use reanalysis as an existing probability value. | Event label derived from reanalysis amount | ERA5 precipitation coverage documented from 1940; archived forecast probability coverage is model/date-dependent and not complete for 2023. | Probability 0-100% (model output); target event binary | All-null combinations: Best Match default on 2023-01-01; ECMWF IFS HRES 9 km on 2023-01-01; UKMO seamless (UKMO Global/UKV) on 2023-01-01; Best Match default on 2023-06-15; ECMWF IFS HRES 9 km on 2023-06-15; UKMO seamless (UKMO Global/UKV) on 2023-06-15; UKMO seamless (UKMO Global/UKV) on 2024-06-15; UKMO seamless (UKMO Global/UKV) on 2025-06-15. Complete combinations: Best Match default on 2024-06-15; ECMWF IFS HRES 9 km on 2024-06-15; ECMWF IFS 0.25 degree on 2024-06-15; Best Match default on 2025-06-15; ECMWF IFS HRES 9 km on 2025-06-15; ECMWF IFS 0.25 degree on 2025-06-15. API unit metadata requiring care: none. | Define the rain-event threshold and matching hour semantics before deriving labels. A 0.1 mm event matches the Open-Meteo documentation wording, but must be formally adopted. ERA5 labels are gridded reanalysis, not gauges. | Recommend a probabilistic classifier trained against historical precipitation-derived rain occurrence (e.g. amount > 0.1 mm in the matching hour, after adopting that threshold). Evaluate probabilities with Brier score and calibration; use independent station labels where available. |
| Humidity | Open-Meteo Historical Weather API, ERA5 | Reanalysis | ERA5 documented from 1940 to present; sample checks at 2023-01-01 and 2025-12-31. | % | Boundary sample missing counts: [0, 0]. No missing values in the tested samples. | Only boundary-day samples were checked. | Suitable consistent gridded humidity target after full range validation; not station truth. |
| UV Index | Open-Meteo Historical Forecast API archived forecasts, with an explicit supported model and per-date missingness checks. | Archived forecast | Historical forecast archives documented from model-specific start dates; representative dates tested in 2023, 2024, and 2025. Availability is variable/model-specific. | UV index (dimensionless index) | All-null combinations: ECMWF IFS HRES 9 km on 2023-01-01; ECMWF IFS HRES 9 km on 2023-06-15; ECMWF IFS HRES 9 km on 2024-06-15; ECMWF IFS 0.25 degree on 2024-06-15; ECMWF IFS HRES 9 km on 2025-06-15; ECMWF IFS 0.25 degree on 2025-06-15. Complete combinations: Best Match default on 2023-01-01; UKMO seamless (UKMO Global/UKV) on 2023-01-01; Best Match default on 2023-06-15; UKMO seamless (UKMO Global/UKV) on 2023-06-15; Best Match default on 2024-06-15; UKMO seamless (UKMO Global/UKV) on 2024-06-15; Best Match default on 2025-06-15; UKMO seamless (UKMO Global/UKV) on 2025-06-15. API unit metadata requiring care: ECMWF IFS HRES 9 km on 2023-01-01: 'undefined'; ECMWF IFS HRES 9 km on 2023-06-15: 'undefined'; ECMWF IFS HRES 9 km on 2024-06-15: 'undefined'; ECMWF IFS 0.25 degree on 2024-06-15: 'undefined'; ECMWF IFS HRES 9 km on 2025-06-15: 'undefined'; ECMWF IFS 0.25 degree on 2025-06-15: 'undefined'. | Historical forecast values are not observations and model identity is not returned in response metadata. | Use only if intentionally forecasting the archived model series, with model/date metadata. Prefer a documented historical/reanalysis or observed UV source if the target is actual UV conditions. |
| Wind speed | Open-Meteo Historical Weather API, ERA5 | Reanalysis | ERA5 documented from 1940 to present; sample checks at 2023-01-01 and 2025-12-31. | km/h | Boundary sample missing counts: [0, 0]. No missing values in the tested samples. | Only boundary-day samples were checked. | Suitable consistent gridded wind-speed target after full range validation; not station truth. |
| Wind direction | Open-Meteo Historical Weather API, ERA5 | Reanalysis | ERA5 documented from 1940 to present; sample checks at 2023-01-01 and 2025-12-31. | degrees (0-360) | Boundary sample missing counts: [0, 0]. No missing values in the tested samples. | Only boundary-day samples were checked. | Suitable after full range validation; evaluate with circular error. ERA5 is gridded reanalysis, not station truth. |

## Readiness and stop point

- **ERA5 weather:** ready as a consistent reanalysis candidate for target preparation, subject to complete-range quality checks during a later authorized backfill.
- **UV Index:** only available here as archived forecast samples; not ready as observed/reanalysis target. Seek a documented historical UV/reanalysis or observation source if modeling actual UV.
- **Rain probability:** archived probabilities are incomplete for tested cases; prefer an explicitly defined precipitation-event label, with the label source identified as ERA5 reanalysis unless independent gauge observations are obtained.
- **CAMS pollutants:** direct ADS dataset is the preferred provenance-identifiable reanalysis candidate, but it requires account/token, accepted dataset terms, client setup, and clarification of 2025 coverage. Access is not configured, so no download was attempted.
- **AQI:** no native AQI field in the direct CAMS dataset form; define a reproducible derivation from pollutant concentrations or identify an observation-based AQI source before training.

No historical backfill was started. Reported API requests/results and catalogue evidence are in `provenance_investigation.json`.

---

## Step 3A.3 — UK-AIR and UV investigation

Investigation report: [uk_air_uv_investigation.json](./uk_air_uv_investigation.json), generated `2026-11-09T09:49:18Z`.

### UK-AIR London station evidence

UK-AIR describes AURN as an automatic network providing hourly pollutant concentrations and links to its Data Selector. The Data Selector warns that unverified (provisional) records should be treated cautiously, especially SO2. Its Data Availability tool reports data accessibility, status, and capture, but status for the specific exports in this investigation was not checked. No AURN historical hourly export was retrieved, so timestamp completeness, export units, and provisional/ratified status remain unverified.

The official site pages and monitoring map identify these nearby AURN candidates. Distances are approximate great-circle distances from the project coordinate.

| Candidate | UK-AIR ID / site ID | Distance | Listed pollutants and start dates | Use/limitation |
|---|---|---:|---|---|
| London Bloomsbury | UKA00211 / CLL2 | 1.68 km | NO2, O3, SO2 from 1992-01-23; PM10 hourly from 1992-01-23; PM2.5 hourly from 1998-03-26 | Closest listed site among those checked with all five DAQI pollutants; export and period-specific data status still need validation. |
| London Marylebone Road | UKA00315 / MY1 | 2.53 km | NO2, O3, SO2, PM10 hourly from 1997-07-17; PM2.5 hourly from 1998-04-01 | Traffic site; useful as a separate exposure type, not a citywide representative. |
| London North Kensington | UKA00253 / KC1 | 6.14 km | NO2, O3, SO2, PM10 hourly from 1996-04-01; PM2.5 hourly from 2008-12-17 | Urban-background comparison site. |
| London Westminster | UKA00435 / HORS | 1.43 km | NO2 and O3 from 2001-07-17; PM2.5 hourly from 2018-04-01; SO2 ended 2012-07-19 | Near the project coordinate but does not provide the five-pollutant set over the requested period. |
| London Farringdon Street | UKA01104 / LOFS | 1.80 km | NO2 and PM2.5 hourly from 2025-05-02 | Too recent for the full 2023-2025 period and lacks other required pollutants. |

These are official station-page measurement start dates, not proof of an uninterrupted 2023-2025 series. Standard concentration units are expected to be ug/m3, but the actual download's units must be checked before use. Preserve each station ID; do not treat any single station as all of London.

### UK DAQI finding

The official UK DAQI is a 1-10 index whose overall value is the highest sub-index across NO2, SO2, O3, PM2.5, and PM10. Its official thresholds use different averaging periods:

| Pollutant | Averaging period | Index 1-10 upper concentration boundaries (ug/m3) |
|---|---|---|
| NO2 | Hourly mean | 67, 134, 200, 267, 334, 400, 467, 534, 600, 601+ |
| SO2 | 15-minute mean | 88, 177, 266, 354, 443, 532, 710, 887, 1064, 1065+ |
| O3 | Running 8-hour mean | 33, 66, 100, 120, 140, 160, 187, 213, 240, 241+ |
| PM2.5 | Daily mean for historical data; current-day 24-hour running mean | 11, 23, 35, 41, 47, 53, 58, 64, 70, 71+ |
| PM10 | Daily mean for historical data; current-day 24-hour running mean | 16, 33, 50, 58, 66, 75, 83, 91, 100, 101+ |

Hourly averages cannot reconstruct the required 15-minute SO2 statistic, and the historical particulate thresholds are daily. Therefore hourly pollutant values alone do not support a complete hourly UK DAQI. The recommended approach is to predict pollutant concentrations and derive a clearly labelled UK DAQI only at the official averaging/reporting cadence when all required windows are available. No suitable historical hourly official DAQI target was verified. UK DAQI and European AQI are not interchangeable.

### Historical UV finding

UK-AIR documents measured total ultraviolet radiation at Reading University Atmospheric Observatory (UKA00578), starting 1993-01-01. The station is about 56 km from the project coordinate, so it is not a confirmed London-local observation. UK-AIR's archive offers a UV Index form with single-day and daily-maximum choices; its 2023-2025 year options are present. A one-day 2024-06-15 request returned an HTTP 200 preview for Reading, but not measurement values. Hourly units, completeness, and missingness were therefore not established. UK-AIR also describes ten UKHSA broadband UV stations, but a London station and historical hourly series were not confirmed.

The previous Open-Meteo archived-forecast checks returned 24/24 non-null values for Best Match and UKMO seamless on the four sampled dates; ECMWF IFS returned 24/24 nulls, and ECMWF IFS 0.25-degree tests on 2024-06-15 and 2025-06-15 were also all null. These remain archived forecasts, not observed or reanalysis UV; the response did not confirm selected model identity. They do not prove full-period coverage.

### Updated source decision table

“Approved” means suitable to proceed with a historical backfill as a training target, not merely that a source responded successfully. No target below is approved yet because full-range or source-specific QA remains incomplete.

| Target | Selected candidate | Data type; units | Target definition | Confirmed coverage | Missingness and remaining uncertainty | Approved for backfill |
|---|---|---|---|---|---|---|
| AQI | UK DAQI derived from validated pollutant data; Bloomsbury is the nearest checked site listing all five pollutants. | Station-derived daily index; 1-10 | Highest of NO2, SO2, O3, PM2.5, PM10 using each official averaging period. | Station pages list those pollutants from 1992-1998; no 2023-2025 data export was retrieved. | Need per-date ratification/completeness. Hourly values cannot reconstruct 15-minute SO2 or historical daily PM DAQI. No hourly official target confirmed. | No |
| Temperature | Open-Meteo Historical Weather API, ERA5 `temperature_2m`. | Reanalysis; deg C | Hourly 2 m temperature at the London grid point. | Documented ERA5 coverage includes requested dates; Step 3A.2 only tested boundary days. | Full timestamp/value QA and grid-cell provenance remain outstanding. | No |
| Precipitation amount | Open-Meteo Historical Weather API, ERA5 `precipitation`. | Reanalysis; mm per preceding hour | Hourly precipitation amount, kept distinct from probability. | Documented ERA5 coverage includes requested dates; Step 3A.2 only tested boundary days. | Not a rain-gauge observation; full-period QA remains outstanding. | No |
| Rain probability | Classifier with an explicitly defined event label derived from historical precipitation amount. | Model probability; event label binary | Probability of rain occurrence over an agreed interval; threshold and hour alignment not yet chosen. | ERA5 precipitation is the candidate source; sampled archived forecast probability was all-null for tested 2023 dates/models. | Do not fill nulls with zero or treat amount as probability. Threshold and gauge-observation option remain undecided. | No |
| Humidity | Open-Meteo Historical Weather API, ERA5 `relative_humidity_2m`. | Reanalysis; percent | Hourly 2 m relative humidity. | Documented ERA5 coverage includes requested dates; Step 3A.2 only tested boundary days. | Full timestamp/value QA and grid-cell provenance remain outstanding. | No |
| UV Index | UK-AIR measured UV at Reading as an observational comparator; no London-local hourly candidate approved. | Reading observation; UV Index dimensionless. Archived forecasts are a separate target class. | Hourly London UV is not supported by a confirmed local observation series. | Reading total UV starts in 1993; 2024-06-15 form preview succeeded but no values were retrieved. | Reading is ~56 km away; complete hourly 2023-2025 coverage, units, and missingness are unverified. Archived forecasts are not observations. | No |
| Wind speed | Open-Meteo Historical Weather API, ERA5 `wind_speed_10m`. | Reanalysis; km/h | Hourly 10 m wind speed. | Documented ERA5 coverage includes requested dates; Step 3A.2 only tested boundary days. | Full timestamp/value QA and grid-cell provenance remain outstanding. | No |
| Wind direction | Open-Meteo Historical Weather API, ERA5 `wind_direction_10m`. | Reanalysis; degrees 0-360 | Hourly 10 m wind direction. | Documented ERA5 coverage includes requested dates; Step 3A.2 only tested boundary days. | Full timestamp/value QA and grid-cell provenance remain outstanding; evaluate with circular error. | No |

### Stop point

No full dataset was downloaded, no data export was retrieved, and no backfill, feature engineering, or model training was started. ERA5 remains the consistent weather candidate, but it is not approved until complete-range QA. UK-AIR pollutant histories are promising named-station candidates, but require a small verified export and provisional/ratified status check. UK DAQI must not be emitted as an hourly target from hourly values. UV is not approved as a London hourly target.

## Step 3A.4 — AURN small-sample validation

Investigation report: [uk_air_sample_validation.json](./uk_air_sample_validation.json), generated `2026-11-09T16:00:02Z`.

### Official method that worked

The official retrieval route that produced historical sample exports was the UK-AIR Data Selector and rendered HTML output for one-day AURN hourly data. This route returned hourly data for London Bloomsbury (CLL2 / UKA00211) for the three requested sample days. It is a valid sample-validation route, but it is not a proof of a full 2023-2025 record or a bulk historical export.

### Sample validation findings

| Date | O3 | NO2 | SO2 | PM10 | PM2.5 | Interpretation |
|---|---|---|---|---|---|---|
| 2023-06-15 | 24 verified values; 0 missing | 24 verified values; 0 missing | 24 verified values; 0 missing | 24 verified values; 0 missing | 24 verified values; 0 missing | Sample is complete and verified for all requested pollutants |
| 2024-06-15 | 24 verified values; 0 missing | 24 verified values; 0 missing | 23 verified values; 1 missing | 24 verified values; 0 missing | 24 verified values; 0 missing | Near-complete sample; SO2 had one missing hourly value |
| 2025-06-15 | 24 verified values; 0 missing | 24 verified values; 0 missing | 0 values returned; 24 missing | 24 verified values; 0 missing | 24 verified values; 0 missing | SO2 was entirely missing in the hourly table for this day |

All sample pages used GMT hour-ending timestamps, with 24 hourly rows across each day. The official quality legend marks `V` as verified; provisional or not-verified values were not treated as ratified in the validation summary.

### DAQI finding

Daily Greater London DAQI values were retrievable from official DAQI pages and tables for the same dates:

| Date | DAQI | Category |
|---|---:|---|
| 2023-06-15 | 6 | Moderate |
| 2024-06-15 | 3 | Low |
| 2025-06-15 | 3 | Low |

This confirms daily regional DAQI availability for the sample dates, but it does not create an hourly AQI target or a station-level historical AQI series.

### Updated recommendation

- AURN hourly station data is promising and the official retrieval route works for small historical samples.
- The sample evidence does not yet justify a full 2023-2025 backfill approval for hourly AQI or station-level pollutant targets.
- SO2 requires extra scrutiny because the 2025 sample was entirely missing and the data selector warns that provisional records should be treated cautiously.
- Daily DAQI may be used only as a separate regional target if the explicit official methodology and completeness are accepted; it must not be treated as an hourly station-level AQI target.

### Stop after validation

No full 2023-2025 dataset was downloaded, no historical backfill was started, and no ingest or model changes were made. The investigation remains limited to small-sample validation and source qualification.

## Step 3A.5 — Full historical coverage audit

Investigation report: [full_period_coverage_audit.json](./full_period_coverage_audit.json), generated `2026-11-09T16:00:00Z`.

### Coverage audit summary

The audit confirms that the required sources are identifiable and partially documented, but none of the eight target classes is fully approved for a three-year historical backfill on the evidence collected so far.

| Target | Source availability | Actual completeness | Data quality / ratification | Backfill approval |
|---|---|---|---|---|
| AQI | Partially confirmed | Partially confirmed | Partially confirmed | Unknown |
| Temperature | Confirmed available | Unknown | Partially confirmed | Unknown |
| Precipitation amount | Confirmed available | Unknown | Partially confirmed | Unknown |
| Rain probability | Partially confirmed | Unknown | Unknown | Unknown |
| Humidity | Confirmed available | Unknown | Partially confirmed | Unknown |
| UV Index | Partially confirmed | Unknown | Unknown | Unavailable |
| Wind speed | Confirmed available | Unknown | Partially confirmed | Unknown |
| Wind direction | Confirmed available | Unknown | Partially confirmed | Unknown |

### AURN Bloomsbury coverage outcome

- The station exists and is served by official UK-AIR pages and year files.
- Sampled hourly AURN data is available and mostly verified for the sample dates.
- SO2 is the main quality concern: 2025 sample returned a full day of missing SO2 entries.
- A full 2023-2025 completeness audit remains open; station availability is confirmed, but full-year coverage is not.

### ERA5 coverage outcome

- ERA5 is the leading candidate for weather targets.
- The source is documented and operational for representative dates.
- Full-range 2023-2025 completeness is still unverified; backfill approval remains pending.

### UV and rain-probability outcome

- UV does not have a confirmed London-local historical target.
- Archived weather forecast UV is not observational truth.
- Rain probability must be derived from a defined precipitation-event target and cannot be copied from archived forecast probabilities.

### Recommendation

No target is ready for full historical backfill at this stage. A controlled pilot should only be considered after explicit completeness checks, ratification review, and source labelling for one target at a time.

## Step 3B.2 — ERA5 approval for historical weather backfill

The historical validation extract was independently inspected and passed a controlled approval check before promotion. The approved source is:

- Source: Open-Meteo Historical Weather API
- Model selection: `era5`
- Location: London, United Kingdom
- Coordinates: 51.5072, -0.1276
- Period: 2023-01-01 through 2025-12-31
- Timezone stored: UTC
- Display timezone: Europe/London
- Units: `temperature_2m` (°C), `precipitation` (mm), `relative_humidity_2m` (%), `wind_speed_10m` (km/h), `wind_direction_10m` (degrees)
- Data classification: reanalysis, not direct station observations

### Validation evidence

The validation extract at `data/validation/era5_full_period/era5_full_period_hourly.csv` was checked before promotion and met the following criteria:

- 26,304 rows total
- 2023: 8,760 rows
- 2024: 8,784 rows
- 2025: 8,760 rows
- exactly five weather variables and one UTC timestamp column
- no duplicate timestamps
- no missing hourly timestamps
- no missing numeric values
- no invalid or infinite numeric values
- first timestamp: `2023-01-01T00:00:00+00:00`
- last timestamp: `2025-12-31T23:00:00+00:00`

This validates the source for the approved historical weather training window and supports its promotion to the canonical dataset at `data/historical/weather/london_era5_hourly_2023_2025.csv`.

### Decision

Approved as the primary historical weather training source for the five ERA5 variables listed above. This approval does not extend to AQI, UV Index, or rain probability, which remain separate targets and are not approved through this decision.

## Step 3B.3 — Full-period AURN Bloomsbury validation

Investigation report: [aurn_full_period_validation.json](./aurn_full_period_validation.json) and [aurn_full_period_validation.md](./aurn_full_period_validation.md).

### Official retrieval and station evidence

The official UK-AIR CLL2 pre-formatted flat-file listing provides one annual hourly CSV per year and is described as updated daily. Separate official 15-minute SO2 tables were also available. The three hourly annual files and all three SO2 15-minute files were retrieved with HTTP 200 and preserved unchanged under `data/raw/uk_air_historical/`.

Station metadata confirms London Bloomsbury (CLL2 / UKA00211), at 51.522290, -0.125889, is an Urban Background AURN site. It lists PM2.5 from 1998-03-26 and PM10, NO2, O3, and SO2 from 1992-01-23, with no end date shown. FIDAS is listed for hourly measured PM10 and PM2.5; the retrieved site page does not specify a site-specific method for NO2, O3, or SO2.

The flat-file timestamps are GMT hour-ending. The annual timestamp axis contains all expected rows: 8,760 (2023), 8,784 (2024), and 8,760 (2025), with no missing or duplicate timestamp rows. The endpoint labels run from `2023-01-01 01:00` through `2026-01-01 00:00`; `24:00` is retained as the following midnight endpoint for the labelled day's final interval.

### Pollutant-specific outcome

All numeric hourly values in these downloaded snapshots carry the official `R` (ratified) flag. UK-AIR defines `P` as provisional and `P*` as supplied; no numeric values in these five series carried those flags in the inspected files. UK-AIR separately warns that ratified data can later be changed or deleted after QA/QC review.

| Pollutant | Numeric readings / expected | Missing | Longest gap | Quality / issue | Decision |
|---|---:|---:|---|---|---|
| PM2.5 | 25,511 / 26,304 (96.99%) | 793 | 483 hours (2024-11-12 to 2024-12-02) | All numeric values `R`; FIDAS; `Ref.eq` unit label | Suitable with limitations |
| PM10 | 25,511 / 26,304 (96.99%) | 793 | 483 hours (2024-11-12 to 2024-12-02) | All numeric values `R`; FIDAS | Suitable with limitations |
| NO2 | 25,560 / 26,304 (97.17%) | 744 | 484 hours (2024-11-12 to 2024-12-02) | All numeric values `R`; no non-numeric or negative values | Suitable with limitations |
| O3 | 24,827 / 26,304 (94.38%) | 1,477 | 589 hours (2023-11-06 to 2023-11-30) | All numeric values `R`; three small negative values require review; UK-AIR documents an approximately 1.24% method-related increase applied from 2025-01-01 | Suitable with limitations |
| SO2 | 22,436 / 26,304 (85.30%) | 3,868 | 1,553 hours (2025-05-25 to 2025-07-29) | All numeric hourly values `R`; extensive outages; separate 15-minute series is not converted | Suitable with limitations |

These are source availability and quality findings for the named station only. They do not establish that the station represents all of London, and no pollutant was promoted into the canonical historical training dataset. Any controlled pilot must retain source identity, ratification flags, original timestamp convention, and missing values.

### SO2 interruption finding

The annual flat files reproduce the earlier hourly samples: 24/24 readings on 2023-06-15, 23/24 on 2024-06-15, and 0/24 on 2025-06-15. The separate 15-minute archive has 94/96, 91/96, and 0/96 readings on those same dates. In 2025, the missing hourly and 15-minute data extend from 2025-05-25 into 2025-07-29. This confirms a real gap in the published data series, not just a limitation of the one-day HTML export. The inspected official files and station page do not establish whether the underlying cause was an instrument, station operation, or another data issue. The 15-minute format uses a `##` provisional-row marker but does not provide per-value ratification flags; no provisional-marked rows were present, which is not proof that every 15-minute value is ratified.

### DAQI and decision

DAQI was not re-audited in this pollutant validation. Existing Step 3A.4 evidence remains sample-date evidence only. Greater London DAQI is a regional daily index, not a Bloomsbury hourly measurement; it must not be repeated over 24 hourly rows or reconstructed from these concentrations without applying the official pollutant averaging periods and methodology.

The five hourly pollutants are suitable for controlled, pollutant-specific pilot work with the limitations above, but this step does not approve full-period dataset promotion, hourly AQI, DAQI, or any unrelated target. No data were imputed, clipped, converted, or merged across stations.

## Step 3B.4 — UV Index and rain-probability target investigation

Investigation report: [uv_rain_target_investigation.json](./uv_rain_target_investigation.json) and [uv_rain_target_investigation.md](./uv_rain_target_investigation.md).

### UV Index

No London-local observed UV source or complete 2023–2025 UV training series was confirmed. UK-AIR identifies measured spectral UV irradiance at Reading University Atmospheric Observatory (UKA00578), approximately 56 km from the project coordinate. Its site metadata lists total ultraviolet radiation from 1993, but the tested UV Index form returned only a preview, not measurement values. Reading must remain a separately labelled regional observation and must not be relabelled as London.

Open-Meteo Historical Forecast samples were queried at four seasonal dates in each year for Best Match, UKMO Seamless, and ECMWF IFS HRES. Best Match and UKMO returned hourly and daily UV values on all sampled dates; ECMWF IFS HRES returned null UV values. The Historical Forecast documentation lists UV Index as a daily variable, although hourly requests also returned values. Model identity was not present in the responses, and the samples do not demonstrate full-period completeness.

**Decision:** Best Match and UKMO Seamless are suitable only as archived forecast references for explicitly labelled, separately validated comparisons. No UV source is approved as a historical training target. A daily maximum may be investigated if daily target cadence is accepted; hourly support and a complete London-local observed series remain unverified.

### Rain-event target candidates

The approved ERA5 precipitation file was independently checked: 26,304 continuous UTC rows, no duplicates or missing/non-finite/negative precipitation values, and the canonical file checksum still matches its metadata. The values are in mm and reported to one decimal place. There are 5,049 positive hours (19.19%) and 21,255 zero hours.

The candidates `precipitation > 0 mm` and `precipitation >= 0.1 mm` produce identical counts: 1,813/8,760 hours in 2023 (20.70%), 1,886/8,784 in 2024 (21.47%), and 1,350/8,760 in 2025 (15.41%). The extract has no positive value below 0.1 mm, so neither the annual nor monthly distributions differ between definitions. This result is limited by the source's one-decimal reporting precision and ERA5's reanalysis classification.

**Provisional recommendation:** carry `>= 0.1 mm` forward as an explicit wet-hour candidate, but do not treat the threshold as finalized or approved. It gives the same labels as `> 0 mm` in this extract. The forecast target must also be selected separately: one event at exactly `t+24` has 5,040 positive origins out of 26,280 (19.18%), while at least one event from `t+1` through `t+24` has 16,120/26,280 positive windows (61.34%). These are distinct labels. Archived forecast precipitation probability was not used as event truth.

No UV series was downloaded, no rain labels were promoted, and no production ingestion, feature engineering, or model training was performed. No final UV or rain target is approved by this investigation.

## Step 3B.5 — Comprehensive historical gap-closure audit

Investigation report: [comprehensive_gap_closure_audit.md](./comprehensive_gap_closure_audit.md) and [comprehensive_gap_closure_audit.json](./comprehensive_gap_closure_audit.json). The complete eight-output matrix is in [target_source_coverage_matrix.md](./target_source_coverage_matrix.md) and [target_source_coverage_matrix.json](./target_source_coverage_matrix.json). Evidence was accessed on 2026-11-09.

### Decisions and evidence

- **AQI:** The official legacy UK-AIR Greater London daily DAQI export returned 1,096/1,096 dates for 2023-2025 (365/366/365 annually), with no missing or duplicate dates. This confirms a regional daily index only; it is not station AQI and must not be repeated across hourly rows. The export contains no ratification flag. Any hourly-derived DAQI-style series must use the official pollutant-specific averaging windows and explicit missing-input rules.
- **AURN:** North Kensington KC1 is the strongest tested urban-background supplement to Bloomsbury, but its SO2 series has substantial gaps. Marylebone Road MY1 is an urban-traffic roadside site and must remain distinct. Do not average or merge these stations into one homogeneous London record. The official DAQI averaging periods and pollutant-specific breakpoints remain mandatory for any derived index.
- **UV Index:** UK-AIR lists a London St Thomas' Hospital monitor (UKA00583), about 1 km from the project coordinate, with five-minute erythemal UV measurements documented from 2013. Its current graph/download configuration does not expose the London series; full-period availability and missingness are unverified. Reading is a separately labelled observed reference about 56.6 km away. NASA Aura OMI OMUVBd provides a coarse, daily local-noon satellite UVI retrieval (metadata granules found for sample dates in 2023-2025), but the London pixel values/quality were not inspected. CAMS and Open-Meteo are model/archived-forecast references, not observation truth. No UVI target is approved.
- **Independent weather observations:** MIDAS Open v202607 indexes 2023-2025 annual files for St James's Park, Kew, Northolt, and Heathrow, but no actual observation rows or completeness were audited. CEDA downloads require token access. St James's Park's older active-date marker conflicts with the current archive index. ERA5 remains the approved historical source; the observational validation gap is still open.
- **Rain probability:** From the approved ERA5 file, `>0 mm` and `>=0.1 mm` have identical labels because values are reported to 0.1 mm. The exact `t+24` wet-hour event is 5,040/26,280 origins (19.18%); at least one wet hour in `t+1..t+24` is 16,120/26,280 (61.34%); at least 1 mm accumulated in that window is 9,771/26,280 (37.18%). These remain candidate labels, not approved production targets.

### Updated source decisions

- The Step 3B.2 ERA5 approval remains in force for temperature, precipitation amount, relative humidity, wind speed, and wind direction only.
- The complete Greater London daily DAQI is a suitable-with-limitations candidate for a separate daily regional target; approval is required before it represents the project's AQI output.
- No complete London UV observation series has been validated. Request UKHSA St Thomas' data and audit its coverage/quality before approval.
- MIDAS is a strong observation-validation candidate, not yet validated as a complete 2023-2025 series.
- Rain-event threshold and forecast window remain unresolved. Keep exact-lead probability separate from the probability of any rain during the next 24 hours.

The promoted ERA5 CSV/metadata and original Bloomsbury AURN raw files were not modified. No features were engineered, targets shifted, models trained, or final historical dataset assembled.

## Step 3B.6 — Unresolved source and target decision closure

Detailed evidence: [step_3b6_decision_closure.md](./step_3b6_decision_closure.md) and [step_3b6_decision_closure.json](./step_3b6_decision_closure.json). Access date: 2026-11-10.

- **AQI:** The official Greater London DAQI archive contains 1,096/1,096 daily values for 2023–2025, but is a regional daily index, not hourly station AQI. UK Government methodology uses the maximum of five pollutant sub-indices, each with its own thresholds and averaging window. A strict all-input Bloomsbury support check yielded 19,945/26,304 candidate hourly endpoints; this is a custom derived-index support count, not the official DAQI. Any hourly product and its missing-window rule still require approval.
- **UV Index:** UK-AIR lists the London St Thomas' UKA00583 five-minute UV monitor, and network documentation identifies an erythemally effective channel, but a full 2023–2025 London export, units, quality flags and completeness remain unverified. OMI is a coarse daily local-noon retrieval; CAMS/Open-Meteo are model forecasts. No London hourly UVI target is approved.
- **MIDAS:** Public CEDA indexes list 2023–2025 weather/rain files for St James's Park, Kew, Northolt and Heathrow. Actual downloads require token authentication; no data rows or coverage were verified. ERA5 remains unchanged and approved.
- **AURN:** Bloomsbury hourly values are ratified where present, but coverage is pollutant-specific (PM2.5 96.99%, PM10 96.99%, NO2 97.17%, O3 94.38%, SO2 85.30%). The SO2 15-minute series has no per-reading ratification flag and a 6,208-slot 2025 gap. The documented ozone method change from 2025-01-01 remains unadjusted. No full-period five-pollutant hourly index is supported.
- **Precipitation:** The user has approved two distinct ERA5-derived project targets: (1) total amount accumulated over the next 24 hours, `sum(P[t+1] ... P[t+24])` in mm, and (2) probability of at least one hourly amount `>=0.1 mm` in that window. Both exclude the current hour and require all 24 consecutive future hourly rows and numeric values; do not partial-sum, call missing hours dry, interpolate, or fill. The 26,280 valid origins end at 2025-12-30 23:00 UTC; the final 24 origins are excluded because their full future window is unavailable. The labels remain derived from reanalysis, not gauge observations. Approval applies to target definitions only and does not authorize dataset assembly, feature engineering, or model training. The exact-lead precipitation and rain-event targets remain distinct unselected candidates.

No datasets, raw source files, or production pipelines were modified. See the Step 3B.6 report for exact source URLs, request evidence, calculations, limitations, and checksums.

### Step 3B.6 precipitation target approval amendment — 2026-11-10

The user explicitly approved the accumulated-next-24-hour precipitation amount and the any-wet-hour (`>=0.1 mm`) next-24-hour probability definitions. The definitions and boundary/missingness safeguards are recorded in [step_3b6_decision_closure.md](./step_3b6_decision_closure.md) and [step_3b6_decision_closure.json](./step_3b6_decision_closure.json). This approval is limited to the precipitation target definitions. AQI, UV, MIDAS, and unresolved AURN decisions remain unapproved. Historical dataset assembly, feature engineering, training, and Hopsworks work remain out of scope.

## Step 3B.7 — Forecast objective reconciliation — 2026-11-10

The current primary objective is **features available at UTC time `t` -> target observation at exactly `t+24h`**. This follows the original requirement to predict each metric 24 hours ahead and shift observations by 24 hours. It is not a requirement for 24 primary outputs covering `t+1..t+24`.

The exact-lead primary weather targets are:

| Target ID | Target | Unit / task |
|---|---|---|
| `temperature_at_t_plus_24h` | ERA5 2 m temperature at `t+24h` | °C / regression |
| `precipitation_amount_at_t_plus_24h` | ERA5 precipitation at `t+24h` | mm / regression |
| `rain_probability_at_t_plus_24h` | Probability that ERA5 precipitation at `t+24h` is `>=0.1 mm` | 0-1 / binary classification |
| `relative_humidity_at_t_plus_24h` | ERA5 2 m relative humidity at `t+24h` | % / regression |
| `wind_speed_at_t_plus_24h` | ERA5 10 m wind speed at `t+24h` | km/h / regression |
| `wind_direction_at_t_plus_24h` | ERA5 10 m wind direction at `t+24h` | degrees clockwise from north / circular evaluation |

This clarifies the forecast horizon only; the five Step 3B.2 ERA5 source approvals remain unchanged. The two user-approved precipitation definitions from 2026-11-10 remain **additional, separate** outputs: `accumulated_amount_next_24h = sum(P[t+1]..P[t+24])` in mm, and `probability_any_wet_hour_next_24h = 1[any P[t+h] >=0.1 mm, h=1..24]`. Neither replaces the primary exact-lead amount or rain-probability target. The exact-lead event has 5,040/26,280 positive origins (19.1781%); the additional any-wet event has 16,120/26,280 positive origins (61.3394%).

The canonical ERA5 CSV was independently verified without modification: 26,304 unique, ordered, continuous UTC hourly rows; no missing, non-numeric or non-finite values in the five variables; 26,280 valid exact-`t+24h` origins. The final 24 source rows have no in-file targets and are forecast-only origins. Additional rainfall targets require all values at `t+1..t+24`; missing, invalid, duplicate, off-grid or incomplete windows are unavailable, never partially aggregated or imputed. Detailed target distributions, source hash, annual evidence and safeguards are recorded in [Step 3B.6 decision closure](./step_3b6_decision_closure.md) and [JSON evidence](./step_3b6_decision_closure.json).

Use chronological splits. Evaluate regression with MAE, RMSE and R²; probability outputs with Brier score, log loss, calibration/reliability, precision-recall and ROC-AUC; wind direction with circular/angular errors. Compare exact-lead predictions to persistence using the observation at `t`. Apply a 24-hour purge/embargo at chronological partition boundaries for overlapping next-24-hour rainfall outcomes, and never use observations after `t` as features. These are evaluation safeguards, not training implementation.

Earlier statements in the Step 3B.5 matrix and Step 3B.6 report describing all 24 hourly leads as the primary objective or exact-lead targets as unselected are retained as historical evidence and superseded only on that objective point by this amendment. AQI, UV, MIDAS and AURN remain unresolved and unapproved: daily DAQI does not define hourly exact-lead AQI, UVI coverage is unverified, MIDAS files/fields/QC were not inspected, and AURN remains incomplete and pollutant/station-specific.

Target outcomes were calculated in memory solely for audit verification; no training-label dataset was assembled or persisted. No feature engineering, historical dataset assembly, imputation, source merge, training, Hopsworks integration, dashboard work or production pipeline modification was performed.
