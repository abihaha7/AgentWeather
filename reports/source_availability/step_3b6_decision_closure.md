# AgentWeather — Step 3B.6 Unresolved Source and Target Decision Closure

**Location:** London, UK (51.5072, -0.1276)

**Period:** 2023-01-01 through 2025-12-31

**Evidence accessed:** 2026-11-10

**Machine-readable evidence:** [step_3b6_decision_closure.json](./step_3b6_decision_closure.json)

This audit closes the requested investigations as far as the public evidence and authorized access allow. It does not assemble a training dataset, engineer features, train a model, fill measurements, or merge stations. The user has approved only the two precipitation target definitions recorded below; no additional sources or targets are approved. ERA5 remains approved as a source only for its existing five weather variables.

## Decision summary

| Area | Finding | Recommendation / status |
|---|---|---|
| AQI | The official complete series is Greater London DAQI at daily cadence. An hourly station-derived index can be calculated only on supported windows and is not the official regional daily index. | Keep daily DAQI separate. An hourly-derived index and its missing-window rule require explicit approval. |
| UV Index | A London-local five-minute UKHSA monitor is listed, but no 2023-2025 London export or coverage evidence was obtainable. Satellite and model alternatives are not hourly ground observations. | Keep the target unresolved; first request the St Thomas' series and quality metadata. |
| MIDAS | Annual files are discoverable for multiple London-area stations, but CEDA access requires an account/token and no data rows were verified. | Strong independent-observation candidate, not yet validated or approved. |
| AURN | Bloomsbury numeric hourly data are ratified but contain pollutant-specific gaps. SO2's 15-minute archive has no per-reading ratification flag and a 6,208-slot outage. | Individual pollutant sub-indices are possible on valid windows; a complete five-pollutant hourly index is not supported. Do not fill gaps or merge stations. |
| Rain targets | The user has approved next-24-hour accumulated precipitation amount and probability of at least one >=0.1 mm wet hour in the next 24 hours. ERA5 provides 26,280 valid forecast origins. | Both are approved project target definitions. They are separate prediction targets; approval does not authorize dataset assembly, feature engineering, or training. |

## A. AQI

### Official method and thresholds

The UK Government describes the DAQI as a short-term health communication index for five pollutants. For a location, the index is the **highest pollutant sub-index**, not an average of pollutant concentrations or sub-indices. Thresholds are in µg/m³:

| Pollutant | Averaging period | DAQI level 1 through level 10 concentration bands |
|---|---|---|
| PM2.5 | Historical daily mean; current-day latest running 24-hour mean | 0–11; 12–23; 24–35; 36–41; 42–47; 48–53; 54–58; 59–64; 65–70; ≥71 |
| PM10 | Historical daily mean; current-day latest running 24-hour mean | 0–16; 17–33; 34–50; 51–58; 59–66; 67–75; 76–83; 84–91; 92–100; ≥101 |
| NO2 | Hourly mean | 0–67; 68–134; 135–200; 201–267; 268–334; 335–400; 401–467; 468–534; 535–600; ≥601 |
| O3 | Running 8-hour mean | 0–33; 34–66; 67–100; 101–120; 121–140; 141–160; 161–187; 188–213; 214–240; ≥241 |
| SO2 | 15-minute mean | 0–88; 89–177; 178–266; 267–354; 355–443; 444–532; 533–710; 711–887; 888–1,064; ≥1,065 |

The reviewed UK guidance establishes the periods, bands, and maximum-sub-index rule but does **not** state an explicit minimum capture rule for missing pollutant windows. A missing pollutant cannot safely be treated as zero or silently omitted, since the maximum could then be understated. The conservative audit support check therefore required every pollutant's complete window and returned no composite value otherwise. That is a proposed audit rule, not a quoted official DAQI data-capture standard.

### Coverage and hourly feasibility

