from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ValidationDomainError
from app.core.timezone import utc_now
from app.ml.features import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES, TARGET_COLUMN, records_to_dataframe
from app.models.optimisation import MLModelVersion, ModelEvaluation
from app.models.production import ProductionTimeRecord


def validate_training_dataframe(df: pd.DataFrame, min_samples: int = 30) -> None:
    """Validate dataset completeness, schema, and positive target values."""
    if len(df) < min_samples:
        raise ValidationDomainError(
            f"Insufficient historical records ({len(df)}) for ML training; minimum required is {min_samples}."
        )
    missing_cols = [c for c in FEATURE_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValidationDomainError(f"Training dataset missing required columns: {missing_cols}")
    if df[FEATURE_COLUMNS + [TARGET_COLUMN]].isna().any().any():
        raise ValidationDomainError("Training dataset contains missing values")
    if (df[TARGET_COLUMN] <= 0).any():
        raise ValidationDomainError("Actual duration must be strictly positive")
    if (df["quantity"] <= 0).any():
        raise ValidationDomainError("Quantity must be strictly positive")


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ]
    )


def train_and_evaluate_dataframe(
    df: pd.DataFrame,
    *,
    artifacts_dir: Path,
    model_version: str,
    data_source: str,
    min_samples: int = 30,
) -> Dict[str, Any]:
    """Train candidate scikit-learn regressors using a chronological holdout split and persist best model."""
    validate_training_dataframe(df, min_samples=min_samples)

    if "recorded_at" in df.columns and df["recorded_at"].notna().all():
        df = df.sort_values("recorded_at").reset_index(drop=True)

    split_idx = max(int(len(df) * 0.8), 1)
    if split_idx >= len(df):
        split_idx = len(df) - 1

    train_df = df.iloc[:split_idx]
    val_df = df.iloc[split_idx:]

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN].astype(float)
    X_val = val_df[FEATURE_COLUMNS]
    y_val = val_df[TARGET_COLUMN].astype(float)

    candidates = {
        "RandomForestRegressor": RandomForestRegressor(n_estimators=120, max_depth=10, random_state=42),
        "GradientBoostingRegressor": GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42),
        "Ridge": Ridge(alpha=1.0),
    }

    best_name = ""
    best_pipeline: Optional[Pipeline] = None
    best_mae = float("inf")
    best_rmse = float("inf")
    best_r2: Optional[float] = None
    experiments: List[Dict[str, Any]] = []

    for alg_name, estimator in candidates.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("regressor", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        preds = np.clip(pipe.predict(X_val), 15.0, None)
        mae = float(mean_absolute_error(y_val, preds))
        rmse = float(root_mean_squared_error(y_val, preds))
        r2 = float(r2_score(y_val, preds)) if len(y_val) >= 2 else None
        experiments.append({"algorithm": alg_name, "mae_minutes": mae, "rmse_minutes": rmse, "r2_score": r2})
        if mae < best_mae:
            best_mae = mae
            best_rmse = rmse
            best_r2 = r2
            best_name = alg_name
            best_pipeline = pipe

    assert best_pipeline is not None
    # Refit selected model architecture on full validated dataset before persisting artifact
    final_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("regressor", candidates[best_name]),
        ]
    )
    final_pipeline.fit(df[FEATURE_COLUMNS], df[TARGET_COLUMN].astype(float))

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_file = (artifacts_dir / f"{model_version}.joblib").resolve()
    joblib.dump(final_pipeline, artifact_file)

    start_dt = df["recorded_at"].min() if "recorded_at" in df.columns else None
    end_dt = df["recorded_at"].max() if "recorded_at" in df.columns else None

    return {
        "model_version": model_version,
        "algorithm": best_name,
        "data_source": data_source,
        "sample_count": int(len(df)),
        "validation_sample_count": int(len(val_df)),
        "mae_minutes": round(best_mae, 2),
        "rmse_minutes": round(best_rmse, 2),
        "r2_score": round(best_r2, 4) if best_r2 is not None else None,
        "training_date_start": start_dt,
        "training_date_end": end_dt,
        "artifact_path": str(artifact_file),
        "feature_columns": FEATURE_COLUMNS,
        "experiments": experiments,
    }


def train_model_from_db(
    db: Session,
    *,
    include_synthetic_demo: bool = False,
    model_version: Optional[str] = None,
) -> MLModelVersion:
    """Extract historical ProductionTimeRecord rows from DB, train & evaluate, and register model version."""
    settings = get_settings()
    query = db.query(ProductionTimeRecord).filter(ProductionTimeRecord.completion_status == "completed")
    if not include_synthetic_demo:
        query = query.filter(ProductionTimeRecord.data_source == "production")

    rows = query.order_by(ProductionTimeRecord.recorded_at.asc()).all()
    records = [
        {
            "garment_category": r.garment_category,
            "task_type": r.task_type,
            "complexity_tier": r.complexity_tier,
            "quantity": r.quantity,
            "machine_type": r.machine_type,
            "required_capability": r.required_capability,
            "worker_skill_band": r.worker_skill_band,
            "actual_duration_minutes": r.actual_duration_minutes,
            "recorded_at": r.recorded_at,
            "data_source": r.data_source,
        }
        for r in rows
    ]
    df = records_to_dataframe(records)
    sources = sorted({r.data_source for r in rows}) if rows else []
    data_source_label = "+".join(sources) if sources else "none"
    version_tag = model_version or f"ml-{utc_now().strftime('%Y%m%d%H%M%S')}"

    result = train_and_evaluate_dataframe(
        df,
        artifacts_dir=settings.ml_artifacts_path,
        model_version=version_tag,
        data_source=data_source_label,
        min_samples=settings.ml_min_training_samples,
    )

    # Archive previous active trained versions
    prev_active = db.query(MLModelVersion).filter(MLModelVersion.status == "trained_active").all()
    for prev in prev_active:
        prev.status = "archived"

    limitations = (
        "Includes explicitly marked synthetic demonstration records for development validation."
        if "synthetic_demo" in data_source_label
        else "Trained on genuine historical production records; accuracy depends on sample diversity."
    )

    def _to_py_dt(val: Any) -> Optional[datetime]:
        if val is None or pd.isna(val):
            return None
        if hasattr(val, "to_pydatetime"):
            return val.to_pydatetime()
        return val

    model_rec = MLModelVersion(
        model_version=result["model_version"],
        algorithm=result["algorithm"],
        status="trained_active",
        data_source=result["data_source"],
        sample_count=result["sample_count"],
        training_date_start=_to_py_dt(result["training_date_start"]),
        training_date_end=_to_py_dt(result["training_date_end"]),
        artifact_path=result["artifact_path"],
        feature_columns_json=result["feature_columns"],
        limitations=limitations,
        trained_at=utc_now(),
    )
    db.add(model_rec)
    db.flush()

    db.add(
        ModelEvaluation(
            model_version_id=model_rec.id,
            mae_minutes=result["mae_minutes"],
            rmse_minutes=result["rmse_minutes"],
            r2_score=result["r2_score"],
            validation_sample_count=result["validation_sample_count"],
            split_strategy="chronological_holdout_80_20",
            evaluated_at=utc_now(),
            notes=f"Experiments: {result['experiments']}",
        )
    )
    db.commit()
    db.refresh(model_rec)
    return model_rec
