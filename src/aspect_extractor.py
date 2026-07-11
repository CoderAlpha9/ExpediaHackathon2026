from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd

from .config import ASPECTS, GENERIC_PHRASES, PHRASE_RULES
from .text_processing import split_sentences


@dataclass(frozen=True)
class AspectObservation:
    review_id: str
    hotel_id: str
    hotel_name: str
    hotel_category: str
    rating: float
    review_date: str
    traveler_type: str
    verified: bool
    sentence: str
    aspect: str
    sentiment: int
    rule: str



def is_generic(sentence: str) -> bool:
    low = sentence.lower()
    return any(g in low for g in GENERIC_PHRASES)


def label_sentence(sentence: str) -> tuple[str, int, str] | None:
    low = sentence.lower()
    if is_generic(sentence):
        return None
    matches = [
        (phrase, aspect, sentiment)
        for phrase, aspect, sentiment in PHRASE_RULES
        if phrase in low
    ]
    if not matches:
        return None
    phrase, aspect, sentiment = max(matches, key=lambda item: len(item[0]))
    return aspect, sentiment, phrase


def extract_observations(reviews: pd.DataFrame) -> pd.DataFrame:
    observations: list[AspectObservation] = []
    for row in reviews.itertuples(index=False):
        for sentence in split_sentences(row.review_text):
            label = label_sentence(sentence)
            if label is None:
                continue
            aspect, sentiment, rule = label
            observations.append(
                AspectObservation(
                    review_id=str(row.review_id),
                    hotel_id=str(row.hotel_id),
                    hotel_name=str(row.hotel_name),
                    hotel_category=str(row.hotel_category),
                    rating=float(row.rating),
                    review_date=pd.Timestamp(row.review_date).date().isoformat(),
                    traveler_type=str(row.traveler_type),
                    verified=bool(row.verified),
                    sentence=sentence,
                    aspect=aspect,
                    sentiment=int(sentiment),
                    rule=rule,
                )
            )
    return pd.DataFrame([o.__dict__ for o in observations])


def build_aspect_lexicon(reviews: pd.DataFrame) -> list[dict]:
    seen = {}
    for text in reviews["review_text"]:
        for sentence in split_sentences(text):
            label = label_sentence(sentence)
            if label is None:
                continue
            aspect, sentiment, rule = label
            seen[sentence] = {"sentence": sentence, "aspect": aspect, "sentiment": sentiment, "matched_rule": rule}
    return sorted(seen.values(), key=lambda x: (x["aspect"], x["sentiment"], x["sentence"]))
