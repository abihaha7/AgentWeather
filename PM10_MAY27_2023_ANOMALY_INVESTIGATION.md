# PM10 Anomaly Investigation — 27 May 2023

## 1. Purpose

Investigate the unusually high CAMS–AURN PM10 difference recorded at London Bloomsbury (CLL2) on 27 May 2023.

The investigation checks:
- Original AURN source record and ratification status.
- Timestamp conversion.
- Adjacent hourly measurements.
- Independent AURN station measurements.
- Other pollutant measurements at the same station and hour.

## 2. Anomalous Observation

| Field | Value |
|---|---|
| Date | 27 May 2023 |
| CAMS comparison timestamp | 05:00 UTC |
| AURN source hour-ending time | 06:00 |
| AURN station | Bloomsbury (CLL2) |
| AURN PM10 | 162.475 µg/m³ |
| CAMS PM10 | 15.474 µg/m³ |
| CAMS minus AURN error | -147.001 µg/m³ |
| AURN status | R (ratified) |
| AURN measurement method | FIDAS |

## 3. Original Source Verification

Source file:

`data/raw/uk_air_historical/CLL2_2023_hourly_site.csv`

The original record confirms:
- PM10 = 162.475 µg/m³
- Status = R
- Unit/method label = ugm-3 (FIDAS)

The AURN source uses hour-ending timestamps. Therefore, the source record ending at 06:00 correctly maps to 05:00 UTC under the project's established hour-ending-to-hour-start convention.

No timestamp correction was made.

## 4. Adjacent Bloomsbury Measurements

| Source hour-ending time | PM10 (µg/m³) | PM2.5 (µg/m³) |
|---|---:|---:|
| 03:00 | 15.975 | 10.495 |
| 04:00 | 16.175 | 10.613 |
| 05:00 | 15.750 | 10.472 |
| 06:00 | 162.475 | 28.043 |
| 07:00 | 16.925 | 9.953 |
| 08:00 | 17.675 | 10.118 |

The PM10 observation is a sharp one-hour spike. PM2.5 also rises at the same hour, but by a much smaller amount. Both return close to their earlier levels in the following hour.

## 5. Independent AURN Station Comparison

The corresponding source hour-ending measurements on 27 May 2023 were:

| Station | PM10 (µg/m³) | PM2.5 (µg/m³) | Status |
|---|---:|---:|---|
| Bloomsbury (CLL2) | 162.475 | 28.043 | R |
| Camden Kerbside (CA1) | 27.054 | 13.0 | R |
| Marylebone Road (MY1) | 22.223 | 13.0 | R |

The two independent stations do not corroborate a comparable PM10 spike. Their PM2.5 readings are also substantially lower than Bloomsbury's reading at that hour.

This suggests a station-specific particulate episode or a station-specific measurement issue. The available evidence does not establish which explanation is correct.

## 6. Other Bloomsbury Pollutants

At the same source hour-ending time (06:00), Bloomsbury recorded:

| Pollutant | Concentration (µg/m³) | Status |
|---|---:|---|
| PM10 | 162.475 | R |
| PM2.5 | 28.043 | R |
| Nitric oxide (NO) | 0.66846 | R |
| Nitrogen dioxide (NO2) | 11.28525 | R |
| Nitrogen oxides as NO2 | 12.3102 | R |
| Ozone (O3) | 50.39143 | R |
| Sulphur dioxide (SO2) | 0.53085 | R |

There is no comparable extreme increase in the other listed pollutants.

## 7. Investigation Conclusion

**Classification:** Ratified, single-hour, station-specific particulate spike; not corroborated by the two comparison stations; cause undetermined.

The observation is unusual and deserves source-quality review. However, its ratified status and the available cross-station comparisons do not prove that it is invalid or that an instrument fault occurred.

A localized coarse-particle event cannot be ruled out.

## 8. Data-Handling Decision

The following decisions apply to the AgentWeather PM10 validation dataset:

1. Preserve the original AURN value of 162.475 µg/m³.
2. Preserve the original ratified status R.
3. Retain the established 05:00 UTC comparison timestamp.
4. Preserve the CAMS value of 15.474 µg/m³.
5. Retain the observation in the validation and alignment calculations.
6. Do not delete, cap, replace, or impute the observation.
7. Flag it for source-quality review and disclose it when interpreting May validation metrics.
8. Do not apply an artificial timestamp shift.

## 9. Investigation Scope and Limitations

This investigation used the available original 2023 AURN records for:
- Bloomsbury (CLL2)
- Camden Kerbside (CA1)
- Marylebone Road (MY1)

The investigation did not establish the physical cause of the spike or independently verify the instrument's operation. Further instrument and site metadata would be required to make that determination.

## 10. Final Status

**May 27, 2023 PM10 anomaly investigation: COMPLETE.**

The observation remains preserved in the source and validation data. No numerical corrections were applied.

