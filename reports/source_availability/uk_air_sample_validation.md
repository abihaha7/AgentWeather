# Step 3A.4 — UK-AIR sample validation for London Bloomsbury

## Objective

Validate a small official AURN sample for London Bloomsbury and check whether a historical daily DAQI target is available without downloading the full 2023-2025 period.

## Official retrieval method that worked

The official route that produced usable sample data was the legacy UK-AIR Data Selector, not a full bulk export route.

- Source: https://uk-air.defra.gov.uk/data/data_selector
- Station: London Bloomsbury (AURN site code CLL2, UK-AIR ID UKA00211)
- Result: one-day historical hourly HTML views were successfully returned for the three requested dates.
- Important limitation: this was a small-sample validation and not a full historical backfill.

The page itself warns that unverified (provisional) data should be treated cautiously, especially SO2. The Data Selector is therefore a valid retrieval route for sample inspection, but it is not proof of a complete 2023-2025 historical dataset.

## Station and source evidence

Official station metadata confirms:

- Name: London Bloomsbury
- UK-AIR ID: UKA00211
- AURN site code: CLL2
- Coordinates: 51.522290, -0.125889
- Environment: Urban Background
- Pollutants listed: O3, NO, NO2, NOx as NO2, SO2, PM10 hourly, PM2.5 hourly, plus modelled wind and temperature fields
- Carbon monoxide ended on 2012-07-16, so it is not a valid 2023-2025 candidate for this project

## Saved sample files

- `data/raw/uk_air_samples/CLL2_AURN_hourly_2023-06-15.html`
- `data/raw/uk_air_samples/CLL2_AURN_hourly_2024-06-15.html`
- `data/raw/uk_air_samples/CLL2_AURN_hourly_2025-06-15.html`

## Sample validation results

All three pages reported 24 hourly rows and a GMT hour-ending convention (`01:00:00` through `24:00:00`). The official page defines `V` as verified, `P` as preliminary/provisional, and `N` as not verified.

### 2023-06-15

| Pollutant | Units | Records | Missing | Quality flags |
|---|---|---:|---:|---|
| O3 | µg/m³ | 24 | 0 | 24 `V` |
| NO2 | µg/m³ | 24 | 0 | 24 `V` |
| SO2 | µg/m³ | 24 | 0 | 24 `V` |
| PM10 | µg/m³ | 24 | 0 | 24 `V` |
| PM2.5 | µg/m³ | 24 | 0 | 24 `V` |

### 2024-06-15

| Pollutant | Units | Records | Missing | Quality flags |
|---|---|---:|---:|---|
| O3 | µg/m³ | 24 | 0 | 24 `V` |
| NO2 | µg/m³ | 24 | 0 | 24 `V` |
| SO2 | µg/m³ | 23 | 1 | 23 `V`, 1 missing |
| PM10 | µg/m³ | 24 | 0 | 24 `V` |
| PM2.5 | µg/m³ | 24 | 0 | 24 `V` |

### 2025-06-15

| Pollutant | Units | Records | Missing | Quality flags |
|---|---|---:|---:|---|
| O3 | µg/m³ | 24 | 0 | 24 `V` |
| NO2 | µg/m³ | 24 | 0 | 24 `V` |
| SO2 | µg/m³ | 0 | 24 | 24 missing |
| PM10 | µg/m³ | 24 | 0 | 24 `V` |
| PM2.5 | µg/m³ | 24 | 0 | 24 `V` |

## Availability and data-status evidence

The official `Data Availability` and `flat_files` pages confirm that year-level site files exist for CLL2 in 2023, 2024 and 2025.

- Availability page: https://uk-air.defra.gov.uk/data/data-availability
- Flat files page: https://uk-air.defra.gov.uk/data/flat_files?site_id=CLL2

This is useful evidence that the site is still served in annual file listings, but it does not prove that every pollutant-hour is complete, available, or ratified across the full 2023-2025 period.

## DAQI evidence

A daily Greater London DAQI was retrieved from the official DAQI regional page for the same dates.

| Date | DAQI value | Category |
|---|---:|---|
| 2023-06-15 | 6 | Moderate |
| 2024-06-15 | 3 | Low |
| 2025-06-15 | 3 | Low |

This confirms that a daily regional DAQI exists for the same period, but it is a regional daily index, not an hourly station-level AQI target.

## Assessment and next step

The samples show that the official AURN data route is viable for small historical sample retrieval, but the evidence is not yet sufficient to approve a three-year hourly AQI backfill.

### Current conclusion

- Official retrieval method: worked for sample retrieval.
- Sample files: successfully retrieved for the three requested dates.
- Pollutants present: O3, NO2, SO2, PM10, PM2.5 were represented in the sample HTML.
- Data status: verified/ratified for the majority of the sample values; SO2 was missing in one 2024 hour and all 2025 hours.
- Coverage check: year-level site files are present, but full 2023-2025 completeness and ratification remain unproven.
- Historical DAQI: retrievable at daily regional resolution, but not as an hourly official target.

### Recommended next step

Do not approve a full AURN hourly AQI backfill from this evidence alone. If the project needs a pollutant target, require explicit completeness and ratification checks across the full period before promotion. For DAQI, keep it as a separate daily regional target only if the official methodology and coverage are accepted for that specific use case.
