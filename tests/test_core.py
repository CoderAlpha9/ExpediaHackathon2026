from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.aspect_extractor import label_sentence, split_sentences
from src.grounded_llm import GroundedAnswerGenerator
from src.insights import label_aspect
from src.profile_parser import parse_custom_intent, parse_profile
from src.semantic_engine import SemanticReviewEngine
from src.validator import validate_official_output


def test_sentence_split_and_label():
    text = "Booked this for a short trip. Felt completely safe walking back alone at night; the area is well-lit and security was attentive."
    sentences = split_sentences(text)
    assert len(sentences) == 2
    assert label_sentence(sentences[1])[0] == "safety"
    assert label_sentence(sentences[1])[1] == 1


def test_profile_parser_business():
    profile = parse_profile("PX", "Corporate road-warrior, needs WiFi and quiet room for calls.")
    assert profile["archetype"] == "business"
    assert "business_wifi" in profile["desired_dims"]


def test_profile_parser_accessibility():
    profile = parse_profile("PX", "Wheelchair user, wants step-free accessibility and helpful staff.")
    assert profile["archetype"] == "accessibility"
    assert "accessibility" in profile["critical_dims"]


def test_official_validator_accepts_schema():
    records = [
        {
            "profile_id": "PX",
            "archetype": "business",
            "desired_dims": ["business_wifi"],
            "top_hotels": [
                {
                    "rank": index,
                    "hotel_id": f"H{index:03d}",
                    "hotel_name": f"Hotel {index}",
                    "hotel_category": "4-star",
                    "score": float(index),
                }
                for index in range(1, 6)
            ],
        }
    ]
    assert validate_official_output(records)["valid"] is True


def test_aspect_labels_are_human_readable():
    assert label_aspect("business_wifi") == "WiFi and work"


def test_semantic_intent_understands_unseen_wording():
    engine = SemanticReviewEngine()
    result = parse_custom_intent(
        "I use a wheelchair and need lifts, an accessible shower and a short trip into the city center.",
        semantic_engine=engine,
    )
    assert "accessibility" in result["desired_dims"]
    assert "accessibility" in result["critical_dims"]
    assert "sentence" in result["method"].lower()


def test_faiss_retrieval_returns_traceable_evidence():
    engine = SemanticReviewEngine()
    observations = pd.read_csv(ROOT / "data" / "processed" / "aspect_observations.csv")
    results = engine.retrieve_evidence(
        "reliable internet and a desk for work calls",
        observations,
        top_k=8,
    )
    assert not results.empty
    assert {"review_id", "sentence", "retrieval_score", "semantic_similarity"}.issubset(results.columns)
    assert "business_wifi" in set(results["aspect"])


def test_grounded_fallback_uses_only_retrieved_evidence():
    evidence = pd.DataFrame(
        [
            {
                "hotel_id": "H001",
                "hotel_name": "Hotel Alpha",
                "aspect": "business_wifi",
                "sentiment": 1,
                "review_id": "R1",
                "sentence": "The WiFi was reliable for calls.",
                "retrieval_score": 0.9,
            },
            {
                "hotel_id": "H001",
                "hotel_name": "Hotel Alpha",
                "aspect": "quietness",
                "sentiment": -1,
                "review_id": "R2",
                "sentence": "Street noise made sleep difficult.",
                "retrieval_score": 0.7,
            },
        ]
    )
    answer = GroundedAnswerGenerator().generate("quiet hotel with WiFi", evidence, prefer_llm=False)
    assert answer["mode"] == "evidence-native"
    assert "Hotel Alpha" in answer["answer"]
