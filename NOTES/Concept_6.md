# Concept 6: Multi-Family Ensembling & Historical Autumn Regime Audit

## 1. Objective & Hypothesis
* **Hypothesis:** Combining distinct gradient boosting architectures—Leaf-wise LightGBM, Depth-wise XGBoost (`max_depth=4`), and Symmetric CatBoost (`depth=4`)—on `feat_44` will reduce variance and improve 31-day validation RMSE below `10.18552`.

## 2. Model Family CV Comparison (`Aug 24 – Sep 23, 2024`)
| Model Architecture | Local CV RMSE | Delta vs. Concept 3B |
| :--- | :---: | :---: |
| LightGBM (`max_depth=5`, `num_leaves=15`) | `10.18552` | Baseline (`0.00000`) |
| **XGBoost (`max_depth=4`, `min_child_weight=60`)** | **`10.16515`** | **`-0.02037` (New CV Best)** |
| CatBoost (`depth=4`, `l2_leaf_reg=15`) | `10.28797` | `+0.10245` |

## 3. Prior-Year Autumn Regime Discovery (`Oct 2023` vs. `Aug–Sep 2024`)
Auditing the exact prior-year test calendar window (`Sep 24 – Oct 24, 2023`) revealed a sharp seasonal regime shift in Kalam:
* **Late Summer (`Aug 24 – Sep 23, 2024`):** Mean = `5.135 kWh/day`, Max = `110.86 kWh`, Zero-kWh Days = **`9.7%`**.
* **Autumn (`Sep 24 – Oct 24, 2023`):** Mean = `0.099 kWh/day`, Max = `8.68 kWh`, Zero-kWh Days = **`64.1%`**.

## 4. Decision
* Adopted a **`0.65 XGBoost + 0.35 LightGBM`** residual ensemble as our core model family.
* Identified that predicting summer-level loads (`~6.03 kWh` mean) across freezing October weather would overpredict consumption, motivating our hydrological cold-damping iterations in Concept 7.