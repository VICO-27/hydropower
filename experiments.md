# Experiments Log

| Date | Who | Idea | CV Score | Notes |
|---|---|---|---|---|
| 2026-12-01 | Vico | Baseline (User 30-day mean) | 10.91206 RMSE | 31-day holdout (`2024-08-24` to `2024-09-23`, 6,014 rows across 194 target users); features restricted to `< 2024-08-24`. |
| 2026-12-01 | Vico | Concept 3A (Raw LightGBM across mixed windows) | 11.49527 RMSE | Direct cutoff framing across mixed dead/active rolling windows. |
| 2026-12-01 | Vico | Concept 3B (Residual LightGBM on active windows, regularized) | 10.18552 RMSE | Residual target (`daily_kwh - kwh_mean_30d`) on active windows (`kwh_mean_30d > 0`), `-0.72654` vs. 30-day mean baseline. |
