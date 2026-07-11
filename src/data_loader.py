from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import pandas as pd


def load_json_records(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Expected a list of records in {path}")
    return data


def load_reviews(path: str | Path) -> pd.DataFrame:
    df = pd.DataFrame(load_json_records(path))
    required = {"review_id", "hotel_id", "hotel_name", "hotel_category", "rating", "review_date", "review_text", "verified"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required review fields: {sorted(missing)}")
    df["review_date"] = pd.to_datetime(df["review_date"], errors="coerce")
    if df["review_date"].isna().any():
        raise ValueError("Some review_date values could not be parsed")
    df["traveler_type"] = df.get("traveler_type", pd.Series([None] * len(df))).fillna("unknown")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["verified"] = df["verified"].astype(bool)
    return df


def load_profiles(path: str | Path) -> pd.DataFrame:
    df = pd.DataFrame(load_json_records(path))
    required = {"profile_id", "description"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required profile fields: {sorted(missing)}")
    return df


def write_json(records: Iterable[dict], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(list(records), f, indent=2, ensure_ascii=False)
