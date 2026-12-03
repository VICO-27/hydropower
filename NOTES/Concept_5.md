# Concept 5: Feature Engineering Expansion vs. Pruning Discipline (56 → 44 Features)

## 1. Objective & Hypothesis
* **Hypothesis:** Expanding our 44-feature baseline with 12 new climate derivatives (`temp_ewm3`, `temp_ewm7`, `temp_accel`, `temp_vol_7d`), cyclical calendar encodings (`sin_dow`, `cos_dow`), parsed `user_slot_id`, and pole-peer aggregates (`56` features total) will capture finer weather dynamics and improve CV below `10.18552`.

## 2. Experimental Results (`Aug 24 – Sep 23, 2024` Temporal Holdout)
* **44-Feature Clean Baseline (Residual LightGBM):** **`10.18552` RMSE**
* **56-Feature Expanded Bundle (Residual LightGBM):** **`10.24427` RMSE** (`+0.05875` worse)

## 3. Why It Degraded & Decision
* **Root Cause:** With 12,493 active training rows and `colsample_bytree=0.7`, adding 12 collinear second-derivative weather columns diluted feature subsampling and crowded out our top predictors (`kwh_mean_30d`, `temp_roll7`, `kwh_when_active_30d`) during split selection.
* **Decision:** Enforced strict CV-gated feature selection—**pruned all 12 noisy additions** and locked in the clean **44-feature matrix (`feat_44`)** for multi-family modeling.