The existing UK-AIR legacy export contains **1,096/1,096 daily Greater London DAQI values** for 2023–2025 (365/366/365 annually), with no missing or duplicate dates. It has no measurement quality/ratification flag. This is a separate **regional daily index**; it must not be repeated across hourly rows or described as station-level AQI.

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
| 2024 | No CSV link; the service returned “no data” for each of the five full-year species requests | The response does not establish whether this is an archive gap or a service/query limitation. |
| 2025 | 34,944 rows per pollutant; last row 2025-12-30 23:45 despite a 31 December request end | PM2.5 26,944; PM10 26,876; NO2 26,752; O3 26,808; SO2 26,628 numeric values. Values begin 2025-03-25 00:00; every row is marked P (provisional). |

The longest blank runs are 12,668 quarter-hour slots from 2023-08-21 01:00 through 2023-12-30 23:45, and 7,968 slots from 2025-01-01 00:00 through 2025-03-24 23:45. The two exports omit the final requested calendar day; the service did not explain this boundary. Responses were inspected in memory only, not saved or used to fill the distinct CLL2 AURN series. These results do not make BL0 a full-period alternative.

**Recommendation:** retain daily Greater London DAQI as a separate candidate target, and keep station pollutant series distinct. If an hourly AQI-like output is still required, explicitly approve the name, pollutant windows, capture rule, negative-value policy, station identity, and behavior when a pollutant is missing. Do not claim that result is the official regional DAQI.

## B. UV Index

### London observation candidate

UK-AIR lists London St Thomas' Hospital, **UKA00583**, as an urban-background site at 51.499423, -0.119112 (about 1.0 km from the project coordinate). Its site record lists “Total ultraviolet radiation” starting 2013-06-27 and no end date. The UKHSA/Defra network documentation says each site has broadband detectors, including an erythemally effective UV channel, recording every five minutes.

This confirms a relevant London-local observation network, **not** the availability of its 2023–2025 export. The current public UV graph configuration does not list London, and the self-service UV download page exposed Reading rather than a London series. No London values, exact exported units, quality flags, completeness, or current end date could be verified. No complete hourly or daily-maximum UVI target can therefore be approved from this evidence.

### Alternatives

| Candidate | Type, resolution and evidence | Limitation / decision |
|---|---|---|
| Reading Observatory (UKA00578) | Half-hourly spectral UV observations converted using the CIE erythemal action spectrum. Bounded samples returned data on 2023-06-15, 2024-06-15 and 2025-07-15; 2025-06-15 returned no records. | About 56.6 km from London; separately labelled observation reference only, not London truth. Full-period coverage is unverified. |
| NASA Aura OMI OMUVBd v003 | Satellite Level 3, 1-degree grid, daily local-solar-noon unitless UVI and daily erythemal dose. Granule metadata was found for one sample date in each of 2023, 2024 and 2025. | Pixel values, quality flags and missingness were not inspected. Not hourly or daily-maximum UVI; spatially coarse for London. |
| CAMS global atmospheric-composition forecasts | Archived model forecasts, 0.4-degree grid, hourly fields, twice-daily initializations and up to five forecast days. Erythemally biologically effective dose in W/m² is documented; its UVI conversion is dose rate ×40. | An explicitly labelled model forecast reference, not observation truth. No London extraction or missingness audit; ADS access required. |
| CAMS EAC4 reanalysis | 0.75-degree, 3-hourly reanalysis through 2025 in the inspected catalogue. | Inspected variables did not provide direct UVI or biologically effective dose. |
| ERA5 | The approved dataset contains no UVI. ERA5 downward surface UV is unweighted accumulated 200–440 nm energy, not erythemally weighted UVI. | Do not convert or relabel solar radiation as UVI without a separate validated scientific method. |
| Open-Meteo Historical Forecast / Previous Runs | Archived forecast products. Previous bounded probes returned some Best Match/UKMO values, but identity was not returned; other probes were null and no full-period test was done. | Forecast reference only; not observed historical target truth or established full-period coverage. |

