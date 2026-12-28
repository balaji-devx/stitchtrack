from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

import pandas as pd
import pytest

from app.core.exceptions import ValidationDomainError
from app.ml.estimator import compute_baseline_duration_minutes, estimate_task_duration
from app.ml.features import FEATURE_COLUMNS, build_feature_row, records_to_dataframe
from app.ml.trainer import train_and_evaluate_dataframe, train_model_from_db, validate_training_dataframe
from app.models.optimisation import MLModelVersion


def test_feature_row_excludes_leakage_and_computes_log_qty():
    row = build_feature_row(
        garment_category="Shirts",
        task_type="Stitching",
        complexity_tier="HIGH",
        quantity=50,
        machine_type="Sewing_Machine",
        required_capability="sewing_machine",
        worker_skill_band="Senior",
    )
    assert set(row.keys()) == set(FEATURE_COLUMNS)
    assert row["garment_category"] == "shirts"
    assert row["quantity"] == 50
    assert row["log_quantity"] > 3.9


def test_baseline_fallback_when_no_trained_model(db_session):
    dur, source = estimate_task_duration(
        db_session,
        garment_category="shirts",
        task_type="stitching",
        complexity_tier="medium",
        quantity=40,
        machine_type="sewing_machine",
        required_capability="sewing_machine",
        worker_skill_band="intermediate",
        baseline_hours=8.0,
    )
    assert source == "baseline"
    assert dur == compute_baseline_duration_minutes(
        task_type="stitching",
        complexity_tier="medium",
        quantity=40,
        worker_skill_band="intermediate",
        baseline_hours=8.0,
    )


def test_dataset_validation_rejects_insufficient_or_invalid_data():
    small_df = pd.DataFrame(
        [
            {
                **build_feature_row(
                    garment_category="shirts",
                    task_type="stitching",
                    complexity_tier="medium",
                    quantity=10,
                    machine_type="sewing_machine",
                    required_capability="sewing_machine",
                    worker_skill_band="intermediate",
                ),
                "actual_duration_minutes": 100,
            }
        ]
    )
    with pytest.raises(ValidationDomainError):
        validate_training_dataframe(small_df, min_samples=10)


def test_training_persistence_and_missing_artifact_fallback(db_session, tmp_path: Path):
    # Train on explicitly tagged synthetic_demo records in isolated temp directory
    now = datetime.now(timezone.utc)
    records = []
    for i in range(36):
        qty = 20 + (i * 5)
        records.append(
            {
                "garment_category": "shirts" if i % 2 == 0 else "trousers",
                "task_type": "stitching" if i % 3 != 0 else "cutting",
                "complexity_tier": "medium" if i % 2 == 0 else "high",
                "quantity": qty,
                "machine_type": "sewing_machine",
                "required_capability": "sewing_machine",
                "worker_skill_band": "senior" if i % 2 == 0 else "intermediate",
                "actual_duration_minutes": 60 + qty * 5,
                "recorded_at": now - timedelta(days=40 - i),
                "data_source": "synthetic_demo",
            }
        )
    df = records_to_dataframe(records)
    result = train_and_evaluate_dataframe(
        df,
        artifacts_dir=tmp_path,
        model_version="test-ml-v1",
        data_source="synthetic_demo",
        min_samples=30,
    )
    assert result["sample_count"] == 36
    assert result["mae_minutes"] >= 0
    assert result["rmse_minutes"] >= 0
    assert Path(result["artifact_path"]).exists()

    # Register model in DB and verify ML inference works
    model_rec = MLModelVersion(
        model_version="test-ml-v1",
        algorithm=result["algorithm"],
        status="trained_active",
        data_source="synthetic_demo",
        sample_count=36,
        artifact_path=result["artifact_path"],
        feature_columns_json=FEATURE_COLUMNS,
        trained_at=now,
    )
    db_session.add(model_rec)
    db_session.commit()

    dur_ml, src_ml = estimate_task_duration(
        db_session,
        garment_category="shirts",
        task_type="stitching",
        complexity_tier="medium",
        quantity=60,
        machine_type="sewing_machine",
        required_capability="sewing_machine",
        worker_skill_band="senior",
    )
    assert src_ml == "ml_model"
    assert dur_ml >= 15

    # Remove artifact and verify graceful baseline fallback (never fabricated prediction)
    Path(result["artifact_path"]).unlink()
    dur_fb, src_fb = estimate_task_duration(
        db_session,
        garment_category="shirts",
        task_type="stitching",
        complexity_tier="medium",
        quantity=60,
        machine_type="sewing_machine",
        required_capability="sewing_machine",
        worker_skill_band="senior",
    )
    assert src_fb == "baseline"
    assert dur_fb >= 30


def test_train_model_from_db_rejects_empty_production_records_without_synthetic_flag(db_session):
    with pytest.raises(ValidationDomainError):
        train_model_from_db(db_session, include_synthetic_demo=False)
