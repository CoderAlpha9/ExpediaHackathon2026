from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .aspect_extractor import build_aspect_lexicon, extract_observations
from .data_loader import load_profiles, load_reviews, write_json
from .profile_parser import parse_profile
from .recommender import official_output, rank_hotels
from .semantic_engine import SemanticReviewEngine
from .text_processing import nlp_stack_status
from .scoring import build_hotel_scores, build_temporal_alerts, build_temporal_table
from .validator import validate_official_output

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"


def run_pipeline() -> dict:
    reviews = load_reviews(DATA_RAW / "hotel_reviews.json")
    profiles = load_profiles(DATA_RAW / "user_profiles.json")

    observations = extract_observations(reviews)
    if observations.empty:
        raise RuntimeError("No aspect observations were extracted")
    observations.to_csv(DATA_PROCESSED / "aspect_observations.csv", index=False)

    semantic_engine = SemanticReviewEngine()
    semantic_stats = semantic_engine.build_index(observations)

    lexicon = build_aspect_lexicon(reviews)
    write_json(lexicon, DATA_PROCESSED / "aspect_lexicon.json")

    hotel_scores = build_hotel_scores(observations, reviews)
    hotel_scores.to_csv(DATA_PROCESSED / "hotel_aspect_scores.csv", index=False)

    temporal = build_temporal_table(observations)
    temporal.to_csv(DATA_PROCESSED / "temporal_scores.csv", index=False)

    alerts = build_temporal_alerts(temporal)
    if not alerts.empty:
        alerts.to_json(OUTPUTS / "reports" / "temporal_alerts.json", orient="records", indent=2)
    else:
        (OUTPUTS / "reports" / "temporal_alerts.json").write_text("[]", encoding="utf-8")

    parsed_profiles = [parse_profile(row.profile_id, row.description) for row in profiles.itertuples(index=False)]
    write_json(parsed_profiles, DATA_PROCESSED / "parsed_profiles.json")

    official_records = []
    detailed_records = []
    for profile in parsed_profiles:
        recs = rank_hotels(
            hotel_scores,
            observations,
            profile,
            top_k=5,
            semantic_engine=semantic_engine,
            query_text=profile["description"],
        )
        official_records.append(official_output(profile, recs))
        detailed_records.append({**profile, "recommendations": recs})

    write_json(official_records, OUTPUTS / "recommendations" / "official_recommendations.json")
    write_json(detailed_records, OUTPUTS / "recommendations" / "detailed_recommendations.json")

    validation = validate_official_output(official_records)
    (OUTPUTS / "reports" / "output_validation.json").write_text(json.dumps(validation, indent=2), encoding="utf-8")
    if not validation["valid"]:
        raise RuntimeError("Official output validation failed: " + "; ".join(validation["errors"][:5]))

    stats = {
        "reviews": int(len(reviews)),
        "hotels": int(reviews["hotel_id"].nunique()),
        "profiles": int(len(profiles)),
        "date_min": str(reviews["review_date"].min().date()),
        "date_max": str(reviews["review_date"].max().date()),
        "aspect_observations": int(len(observations)),
        "aspect_lexicon_entries": int(len(lexicon)),
        "temporal_alerts": int(len(alerts)),
        "missing_traveler_type": int((reviews["traveler_type"] == "unknown").sum()),
        "missing_traveler_type_pct": round(float((reviews["traveler_type"] == "unknown").mean() * 100), 2),
        "semantic": semantic_stats,
        "nlp_stack": nlp_stack_status(),
    }
    (OUTPUTS / "reports").mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "reports" / "dataset_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


if __name__ == "__main__":
    print(json.dumps(run_pipeline(), indent=2))
