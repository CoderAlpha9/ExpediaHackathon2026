from __future__ import annotations

from collections import Counter
import os
from pathlib import Path
from typing import Iterable

import pandas as pd

from .config import DEFAULT_HF_GENERATOR
from .insights import label_aspect

ROOT = Path(__file__).resolve().parents[1]


class GroundedAnswerGenerator:
    """Generate a concise answer from retrieved review evidence.

    A local Hugging Face FLAN-T5 model is used when it is installed under
    models/flan-t5-small. The evidence-native fallback is always available, so
    the product remains usable on machines without the optional model files.
    """

    def __init__(self, model_name: str = DEFAULT_HF_GENERATOR, local_dir: str | Path | None = None) -> None:
        self.model_name = model_name
        self.local_dir = Path(local_dir or ROOT / "models" / "flan-t5-small")
        self._tokenizer = None
        self._model = None

    def status(self) -> dict:
        ready = (self.local_dir / "config.json").exists()
        return {
            "ready": ready,
            "model_name": self.model_name,
            "local_path": str(self.local_dir.relative_to(ROOT)) if self.local_dir.is_relative_to(ROOT) else str(self.local_dir),
            "backend": "Hugging Face Transformers" if ready else "Evidence-native fallback",
        }

    def _load(self) -> bool:
        if self._model is not None and self._tokenizer is not None:
            return True
        if not (self.local_dir / "config.json").exists():
            return False
        try:
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(str(self.local_dir), local_files_only=True)
            self._model = AutoModelForSeq2SeqLM.from_pretrained(str(self.local_dir), local_files_only=True)
            self._model.eval()
            return True
        except Exception:
            self._tokenizer = None
            self._model = None
            return False

    @staticmethod
    def _evidence_lines(evidence: pd.DataFrame, limit: int = 10) -> list[str]:
        if evidence.empty:
            return []
        lines = []
        for row in evidence.head(limit).itertuples(index=False):
            polarity = "positive" if int(row.sentiment) > 0 else "negative"
            lines.append(
                f"{row.hotel_id} | {row.hotel_name} | {row.aspect} | {polarity} | {row.review_id}: {row.sentence}"
            )
        return lines

    def _generate_with_model(self, query: str, evidence: pd.DataFrame) -> str | None:
        if not self._load():
            return None
        lines = self._evidence_lines(evidence)
        if not lines:
            return None
        prompt = (
            "You are a hotel review analyst. Answer the traveler query using only the supplied evidence. "
            "Name the strongest hotel options, mention one caution when present, and do not invent facts. "
            "Keep the answer below 100 words.\n\n"
            f"Traveler query: {query}\n\nEvidence:\n" + "\n".join(lines)
        )
        encoded = self._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=768)
        output = self._model.generate(
            **encoded,
            max_new_tokens=120,
            num_beams=4,
            no_repeat_ngram_size=3,
            length_penalty=0.9,
            early_stopping=True,
        )
        text = self._tokenizer.decode(output[0], skip_special_tokens=True).strip()
        return text or None

    @staticmethod
    def _fallback(query: str, evidence: pd.DataFrame) -> str:
        if evidence.empty:
            return "No review evidence matched this request closely enough. Broaden the wording or remove a filter."

        hotel_rows = []
        for hotel_id, group in evidence.groupby("hotel_id"):
            positive = group[group["sentiment"] > 0]
            negative = group[group["sentiment"] < 0]
            weighted = float((group["retrieval_score"] * group["sentiment"]).sum())
            hotel_rows.append(
                {
                    "hotel_id": hotel_id,
                    "hotel_name": group["hotel_name"].iloc[0],
                    "weighted": weighted,
                    "positive": len(positive),
                    "negative": len(negative),
                    "top_aspects": [a for a, _ in Counter(positive["aspect"]).most_common(3)],
                    "caution": Counter(negative["aspect"]).most_common(1),
                    "aspect_count": int(positive["aspect"].nunique()),
                }
            )
        hotel_rows.sort(
            key=lambda row: (row["aspect_count"], row["weighted"], row["positive"]),
            reverse=True,
        )
        top = hotel_rows[:3]
        parts = []
        for row in top:
            strengths = ", ".join(label_aspect(a).lower() for a in row["top_aspects"]) or "the requested priorities"
            if row["positive"] > 0:
                phrase = f"{row['hotel_name']} has strong matching evidence for {strengths}"
            else:
                phrase = f"{row['hotel_name']} is relevant to the request, but the retrieved evidence is cautionary"
            if row["caution"]:
                phrase += f", with some caution around {label_aspect(row['caution'][0][0]).lower()}"
            parts.append(phrase)
        return ". ".join(parts) + ". The answer is based only on the retrieved review snippets shown below."

    def generate(self, query: str, evidence: pd.DataFrame, prefer_llm: bool = True) -> dict:
        mode = "evidence-native"
        answer = None
        if prefer_llm:
            answer = self._generate_with_model(query, evidence)
            if answer:
                mode = "local-open-source-llm"
        if not answer:
            answer = self._fallback(query, evidence)
        return {
            "answer": answer,
            "mode": mode,
            "model": self.model_name if mode == "local-open-source-llm" else "deterministic grounded summarizer",
            "evidence_count": int(len(evidence)),
        }
