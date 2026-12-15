# Step 3A.5 — Full historical coverage audit

## Scope and method

This report audits source availability for the complete 2023-01-01 through 2025-12-31 period using the evidence accumulated in Steps 3A.1 through 3A.4. No full historical download was performed for this audit. The objective is coverage qualification, not backfill or training.

Status labels used below:

- Confirmed available
- Partially confirmed
- Unknown
- Unavailable

## 1) AURN Bloomsbury station (CLL2 / UKA00211)

Official station metadata and the annual flat-file listing confirm that London Bloomsbury is a documented AURN site with pollutant files for 2023, 2024, and 2025. Small-sample HTML retrieval for 2023-06-15, 2024-06-15, and 2025-06-15 confirms that the route works for selected dates and shows mostly verified values. It does not confirm that the full 2023-2025 continuous record is complete or ratified for every pollutant.

### Pollutant coverage by year

| Pollutant | Source availability | Actual completeness | Data quality / ratification | Backfill approval |
|---|---|---|---|---|
| PM2.5 | Confirmed available | Partially confirmed | Partially confirmed | Unknown |
| PM10 | Confirmed available | Partially confirmed | Partially confirmed | Unknown |
| NO2 | Confirmed available | Partially confirmed | Partially confirmed | Unknown |
| O3 | Confirmed available | Partially confirmed | Partially confirmed | Unknown |
| SO2 | Confirmed available | Partially confirmed | Partially confirmed | Unknown |

### Year notes

- 2023: Small sample showed all requested pollutants complete and verified for 2023-06-15.
- 2024: Small sample showed all requested pollutants complete and verified except SO2, which had one missing hour in the sampled table.
- 2025: Small sample showed O3, NO2, PM10, PM2.5 complete and verified, while SO2 was entirely missing in the sampled day table.

### Overall station conclusion

The AURN station is established and the retrieval path is real, but a full historical hourly completion audit is still required before a pollutant series can be approved for historical backfill. The evidence supports a candidate source, not a full approved dataset.

## 2) Greater London DAQI coverage

Official daily DAQI values were retrieved for sample dates, demonstrating the metric exists for the same period.

| Year | Availability | Data completeness | Ratification / quality | Backfill approval |
|---|---|---|---|---|
| 2023 | Confirmed available | Partially confirmed | Unknown | Unknown |
| 2024 | Confirmed available | Partially confirmed | Unknown | Unknown |
| 2025 | Confirmed available | Partially confirmed | Unknown | Unknown |

### Key limitations

- DAQI is a daily regional target, not a station-level hourly AQI target.
- It is not interchangeable with European AQI or with hourly pollutant concentrations.
- No full 2023-2025 daily coverage audit was done here, so the metric remains a candidate target rather than an approved backfill source.

## 3) ERA5 weather coverage

The official historical weather documentation confirms the availability of the required ERA5 variables at the project location. The deeper remaining issue is not discovery of the source, but proving full-period completeness and alignment across the full 2023-2025 period.

| Variable | Source availability | Actual completeness | Data quality / ratification | Backfill approval |
|---|---|---|---|---|
| temperature_2m | Confirmed available | Unknown | Partially confirmed | Unknown |
| precipitation | Confirmed available | Unknown | Partially confirmed | Unknown |
| relative_humidity_2m | Confirmed available | Unknown | Partially confirmed | Unknown |
| wind_speed_10m | Confirmed available | Unknown | Partially confirmed | Unknown |
| wind_direction_10m | Confirmed available | Unknown | Partially confirmed | Unknown |

### Notes

- ERA5 is reanalysis data, not a measured station series.
- The historical weather API route is confirmed for representative dates and is the leading candidate for the weather-target set.
- The key missing fact is a full-period completeness review; the current evidence does not justify full approval for backfill.

## 4) UV Index coverage

The project must keep UV observations, reanalysis, and archived forecast values distinct.

| UV source type | Status | Evidence |
|---|---|---|
| Observed UV measurement | Unavailable | No confirmed London-local historical UV observation series was identified for the project. The Reading UV station is not a London-local source. |
| Reanalysis UV | Unknown | No validated London-local reanalysis source was confirmed. |
| Archived weather forecast UV | Partially confirmed | Some archived forecast requests returned values on sampled dates, but these are forecast values, not observations or reanalysis. |

### Conclusion

No suitable London-local historical UV target is confirmed for full-period use. Archived forecast UV should not be treated as observed truth and should remain separate from any observational target.

## 5) Rain probability evaluation

The project must not use archived forecast precipitation probability as observed rainfall truth. A more defensible target is a derived rain-occurrence target from historical precipitation amounts.

| Candidate event definition | Status | Notes |
|---|---|---|
| precipitation > 0 mm | Partially confirmed | Sensitive to trace precipitation and may overstate rain occurrence |
| precipitation > 0.1 mm | Partially confirmed | More robust than 0 mm for a rain-occurrence definition, but still depends on chosen interval and aggregation |

### Required caution

- Archived forecast probability was missing or unusable in the historical diagnostics.
- No zero-fill or substitution is acceptable.
- The final event target must specify a threshold and interval before any training label is created.

## 6) Final eight-target coverage status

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

## Recommendation for controlled backfill

No target is ready for a full controlled backfill on the evidence gathered so far.

The best candidates for a further limited QA phase, if the project later chooses a pilot, are:

- ERA5 weather variables for temperature, precipitation amount, humidity, wind speed, and wind direction
- London Bloomsbury AURN hourly records for selected pollutants after explicit completeness and ratification checks

The following remain not ready:

- Hourly AQI target
- Full DAQI target without explicit methodology approval for the required forecasting use case
- UV Index target
- Rain probability target based on archived forecast probability

A controlled pilot, if approved later, should be limited to one target at a time and must require documented completeness checks, quality review, and a clear source label before any candidate is promoted.
