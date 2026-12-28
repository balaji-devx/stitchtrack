# StitchTrack Machine Learning Documentation

## 1. Purpose
Predict production task duration in minutes using only features available before execution begins, supplying duration inputs to the OR-Tools scheduling optimiser and order completion estimator.

## 2. Input Features (Zero Data Leakage)
Defined in `apps/api/app/ml/features.py`:
- `garment_category` (categorical)
- `task_type` (categorical, e.g., `cutting`, `stitching`, `finishing`, `quality_inspection`)
- `complexity_tier` (categorical: `low`, `medium`, `high`)
- `quantity` (numeric) and `log_quantity` (`log1p(quantity)`)
- `machine_type` (categorical)
- `required_capability` (categorical)
- `worker_skill_band` (categorical: `junior`, `intermediate`, `senior`, `master`)

Post-execution timestamps, actual interruptions, and sensitive personal worker traits are strictly excluded.

## 3. Cold-Start Baseline Fallback
When fewer than `ML_MIN_TRAINING_SAMPLES` (default `30`) validated records exist or no trained model artifact is present on disk, `app/ml/estimator.py` automatically falls back to `compute_baseline_duration_minutes()` and returns `duration_source = "baseline"`. StitchTrack never labels a baseline estimate as a trained ML prediction.

## 4. Training, Chronological Evaluation & Versioning
`app/ml/trainer.py` (and `ml/training/train.py`):
- Sorts `ProductionTimeRecord` rows chronologically by `recorded_at`.
- Splits 80% train / 20% validation chronologically to prevent future leakage.
- Compares Scikit-learn `RandomForestRegressor`, `GradientBoostingRegressor`, and `Ridge` inside preprocessing pipelines (`OneHotEncoder` + `StandardScaler`).
- Evaluates MAE (minutes), RMSE (minutes), and R2; persists the winning pipeline to `ml/artifacts/<version>.joblib` and logs metadata + limitations in `ml_model_versions` and `model_evaluations`.
- Synthetic demonstration records (`data_source="synthetic_demo"`) are excluded from training by default unless `include_synthetic_demo=True` is explicitly passed.
