# StitchTrack Machine Learning Layer

This directory contains standalone schemas, training pipelines, evaluation scripts, and persisted model artifacts for StitchTrack's production task duration estimation.

## Key Design Principles
1. **No Data Leakage**: Only pre-execution features known at scheduling time (`garment_category`, `task_type`, `complexity_tier`, `quantity`, `machine_type`, `required_capability`, `worker_skill_band`) are used.
2. **Chronological Validation**: Models are evaluated with an 80/20 time-ordered holdout split using MAE, RMSE, and R2.
3. **Cold-Start Integrity**: Until sufficient genuine production history exists (`ML_MIN_TRAINING_SAMPLES`), StitchTrack uses a transparent deterministic baseline estimator (`baseline-v1`) and labels estimates clearly as `baseline`.
4. **Synthetic Demo Isolation**: Any demonstration records used for local experimentation are explicitly tagged `data_source="synthetic_demo"` and never mislabelled as genuine production history.

## Usage (from `apps/api` virtualenv)
```powershell
python ..\..\ml\training\train.py --include-synthetic-demo
python ..\..\ml\evaluation\evaluate.py
```
