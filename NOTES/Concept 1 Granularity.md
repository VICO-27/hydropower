## Concept 1: Granularity Alignment (5-Minute Telemetry & Hourly Climate -> Daily Panel)

### 1. Core Idea
- **Why Aggregate?** Raw telemetry (`Data.csv`) contains 39,147,559 rows sampled every 5 minutes (288 intervals/day), whereas the competition evaluates **daily total energy (`daily_kwh`)** over a 31-day future window (`2024-09-24` to `2024-10-24`).
- **Incremental Energy Physics:** Audit confirmed `kwh` is incremental per 5-minute interval ($\text{kWh} = V \cdot I \cdot \text{PF} / 1000 \times 5/60$), so daily consumption equals `SUM(kwh)`.
- **Why Keep Reference Users (`is_test_user = 0`)?** Out of 585 total user time series across 39 poles, 194 are target test users and 391 are reference users. Keeping reference users during aggregation preserves pole-level outage signals (`zero_volt_intervals`) across shared transformers.
- **Climate Alignment:** Hourly weather (`Kalam Climate Data.xlsx`, 12,228 rows covering both train and test dates) is aggregated to daily min/mean/max temperature, dewpoint, resultant wind speed ($\sqrt{u^2 + v^2}$), total precipitation, snowfall, and snow cover.

### 2. Implementation Summary
- Streamed `Data.csv` via **DuckDB** (`GROUP BY Source, CAST(date_time AS DATE)`) to compute `daily_kwh`, `active_intervals`, `zero_volt_intervals`, `mean_voltage`, `mean_current`, `mean_pf`, `device_id`, and `phase` (`red`/`blue`/`yellow`).
- Materialized `daily_telemetry.parquet` and `daily_climate.parquet` into Google Drive (`MyDrive/hydropower_data/processed/`) so downstream notebooks load in <1 second without re-parsing the 2+ GB raw CSV.
