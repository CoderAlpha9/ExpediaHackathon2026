from __future__ import annotations

from functools import lru_cache
import re

import nltk
import spacy
from nltk.stem import PorterStemmer
from nltk.tokenize import RegexpTokenizer

_TOKENIZER = RegexpTokenizer(r"[A-Za-z0-9']+")
_STEMMER = PorterStemmer()
_FALLBACK_SPLIT = re.compile(r"(?<=[.!?])\s+")


@lru_cache(maxsize=1)
def _spacy_pipeline():
    nlp = spacy.blank("en")
    nlp.add_pipe("sentencizer")
    return nlp


def split_sentences(text: str) -> list[str]:
    """Split review text with spaCy and retain a safe regex fallback."""
    if not isinstance(text, str) or not text.strip():
        return []
    try:
        doc = _spacy_pipeline()(text.strip())
        parts = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
        if parts:
            return parts
    except Exception:
        pass
    return [part.strip() for part in _FALLBACK_SPLIT.split(text) if part.strip()]


def normalized_tokens(text: str) -> list[str]:
    """Normalize intent text with NLTK tokenization and stemming."""
    if not isinstance(text, str):
        return []
    return [_STEMMER.stem(token.lower()) for token in _TOKENIZER.tokenize(text)]


def lexical_overlap(left: str, right: str) -> float:
    left_tokens = set(normalized_tokens(left))
    right_tokens = set(normalized_tokens(right))
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def nlp_stack_status() -> dict[str, str]:
    return {
        "spacy": spacy.__version__,
        "nltk": nltk.__version__,
        "sentence_splitter": "spaCy sentencizer",
        "query_normalizer": "NLTK RegexpTokenizer and PorterStemmer",
    }
