"""Dataset validation schema for StitchTrack duration estimation."""

from typing import Literal
from pydantic import BaseModel, Field


class ProductionDurationSample(BaseModel):
    garment_category: str = Field(min_length=1)
    task_type: str = Field(min_length=1)
    complexity_tier: Literal["low", "medium", "high"]
    quantity: int = Field(gt=0)
    machine_type: str = Field(min_length=1)
    required_capability: str = Field(min_length=1)
    worker_skill_band: Literal["junior", "intermediate", "senior", "master"]
    actual_duration_minutes: int = Field(gt=0)
    data_source: Literal["production", "synthetic_demo"] = "production"
