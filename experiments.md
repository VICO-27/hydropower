# Experiments Log

| Date | Who | Idea | CV Score | Notes |
|---|---|---|---|---|
| 2026-12-01 | Vico | Baseline (User 30-day mean) | 10.91206 RMSE | 31-day holdout (`2024-08-24` to `2024-09-23`, 6,014 rows across 194 target users); features restricted to `< 2024-08-24`. |
| 2026-12-01 | Vico | Concept 3A (Raw LightGBM across mixed windows) | 11.49527 RMSE | Direct cutoff framing across mixed dead/active rolling windows. |
| 2026-12-01 | Vico | Concept 3B (Residual LightGBM on active windows, regularized) | 10.18552 RMSE | Residual target (`daily_kwh - kwh_mean_30d`) on active windows (`kwh_mean_30d > 0`), `-0.72654` vs. 30-day mean baseline. |
| 2026-12-03 | Vico | Baseline (User 7-day mean, Concept 4) | 11.00008 RMSE | Rejected vs. 30-day mean (`+0.08802`); pre-cutoff feeder outage depressed `kwh_mean_7d` for commercial loads. |
| 2026-12-03 | Vico | Concept 5 (Expanded 56-feature Residual LightGBM) | 10.24427 RMSE | `+0.05875` worse than `feat_44`; collinear climate derivatives pruned back to 44 clean features. |
| 2026-12-03 | Vico | Concept 6 (XGBoost `max_depth=4`, `min_child_weight=60` on `feat_44`) | 10.16515 RMSE | `-0.02037` vs. LightGBM Concept 3B; paired in `0.65 XGBoost + 0.35 LightGBM` ensemble. |
| 2026-12-03 | Vico | Concept 6 (CatBoost `depth=4`, `l2_leaf_reg=15` on `feat_44`) | 10.28797 RMSE | `+0.10245` vs. LightGBM Concept 3B on 31-day holdout. |
| 2026-12-03 | Vico | Concept 7 V3 (2023 rows + upward `load * HDD` scaling) | 10.43613 CV / 13.23530 Pub / 6.91147 Priv | Overpredicted cold October commercial demand (`HDD` pushed loads up against hydro physics). |
| 2026-12-03 | Vico | Concept 7 V4 (7-day uptime gate `< 0.15` + hydrological cold-damping `0.35` floor) | 10.27841 CV / 10.60600 Pub / 5.21240 Priv | Final winning model (`submission_vico_v4_hydro.csv`, `-2.63` Pub / `-1.70` Priv vs. V3). |
| 2026-12-03 | Vico | Concept 7 V5 (3-day shutoff gate `< 0.10` + `0.22` temp floor) | 10.39114 CV / 11.27098 Pub / 5.22368 Priv | Over-damped; 3-day gate zeroed meters with brief 48h maintenance dips. |
| 2026-12-03 | Vico | Concept 7 V6 (`0.42` floor + `75% V4-Calibrated / 25% V1` blend) | 10.21908 CV / 10.63648 Pub / 5.21385 Priv | Confirmed V4 sits at optimal bias-variance sweet spot. |
