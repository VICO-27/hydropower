## Concept 2: Exploratory Time-Series Analysis & Leakage-Free 31-Day Validation

### 1. Core Idea
- **Structural Regime Shift:** Plotting daily mean kWh against `zero_volt_intervals` revealed that most poles were inactive (`288/288` zero-volt intervals) from Jan–Jun 2024 and came online in Jul–Sep 2024. Training or averaging naively over inactive periods severely underpredicts current demand.
- **Calendar Completeness:** Reindexing audit confirmed `0` skipped calendar dates within each user's active span (`2023-06-24` to `2024-09-23`).
- **Leakage-Free Validation Design:** Because the test set forecasts a contiguous 31-day future block (`2024-09-24` to `2024-10-24`) without mid-month meter updates, local CV holds out the final 31 days of training (`2024-08-24` to `2024-09-23`, `6,014 rows` across `194 users`) and restricts all historical user features strictly to dates `< 2024-08-24`.

### 2. Local CV Benchmark Results (RMSE)
- Baseline 0 (All zeros): `13.00996`
- Baseline 1 (User all-time mean): `11.89344`
- **Baseline 2 (User last 30-day mean): `10.91206`** *(Current benchmark to beat)*
- Baseline 3 (User last 14-day mean): `10.96721`
- Baseline 4 (User last 7-day mean): `11.10749`
