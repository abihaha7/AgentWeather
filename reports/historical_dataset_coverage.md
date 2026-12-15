# Historical Dataset Coverage Report

- Rows: 26304
- Timestamp range: 2023-01-01T00:00:00+00:00 to 2025-12-31T23:00:00+00:00
- CAMS grid: official `(215,248)` only
- UV: unavailable pending an approved historical London-local source

## Target availability

### 2023
- `target_temperature_t24_c`: 8760
- `target_precipitation_t24_mm`: 8760
- `target_humidity_t24_pct`: 8760
- `target_uv_index_t24`: 0
- `target_wind_speed_t24_kmh`: 8760
- `target_wind_direction_t24_deg`: 8760
- `target_aqi_estimate_t24`: 8760
- `target_precipitation_accumulated_t1_to_t24_mm`: 8760
- `target_rain_any_hour_t1_to_t24`: 8760

### 2024
- `target_temperature_t24_c`: 8784
- `target_precipitation_t24_mm`: 8784
- `target_humidity_t24_pct`: 8784
- `target_uv_index_t24`: 0
- `target_wind_speed_t24_kmh`: 8784
- `target_wind_direction_t24_deg`: 8784
- `target_aqi_estimate_t24`: 8760
- `target_precipitation_accumulated_t1_to_t24_mm`: 8784
- `target_rain_any_hour_t1_to_t24`: 8784

### 2025
- `target_temperature_t24_c`: 8736
- `target_precipitation_t24_mm`: 8736
- `target_humidity_t24_pct`: 8736
- `target_uv_index_t24`: 0
- `target_wind_speed_t24_kmh`: 8736
- `target_wind_direction_t24_deg`: 8736
- `target_aqi_estimate_t24`: 0
- `target_precipitation_accumulated_t1_to_t24_mm`: 8736
- `target_rain_any_hour_t1_to_t24`: 8736

## Forecast-only rows

- 2025-12-31 00:00 UTC through 2025-12-31 23:00 UTC
- No complete exact `t+24h` or next-24-hour precipitation window

## CAMS availability

### 2023
- `cams_pm25_ug_m3`: 8760
- `cams_pm10_ug_m3`: 8760
- `cams_o3_ug_m3`: 8760
- `cams_so2_ug_m3`: 8760
- `cams_no2_ug_m3`: 8760

### 2024
- `cams_pm25_ug_m3`: 8784
- `cams_pm10_ug_m3`: 8784
- `cams_o3_ug_m3`: 8784
- `cams_so2_ug_m3`: 8784
- `cams_no2_ug_m3`: 8784

### 2025
- `cams_pm25_ug_m3`: 0
- `cams_pm10_ug_m3`: 0
- `cams_o3_ug_m3`: 0
- `cams_so2_ug_m3`: 0
- `cams_no2_ug_m3`: 0

## CAMS-derived EPA AQI availability

### 2023
- `epa_pm25_subindex`: 8752
- `epa_pm10_subindex`: 8743
- `epa_o3_subindex`: 8755
- `epa_so2_subindex`: 8760
- `epa_no2_subindex`: 8760
- `epa_aqi_estimate`: 8760

### 2024
- `epa_pm25_subindex`: 8784
- `epa_pm10_subindex`: 8784
- `epa_o3_subindex`: 8784
- `epa_so2_subindex`: 8784
- `epa_no2_subindex`: 8784
- `epa_aqi_estimate`: 8784

### 2025
- `epa_pm25_subindex`: 0
- `epa_pm10_subindex`: 0
- `epa_o3_subindex`: 0
- `epa_so2_subindex`: 0
- `epa_no2_subindex`: 0
- `epa_aqi_estimate`: 0

## Missingness

