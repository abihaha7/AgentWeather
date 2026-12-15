# Step 3B.5 — Comprehensive historical data gap closure audit

**Project:** AgentWeather, London, UK (51.5072, -0.1276)
**Period:** 2023-01-01 through 2025-12-31
**Stored timezone:** UTC; present in Europe/London
**Evidence access date:** 2026-11-09

This audit distinguishes direct observations, reanalysis, archived forecasts, regional indices, and derived labels. A catalogue listing or a few successful requests do not establish full-period completeness. No sources were imputed or merged, and no training dataset was assembled.

The machine-readable evidence is in [comprehensive_gap_closure_audit.json](./comprehensive_gap_closure_audit.json); the eight-target decision matrix is in [target_source_coverage_matrix.md](./target_source_coverage_matrix.md) and [target_source_coverage_matrix.json](./target_source_coverage_matrix.json).

## Executive findings

- **Weather:** The approved ERA5 file remains complete for its five variables. ERA5 is gridded reanalysis, not direct London station observation. MIDAS Open is the strongest candidate for independent point-observation checks, but only catalogue indexes were checked; no station readings or completeness were validated.
- **AQI:** The official legacy UK-AIR Greater London daily DAQI export returned all **1,096 of 1,096 daily values**. It is a regional daily index, not an hourly station AQI. A defensible hourly-aligned DAQI-style series must use different pollutant averaging windows and explicit missing-input rules.
- **AURN:** North Kensington (KC1) is the strongest checked urban-background supplement to Bloomsbury. Marylebone Road (MY1) is a distinct roadside exposure. Pollutant gaps, ratification, and methods vary; do not average or concatenate stations indiscriminately.
- **UV:** A London-local official monitor is listed at St Thomas' Hospital, about 1 km from the project coordinate, but it is absent from the current public graph configuration and not available through the Reading-only self-service form. Its full-period series and missingness remain unverified. Reading provides a separately labelled observed reference; NASA Aura OMI provides daily, coarse-grid local-noon UVI retrievals; CAMS and Open-Meteo provide model/forecast references, not observation truth.
- **Rain probability:** From the ERA5 file, `>0 mm` and `>=0.1 mm` have identical hourly labels because precipitation is reported to one decimal place. The next-24-hour probability target and exact `t+24` hour target have materially different class balances.
- **Approval:** No new target/source is approved by this audit. Existing ERA5 approval remains limited to the five weather variables.

## 1. UV Index

### Official London observation candidate

UK-AIR identifies a direct UV monitoring site at **St Thomas' Hospital (UKA00583)** at 51.499423, -0.119112, approximately 1.0 km from the project point. Its station record lists total UV radiation from 2013-06-27 onward, and the UK UV network describes five-minute broadband measurements including erythemally effective UV that can be converted to UV Index.

There is an important access conflict: UK-AIR's station metadata lists London, but its current public graph configuration does not list the site and its self-service UV data page offers Reading data only. No London time series, current end date, completeness, missingness, or quality-flag distribution could be retrieved. UK-AIR directs requests for other sites to `solar@ukhsa.gov.uk`.

**Assessment:** This is the best local target candidate, but it is not yet a validated 2023-2025 dataset. Request the London series and station-specific quality/provenance information before approval.

