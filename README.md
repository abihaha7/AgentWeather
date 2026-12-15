# AgentWeather

AgentWeather is a weather-data and forecasting project.

## Project structure

- `config/` — application settings and thresholds
- `data/` — raw, processed, and backfill data
- `src/` — application packages
- `tests/` — automated tests
- `reports/` — generated reports
- `dashboard/` — dashboard application

## Architecture decisions

### Forecast horizon

The primary supervised forecasting objective is one exact 24-hour-ahead
prediction: features available at UTC time `t` predict the observation valid
at exactly `t+24h`. The newest 24 observation hours have no target yet and are
forecast-only origins. This is not a requirement to issue 24 primary outputs
for `t+1` through `t+24`.

Precipitation also has two separately approved additional outputs: accumulated
precipitation across `t+1h` through `t+24h`, and the probability of at least one
hour with precipitation `>=0.1 mm` in that window. These do not replace the
exact-`t+24h` precipitation amount and rain-probability targets. In particular,
the exact-lead event is precipitation at `t+24h >=0.1 mm`; it is not the
next-24-hour any-wet event.

Keep forecast origin and target valid time explicit, use UTC for alignment,
and never use observations after `t` as features. Evaluate primary exact-lead
targets separately from the additional rainfall outputs. Identify the
reference source and data kind for every evaluation; model forecasts or
reanalysis must not be presented as independent ground observations. Target
coverage and unresolved AQI/UV definitions are documented in the
[target/source coverage matrix](reports/source_availability/target_source_coverage_matrix.md).

The project specification defines six forecast categories: AQI, temperature,
precipitation, humidity, UV, and wind. Precipitation includes amount and rain
probability; wind includes speed and direction. Where a category has multiple
numeric fields, results will remain identifiable and evaluable per field.

### Model promotion

Training a candidate model does not automatically replace the production
champion. Promotion requires the candidate to outperform the current champion
under the following evaluation protocol:

- Evaluate the six forecast categories separately. Report precipitation
  amount and rain probability separately, as well as wind speed and direction.
- Report RMSE, MAE, and R². Use MAE as the recommended primary promotion
  metric, RMSE as a large-error safeguard, and R² as a supplementary
  diagnostic.
- Evaluate wind direction with circular error calculations and rain
  probability with a probability-sensitive metric such as Brier Score.
- Use chronological, time-based training, validation, and test splits. Do not
  randomly shuffle time-series data.
- Compare models on the same validation timestamps and forecast horizons, and
  compare each candidate with a naive persistence baseline using the
  corresponding value from 24 hours earlier.
- Use rolling-origin evaluation where practical. Keep the final test period
  untouched until final model selection and reporting.

The numerical improvement threshold, validation-window duration, and
acceptable regression limits will be set after the statistical, classical ML,
deep learning, and naive baselines have been evaluated. Until then, a candidate
must show measurable improvement on the agreed primary validation metric
without unacceptable regressions in other metrics or categories; promotion
also requires review of stability and performance across all six categories.
If it does not meet the eventual acceptance criteria, the current champion
remains active. Record evaluation results, model versions, and promotion
decisions in the Model Registry.

### Agent workflow

The system will use a conditional LangGraph workflow, not four disconnected
chatbots:

1. Ingest hourly weather and air-quality data.
2. Engineer features and write them to the feature store.
3. Run a Forecast Agent to produce the six forecast categories.
4. Run an Alert Agent to check hazards and generate alerts.
5. Run a Drift Agent to monitor data and model drift.
6. Route conditionally from drift monitoring to training when drift warrants
   it; any resulting candidate remains subject to the model promotion criteria
   above.
7. After every successful Alert Agent assessment, generate a public-facing
   weather report, whether or not alerts were raised. Generate the daily report
   after the daily forecast and alert assessment, and an updated report when a
   newly assessed alert is created. If drift-triggered retraining updates a
   forecast, report on it only after that forecast has passed through alert
   assessment. A no-alert report covers all six forecast categories and says
   explicitly that no configured hazard thresholds were triggered.
8. Persist forecasts and execution records to the forecast ledger and logs, for
   monitoring and dashboard use. Timestamp reports and record them in the
   Forecast Ledger or report history; avoid duplicates for the same forecast
   run and alert event. Do not publish incomplete reports. Record report
   failures, and use a clearly labelled fallback only when sufficient
   validated forecast information is available.

## Step 2: Hourly data ingestion

The initial ingestion uses the Open-Meteo Weather Forecast and Air Quality
APIs for the configured location (London by default). Configuration lives in
`config/settings.py`; optional location overrides belong in a local `.env`
copied from `.env.example`. The APIs used here do not require API keys.

The client requests two forecast days in UTC and metric weather units. The
normalizer validates timestamps and numeric values, outer-joins weather and
air-quality records, and adds a `Europe/London` display timestamp. Missing
fields stay missing and are reported; ingestion does not impute observations.
Each row records the run ID, ingestion time, location, source, and `forecast`
data kind. These API forecast values are not independent station or monitor
observations.

