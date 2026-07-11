from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from .config import ARCHETYPE_LABELS, ASPECTS

ASPECT_LABELS = {
    "safety": "Safety",
    "location_central": "Central location",
    "local_culture": "Local culture",
    "business_wifi": "WiFi and work",
    "quietness": "Quiet rooms",
    "family_facilities": "Family facilities",
    "spa_wellness": "Spa and wellness",
    "service": "Service",
    "luxury": "Luxury feel",
    "value": "Value",
    "nightlife": "Nightlife",
    "dining": "Dining",
    "accessibility": "Accessibility",
    "beach_access": "Beach access",
    "cleanliness": "Cleanliness",
}

def label_aspect(aspect: str) -> str:
    return ASPECT_LABELS.get(aspect, aspect.replace("_", " ").title())


def profile_weight_frame(profile: dict) -> pd.DataFrame:
    weights = profile.get("weights", {})
    rows = []
    for aspect, weight in sorted(weights.items(), key=lambda x: x[1], reverse=True):
        rows.append({
            "aspect": aspect,
            "dimension": label_aspect(aspect),
            "weight": float(weight),
            "critical": aspect in profile.get("critical_dims", []),
        })
    return pd.DataFrame(rows)


def hotel_aspect_frame(row: pd.Series | dict) -> pd.DataFrame:
    if not isinstance(row, pd.Series):
        row = pd.Series(row)
    rows = []
    for aspect in ASPECTS:
        rows.append({
            "aspect": aspect,
            "dimension": label_aspect(aspect),
            "score": float(row.get(f"{aspect}_score", 0.5)),
            "centered_score": float(row.get(f"{aspect}_centered", 0.0)),
            "mentions": int(row.get(f"{aspect}_mentions", 0)),
            "positive": int(row.get(f"{aspect}_positive", 0)),
            "negative": int(row.get(f"{aspect}_negative", 0)),
            "contradiction": float(row.get(f"{aspect}_contradiction", 0.0)),
        })
    return pd.DataFrame(rows)


def build_decision_brief(recommendation: dict, profile: dict) -> str:
    dims = recommendation.get("strongest_dimensions", [])[:2]
    positives = ", ".join(label_aspect(d["aspect"]).lower() for d in dims) if dims else "the selected priorities"
    cautions = recommendation.get("possible_concerns", [])[:1]
    caution_text = ""
    if cautions and cautions[0].get("negative_mentions", 0) > 0:
        caution_text = f" Watch {label_aspect(cautions[0]['aspect']).lower()} because the evidence is mixed."
    archetype = profile.get("archetype", "traveler").replace("_", " ")
    return f"Best current match for a {archetype}: strong evidence on {positives}.{caution_text}"


def temporal_delta_frame(temporal: pd.DataFrame, hotel_id: str) -> pd.DataFrame:
    if temporal.empty:
        return pd.DataFrame()
    rows = []
    scoped = temporal[temporal["hotel_id"].eq(hotel_id)].copy()
    for aspect, group in scoped.groupby("aspect"):
        group = group.sort_values("quarter")
        if len(group) < 2:
            continue
        latest = group.iloc[-1]
        prev = group.iloc[-2]
        rows.append({
            "aspect": aspect,
            "dimension": label_aspect(aspect),
            "latest_quarter": latest["quarter"],
            "previous_quarter": prev["quarter"],
            "delta": float(latest["centered_score"] - prev["centered_score"]),
            "latest_mentions": int(latest["mention_count"]),
            "previous_mentions": int(prev["mention_count"]),
        })
    return pd.DataFrame(rows).sort_values("delta") if rows else pd.DataFrame()


def portfolio_risk_table(hotel_scores: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in hotel_scores.itertuples(index=False):
        penalties = []
        for aspect in ["safety", "accessibility", "cleanliness", "service", "business_wifi"]:
            neg = int(getattr(row, f"{aspect}_negative"))
            mentions = int(getattr(row, f"{aspect}_mentions"))
            share = neg / mentions if mentions else 0
            if neg >= 5 and share >= 0.35:
                penalties.append(f"{label_aspect(aspect)} risk")
        if penalties:
            rows.append({
                "hotel_id": row.hotel_id,
                "hotel_name": row.hotel_name,
                "hotel_category": row.hotel_category,
                "review_count": int(row.review_count),
                "avg_rating": round(float(row.avg_rating), 2),
                "risk_flags": ", ".join(penalties[:3]),
                "flag_count": len(penalties),
            })
    return pd.DataFrame(rows).sort_values(["flag_count", "review_count"], ascending=False) if rows else pd.DataFrame()


def archetype_label(archetype: str) -> str:
    return ARCHETYPE_LABELS.get(archetype, archetype.replace("_", " ").title())
