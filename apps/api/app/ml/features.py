import math
from typing import Any, Dict, List

import pandas as pd

FEATURE_COLUMNS: List[str] = [
    "garment_category",
    "task_type",
    "complexity_tier",
    "quantity",
    "log_quantity",
    "machine_type",
    "required_capability",
    "worker_skill_band",
]

CATEGORICAL_FEATURES: List[str] = [
    "garment_category",
    "task_type",
    "complexity_tier",
    "machine_type",
    "required_capability",
    "worker_skill_band",
]

NUMERIC_FEATURES: List[str] = [
    "quantity",
    "log_quantity",
]

TARGET_COLUMN = "actual_duration_minutes"


def build_feature_row(
    *,
    garment_category: str,
    task_type: str,
    complexity_tier: str,
    quantity: int,
    machine_type: str,
    required_capability: str,
    worker_skill_band: str,
) -> Dict[str, Any]:
    """Construct a single pre-execution feature dictionary with zero post-execution leakage."""
    qty = max(1, int(quantity))
    return {
        "garment_category": (garment_category or "general").strip().lower(),
        "task_type": (task_type or "stitching").strip().lower(),
        "complexity_tier": (complexity_tier or "medium").strip().lower(),
        "quantity": qty,
        "log_quantity": math.log1p(qty),
        "machine_type": (machine_type or "manual_station").strip().lower(),
        "required_capability": (required_capability or "general").strip().lower(),
        "worker_skill_band": (worker_skill_band or "intermediate").strip().lower(),
    }


def records_to_dataframe(records: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert raw training records into a validated feature + target DataFrame."""
    rows = []
    for rec in records:
        feat = build_feature_row(
            garment_category=rec["garment_category"],
            task_type=rec["task_type"],
            complexity_tier=rec["complexity_tier"],
            quantity=int(rec["quantity"]),
            machine_type=rec["machine_type"],
            required_capability=rec["required_capability"],
            worker_skill_band=rec["worker_skill_band"],
        )
        feat[TARGET_COLUMN] = float(rec["actual_duration_minutes"])
        feat["recorded_at"] = rec.get("recorded_at")
        feat["data_source"] = rec.get("data_source", "production")
        rows.append(feat)
    return pd.DataFrame(rows)