**Recommendation:** request the St Thomas' five-minute erythemally effective channel for 2023–2025 with original units, UVI conversion definition, calibration/quality flags, timestamp convention and missingness. Keep UVI as an explicit required-but-unresolved category until that audit is completed. CAMS/Open-Meteo may be forecast comparisons; OMI may be a daily satellite comparison after pixel-level QA. None fills the hourly London observation gap.

## C. MIDAS independent weather observations

Met Office MIDAS Open v202607 is an official observation archive under the UK Open Government Licence. Its CEDA weather and hourly-rain catalogues and public indexes list annual 2023, 2024 and 2025 files for:

| Station | MIDAS ID | Approximate distance | Index evidence |
|---|---:|---:|---|
| London St James's Park | 00697 | 0.34 km | Annual files listed; an older station-status marker says the site ended in 2018, so continuity is unresolved. |
| Kew Gardens | 00723 | 11.8 km | Annual files listed. |
| Northolt | 00709 | 20.4 km | Annual files listed. |
| Heathrow | 00708 | 22.7 km | Annual files listed. |

Direct archive and station-metadata requests redirected to CEDA account/token authentication. No observation rows were retrieved; **no 2023–2025 coverage, missingness, quality distribution, or actual field availability is verified**.

- Temperature, wind speed and direction are hourly-weather candidates, but message type, measurement/averaging period, height and QC fields must be checked.
- Rain is a separate hourly-gauge product. Gauge type, accumulation interval and trace coding vary; do not assume every row is the preceding clock-hour total.
- Relative humidity is not guaranteed as a direct hourly field at every station. Verify columns before considering a separately labelled derived value.
- MIDAS point data from Kew, Northolt or Heathrow must not be relabelled as central London observations. Station observations may also have been assimilated into ERA5, so statistical independence is not assured.

**Recommendation:** MIDAS is the strongest official candidate for independent point-observation evaluation, not a verified source yet. Resolve the St James's Park station-history conflict, obtain authorized CEDA access, and audit actual per-variable rows, units, timestamps, quality flags and missing runs before use. Do not replace or alter ERA5.

## D. AURN pollutant coverage and hourly-index feasibility

The source is London Bloomsbury CLL2 / UKA00211, an urban-background site. The three hourly files have a complete 26,304-slot GMT hour-ending axis. All numeric values in this snapshot carry an `R` (ratified) flag; blanks remain unobserved, not zero. PM methods are listed as FIDAS (PM10) and FIDAS with `Ref.eq` label (PM2.5); the retrieved metadata does not specify NO2, O3 or SO2 methods.

| Pollutant | Numeric / expected, 2023 | 2024 | 2025 | Total coverage | Longest missing-data gap (UTC) | Additional issue |
|---|---:|---:|---:|---:|---|---|
| PM2.5 | 8,508 / 8,760 | 8,255 / 8,784 | 8,748 / 8,760 | 25,511 / 26,304 (96.99%) | 483 h, 2024-11-12 13:00 to 2024-12-02 15:00 | FIDAS; `Ref.eq` unit tag. |
| PM10 | 8,508 / 8,760 | 8,255 / 8,784 | 8,748 / 8,760 | 25,511 / 26,304 (96.99%) | 483 h, 2024-11-12 13:00 to 2024-12-02 15:00 | FIDAS. |
| NO2 | 8,678 / 8,760 | 8,220 / 8,784 | 8,662 / 8,760 | 25,560 / 26,304 (97.17%) | 484 h, 2024-11-12 12:00 to 2024-12-02 15:00 | Method not specified in retrieved site metadata. |
| O3 | 7,942 / 8,760 | 8,208 / 8,784 | 8,677 / 8,760 | 24,827 / 26,304 (94.38%) | 589 h, 2023-11-06 01:00 to 2023-11-30 13:00 | Three negative numeric samples; no clipping. |
| SO2 | 8,017 / 8,760 | 7,382 / 8,784 | 7,037 / 8,760 | 22,436 / 26,304 (85.30%) | 1,553 h, 2025-05-25 21:00 to 2025-07-29 13:00 | Official DAQI needs 15-minute means; separate series has no per-value `R` flag. |

