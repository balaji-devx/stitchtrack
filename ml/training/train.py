"""CLI training runner for StitchTrack duration estimation model."""

import argparse
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[2] / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.db.session import SessionLocal  # noqa: E402
from app.ml.trainer import train_model_from_db  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Train StitchTrack duration estimation model from database records.")
    parser.add_argument(
        "--include-synthetic-demo",
        action="store_true",
        help="Include records tagged data_source='synthetic_demo' for development verification.",
    )
    parser.add_argument("--version", type=str, default=None, help="Optional explicit model version tag.")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        model_rec = train_model_from_db(
            db,
            include_synthetic_demo=args.include_synthetic_demo,
            model_version=args.version,
        )
        print(
            f"Trained model {model_rec.model_version} ({model_rec.algorithm}) "
            f"from {model_rec.sample_count} samples [source={model_rec.data_source}]."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
