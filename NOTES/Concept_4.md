# Concept 4: Error Diagnostics & Pre-Cutoff Recency Audit

## 1. Objective & Hypothesis
After achieving `10.18552` CV RMSE with our Day 1 Residual LightGBM baseline (Concept 3B), we audited where the remaining errors came from.
* **Hypothesis:** Heavy commercial users (`device_2`, `device_18`, `device_32`) ramped up right before the `2024-08-23` validation cutoff, so replacing our 30-day rolling anchor (`kwh_mean_30d`) with a 7-day recency anchor (`kwh_mean_7d`) should lower RMSE.

## 2. Diagnostic Findings
1. **Concentration of Error (Pareto Effect):** Just 10 heavy/three-phase commercial meters generate **~73% of total MSE** across the 194 target users.
2. **Pre-Cutoff Blackout Trap:** Right before `2024-08-23`, a distribution feeder outage temporarily crushed `kwh_mean_7d` for major commercial loads:
   * `consumer_device_32_data_user_19`: `kwh_mean_30d = 13.04 kWh`, `kwh_mean_7d = 3.69 kWh`, actual post-cutoff mean = **`73.10 kWh/day`**.
   * `consumer_device_2_data_user_1`: `kwh_mean_30d = 17.61 kWh`, `kwh_mean_7d = 8.21 kWh`, actual post-cutoff mean = **`74.22 kWh/day`**.
3. **Baseline Comparison on Validation (`Aug 24 – Sep 23, 2024`):**
   * Pure 30-day mean baseline (`kwh_mean_30d`): **`10.91206` RMSE**
   * Pure 7-day mean baseline (`kwh_mean_7d`): **`11.00008` RMSE** (`+0.08802` worse)
4. **Seasonal Climate Cliff Identified:** Validation (`Aug 24 – Sep 23`) averaged `10.50°C` (`0%` snow cover), whereas the test month (`Sep 24 – Oct 24`) drops to `4.30°C` (min `-2.60°C`, `14.9%` snow cover).

## 3. Decision
* **Rejected** `kwh_mean_7d` as a standalone anchor because brief pre-cutoff maintenance blackouts distort short windows.
* **Retained** `kwh_mean_30d` paired with `kwh_when_active` features (which divide consumption by active uptime intervals) so trees see true active load capacity.
