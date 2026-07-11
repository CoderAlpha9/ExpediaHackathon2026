from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .config import ASPECTS


def add_temporal_fields(observations: pd.DataFrame) -> pd.DataFrame:
    obs = observations.copy()
    obs["review_date"] = pd.to_datetime(obs["review_date"])
    obs["quarter"] = obs["review_date"].dt.to_period("Q").astype(str)
    max_date = obs["review_date"].max()
    days_old = (max_date - obs["review_date"]).dt.days.clip(lower=0)
    obs["recency_weight"] = np.exp(-days_old / 365.0)
    obs["verified_weight"] = np.where(obs["verified"], 1.20, 1.00)
    obs["weighted_sentiment"] = obs["sentiment"] * obs["recency_weight"] * obs["verified_weight"]
    obs["observation_weight"] = obs["recency_weight"] * obs["verified_weight"]
    return obs


def smoothed_sentiment(pos: float, neg: float, prior_strength: float = 8.0) -> float:
    # Returns a 0..1 score. 0.5 is neutral before centering.
    return (pos + prior_strength * 0.5) / (pos + neg + prior_strength)


def build_hotel_scores(observations: pd.DataFrame, reviews: pd.DataFrame) -> pd.DataFrame:
    obs = add_temporal_fields(observations)
    rows = []
    hotel_meta = reviews.groupby("hotel_id").agg(
        hotel_name=("hotel_name", "first"),
        hotel_category=("hotel_category", "first"),
        review_count=("review_id", "count"),
        avg_rating=("rating", "mean"),
        verified_ratio=("verified", "mean"),
    ).reset_index()

    grouped = obs.groupby(["hotel_id", "aspect"])
    stats = {}
    for (hotel_id, aspect), g in grouped:
        pos = float(g.loc[g.sentiment > 0, "observation_weight"].sum())
        neg = float(g.loc[g.sentiment < 0, "observation_weight"].sum())
        mention_count = int(len(g))
        score = smoothed_sentiment(pos, neg)
        raw_mean = float(g["sentiment"].mean())
        contradiction = 0.0
        if pos + neg > 0:
            p = pos / (pos + neg)
            contradiction = 4 * p * (1 - p)
        stats[(hotel_id, aspect)] = {
            "aspect_score": score,
            "aspect_sentiment_centered": 2 * score - 1,
            "mention_count": mention_count,
            "positive_mentions": int((g.sentiment > 0).sum()),
            "negative_mentions": int((g.sentiment < 0).sum()),
            "contradiction": contradiction,
            "raw_mean": raw_mean,
        }

    for meta in hotel_meta.itertuples(index=False):
        row = meta._asdict()
        for aspect in ASPECTS:
            s = stats.get((meta.hotel_id, aspect), None)
            if s is None:
                row[f"{aspect}_score"] = 0.50
                row[f"{aspect}_centered"] = 0.00
                row[f"{aspect}_mentions"] = 0
                row[f"{aspect}_positive"] = 0
                row[f"{aspect}_negative"] = 0
                row[f"{aspect}_contradiction"] = 0.0
            else:
                row[f"{aspect}_score"] = s["aspect_score"]
                row[f"{aspect}_centered"] = s["aspect_sentiment_centered"]
                row[f"{aspect}_mentions"] = s["mention_count"]
                row[f"{aspect}_positive"] = s["positive_mentions"]
                row[f"{aspect}_negative"] = s["negative_mentions"]
                row[f"{aspect}_contradiction"] = s["contradiction"]
        rows.append(row)
    df = pd.DataFrame(rows)
    df["rating_score"] = (df["avg_rating"] - 1) / 4
    df["confidence"] = np.sqrt(df["review_count"]) / np.sqrt(df["review_count"].max())
    return df


def build_temporal_table(observations: pd.DataFrame) -> pd.DataFrame:
    obs = add_temporal_fields(observations)
    rows = []
    for (hotel_id, hotel_name, aspect, quarter), g in obs.groupby(["hotel_id", "hotel_name", "aspect", "quarter"]):
        pos = float((g.sentiment > 0).sum())
        neg = float((g.sentiment < 0).sum())
        rows.append({
            "hotel_id": hotel_id,
            "hotel_name": hotel_name,
            "aspect": aspect,
            "quarter": quarter,
            "mention_count": len(g),
            "positive_mentions": int(pos),
            "negative_mentions": int(neg),
            "score": smoothed_sentiment(pos, neg, prior_strength=4.0),
            "centered_score": 2 * smoothed_sentiment(pos, neg, prior_strength=4.0) - 1,
        })
    return pd.DataFrame(rows)


def build_temporal_alerts(temporal: pd.DataFrame, min_mentions: int = 10) -> pd.DataFrame:
    if temporal.empty:
        return temporal
    temp = temporal.copy().sort_values(["hotel_id", "aspect", "quarter"])
    alerts = []
    for (hotel_id, aspect), g in temp.groupby(["hotel_id", "aspect"]):
        g = g.sort_values("quarter")
        if len(g) < 2:
            continue
        latest = g.iloc[-1]
        prev = g.iloc[-2]
        if latest.mention_count < min_mentions or prev.mention_count < min_mentions:
            continue
        delta = latest.centered_score - prev.centered_score
        if abs(delta) >= 0.30:
            alerts.append({
                "hotel_id": hotel_id,
                "hotel_name": latest.hotel_name,
                "aspect": aspect,
                "latest_quarter": latest.quarter,
                "previous_quarter": prev.quarter,
                "delta": round(float(delta), 3),
                "direction": "improvement" if delta > 0 else "decline",
                "latest_mentions": int(latest.mention_count),
                "previous_mentions": int(prev.mention_count),
            })
    return pd.DataFrame(alerts).sort_values("delta", ascending=True) if alerts else pd.DataFrame(alerts)