The separate Bloomsbury SO2 15-minute files contain 31,414/35,040 numeric samples in 2023, 28,988/35,136 in 2024 and 27,574/35,040 in 2025. Their longest blank runs are 2,400 slots (2023-03-07 00:15 to 2023-04-01 00:00 UTC), 4,754 (2024-11-12 11:45 to 2025-01-01 00:00), and 6,208 (2025-05-25 20:45 to 2025-07-29 12:30). No `##` provisional row marker appeared, but absence of that marker is not a per-reading ratification status. Published files do not establish the operational cause of the long SO2 outage.

UK-AIR reports an approximately **1.24% ozone measurement/reference-method change from 2025-01-01**, related to an updated ozone absorption cross-section reflected in EN14625:2024. No retrospective adjustment was made. The O3 series must not be silently normalized across this change; the three negative ratified numeric values likewise require a documented policy before sub-index calculation.

**Gap handling:** preserve missing values, calculate pollutant-specific means only when their explicit capture rule is met, and do not interpolate long gaps. A strict support check using all 24 PM readings, all 8 O3 readings, current NO2 and a numeric 15-minute SO2 value found only 19,945/26,304 candidate hourly endpoints. This supports partial custom indices, not a complete hourly DAQI. None of the five pollutant series alone can be considered a full-period target with no caveat, and together they do not establish a full-period five-pollutant index.

## E. Precipitation target definitions

Calculations use the unchanged approved ERA5 file: 26,304 continuous hourly rows, UTC, mm, one-decimal reporting precision and no missing precipitation values. The observed positive values are at least 0.1 mm, so `>0 mm` and `>=0.1 mm` have identical labels here. These are ERA5-derived labels, not gauge-observed truth.

### Approved target definitions and alignment

The user approved both project target definitions on 2026-11-10:

1. **Precipitation amount (regression):** for origin `t`, `y_amount(t) = sum(P[t+h] for h=1..24)` in mm. This is the accumulated amount across 24 hourly precipitation values.
2. **Rain probability (probability classification):** `y_rain(t) = 1` if any `P[t+h] >= 0.1 mm` for `h=1..24`, else `0`. A trained model's predicted probability is the chance of at least one threshold-meeting wet hour across that interval.

These are separate prediction targets: an amount regression target and a binary-event probability target. Rain probability is not the accumulated amount, and an hourly probability prediction is not being substituted for the approved next-24-hour event.

For both targets, `t` is a UTC forecast-origin timestamp and the target window is the 24 consecutive hourly timestamps `t+1h` through `t+24h`, inclusive. The current hour at `t` is explicitly excluded. Only origins from **2023-01-01 00:00 UTC through 2025-12-30 23:00 UTC** have the full future window: 26,280 origins. The final 24 origins on 2025-12-31 are excluded because their full `t+24` window is not present.

Safeguards: require the complete 24-hour timestamp sequence and a numeric precipitation value at every target timestamp. If any timestamp/value is missing, duplicated, off the hourly grid, or invalid, mark both targets unavailable at that origin; do not sum partial data, treat missing hours as dry, interpolate, or fill. The canonical ERA5 file has a continuous hourly axis and zero missing precipitation values, so all 26,280 in-bounds windows are currently valid. Target-definition approval does not authorize dataset assembly, feature engineering, or model training.

| Target | Exact definition and alignment | Task | Valid samples and class/amount summary |
|---|---|---|---|
| Amount at exactly t+24 | `P[t+24]` in mm; one source hour exactly 24 UTC hours after origin | Regression | 26,280; 21,240 zero and 5,040 nonzero; total 2,197.6 mm across targets, mean 0.08362 mm, median 0, max 6.9 mm. At `>=0.1 mm`: 5,040 positive / 21,240 negative (19.1781%). |
| Accumulated next-24-hour amount | `sum(P[t+1] ... P[t+24])` in mm; 24 future hourly amounts inclusive | Regression | 26,280; 10,160 zero and 16,120 positive; mean 2.00973 mm, median 0.3 mm, max 27.9 mm. At `>=1 mm`: 9,771 positive / 16,509 negative (37.1804%). **Approved amount target.** |
| Any wet hour in next 24 hours | `1[any P[t+h] >= 0.1 mm, h=1..24]` | Probability classification | 26,280; 16,120 positive / 10,160 negative (61.3394%). **Approved rain-probability target.** Interpretation: chance of at least one wet hour during the next 24 hours. |
| Wet at exactly t+24 | `1[P[t+24] >= 0.1 mm]` | Probability classification | 26,280; 5,040 positive / 21,240 negative (19.1781%). Interpretation: chance of rain in one hour at the 24-hour lead, not any rain during the next day. |

