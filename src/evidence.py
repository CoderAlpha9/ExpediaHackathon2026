from __future__ import annotations

import pandas as pd


def get_evidence(observations: pd.DataFrame, hotel_id: str, desired_dims: list[str], limit: int = 6) -> dict:
    scoped = observations[(observations["hotel_id"] == hotel_id) & (observations["aspect"].isin(desired_dims))].copy()
    if not pd.api.types.is_datetime64_any_dtype(scoped["review_date"]):
        scoped["review_date"] = pd.to_datetime(scoped["review_date"])
    pos = scoped[scoped["sentiment"] > 0].sort_values(["verified", "review_date"], ascending=[False, False]).head(limit)
    neg = scoped[scoped["sentiment"] < 0].sort_values(["verified", "review_date"], ascending=[False, False]).head(limit)
    return {
        "supporting_evidence": [
            {
                "review_id": r.review_id,
                "date": r.review_date.date().isoformat(),
                "aspect": r.aspect,
                "sentence": r.sentence,
                "verified": bool(r.verified),
            }
            for r in pos.itertuples(index=False)
        ],
        "caution_evidence": [
            {
                "review_id": r.review_id,
                "date": r.review_date.date().isoformat(),
                "aspect": r.aspect,
                "sentence": r.sentence,
                "verified": bool(r.verified),
            }
            for r in neg.itertuples(index=False)
        ],
    }
