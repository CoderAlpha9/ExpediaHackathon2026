from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Iterable

import faiss
import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer

from .config import (
    ASPECTS,
    ASPECT_DESCRIPTIONS,
    ASPECT_QUERY_EXAMPLES,
    SEMANTIC_EMBEDDINGS_PATH,
    SEMANTIC_INDEX_PATH,
    SEMANTIC_METADATA_PATH,
    SEMANTIC_MODEL_DIR,
)
from .text_processing import lexical_overlap, normalized_tokens

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class SemanticMatch:
    aspect: str
    score: float
    neural_score: float
    lexical_score: float
    direct_score: float


class SemanticReviewEngine:
    """Local sentence embedding and FAISS retrieval layer.

    The bundled encoder is a compact SentenceTransformers model trained on the
    supplied review vocabulary and StayLens aspect taxonomy. It works without
    external model downloads.
    """

    def __init__(
        self,
        model_path: str | Path | None = None,
        index_path: str | Path | None = None,
        metadata_path: str | Path | None = None,
        embeddings_path: str | Path | None = None,
    ) -> None:
        torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
        self.model_path = Path(model_path or ROOT / SEMANTIC_MODEL_DIR)
        self.index_path = Path(index_path or ROOT / SEMANTIC_INDEX_PATH)
        self.metadata_path = Path(metadata_path or ROOT / SEMANTIC_METADATA_PATH)
        self.embeddings_path = Path(embeddings_path or ROOT / SEMANTIC_EMBEDDINGS_PATH)
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Semantic model not found at {self.model_path}. Run tools/train_semantic_model.py."
            )
        self.model = SentenceTransformer(str(self.model_path), device="cpu")
        self.dimension = int(self.model.get_sentence_embedding_dimension())
        self._aspect_names = list(ASPECTS)
        self._aspect_texts = [ASPECT_DESCRIPTIONS[a] for a in self._aspect_names]
        self._aspect_embeddings = self.encode(self._aspect_texts)
        self.index: faiss.Index | None = None
        self.metadata: list[dict] = []
        self._template_cache: dict[tuple[str, int], list[dict]] = {}
        self._query_embedding_cache: dict[str, np.ndarray] = {}
        self._load_index_if_present()

    def encode(self, texts: Iterable[str]) -> np.ndarray:
        values = list(texts)
        if not values:
            return np.empty((0, self.dimension), dtype=np.float32)
        return np.asarray(
            self.model.encode(
                values,
                normalize_embeddings=True,
                show_progress_bar=False,
                convert_to_numpy=True,
            ),
            dtype=np.float32,
        )

    def _load_index_if_present(self) -> None:
        if self.index_path.exists() and self.metadata_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))

    def build_index(self, observations: pd.DataFrame) -> dict:
        required = {"sentence", "aspect", "sentiment"}
        if not required.issubset(observations.columns):
            raise ValueError(f"Observations must contain {sorted(required)}")

        unique = (
            observations.groupby(["sentence", "aspect", "sentiment"], as_index=False)
            .agg(
                observation_count=("review_id", "count"),
                verified_count=("verified", "sum"),
            )
            .sort_values(["aspect", "sentiment", "sentence"])
            .reset_index(drop=True)
        )
        texts = unique["sentence"].astype(str).tolist()
        embeddings = self.encode(texts)
        index = faiss.IndexFlatIP(self.dimension)
        index.add(embeddings)

        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(self.index_path))
        np.save(self.embeddings_path, embeddings)
        self.metadata = unique.to_dict(orient="records")
        self.metadata_path.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")
        self.index = index

        return {
            "backend": "SentenceTransformers and FAISS",
            "model": self.model_path.name,
            "embedding_dimension": self.dimension,
            "indexed_sentence_templates": int(len(unique)),
            "indexed_observations": int(unique["observation_count"].sum()),
            "index_type": "FAISS IndexFlatIP",
        }

    def status(self) -> dict:
        manifest_path = self.model_path / "staylens_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        return {
            "model_ready": self.model_path.exists(),
            "index_ready": self.index is not None,
            "model_name": manifest.get("model_name", self.model_path.name),
            "architecture": manifest.get("architecture", "SentenceTransformers encoder"),
            "embedding_dimension": self.dimension,
            "indexed_sentence_templates": len(self.metadata),
            "external_download_required": manifest.get("external_download_required", False),
        }

    def interpret_intent(self, text: str, top_k: int = 6) -> dict:
        clean = (text or "").strip()
        if not clean:
            return {
                "weights": {},
                "desired_dims": [],
                "critical_dims": [],
                "matches": [],
                "method": "sentence-transformer",
                "confidence": 0.0,
            }

        from .profile_parser import CUSTOM_ASPECT_KEYWORDS

        query_embedding = self.encode([clean])[0]
        neural = self._aspect_embeddings @ query_embedding
        tokens = set(normalized_tokens(clean))
        low = clean.lower()

        combined = []
        for idx, aspect in enumerate(self._aspect_names):
            reference_text = " ".join([ASPECT_DESCRIPTIONS[aspect], *ASPECT_QUERY_EXAMPLES[aspect]])
            lexical = lexical_overlap(clean, reference_text)
            examples_tokens = set(normalized_tokens(reference_text))
            token_overlap = 0.0
            if tokens and examples_tokens:
                token_overlap = min(1.0, len(tokens & examples_tokens) / max(1, min(4, len(tokens))))

            direct_hits = sum(1 for term in CUSTOM_ASPECT_KEYWORDS.get(aspect, []) if term in low)
            direct_score = min(1.0, direct_hits / 2.0)
            neural_relative = float(neural[idx])
            combined_score = (
                0.35 * neural_relative
                + 0.20 * lexical
                + 0.15 * token_overlap
                + 0.30 * direct_score
            )
            combined.append((aspect, combined_score, neural_relative, lexical, direct_score))

        combined.sort(key=lambda item: item[1], reverse=True)
        selected = combined[:top_k]
        raw = np.asarray([item[1] for item in selected], dtype=float)
        # Softmax uses relative evidence, so negative cosine values remain usable.
        scaled = np.exp((raw - raw.max()) / 0.22)
        probabilities = scaled / scaled.sum()

        matches = [
            SemanticMatch(
                aspect=item[0],
                score=round(float(probabilities[i]), 4),
                neural_score=round(float(item[2]), 4),
                lexical_score=round(float(item[3]), 4),
                direct_score=round(float(item[4]), 4),
            )
            for i, item in enumerate(selected)
        ]

        # Keep enough dimensions to express compound queries without adding noise.
        retained = [
            match for match in matches
            if match.score >= 0.13 or match.direct_score > 0
        ][:5]
        if not retained:
            retained = matches[:3]
        total = sum(match.score for match in retained) or 1.0
        weights = {match.aspect: round(match.score / total, 4) for match in retained}

        low = clean.lower()
        critical = []
        if any(term in low for term in ["wheelchair", "step free", "step-free", "reduced mobility", "accessible"]):
            critical.append("accessibility")
        if any(term in low for term in ["solo woman", "solo female", "traveling alone", "travelling alone", "safety", "safe at night"]):
            critical.append("safety")

        confidence = float(probabilities[0] - probabilities[min(2, len(probabilities) - 1)])
        return {
            "weights": weights,
            "desired_dims": list(weights),
            "critical_dims": critical,
            "matches": [match.__dict__ for match in matches],
            "method": "bundled SentenceTransformers encoder with NLTK lexical calibration",
            "confidence": round(max(0.0, min(1.0, confidence + probabilities[0])), 4),
        }

    def search_templates(self, query: str, top_k: int = 12) -> list[dict]:
        if self.index is None:
            raise RuntimeError("Semantic index is not ready. Run python run_pipeline.py first.")
        cache_key = (query.strip().lower(), int(top_k))
        if cache_key in self._template_cache:
            return [dict(item) for item in self._template_cache[cache_key]]
        query_key = query.strip().lower()
        query_embedding = self._query_embedding_cache.get(query_key)
        if query_embedding is None:
            query_embedding = self.encode([query])
            self._query_embedding_cache[query_key] = query_embedding
        scores, indices = self.index.search(query_embedding, min(top_k, len(self.metadata)))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            item = dict(self.metadata[int(idx)])
            item["similarity"] = round(float(score), 4)
            results.append(item)
        self._template_cache[cache_key] = [dict(item) for item in results]
        return results

    def _candidate_evidence(
        self,
        query: str,
        observations: pd.DataFrame,
        template_k: int = 24,
        hotel_ids: list[str] | None = None,
        verified_only: bool = False,
    ) -> pd.DataFrame:
        templates = self.search_templates(query, top_k=template_k)
        intent = self.interpret_intent(query, top_k=6)
        allowed_aspects = set(intent.get("desired_dims", []))
        if allowed_aspects:
            templates = [item for item in templates if item.get("aspect") in allowed_aspects]
        if not templates:
            return pd.DataFrame()
        similarity = {item["sentence"]: float(item["similarity"]) for item in templates}
        scoped = observations[observations["sentence"].isin(similarity)].copy()
        if hotel_ids:
            scoped = scoped[scoped["hotel_id"].isin(hotel_ids)]
        if verified_only:
            scoped = scoped[scoped["verified"].astype(bool)]
        if scoped.empty:
            return scoped
        scoped["semantic_similarity"] = scoped["sentence"].map(similarity).astype(float)
        scoped["review_date"] = pd.to_datetime(scoped["review_date"])
        min_score = float(scoped["semantic_similarity"].min())
        max_score = float(scoped["semantic_similarity"].max())
        denominator = max(1e-6, max_score - min_score)
        scoped["semantic_relevance"] = (scoped["semantic_similarity"] - min_score) / denominator
        max_date = scoped["review_date"].max()
        age_days = (max_date - scoped["review_date"]).dt.days.clip(lower=0)
        scoped["recency_weight"] = np.exp(-age_days / 730.0)
        scoped["retrieval_score"] = (
            0.70 * scoped["semantic_relevance"]
            + 0.18 * scoped["verified"].astype(float)
            + 0.12 * scoped["recency_weight"]
        )
        return scoped

    def retrieve_evidence(
        self,
        query: str,
        observations: pd.DataFrame,
        top_k: int = 24,
        hotel_ids: list[str] | None = None,
        verified_only: bool = False,
    ) -> pd.DataFrame:
        scoped = self._candidate_evidence(
            query,
            observations,
            template_k=max(12, min(40, top_k)),
            hotel_ids=hotel_ids,
            verified_only=verified_only,
        )
        if scoped.empty:
            return scoped
        scoped = scoped.sort_values(
            ["retrieval_score", "verified", "review_date"],
            ascending=[False, False, False],
        ).drop_duplicates(["hotel_id", "sentence", "sentiment"])

        def diversify(frame: pd.DataFrame, quota: int) -> list[int]:
            selected: list[int] = []
            sentence_counts: dict[str, int] = {}
            hotel_counts: dict[str, int] = {}
            sentence_cap = max(1, quota // 8)
            hotel_cap = max(2, quota // 4)
            for idx, row in frame.iterrows():
                sentence = str(row["sentence"])
                hotel_id = str(row["hotel_id"])
                if sentence_counts.get(sentence, 0) >= sentence_cap:
                    continue
                if hotel_counts.get(hotel_id, 0) >= hotel_cap:
                    continue
                selected.append(idx)
                sentence_counts[sentence] = sentence_counts.get(sentence, 0) + 1
                hotel_counts[hotel_id] = hotel_counts.get(hotel_id, 0) + 1
                if len(selected) >= quota:
                    break
            return selected

        positive_quota = int(round(top_k * 0.6))
        negative_quota = top_k - positive_quota
        positive_idx = diversify(scoped[scoped["sentiment"] > 0], positive_quota)
        negative_idx = diversify(scoped[scoped["sentiment"] < 0], negative_quota)
        selected_idx = positive_idx + negative_idx
        selected = scoped.loc[selected_idx] if selected_idx else scoped.head(0)
        if len(selected) < top_k:
            remaining = scoped.drop(index=selected.index, errors="ignore")
            fill_idx = diversify(remaining, top_k - len(selected))
            if fill_idx:
                selected = pd.concat([selected, remaining.loc[fill_idx]], ignore_index=False)
        return selected.sort_values(
            ["retrieval_score", "verified", "review_date"],
            ascending=[False, False, False],
        ).head(top_k)


    def hotel_search_summary(
        self,
        query: str,
        observations: pd.DataFrame,
        hotel_ids: list[str] | None = None,
        verified_only: bool = False,
    ) -> pd.DataFrame:
        """Aggregate all matched evidence for hotel-level semantic search ranking."""
        evidence = self._candidate_evidence(
            query,
            observations,
            template_k=40,
            hotel_ids=hotel_ids,
            verified_only=verified_only,
        )
        if evidence.empty:
            return pd.DataFrame()
        evidence = evidence.copy()
        evidence["signed_match"] = evidence["retrieval_score"] * evidence["sentiment"]
        evidence["positive_weight"] = evidence["retrieval_score"].where(evidence["sentiment"] > 0, 0.0)
        evidence["negative_weight"] = evidence["retrieval_score"].where(evidence["sentiment"] < 0, 0.0)
        summary = evidence.groupby(
            ["hotel_id", "hotel_name", "hotel_category"],
            as_index=False,
        ).agg(
            evidence_count=("review_id", "count"),
            aspects_covered=("aspect", "nunique"),
            semantic_match=("retrieval_score", "mean"),
            net_evidence=("signed_match", "sum"),
            positive_weight=("positive_weight", "sum"),
            negative_weight=("negative_weight", "sum"),
            positive_mentions=("sentiment", lambda values: int((values > 0).sum())),
            caution_mentions=("sentiment", lambda values: int((values < 0).sum())),
        )
        total_weight = (summary["positive_weight"] + summary["negative_weight"]).replace(0, 1)
        summary["evidence_balance"] = (
            summary["positive_weight"] - summary["negative_weight"]
        ) / total_weight
        desired_count = max(1, len(self.interpret_intent(query).get("desired_dims", [])))
        summary["coverage_score"] = (summary["aspects_covered"] / desired_count).clip(0, 1)
        volume_confidence = np.minimum(1.0, np.sqrt(summary["evidence_count"]) / 5.0)
        summary["search_score"] = (
            0.38 * summary["semantic_match"]
            + 0.37 * ((summary["evidence_balance"] + 1.0) / 2.0)
            + 0.15 * summary["coverage_score"]
            + 0.10 * volume_confidence
        )
        return summary.sort_values(["search_score", "evidence_count"], ascending=False)

    def hotel_semantic_scores(self, query: str, observations: pd.DataFrame) -> pd.DataFrame:
        evidence = self._candidate_evidence(query, observations, template_k=40)
        if evidence.empty:
            return pd.DataFrame(columns=["hotel_id", "semantic_relevance", "semantic_mentions"])
        evidence = evidence.copy()
        evidence["signed_signal"] = evidence["retrieval_score"] * evidence["sentiment"].astype(float)
        grouped = evidence.groupby("hotel_id").agg(
            signed_signal=("signed_signal", "sum"),
            total_weight=("retrieval_score", "sum"),
            semantic_mentions=("review_id", "count"),
        ).reset_index()
        grouped["semantic_relevance"] = 0.5 + 0.5 * (
            grouped["signed_signal"] / grouped["total_weight"].replace(0, np.nan)
        ).fillna(0.0)
        confidence = np.minimum(1.0, np.sqrt(grouped["semantic_mentions"]) / 5.0)
        grouped["semantic_relevance"] = 0.5 + (grouped["semantic_relevance"] - 0.5) * confidence
        return grouped[["hotel_id", "semantic_relevance", "semantic_mentions"]]


def load_semantic_engine() -> SemanticReviewEngine:
    return SemanticReviewEngine()
