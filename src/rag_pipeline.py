from __future__ import annotations

import pandas as pd

from .grounded_llm import GroundedAnswerGenerator
from .profile_parser import parse_custom_intent
from .semantic_engine import SemanticReviewEngine


class SemanticRAGPipeline:
    """Orchestrate intent interpretation, hotel ranking, retrieval and answers."""

    def __init__(
        self,
        semantic_engine: SemanticReviewEngine,
        answer_generator: GroundedAnswerGenerator,
    ) -> None:
        self.semantic_engine = semantic_engine
        self.answer_generator = answer_generator

    def search(
        self,
        query: str,
        observations: pd.DataFrame,
        top_k: int = 30,
        hotel_ids: list[str] | None = None,
        verified_only: bool = False,
        prefer_llm: bool = True,
    ) -> dict:
        clean = (query or "").strip()
        if not clean:
            raise ValueError("A non-empty semantic query is required")

        intent = parse_custom_intent(clean, semantic_engine=self.semantic_engine)
        hotel_results = self.semantic_engine.hotel_search_summary(
            clean,
            observations,
            hotel_ids=hotel_ids,
            verified_only=verified_only,
        )

        evidence_hotel_ids = hotel_ids
        if evidence_hotel_ids is None and not hotel_results.empty:
            evidence_hotel_ids = hotel_results.head(8)["hotel_id"].astype(str).tolist()

        evidence = self.semantic_engine.retrieve_evidence(
            clean,
            observations,
            top_k=top_k,
            hotel_ids=evidence_hotel_ids,
            verified_only=verified_only,
        )
        answer = self.answer_generator.generate(
            clean,
            evidence.head(14),
            prefer_llm=prefer_llm,
        )

        return {
            "query": clean,
            "intent": intent,
            "evidence": evidence,
            "answer": answer,
            "hotel_results": hotel_results,
        }