Sources: [St Thomas' station record](https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00583), [UK UV monitoring network](https://uk-air.defra.gov.uk/research/ozone-uv/uv-uk-monitoring), [UK-AIR UV download page](https://uk-air.defra.gov.uk/data/uv-data), [current UV graph configuration](https://uk-air.defra.gov.uk/uv-data/uv-graph-data/data/UVsettings.json), [NASA OMUVBd collection metadata](https://cmr.earthdata.nasa.gov/search/collections.umm_json?short_name=OMUVBd&provider=GES_DISC&version=003), [NASA OMUVBd product page](https://disc.gsfc.nasa.gov/datacollection/OMUVBd_003.html).

### Reading observed UV

Reading University Atmospheric Observatory (UKA00578) is approximately **56.6 km** from London. It measures spectral UV; UK-AIR describes conversion using the CIE erythemal action spectrum. The native cadence is half-hourly since 2000, with quality status and quality flags. The self-service form returned:

| Date | Records | Maximum sampled UVI | Status / quality evidence |
|---|---:|---:|---|
| 2020-06-01 | 30 | 6.5 | Ratified / Good |
| 2023-06-15 | 31 | 5.9 | Ratified; Good, Moderate, and Poor flags |
| 2024-06-15 | 31 | 6.0 | Ratified; Good, Moderate, and Poor flags |
| 2025-06-15 | 0 | — | No table rows returned |
| 2025-07-15 | 30 | 5.9 | Ratified; Good, Moderate, and Poor flags |

These are bounded samples, not a coverage audit. The 2025-06-15 empty response demonstrates why sample success cannot establish complete coverage. Reading remains a distant observation and must not be relabelled as London.

### Model and reanalysis candidates

| Candidate | Evidence and classification | Decision |
|---|---|---|
| Open-Meteo Historical Forecast, Best Match and UKMO Seamless | Archived forecasts, not observations. Twelve seasonal dates across 2023-2025 each returned 24/24 hourly values for both selections. Model identity is not returned. Documentation lists UVI as daily while hourly API requests also returned values. Some June responses requested as Europe/London returned GMT with offset 0; validate time-zone semantics. Free service use is non-commercial; CC BY 4.0 attribution applies, and commercial use requires the paid service/license. | Suitable only as a separately labelled archived forecast reference on sampled requests; not historical observation truth or proven full coverage. |
| Open-Meteo Historical Forecast, ECMWF IFS HRES | Twelve seasonal requests returned HTTP 200, but all 288 sampled hourly UV values were null. | Not usable for UVI on those tested dates. |
| Open-Meteo Previous Runs | `uv_index_previous_day1` was null for all 72 hours in a three-day probe. | Insufficient evidence for lead-time UVI training/evaluation. |
| NASA Aura OMI OMUVBd v003 | Satellite-retrieval Level 3 daily 1° grid. NASA CMR defines a unitless `UVindex` at local solar noon and daily erythemal dose. Metadata granules were found for 2023-06-15, 2024-06-15, and 2025-06-15. Pixel values, quality flags, and missingness were not downloaded or checked; NASA Earthdata/GES DISC data links require access. | A possible daily satellite reference after a pixel/quality audit; too coarse and too low-cadence for an hourly London target, and local-noon UVI is not a daily maximum. |
| CAMS global atmospheric-composition forecasts | Forecast product, 0.4° grid, hourly single-level fields, two initializations daily, up to five forecast days; catalogue coverage begins 2015. The product supplies erythemally weighted `uv_biologically_effective_dose` in W/m². ECMWF describes conversion to UVI as multiplying by 40. CC BY 4.0 is listed; access is through the Atmosphere Data Store. No London series or missingness audit was performed. | Strong model-reference candidate after an extraction audit; coarse for London and not observation truth. |
| CAMS EAC4 reanalysis | 2003-2025 catalogue coverage, 0.75° and 3-hourly. The inspected variable list has UV-visible albedo but no direct biologically effective UV dose/UVI. | Not a direct UVI target source. |
| ERA5 | The surface downward-UV variable is unweighted accumulated 200-440 nm energy in J/m², not erythemally weighted UVI. A unit conversion alone does not produce UVI. Open-Meteo ERA5 UVI and Previous Runs UVI probes returned nulls. The approved ERA5 dataset has no UV variable. | Do not treat ERA5 UV radiation as UVI or imply approved ERA5 contains UVI. |
| Met Office historical observations | No public historical UV observation archive was established; DataPoint is decommissioned. | Not confirmed as a historical target source. |

**UV recommendation:** Insufficient evidence to approve a full-period London UVI training target. First request the St Thomas' record and audit all 2023-2025 timestamps and flags. If access fails, decide whether a distant Reading observation is acceptable as a separate validation reference; use CAMS/Open-Meteo only as clearly labelled forecast-model references. Decide separately whether the public target is hourly UVI, daily maximum UVI, or both.

## 2. Air quality and AQI

### Greater London daily DAQI

The official UK-AIR legacy regional query for region ID 15 returned the complete daily export:

- Query page: [UK-AIR DAQI regional data](https://uk-air.defra.gov.uk/data/DAQI-regional-data)
- Downloaded response: `index202611091321.csv`, HTTP 200, 15,485 bytes
- Accessed: 2026-11-09 12:14 UTC
- SHA-256: `511663f81cd85a1b8f6a162eee3796b98d694b9585be264d456cf32911d68f29`
- Period and coverage: 2023-01-01 to 2025-12-31, 1,096 rows, zero missing/duplicate dates
- Year counts: 2023: 365; 2024: 366; 2025: 365
- Values: integer levels 1-10; no ratification or measurement-quality flag was present.
- Bands: Low 927; Moderate 156; High 11; Very High 2.

This is a **regional daily index**, not a station measurement, pollutant concentration, or hourly AQI. Do not copy daily values into hourly records. UK-AIR is being replaced; the current replacement service describes its data offering as limited and growing.

### Official DAQI methodology and hourly feasibility

Official [DAQI guidance](https://www.gov.uk/government/publications/health-effects-of-air-pollution/using-the-daily-air-quality-index-daqi) defines the score as the highest pollutant sub-index across PM2.5, PM10, NO2, O3, and SO2. The pollutant-specific [concentration table](https://www.gov.uk/government/publications/health-effects-of-air-pollution/pollutant-concentrations-for-the-daily-air-quality-index-daqi) uses different averaging windows:

- PM2.5 and PM10: historical daily mean; for current-day reporting, a running 24-hour mean.
- NO2: hourly mean.
- O3: running 8-hour mean.
- SO2: 15-minute mean.

Therefore, raw hourly values cannot all be thresholded on the same hourly window to reproduce DAQI. An hourly-aligned derived DAQI-style index would need to calculate each pollutant over its prescribed window, apply its own breakpoints, then take the maximum. If an input window is missing, silently using only the other pollutants may understate the actual maximum. Such a derived series must be labelled as derived and not represented as the official regional index.

### AURN stations and data quality

Official AURN station profiles and flat-file indexes were checked. Additional KC1 files were requested by year and parsed in memory; they were not saved into or used to alter project data. MY1 measurements were independently audited from official annual responses in memory. All hourly values in the audited files used official `R` flags; ratification can still be revised after QA/QC. Negative or suspicious readings were not clipped or repaired.

| Site | Exposure / measurements | 2023-2025 numeric coverage | Longest gaps / caveats | Assessment |
|---|---|---|---|---|
| Bloomsbury CLL2 / UKA00211 | Urban Background; five pollutants | PM2.5 25,511/26,304 (96.99%); PM10 25,511 (96.99%); NO2 25,560 (97.17%); O3 24,827 (94.38%); SO2 22,436 (85.30%) | Longest gaps: 483, 483, 484, 589, 1,553 hours. SO2 2025 gap spans 2025-05-25 to 2025-07-29. FIDAS listed for PM; O3 method-related increase approximately 1.24% from 2025-01-01. | Suitable with limitations for station-specific pollutant pilot; incomplete as a five-pollutant AQI input. |
| North Kensington KC1 / UKA00253 | Urban Background; all five pollutants; hourly PM uses FIDAS | PM2.5 and PM10 26,220/26,304 (99.68%); NO2 26,058 (99.06%); O3 25,524 (97.03%); SO2 20,935 (79.59%) | Longest gaps: PM 25h; NO2 28h; O3 284h; SO2 1,495h. SO2 15-minute coverage is 78.70%, 80.04%, 76.58% by year; max gap 1,495 quarter-hour slots (about 62 days). | Best tested urban-background supplement, but SO2 prevents assuming continuous five-pollutant DAQI. |
| Marylebone Road MY1 / UKA00315 | Urban Traffic; five listed pollutants; PM uses BAM at a 5 m inlet | PM10 24,718/26,304 (93.97%); PM2.5 25,050 (95.23%); NO2 25,230 (95.92%); O3 25,151 (95.62%); SO2 25,374 (96.46%) | Longest gaps: PM10 120h; PM2.5 81h; NO2 314h; O3 219h; SO2 206h. SO2 15-minute series has 99,653/105,216 readings (94.71%), 823-slot maximum gap, and 611 negative readings. | Separate roadside exposure; do not substitute for or average with urban-background sites. |
| Haringey Priory Park South HG4 / UKA00568 | Urban Background | Profile lists hourly PM from 2025-03-04; no SO2 row | Cannot supply five pollutants over the full period; other pollutant coverage was not fully audited. | Not suitable as full-period five-pollutant replacement. |
| Bexley BEX / UKA00238 | Suburban Background | O3 and SO2 profile dates end in 2007 and 2014 respectively | Metadata-only profile review; no full annual file audit. | Not suitable as a five-pollutant 2023-2025 source. |
| Harlington HRL / UKA00472 | Urban Industrial | PM10, PM2.5, NO2, O3 listed; SO2 not listed in profile | Metadata-only profile review; no full annual file audit. | Not confirmed as a five-pollutant source. |

Annual hourly coverage, ratification, and long gaps for the three audited stations:

| Site / year | Expected hours | PM2.5 | PM10 | NO2 | O3 | SO2 |
|---|---:|---:|---:|---:|---:|---:|
| CLL2 2023 | 8,760 | 8,508 (97.12%) | 8,508 (97.12%) | 8,678 (99.06%) | 7,942 (90.66%) | 8,017 (91.52%) |
| CLL2 2024 | 8,784 | 8,255 (93.98%) | 8,255 (93.98%) | 8,220 (93.58%) | 8,208 (93.44%) | 7,382 (84.04%) |
| CLL2 2025 | 8,760 | 8,748 (99.86%) | 8,748 (99.86%) | 8,662 (98.88%) | 8,677 (99.05%) | 7,037 (80.33%) |
| KC1 2023 | 8,760 | 8,725 (99.60%) | 8,725 (99.60%) | 8,690 (99.20%) | 8,258 (94.27%) | 7,001 (79.92%) |
| KC1 2024 | 8,784 | 8,751 (99.62%) | 8,751 (99.62%) | 8,702 (99.07%) | 8,705 (99.10%) | 7,134 (81.22%) |
| KC1 2025 | 8,760 | 8,744 (99.82%) | 8,744 (99.82%) | 8,666 (98.93%) | 8,561 (97.73%) | 6,800 (77.63%) |
| MY1 2023 | 8,760 | 8,240 (94.06%) | 8,253 (94.21%) | 8,353 (95.35%) | 8,310 (94.86%) | 8,295 (94.69%) |
| MY1 2024 | 8,784 | 8,311 (94.62%) | 8,071 (91.88%) | 8,354 (95.10%) | 8,605 (97.96%) | 8,664 (98.63%) |
| MY1 2025 | 8,760 | 8,499 (97.02%) | 8,394 (95.82%) | 8,523 (97.29%) | 8,236 (94.02%) | 8,415 (96.06%) |

All audited hourly timestamp axes matched the expected yearly counts. All numeric hourly records in the KC1 and MY1 downloads carried `R`; the CLL2 ratification results are detailed in the existing [AURN full-period report](./aurn_full_period_validation.md). Annual maximum hourly gaps were: CLL2—PM2.5/PM10 (214, 483, 3h), NO2 (27, 484, 27h), O3 (589, 485, 27h), SO2 (600, 1,189, 1,553h); KC1—PM2.5/PM10 (25, 22, 7h), NO2 (25, 28, 26h), O3 (284, 26, 122h), SO2 (1,094, 744, 1,495h); MY1—PM2.5 (81, 79, 80h), PM10 (81, 120, 80h), NO2 (219, 314, 39h), O3 (219, 30, 143h), SO2 (171, 30, 206h).

The additional Marylebone native 15-minute SO2 data had 32,521/35,040 (92.81%) values in 2023, 34,084/35,136 (97.01%) in 2024, and 33,048/35,040 (94.32%) in 2025. The longest gaps were 682, 118, and 823 slots; 360, 129, and 122 negative readings were present by year. No rows beginning with `##` were found in these files. KC1 native 15-minute SO2 annual counts and gaps are in the JSON record; the file format has no per-reading `R`/`P` status triplets.

The flat-file pollutant units were `ugm-3` variants. KC1 PM10 was labelled FIDAS and PM2.5 Ref.eq; MY1 PM2.5 was labelled BAM and PM10 Ref.eq, while the site profile lists BAM at a 5 m inlet. Negative measurements were retained, not clipped: CLL2 has three negative O3 values; KC1 has one negative O3 and 110 negative hourly SO2 values; MY1 has negative PM, O3, and SO2 values. The native MY1 SO2 quarter-hour series has 611 negative readings. These values require source/method review rather than silent correction. No complete historical instrument/reference-method change timeline was established for KC1 or MY1 from the reviewed profiles.

Primary links: [CLL2 station profile](https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00211), [KC1 station profile](https://uk-air.defra.gov.uk/networks/site-info?site_id=KC1), [MY1 station profile](https://uk-air.defra.gov.uk/networks/site-info?site_id=MY1), [AURN network overview](https://uk-air.defra.gov.uk/networks/network-info?view=aurn), [UK-AIR data selector and provisional-data caveats](https://uk-air.defra.gov.uk/data/data_selector).

**Air-quality recommendation:** Preserve the daily Greater London DAQI as a distinct, complete historical target candidate. Keep hourly pollutant forecasts station-specific and retain site, method, unit, status, and timestamp provenance. Do not make a London average by mixing background and roadside readings. If an hourly AQI-like output is required, approve a documented derived methodology and explicit behavior when any required pollutant window is missing.

## 3. Independent weather observations

Met Office **MIDAS Open v202607** is the strongest official candidate. The catalogue records include data through 2025, and public archive indexes list 2023, 2024, and 2025 files for St James's Park, Kew Gardens, Northolt, and Heathrow. These filenames do **not** prove complete hourly coverage. No observation file was downloaded or parsed, so no first/last timestamp, value coverage, gaps, QC distribution, actual columns, or station moves are confirmed.

| Candidate | MIDAS ID | Approx. distance | Index evidence | Status |
|---|---:|---:|---|---|
| St James's Park | 00697 | 0.34 km | Weather and rain indexes list 2023-2025 files | Best location, but a 2019 station marker says active only through 2018; resolve against current station metadata and rows. |
| Kew Gardens | 00723 | 11.8 km | Weather and rain indexes list all three years | Nearby western-London cross-check; not central London. |
| Northolt | 00709 | 20.4 km | Weather and rain indexes list all three years | Distant comparison, not central urban exposure. |
| Heathrow | 00708 | 22.7 km | Weather and rain indexes list all three years | Airport exposure; not interchangeable with central London. |
| Hampstead / London Weather Centre | 00695 / 19144 | 7.0 / about 1.7 km | Indexes end in 2016 / 2010 | No 2023-2025 files listed. |

Variable-specific cautions:

- Hourly weather records include temperature and wind; measurement resolution and units vary by report type.
- Hourly precipitation is a separate product. Message/gauge accumulation intervals and trace coding vary; do not assume every row is the preceding clock hour.
- Direct hourly RH is not guaranteed by the catalogue. Inspect station capability and actual columns; humidity derived from temperature/dew point must be labelled as derived.
- MIDAS `qc-version-1` is the latest data state, not a guarantee every observation has completed QC. Files carry `_q` quality columns; a zero flag may mean QC had not run.
- MIDAS Open is licensed under the UK Open Government Licence, but CEDA file downloads require token authentication. “Open” does not mean anonymous download access.
- MIDAS point observations may also be assimilated into ERA5; they can validate against observations but are not guaranteed statistically independent of the reanalysis.

Alternatives: [HadUK-Grid](https://www.metoffice.gov.uk/research/climate/maps-and-data/data/haduk-grid/datasets) is a 1 km interpolated climate product with daily temperature/rain and monthly mean wind/RH, but no wind direction and not point station truth. [NOAA/NCEI ISD](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database) is a possible corroborating archive, but no London 2023-2025 station provenance or source independence was verified. Met Office historic station data is limited monthly data, not an established hourly validation source.

**Recommendation:** Request CEDA token access, check current station metadata and capability files, resolve St James's Park's status conflict, and audit actual files before calling any MIDAS series complete or independent.

## 4. Rain-event definitions

Calculations were independently recomputed from the approved canonical ERA5 CSV. It contains 26,304 continuous UTC rows, precipitation in mm reported to 0.1 mm, 5,049 positive hours, and 21,255 zero hours. There are no positive values below 0.1 mm, so `>0 mm` and `>=0.1 mm` are identical in this extract.

### Hourly wet-event frequency

| Target observation year | Positive hours | Hours | Frequency |
|---|---:|---:|---:|
| 2023 | 1,813 | 8,760 | 20.70% |
| 2024 | 1,886 | 8,784 | 21.47% |
| 2025 | 1,350 | 8,760 | 15.41% |
| Total | 5,049 | 26,304 | 19.19% |

The full month-by-month `>0 mm` / `>=0.1 mm` table is in the prior [UV/rain target investigation](./uv_rain_target_investigation.md). Both event thresholds have identical counts in every month; the series' one-decimal reporting precision does not establish physical absence of trace precipitation.

### Forecast-origin target alternatives

For origin `t`, valid origins require the full target period to be present; the last 24 possible origins are excluded. All next-24-hour windows use exactly `t+1` through `t+24`.

| Target | Positive / valid origins | Frequency | Meaning |
|---|---:|---:|---|
| Exact lead `t+24 >=0.1 mm` | 5,040 / 26,280 | 19.18% | One wet hour exactly 24 hours after origin. |
| Any wet hour in `t+1..t+24` | 16,120 / 26,280 | 61.34% | At least one wet hour during the coming 24 hours. |
| Accumulated `t+1..t+24 >=1.0 mm` | 9,771 / 26,280 | 37.18% | At least 1 mm total in the coming 24 hours. |

By forecast-origin year, the any-wet-hour-next-24h rates are 64.27% (2023), 65.52% (2024), and 54.20% (2025). Seasonal rates for the three event definitions are:

| Forecast-origin season | Exact `t+24` wet hour | Any wet hour next 24h | Next-24h total >=1 mm |
|---|---:|---:|---:|
| DJF | 17.22% | 55.12% | 35.94% |
| MAM | 21.62% | 64.87% | 40.28% |
| JJA | 17.38% | 62.21% | 30.92% |
| SON | 20.47% | 63.03% | 41.61% |

**Recommendation:** Carry `>=0.1 mm` as a provisional wet-hour definition because it is explicit at the stored precision, but do not claim it distinguishes trace rain in this ERA5 file. For a public “chance of rain in the next 24 hours,” the most interpretable candidate is the probability of at least one such wet hour in `t+1..t+24`. Keep probability at exact lead `t+24` separate. Keep amount in mm distinct from either probability. Use time-forward validation and account for overlapping windows. Evaluate with Brier score, log loss, calibration/reliability, and a climatological baseline. Do not use archived forecast precipitation probability as event truth.

## 5. Target coverage and ranked gap closure

The complete eight-row matrix with target definition, cadence, horizon, sources, coverage, missingness, limits, metrics, and approval status is in [target_source_coverage_matrix.md](./target_source_coverage_matrix.md).

Ranked actions:

1. **AQI:** Preserve the complete regional daily DAQI as the current historical target candidate. If hourly AQI remains a requirement, approve a separately named derived index and its pollutant windows and missing-data behavior.
2. **UV:** Request the local St Thomas' UKHSA series, including raw cadence, ratification/quality flags, and download/reuse terms. Until obtained and audited, do not approve a full-period London UV target. Reading is a distant observation; CAMS/Open-Meteo are model references.
3. **Weather validation:** Obtain authorized CEDA token access. Resolve St James's Park metadata conflict, then validate file fields, station continuity, hourly axis, units, gaps, and QC. Use Kew as a labelled secondary station.
4. **Air quality:** Keep KC1 as the best tested background supplement and MY1 as a separately labelled roadside series. Do not merge or average exposures; audit exact method changes and missing-window rules before any DAQI reconstruction.
5. **Rain probability:** Obtain approval for the `>=0.1 mm` candidate and for the next-24-hour versus exact-lead target. Preserve both as distinct definitions if both user-facing outputs are desired.

## 6. Remaining decisions requiring approval

- Does the AQI output mean daily Greater London DAQI, station-derived pollutant-specific index, or both as separate outputs?
- Should UKHSA St Thomas' data be requested, and should UV output be hourly, daily maximum, or both? A Reading substitute must remain labelled as Reading.
- Approve the wet-hour threshold and choose the primary rain-probability event window; retain exact `t+24` probability as a distinct lead if needed.
- Is CEDA token access available for the MIDAS observation audit, and which station exposures are acceptable for validation?
- Should air quality remain station-specific pollutant forecasts in addition to the regional DAQI?

## Scope and preservation

- No full-period UV series was downloaded.
- Additional AURN responses were inspected in memory only; no new raw AURN files were saved.
- The promoted ERA5 CSV and metadata were not modified.
- Original Bloomsbury AURN raw files were not modified.
- No feature engineering, target shifting, model training, final dataset assembly, Hopsworks work, or dashboard work was started.
