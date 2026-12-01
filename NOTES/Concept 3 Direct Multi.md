## Concept 3: Direct Multi-Horizon Framing & Residual Target Boosting

### 1. Core Idea
- **Why Direct Cutoff Framing?** In a 31-day future forecast (`Sep 24 – Oct 24`), telemetry lags like `yesterday_kwh` do not exist past Day 1. Instead, every training window freezes user and pole statistics strictly at a cutoff date $t_0$ (`7d`, `14d`, `30d` lookbacks) and pairs them with known future weather features across $[t_0 + 1, t_0 + 31]$.
- **Why Residual Boosting (`daily_kwh - kwh_mean_30d`)?** Users span wide consumption scales (single-phase residential vs. three-phase commercial). Predicting the residual against the user's 30-day baseline preserves exact user scale and lets gradient boosted trees focus purely on weather, trend, and outage adjustments.
- **Why Active-Regime Filtering?** Training only on rolling cutoffs inside the active summer 2024 grid regime (`kwh_mean_30d > 0`) prevents dead pre-activation months (Jan–Jun 2024) from biasing predictions toward zero.

### 2. Local CV Progression (31-Day Holdout: `2024-08-24` to `2024-09-23`)
- Baseline (User 30-day mean): `10.91206`
- Concept 3A (Raw LightGBM across mixed dead/active windows): `11.49527`
- **Concept 3B (Residual LightGBM on active windows, regularized):** **`10.18552`** (`-0.72654` vs. benchmark)
