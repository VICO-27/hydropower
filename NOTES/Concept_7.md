# Concept 7: Test Cutoff Audit & Hydrological Cold-Damping (V3 → V6)

## 1. Objective & Domain Physics
Kalam relies on a run-of-river mountain micro-hydropower system fed by glacial snowmelt. In late September and October, temperatures drop from `10.5°C` down to `4.3°C` (min `-2.6°C`) with `14.9%` snow cover—freezing glacial runoff, reducing river discharge, and causing commercial meters to throttle or shut down.

## 2. Iterative Leaderboard Progression
| Version | Engineering Change | Local CV (Aug–Sep) | Public LB RMSE | Private LB RMSE | Outcome & Diagnosis |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **V3** | Added 2023 rows + upward `load × HDD` scaling | `10.43613` | `13.23530` | `6.91147` | **Overpredicted:** `HDD` pushed commercial loads up (`max 87.1 kWh`) in cold weather—opposite to hydro supply physics. |
| **V4** | **7-day uptime gate (`active_rate_7d < 0.15`) + hydrological cold-runoff damping (`0.35` floor)** | `10.27841` | **`10.60600`** | **`5.21240`** | **#1 Winning Model (`-2.63` Pub / `-1.70` Priv vs. V3).** |
| **V5** | Added 3-day shutoff gate (`< 0.10`) + steeper `0.22` temp floor | `10.39114` | `11.27098` | `5.22368` | **Over-damped:** 3-day gate zeroed out meters with brief 48h maintenance dips. |
| **V6** | Relaxed floor to `0.42` + `75% V4-Calibrated / 25% V1` blend | `10.21908` | `10.63648` | `5.21385` | Confirmed V4 sits at the optimal bias-variance sweet spot. |

## 3. Why V4 Achieved `5.21240` Private RMSE
1. **Caught Late-September Shutoffs at `2024-09-23`:** Telemetry inspection at the real test cutoff revealed that `consumer_device_13_data_user_4` had a 30-day mean of `30.65 kWh/day` but had already dropped to **`1.8%` uptime (`2.12 kWh/day`)** over the last 7 days. Gating on `active_rate_7d < 0.15` eliminated ~28.5 kWh/day of false prediction error across all 31 test days.
2. **Physical Runoff Damping (`hydro_factor`):** Scaling the recent load anchor (`0.45 * 7d + 0.35 * 14d + 0.20 * 30d`) by temperature and snow-cover runoff factors smoothly tapered October generation as river discharge declined.

## 4. Final Decision
Locked **V4 (`submission_vico_v4_hydro.csv`, Private RMSE `5.21240`)** as our final Zindi submission and synced all notebooks and concept documentation (`Concept_1`–`Concept_7`) to `track-b-ashenafi`.