Annual counts are grouped by **forecast-origin year**. The target windows may cross a year boundary:

| Origin year | Valid origins | Wet at exactly t+24 | Any wet hour next 24h | Next-24h total ≥1 mm |
|---|---:|---:|---:|---:|
| 2023 | 8,760 | 1,813 | 5,630 | 3,484 |
| 2024 | 8,784 | 1,889 | 5,755 | 3,588 |
| 2025 | 8,736 | 1,338 | 4,735 | 2,699 |

The exact-lead and any-event definitions are not interchangeable. The approved rain-probability target is any wet hour in the full next-24-hour window; the exact `t+24` target remains a separate, unselected comparison definition. Probability models should be assessed with Brier score, log loss and reliability/calibration, alongside discrimination metrics; amount targets should use regression metrics such as MAE, RMSE and bias. Target definitions are approved, but model training and dataset assembly remain out of scope.

## Decisions requiring approval

1. Is the AQI output a separate daily Greater London DAQI, a custom hourly station-derived index, or both as separate products?
2. If hourly AQI-like output is required, what station-specific missing-window/capture policy and negative O3 handling should apply?
3. Should the UKHSA St Thomas' UV series be requested, and should the target be hourly UVI, daily maximum UVI, or both?
4. Should authorized CEDA MIDAS access be pursued, and which observation station(s) are acceptable for independent evaluation?
5. What AURN pollutant/method series and missing-data policies are acceptable for any later pollutant-specific pilot? Existing unresolved AURN findings remain unapproved.

The two precipitation target-definition decisions are closed by the user's approval. Any later change to those definitions would require a new explicit decision.

## Validation and preservation

Offline tests validate the JSON structure, approved precipitation target definitions and alignment, ERA5-based rain counts, boundary and missing-data safeguards, AURN coverage reconciliation, and preserved checksums. No approved ERA5 data, ERA5 metadata, original CLL2 AURN hourly files, original SO2 15-minute files, or production ingestion files were edited. LondonAir CSV responses were inspected in memory only and were not retained as training data.

## Source references

