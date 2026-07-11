from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.grounded_llm import GroundedAnswerGenerator
from src.rag_pipeline import SemanticRAGPipeline
from src.semantic_engine import SemanticReviewEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a local semantic search over StayLens review evidence.")
    parser.add_argument("query", help="Natural-language hotel request")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--verified-only", action="store_true")
    parser.add_argument("--use-llm", action="store_true")
    args = parser.parse_args()

    observations = pd.read_csv(ROOT / "data" / "processed" / "aspect_observations.csv")
    pipeline = SemanticRAGPipeline(SemanticReviewEngine(), GroundedAnswerGenerator())
    result = pipeline.search(
        args.query,
        observations,
        top_k=args.limit,
        verified_only=args.verified_only,
        prefer_llm=args.use_llm,
    )

    print("\nANSWER\n")
    print(result["answer"]["answer"])
    print("\nTOP HOTELS\n")
    if result["hotel_results"].empty:
        print("No matching hotels")
    else:
        print(result["hotel_results"].head(5).to_string(index=False))
    print("\nTOP EVIDENCE\n")
    columns = ["hotel_name", "aspect", "sentiment", "review_id", "sentence"]
    print(result["evidence"][columns].head(args.limit).to_string(index=False))


if __name__ == "__main__":
    main()
