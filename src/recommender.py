from __future__ import annotations

from typing import Any, TYPE_CHECKING

import numpy as np
import pandas as pd

from .config import ASPECTS
from .evidence import get_evidence

if TYPE_CHECKING:
    from .semantic_engine import SemanticReviewEngine


def _normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    valid = {key: float(value) for key, value in weights.items() if key in ASPECTS and float(value) > 0}
    total = sum(valid.values())
    if total <= 0:
        return {}
    return {key: value / total for key, value in valid.items()}


def _semantic_evidence_records(frame: pd.DataFrame, limit: int = 4) -> list[dict]:
    if frame.empty:
        return []
    records = []
    for row in frame.head(limit).itertuples(index=False):
        records.append(
            {
                "review_id": row.review_id,
                "date": pd.Timestamp(row.review_date).date().isoformat(),
                "aspect": row.aspect,
                "sentence": row.sentence,
                "verified": bool(row.verified),
                "similarity": round(float(row.semantic_similarity), 4),
                "retrieval_score": round(float(row.retrieval_score), 4),
                "sentiment": int(row.sentiment),
            }
        )
    return records


def rank_hotels(
    hotel_scores: pd.DataFrame,
    observations: pd.DataFrame,
    profile: dict[str, Any],
    top_k: int = 5,
    city_filter: str | None = None,
    category_filter: str | None = None,
    semantic_engine: "SemanticReviewEngine | None" = None,
    query_text: str | None = None,
) -> list[dict]:
    weights = _normalize_weights(profile.get("weights", {}))
    if not weights:
        raise ValueError("Profile has no usable weights")

    df = hotel_scores.copy()
    if city_filter:
        df = df[df["hotel_name"].str.contains(city_filter, case=False, na=False)]
    if category_filter:
        df = df[df["hotel_category"].eq(category_filter)]
    if df.empty:
        return []

    fit = np.zeros(len(df), dtype=float)
    contradiction = np.zeros(len(df), dtype=float)
    critical_penalty = np.zeros(len(df), dtype=float)

    for aspect, weight in weights.items():
        fit += weight * df[f"{aspect}_score"].to_numpy()
        contradiction += weight * df[f"{aspect}_contradiction"].to_numpy()

    for aspect in profile.get("critical_dims", []):
        if aspect not in ASPECTS:
            continue
        negative_mentions = df[f"{aspect}_negative"].to_numpy()
        total_mentions = df[f"{aspect}_mentions"].replace(0, 1).to_numpy()
        negative_share = negative_mentions / total_mentions
        critical_penalty += np.where((negative_mentions >= 3) & (negative_share >= 0.35), 0.25, 0.0)

    effective_query = (query_text or profile.get("description") or "").strip()
    df["semantic_relevance"] = fit
    df["semantic_mentions"] = 0
    semantic_method = "aspect fit proxy"
    if semantic_engine is not None and effective_query:
        try:
            semantic = semantic_engine.hotel_semantic_scores(effective_query, observations)
            if not semantic.empty:
                df = df.merge(semantic, on="hotel_id", how="left", suffixes=("", "_retrieved"))
                retrieved_col = "semantic_relevance_retrieved"
                mentions_col = "semantic_mentions_retrieved"
                if retrieved_col in df:
                    df["semantic_relevance"] = df[retrieved_col].fillna(0.5)
                    df.drop(columns=[retrieved_col], inplace=True)
                if mentions_col in df:
                    df["semantic_mentions"] = df[mentions_col].fillna(0).astype(int)
                    df.drop(columns=[mentions_col], inplace=True)
                semantic_method = "SentenceTransformers plus FAISS evidence match"
        except Exception:
            semantic_method = "aspect fit proxy"

    df["profile_fit"] = fit
    df["contradiction_penalty"] = contradiction * 0.10
    df["critical_penalty"] = critical_penalty
    df["score"] = (
        0.50 * df["profile_fit"]
        + 0.10 * df["semantic_relevance"]
        + 0.15 * df["rating_score"]
        + 0.15 * df["confidence"]
        + 0.10 * df["verified_ratio"]
        - df["contradiction_penalty"]
        - df["critical_penalty"]
    )
    df = df.sort_values(["score", "semantic_relevance", "confidence", "avg_rating"], ascending=False).head(top_k)

    recommendations = []
    desired = list(weights)
    semantic_by_hotel: dict[str, pd.DataFrame] = {}
    if semantic_engine is not None and effective_query:
        try:
            hotel_ids = df["hotel_id"].astype(str).tolist()
            retrieved_all = semantic_engine.retrieve_evidence(
                effective_query,
                observations,
                top_k=max(40, len(hotel_ids) * 12),
                hotel_ids=hotel_ids,
            )
            if not retrieved_all.empty:
                semantic_by_hotel = {
                    str(hotel_id): group.sort_values("retrieval_score", ascending=False)
                    for hotel_id, group in retrieved_all.groupby("hotel_id")
                }
        except Exception:
            semantic_by_hotel = {}

    for rank, row in enumerate(df.itertuples(index=False), start=1):
        evidence = get_evidence(observations, row.hotel_id, desired, limit=4)
        semantic_evidence = _semantic_evidence_records(
            semantic_by_hotel.get(str(row.hotel_id), pd.DataFrame()),
            limit=5,
        )

        strongest = sorted(
            [
                {
                    "aspect": aspect,
                    "score": float(getattr(row, f"{aspect}_score")),
                    "mentions": int(getattr(row, f"{aspect}_mentions")),
                }
                for aspect in desired
            ],
            key=lambda item: item["score"],
            reverse=True,
        )[:3]
        concerns = sorted(
            [
                {
                    "aspect": aspect,
                    "negative_mentions": int(getattr(row, f"{aspect}_negative")),
                    "contradiction": float(getattr(row, f"{aspect}_contradiction")),
                }
                for aspect in desired
            ],
            key=lambda item: (item["negative_mentions"], item["contradiction"]),
            reverse=True,
        )[:3]
        recommendations.append(
            {
                "rank": rank,
                "hotel_id": row.hotel_id,
                "hotel_name": row.hotel_name,
                "hotel_category": row.hotel_category,
                "score": round(float(row.score) * 5, 3),
                "confidence": round(float(row.confidence), 3),
                "avg_rating": round(float(row.avg_rating), 2),
                "review_count": int(row.review_count),
                "semantic_relevance": round(float(row.semantic_relevance), 3),
                "semantic_mentions": int(row.semantic_mentions),
                "semantic_method": semantic_method,
                "score_components": {
                    "profile_fit": round(float(row.profile_fit), 4),
                    "semantic_relevance": round(float(row.semantic_relevance), 4),
                    "rating_reliability": round(float(row.rating_score), 4),
                    "evidence_confidence": round(float(row.confidence), 4),
                    "verified_ratio": round(float(row.verified_ratio), 4),
                    "contradiction_penalty": round(float(row.contradiction_penalty), 4),
                    "critical_penalty": round(float(row.critical_penalty), 4),
                },
                "strongest_dimensions": strongest,
                "possible_concerns": concerns,
                "semantic_evidence": semantic_evidence,
                **evidence,
            }
        )
    return recommendations


def official_output(profile: dict[str, Any], recs: list[dict]) -> dict:
    return {
        "profile_id": profile["profile_id"],
        "archetype": profile["archetype"],
        "desired_dims": profile["desired_dims"],
        "top_hotels": [
            {
                "rank": recommendation["rank"],
                "hotel_id": recommendation["hotel_id"],
                "hotel_name": recommendation["hotel_name"],
                "hotel_category": recommendation["hotel_category"],
                "score": recommendation["score"],
            }
            for recommendation in recs
        ],
    }