- [UK Government: Using the Daily Air Quality Index](https://www.gov.uk/government/publications/health-effects-of-air-pollution/using-the-daily-air-quality-index-daqi)
- [UK Government: Pollutant concentration bands for DAQI](https://www.gov.uk/government/publications/health-effects-of-air-pollution/pollutant-concentrations-for-the-daily-air-quality-index-daqi)
- [UK-AIR: Greater London DAQI data](https://uk-air.defra.gov.uk/data/DAQI-regional-data)
- [UK-AIR: London Bloomsbury station CLL2 / UKA00211](https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00211)
- [UK-AIR: CLL2 annual flat-file listing](https://uk-air.defra.gov.uk/data/flat_files?site_id=CLL2)
- [LondonAir: Data downloads](https://www.londonair.org.uk/london/asp/datadownload.asp) and [download help](https://www.londonair.org.uk/london/asp/datasite.asp?info=help&site=BX2&cbxspecies1=&cbxspecies2=&cbxspecies3=&cbxspecies4=&cbxspecies5=&cbxspecies6=&day1=1&month1=jan&year1=2018&day2=1&month2=jan&year2=2019&res=&period=)
- [UK-AIR: UV monitoring network](https://uk-air.defra.gov.uk/research/ozone-uv/uv-uk-monitoring) and [London St Thomas' station UKA00583](https://uk-air.defra.gov.uk/networks/site-info?uka_id=UKA00583)
- [UK-AIR: UV data access](https://uk-air.defra.gov.uk/data/uv-data) and [UV graph configuration](https://uk-air.defra.gov.uk/uv-data/uv-graph-data/data/UVsettings.json)
- [NASA CMR: OMI OMUVBd v003 metadata](https://cmr.earthdata.nasa.gov/search/collections.umm_json?short_name=OMUVBd&provider=GES_DISC&version=003) and [NASA product page](https://disc.gsfc.nasa.gov/datacollection/OMUVBd_003.html)
- [CAMS global atmospheric-composition forecasts](https://ads.atmosphere.copernicus.eu/datasets/cams-global-atmospheric-composition-forecasts?tab=overview) and [CAMS EAC4 reanalysis](https://ads.atmosphere.copernicus.eu/datasets/cams-global-reanalysis-eac4?tab=overview)
- [Met Office MIDAS Open hourly weather catalogue](https://catalogue.ceda.ac.uk/uuid/d04207b551674c07801b7d4e6d883e50) and [hourly rainfall catalogue](https://catalogue.ceda.ac.uk/uuid/40577fca24d1483eb1fc9d6d6648e465)
- [MIDAS St James's Park weather index](https://data.ceda.ac.uk/badc/ukmo-midas-open/data/uk-hourly-weather-obs/dataset-version-202607/greater-london/00697_london-st-jamess-park/qc-version-1/)
- [UK-AIR ozone cross-section notice](https://www.bipm.org/en/-/2023-09-15-ozone-cross-section)
- [Open-Meteo Previous Runs API documentation](https://open-meteo.com/en/docs/previous-runs-api)
- Approved [ERA5 canonical dataset](../../data/historical/weather/london_era5_hourly_2023_2025.csv) and preserved AURN evidence in [aurn_full_period_validation.json](./aurn_full_period_validation.json).

## Step 3B.7 — Forecast objective reconciliation amendment (2026-11-10)

This dated amendment records the approved Option B objective: **the primary supervised relationship is information available at UTC time `t` -> the observation valid at exactly `t+24h`**. The requirement to predict each metric 24 hours ahead does not require 24 primary outputs at `t+1..t+24`. The earlier Step 3B.5 complete-horizon wording and Step 3B.6 statements calling exact-lead precipitation candidates unselected are historical; this amendment supersedes those horizon interpretations without deleting their evidence or changing the Step 3B.2 ERA5 source approvals.

### Independently verified canonical ERA5 coverage

The unchanged [canonical ERA5 CSV](../../data/historical/weather/london_era5_hourly_2023_2025.csv) was read end-to-end. Its SHA-256 is `e6c1fff9ba7c0e3eda678987513fffcb36ae60ee333d43dfab34c8876caddd3f`. The file has 26,304 unique, strictly ordered, continuous hourly UTC timestamps from 2023-01-01 00:00 through 2025-12-31 23:00 UTC. Each of the five ERA5 variables has zero missing, non-numeric or non-finite source values. For primary alignment, source row `i` maps to target row `i+24`; 26,280 labeled origins run from 2023-01-01 00:00 through 2025-12-30 23:00 UTC. The final 24 source timestamps (2025-12-31 00:00 through 23:00 UTC) have no in-file `t+24h` target and remain forecast-only origins.

| Primary target ID | Definition at exactly `t+24h` | Unit / task | Valid targets and independently calculated summary |
|---|---|---|---|
| `temperature_at_t_plus_24h` | ERA5 2 m temperature at `t+24h` | °C / regression | 26,280; 0 missing; min -4.7, max 32.3, mean 12.0076598, median 11.8. |
| `precipitation_amount_at_t_plus_24h` | ERA5 hourly precipitation at `t+24h` | mm / regression | 26,280; 0 missing; min 0, max 6.9, sum 2,197.6, mean 0.0836225, median 0; 21,240 zero and 5,040 positive. |
| `rain_probability_at_t_plus_24h` | Event `1[P(t+24h) >= 0.1 mm]`; model predicts probability | 0-1 / binary classification | 26,280; 5,040 positive and 21,240 negative (19.1781%). |
| `relative_humidity_at_t_plus_24h` | ERA5 2 m relative humidity at `t+24h` | % / regression | 26,280; 0 missing; min 30, max 100, mean 79.8815449, median 84. |
| `wind_speed_at_t_plus_24h` | ERA5 10 m wind speed at `t+24h` | km/h / regression | 26,280; 0 missing; min 0.2, max 48.8, mean 14.5332801, median 13.6. |
| `wind_direction_at_t_plus_24h` | ERA5 10 m wind direction at `t+24h` | degrees clockwise from north / circular target | 26,280; 0 missing; values range 1-360°. |

These are ERA5 reanalysis targets, not direct station measurements. Source approvals are unchanged. Wind direction must be evaluated circularly rather than with ordinary absolute degree error across 0/360.

### Approved additional precipitation targets retained

The two definitions approved on 2026-11-10 remain distinct additional outputs; neither replaces the primary exact-lead target:

**Precipitation temporal convention:** Each ERA5 precipitation value at timestamp `t` represents accumulated water during the preceding hour, interval `(t-1h, t]`. This convention is documented in the [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api).

Consequently:
- Precipitation at `t+24h` represents accumulation during `(t+23h, t+24h]` — the final hour of the 24-hour forecast window.
- The sum `P[t+1] through P[t+24]` represents total accumulation during `(t, t+24h]` — the entire forecast window.

Target definitions:

1. **`accumulated_amount_next_24h`** — `sum(P[t+h])` for `h=1..24`, inclusive, in mm; regression. Independently verified: 26,280 origins, 10,160 zero and 16,120 positive; mean 2.0097336377 mm, median 0.3 mm, maximum 27.9 mm.
2. **`probability_any_wet_hour_next_24h`** — event `1[any P[t+h] >= 0.1 mm for h=1..24]`, otherwise 0; the model predicts probability. Independently verified: 26,280 origins, 16,120 positive and 10,160 negative (61.3394%).

The exact-lead rain event is the single observation at `t+24h` (5,040/26,280 positive, 19.1781%); the additional event spans `t+1h..t+24h` (16,120/26,280 positive, 61.3394%). For the latter, both target-generation definitions require the complete 24-hour future window. Exclude an origin without an in-file `t+24h` target or with a missing, invalid, non-finite, duplicated, off-grid or incomplete required value. Never partially sum, treat a missing value as dry, interpolate or fill. No target labels were saved or added to the canonical file.

### Evaluation and leakage safeguards

- Use chronological splits, never random splits. Report MAE, RMSE and R² for regression; Brier score, log loss, calibration/reliability, precision-recall and ROC-AUC for probability predictions.
- Compare primary exact-`t+24h` predictions with persistence using the observation available at origin `t`. Evaluate the two additional rainfall targets separately from exact-lead outcomes.
- Use circular/angular direction errors. Purge/embargo 24 hours at chronological partition boundaries for overlapping next-24-hour rainfall windows. Never use observations after `t` as features.
- These are evaluation recommendations only; no training or evaluation was run.

### Reconciled status

AQI, UV, MIDAS and AURN remain unresolved as previously documented. Daily Greater London DAQI does not create an hourly exact-`t+24h` target and must not be repeated across hours. UV is not approved; ERA5 downward UV radiation is not UVI. MIDAS full-period files/fields/QC remain unverified. AURN remains pollutant-specific with station and coverage limitations and is not a complete independent AQI target.

The complete machine-readable amendment and figures are in [step_3b6_decision_closure.json](./step_3b6_decision_closure.json). This work changed documentation only: target outcomes were calculated in memory solely for audit verification, but no training-label dataset was assembled or persisted. No canonical ERA5, metadata, raw AURN file, source data or production pipeline was modified; no feature engineering, historical dataset assembly, model training or Hopsworks integration was started.
