import logging
from pathlib import Path
from typing import Optional, Tuple

import joblib
import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ml.features import FEATURE_COLUMNS, build_feature_row
from app.models.optimisation import MLModelVersion

logger = logging.getLogger(__name__)

COMPLEXITY_MULTIPLIER = {
    "low": 0.85,
    "medium": 1.0,
    "high": 1.35,
}

SKILL_MULTIPLIER = {
    "junior": 1.2,
    "intermediate": 1.0,
    "senior": 0.9,
    "master": 0.82,
}

PER_UNIT_MINUTES_BY_TASK = {
    "order_confirmed": 0.0,
    "production_planning": 0.0,
    "material_preparation": 1.5,
    "cutting": 3.0,
    "stitching": 7.5,
    "finishing": 2.5,
    "quality_inspection": 1.5,
    "alteration_rework": 4.0,
    "final_completion": 0.0,
}


def compute_baseline_duration_minutes(
    *,
    task_type: str,
    complexity_tier: str,
    quantity: int,
    worker_skill_band: str,
    baseline_hours: float = 4.0,
) -> int:
    """Transparent deterministic cold-start baseline estimator (never misrepresented as trained ML)."""
    qty = max(1, int(quantity))
    task_key = (task_type or "stitching").strip().lower()
    per_unit = PER_UNIT_MINUTES_BY_TASK.get(task_key, 3.0)
    if per_unit == 0.0:
        return max(30, int(round(baseline_hours * 60)))

    setup_minutes = max(30.0, baseline_hours * 15.0)
    comp_mult = COMPLEXITY_MULTIPLIER.get((complexity_tier or "medium").lower(), 1.0)
    skill_mult = SKILL_MULTIPLIER.get((worker_skill_band or "intermediate").lower(), 1.0)
    total = (setup_minutes + qty * per_unit * comp_mult) * skill_mult
    return max(30, int(round(total)))


def load_active_trained_pipeline(db: Session) -> Tuple[Optional[object], Optional[MLModelVersion]]:
    """Load the currently active validated ML pipeline artifact if present and valid."""
    model_rec = (
        db.query(MLModelVersion)
        .filter(MLModelVersion.status == "trained_active")
        .order_by(MLModelVersion.trained_at.desc())
        .first()
    )
    if not model_rec or not model_rec.artifact_path:
        return None, None

    settings = get_settings()
    if model_rec.sample_count < settings.ml_min_training_samples:
        return None, None

    artifact = Path(model_rec.artifact_path)
    if not artifact.is_absolute():
        artifact = (settings.ml_artifacts_path / artifact.name).resolve()
    if not artifact.exists():
        logger.warning("ML artifact missing at %s; falling back to baseline estimator", artifact)
        return None, None

    try:
        pipeline = joblib.load(artifact)
        return pipeline, model_rec
    except Exception as exc:
        logger.warning("Failed to load ML artifact %s: %s", artifact, exc)
        return None, None


def estimate_task_duration(
    db: Session,
    *,
    garment_category: str,
    task_type: str,
    complexity_tier: str,
    quantity: int,
    machine_type: str,
    required_capability: str,
    worker_skill_band: str,
    baseline_hours: float = 4.0,
) -> Tuple[int, str]:
    """Predict duration in minutes using a validated trained ML model, or fall back to baseline.

    Returns (duration_minutes, source) where source is 'ml_model' or 'baseline'.
    """
    pipeline, model_rec = load_active_trained_pipeline(db)
    if pipeline is not None and model_rec is not None:
        try:
            row = build_feature_row(
                garment_category=garment_category,
                task_type=task_type,
                complexity_tier=complexity_tier,
                quantity=quantity,
                machine_type=machine_type,
                required_capability=required_capability,
                worker_skill_band=worker_skill_band,
            )
            df = pd.DataFrame([row])[FEATURE_COLUMNS]
            pred = float(pipeline.predict(df)[0])
            if pred > 0:
                return max(15, int(round(pred))), "ml_model"
        except Exception as exc:
            logger.warning("ML inference failed, using baseline fallback: %s", exc)

    baseline = compute_baseline_duration_minutes(
        task_type=task_type,
        complexity_tier=complexity_tier,
        quantity=quantity,
        worker_skill_band=worker_skill_band,
        baseline_hours=baseline_hours,
    )
    return baseline, "baseline"
