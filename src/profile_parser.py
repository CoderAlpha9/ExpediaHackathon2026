from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from .config import CRITICAL_DIMS, PROFILE_WEIGHTS
from .text_processing import normalized_tokens

if TYPE_CHECKING:
    from .semantic_engine import SemanticReviewEngine

KEYWORDS = {
    "solo_female_culture": ["solo female", "woman traveling alone", "safety-conscious", "alone", "local culture", "markets", "walkable"],
    "business": ["corporate", "business", "office", "meeting", "calls", "expense", "road-warrior"],
    "family": ["parents", "toddlers", "family", "children", "kids", "connecting rooms", "pool"],
    "romantic": ["romantic", "couple", "honeymoon", "peaceful", "personal service"],
    "budget": ["budget", "backpacker", "shoestring", "cheaply", "tight budget", "value is everything"],
    "luxury": ["luxury", "high-end", "five-star", "privacy", "refinement", "budget is no object"],
    "culinary": ["culinary", "foodie", "food", "restaurant", "dining", "wine"],
    "accessibility": ["mobility", "wheelchair", "step-free", "accessibility", "accessible"],
    "beach": ["beach", "sun-seeker", "direct beach", "on-site dining"],
    "remote_worker": ["remote worker", "digital nomad", "freelancer", "long-stay", "wifi", "focus"],
    "group_nightlife": ["bachelor", "bachelorette", "group", "friends", "nightlife", "bars", "city break"],
    "wellness": ["wellness", "self-care", "retreat", "spa", "spotless", "restful"],
}

CUSTOM_ASPECT_KEYWORDS = {
    "safety": ["safe", "safety", "secure", "alone", "solo", "female"],
    "location_central": ["central", "walkable", "near", "office", "city", "location"],
    "local_culture": ["culture", "local", "markets", "authentic", "street"],
    "business_wifi": ["wifi", "work", "business", "meeting", "desk", "calls", "remote"],
    "quietness": ["quiet", "peaceful", "sleep", "restful", "noise", "soundproof"],
    "family_facilities": ["kids", "family", "children", "toddlers", "pool", "connecting"],
    "spa_wellness": ["spa", "wellness", "retreat", "yoga", "massage"],
    "service": ["service", "staff", "helpful", "attentive"],
    "luxury": ["luxury", "five-star", "premium", "refined", "privacy"],
    "value": ["value", "budget", "cheap", "affordable", "cost"],
    "nightlife": ["nightlife", "bars", "clubs", "party"],
    "dining": ["dining", "restaurant", "food", "breakfast", "culinary"],
    "accessibility": ["wheelchair", "step-free", "accessible", "mobility", "ramps"],
    "beach_access": ["beach", "sea", "beachfront", "shore"],
    "cleanliness": ["clean", "spotless", "housekeeping", "bathroom", "hygiene"],
}


def infer_archetype(description: str) -> str:
    text = description.lower()
    scores = Counter()
    for archetype, words in KEYWORDS.items():
        for keyword in words:
            if keyword in text:
                scores[archetype] += 1
    if not scores:
        return "solo_female_culture"
    return scores.most_common(1)[0][0]


def parse_profile(profile_id: str, description: str) -> dict:
    archetype = infer_archetype(description)
    weights = PROFILE_WEIGHTS[archetype]
    return {
        "profile_id": profile_id,
        "description": description,
        "archetype": archetype,
        "desired_dims": list(weights.keys()),
        "weights": weights,
        "critical_dims": CRITICAL_DIMS.get(archetype, []),
        "intent_method": "curated archetype weights",
    }


def _keyword_intent(text: str) -> dict:
    low = text.lower()
    stemmed = set(normalized_tokens(text))
    hits = Counter()
    for aspect, words in CUSTOM_ASPECT_KEYWORDS.items():
        for word in words:
            if word in low or any(token in stemmed for token in normalized_tokens(word)):
                hits[aspect] += 1
    if not hits:
        return {
            "weights": {},
            "desired_dims": [],
            "critical_dims": [],
            "matches": [],
            "method": "NLTK normalized keyword fallback",
            "confidence": 0.0,
        }
    total = sum(hits.values())
    weights = {aspect: round(count / total, 4) for aspect, count in hits.items()}
    critical = []
    if any(term in low for term in ["wheelchair", "step-free", "step free", "accessible", "mobility"]):
        critical.append("accessibility")
    if any(term in low for term in ["safe", "safety", "solo female", "woman traveling alone", "travelling alone"]):
        critical.append("safety")
    return {
        "weights": weights,
        "desired_dims": list(weights),
        "critical_dims": critical,
        "matches": [
            {"aspect": aspect, "score": weight, "neural_score": 0.0, "lexical_score": weight}
            for aspect, weight in sorted(weights.items(), key=lambda item: item[1], reverse=True)
        ],
        "method": "NLTK normalized keyword fallback",
        "confidence": round(max(weights.values()), 4),
    }


def parse_custom_intent(text: str, semantic_engine: "SemanticReviewEngine | None" = None) -> dict:
    """Interpret a free-text request with embeddings and a safe lexical fallback."""
    clean = (text or "").strip()
    if not clean:
        return _keyword_intent(clean)
    if semantic_engine is not None:
        try:
            semantic = semantic_engine.interpret_intent(clean)
            if semantic.get("weights"):
                return semantic
        except Exception:
            pass
    return _keyword_intent(clean)
