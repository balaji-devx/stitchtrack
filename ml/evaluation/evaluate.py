"""CLI evaluation summary script for registered StitchTrack ML models."""

import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[2] / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.db.session import SessionLocal  # noqa: E402
from app.services.optimisation_service import list_ml_models  # noqa: E402


def main() -> None:
    db = SessionLocal()
    try:
        models = list_ml_models(db)
        if not models:
            print("No ML models registered.")
            return
        for m in models:
            print(f"Version: {m.model_version} | Status: {m.status} | Alg: {m.algorithm} | Samples: {m.sample_count} | Source: {m.data_source}")
            for ev in m.evaluations:
                print(
                    f"  Eval ({ev.split_strategy}, n={ev.validation_sample_count}): "
                    f"MAE={ev.mae_minutes} min, RMSE={ev.rmse_minutes} min, R2={ev.r2_score}"
                )
    finally:
        db.close()


if __name__ == "__main__":
    main()