- `timestamp_utc`: 0 missing (0.0000%)
- `cams_no2_ug_m3`: 8760 missing (33.3029%)
- `cams_pm25_ug_m3`: 8760 missing (33.3029%)
- `cams_pm10_ug_m3`: 8760 missing (33.3029%)
- `cams_o3_ug_m3`: 8760 missing (33.3029%)
- `cams_so2_ug_m3`: 8760 missing (33.3029%)
- `timestamp_london`: 0 missing (0.0000%)
- `location_id`: 0 missing (0.0000%)
- `era5_source_version`: 0 missing (0.0000%)
- `cams_source_version`: 0 missing (0.0000%)
- `cams_grid_row`: 0 missing (0.0000%)
- `cams_grid_column`: 0 missing (0.0000%)
- `era5_temperature_2m_c`: 0 missing (0.0000%)
- `era5_precipitation_mm`: 0 missing (0.0000%)
- `era5_relative_humidity_2m_pct`: 0 missing (0.0000%)
- `era5_wind_speed_10m_kmh`: 0 missing (0.0000%)
- `era5_wind_direction_10m_deg`: 0 missing (0.0000%)
- `hour`: 0 missing (0.0000%)
- `day`: 0 missing (0.0000%)
- `day_of_week`: 0 missing (0.0000%)
- `month`: 0 missing (0.0000%)
- `weekend`: 0 missing (0.0000%)
- `hour_sin`: 0 missing (0.0000%)
- `hour_cos`: 0 missing (0.0000%)
- `day_of_week_sin`: 0 missing (0.0000%)
- `day_of_week_cos`: 0 missing (0.0000%)
- `month_sin`: 0 missing (0.0000%)
- `month_cos`: 0 missing (0.0000%)
- `era5_temperature_2m_c_change_1h`: 1 missing (0.0038%)
- `era5_temperature_2m_c_change_24h`: 24 missing (0.0912%)
- `era5_precipitation_mm_change_1h`: 1 missing (0.0038%)
- `era5_precipitation_mm_change_24h`: 24 missing (0.0912%)
- `era5_relative_humidity_2m_pct_change_1h`: 1 missing (0.0038%)
- `era5_relative_humidity_2m_pct_change_24h`: 24 missing (0.0912%)
- `era5_wind_speed_10m_kmh_change_1h`: 1 missing (0.0038%)
- `era5_wind_speed_10m_kmh_change_24h`: 24 missing (0.0912%)
- `era5_temperature_2m_c_rolling_mean_24h`: 23 missing (0.0874%)
- `era5_temperature_2m_c_rolling_mean_168h`: 167 missing (0.6349%)
- `era5_precipitation_mm_rolling_mean_24h`: 23 missing (0.0874%)
- `era5_precipitation_mm_rolling_mean_168h`: 167 missing (0.6349%)
- `era5_relative_humidity_2m_pct_rolling_mean_24h`: 23 missing (0.0874%)
- `era5_relative_humidity_2m_pct_rolling_mean_168h`: 167 missing (0.6349%)
- `era5_wind_speed_10m_kmh_rolling_mean_24h`: 23 missing (0.0874%)
- `era5_wind_speed_10m_kmh_rolling_mean_168h`: 167 missing (0.6349%)
- `era5_precipitation_mm_rolling_sum_24h`: 23 missing (0.0874%)
- `era5_precipitation_mm_rolling_sum_168h`: 167 missing (0.6349%)
- `cams_pm25_ug_m3_change_1h`: 8761 missing (33.3067%)
- `cams_pm25_ug_m3_rolling_mean_24h`: 8783 missing (33.3904%)
- `cams_pm10_ug_m3_change_1h`: 8761 missing (33.3067%)
- `cams_pm10_ug_m3_rolling_mean_24h`: 8783 missing (33.3904%)
- `cams_o3_ug_m3_change_1h`: 8761 missing (33.3067%)
- `cams_o3_ug_m3_rolling_mean_24h`: 8783 missing (33.3904%)
- `cams_so2_ug_m3_change_1h`: 8761 missing (33.3067%)
- `cams_so2_ug_m3_rolling_mean_24h`: 8783 missing (33.3904%)
- `cams_no2_ug_m3_change_1h`: 8761 missing (33.3067%)
- `cams_no2_ug_m3_rolling_mean_24h`: 8783 missing (33.3904%)
- `wind_direction_sin`: 0 missing (0.0000%)
- `wind_direction_cos`: 0 missing (0.0000%)
- `uv_index`: 26304 missing (100.0000%)
- `uv_source_status`: 0 missing (0.0000%)
- `target_uv_index_t24`: 26304 missing (100.0000%)
- `epa_pm25_subindex`: 8768 missing (33.3333%)
- `epa_pm10_subindex`: 8777 missing (33.3675%)
- `epa_o3_subindex`: 8765 missing (33.3219%)
- `epa_so2_subindex`: 8760 missing (33.3029%)
- `epa_no2_subindex`: 8760 missing (33.3029%)
- `epa_aqi_estimate_valid_input_count`: 0 missing (0.0000%)
- `epa_aqi_available_subindices`: 0 missing (0.0000%)
- `epa_aqi_estimate`: 8760 missing (33.3029%)
- `epa_aqi_estimate_driving_pollutant`: 8760 missing (33.3029%)
- `epa_aqi_estimate_missing_inputs`: 0 missing (0.0000%)
- `target_temperature_t24_c`: 24 missing (0.0912%)
- `target_precipitation_t24_mm`: 24 missing (0.0912%)
- `target_humidity_t24_pct`: 24 missing (0.0912%)
- `target_wind_speed_t24_kmh`: 24 missing (0.0912%)
- `target_wind_direction_t24_deg`: 24 missing (0.0912%)
- `target_aqi_estimate_t24`: 8784 missing (33.3942%)
- `target_precipitation_accumulated_t1_to_t24_mm`: 24 missing (0.0912%)
- `target_rain_any_hour_t1_to_t24`: 24 missing (0.0912%)