Each run saves the unmodified API response payloads and request metadata under
`data/raw/`, appends normalized records to
`data/processed/<city>_hourly_snapshots.csv`, and refreshes
`data/processed/latest_<city>_snapshot.csv` (`london` by default). If one API
fails, the other source is retained and the unavailable fields remain missing.
If both fail, the failure is logged and the run raises an error rather than
reporting success. A pre-existing snapshot with a different schema is
preserved and causes an explicit error instead of being overwritten.

`config/thresholds.yaml` currently contains an empty threshold map because
hazard thresholds have not been agreed. Consequently, this ingestion stage
does not generate hazard alerts.

### Setup and commands (PowerShell)

From the project directory:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py
```

The `.env` file is optional when using the London defaults. Keep real
credentials out of Git; do not put secrets in `.env.example`.

### Historical weather dataset (approved ERA5 source)

The project uses the Open-Meteo Historical Weather API with `models=era5`
as the primary historical weather source for London, United Kingdom.

ERA5 is a gridded reanalysis product rather than a direct station observation,
so it is appropriate for historical model training but not treated as a
London monitor measurement. We selected it for the approved 2023-2025 window
because the full-period validation showed complete hourly coverage and no
missing or invalid values for the five required weather variables.

Approved variables and units:

- `temperature_2m` — °C
- `precipitation` — mm
- `relative_humidity_2m` — %
- `wind_speed_10m` — km/h
- `wind_direction_10m` — degrees

The canonical historical weather extract is stored at:

- `data/historical/weather/london_era5_hourly_2023_2025.csv`
- `data/historical/weather/london_era5_hourly_2023_2025.metadata.json`

This dataset covers 2023-01-01 through 2025-12-31 in UTC and remains strictly
separate from the live forecast ingestion pipeline. Reanalysis data remains
subject to known limitations: it is modelled, gridded, and not a direct
station measurement; therefore it is suitable for historical feature generation
and model training under the project’s source-approval rules, but it must be
labelled as reanalysis throughout reporting and evaluation.

### Step 2 status

- Implemented: API client with transient retries and timeout; UTC hourly
  normalization; validation and outer merge; raw response preservation;
  append-only snapshots and latest snapshot; logging; missing-value reporting;
  offline unit tests.
- Not yet implemented: automated hourly scheduling, historical backfill,
  feature engineering, or the later forecasting and agent workflow.
- Live-verified in the current environment: both APIs responded; 48 hourly
  rows were saved with all expected fields present, zero missing values, UTC
  and London timestamps aligned, and raw responses preserved. This live run
  does not verify automated hourly scheduling or historical backfill.

Before public or commercial deployment, retain the required source attribution
and review the [Open-Meteo terms of use](https://open-meteo.com/en/terms).

## Phase 1 — Historical forecasting dataset

The historical builder combines the approved ERA5 canonical file with the
official CAMS Europe grid cell `(215,248)` for 2023–2024.

```powershell
.\.venv\Scripts\python.exe scripts\build_historical_forecast_dataset.py
.\.venv\Scripts\python.exe -m unittest tests.test_epa_aqi tests.test_historical_forecast_dataset -v
```

Outputs:

- `data/historical/forecasting/london_historical_forecasting_2023_2025.csv`
- `data/historical/forecasting/london_historical_forecasting_2023_2025.metadata.json`
- `reports/historical_dataset_coverage.md`
- `reports/historical_dataset_coverage.json`

The output is a historical feature-and-target dataset. It is not a model,
agent, forecast service, dashboard, or live ingestion change.

### Sources and provenance

- ERA5 remains the approved gridded weather/reanalysis source for 2023–2025.
- CAMS official-cell concentrations cover 2023–2024 only.
- 2025 CAMS pollutant fields remain missing.
- CAMS–AURN validation-pair files, AURN observations, neighbouring CAMS cells,
  CLL2, MY1, and other monitoring stations are not included in the main
  historical training dataset.

### AQI

The main AQI fields are named `epa_aqi_estimate` and related sub-index fields
because they are estimates derived from CAMS reanalysis, not measured,
official-station, or certified AQI observations.

The implementation uses:

- PM2.5: 12-hour NowCast, with at least 9 finite observations.
- PM10: project-defined trailing 24-hour mean, with at least 18 finite
  observations.
- O3: maximum eligible complete 8-hour mean, plus the explicitly documented
  high-concentration 1-hour pathway.
- SO2: latest valid 1-hour concentration below AQI 200; calendar UTC
  24-hour block average for the 201+ pathway.
- NO2: latest valid 1-hour concentration.

Missing concentrations are never replaced by zero or imputed. EPA truncation,
breakpoint interpolation, rounding, and available-sub-index composite logic
are implemented in `src/features/epa_aqi.py`.

### Missing UV

The historical `uv_index` and `target_uv_index_t24` fields remain missing.
`uv_source_status` is
`unavailable_pending_approved_historical_source`. This is an unresolved source
limitation, not permission to substitute archived forecasts, radiation,
satellite retrievals, or Reading observations.

### Targets and leakage

At origin `t`, exact t+24 weather/AQI targets come from source timestamp
`t+24h`. The accumulated precipitation target sums `t+1h` through `t+24h`.
The rain indicator is `1` when any hour in that window has precipitation
greater than or equal to 0.1 mm; it is not a predicted probability.

Rolling and change features use observations through origin `t` only. The final
24 timestamps in 2025 are retained as forecast-only rows and have no target.
