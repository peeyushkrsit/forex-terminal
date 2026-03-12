"""
FinBERT-based sentiment analyser for financial text.
Falls back to a lightweight lexicon-based approach when torch/transformers
are not available in the current environment.
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)

# Attempt to load the heavy ML stack; gracefully degrade if absent
try:
    from transformers import pipeline  # type: ignore
    import torch  # type: ignore

    _TRANSFORMERS_AVAILABLE = True
except ImportError:
    _TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers/torch not available; using lexicon-based sentiment.")

from backend.config import settings


class SentimentAnalyzer:
    """Sentiment classifier for financial headlines and text."""

    def __init__(self) -> None:
        self._pipeline = None
        self._lexicon_pos = {
            "bullish", "rally", "surge", "gain", "rise", "positive", "growth",
            "strong", "beat", "outperform", "upgrade", "profit", "record",
            "soar", "jump", "boost", "recovery", "optimism",
        }
        self._lexicon_neg = {
            "bearish", "drop", "fall", "decline", "loss", "negative", "weak",
            "miss", "underperform", "downgrade", "deficit", "slump", "crash",
            "plunge", "risk", "fear", "recession", "concern", "worry",
        }

    def _load_pipeline(self) -> None:
        """Lazy-load the FinBERT pipeline on first use."""
        if self._pipeline is not None or not _TRANSFORMERS_AVAILABLE:
            return
        try:
            self._pipeline = pipeline(
                "text-classification",
                model=settings.sentiment_model,
                device=0 if (_TRANSFORMERS_AVAILABLE and torch.cuda.is_available()) else -1,
            )
            logger.info("FinBERT pipeline loaded.")
        except Exception as exc:
            logger.error("Failed to load FinBERT: %s", exc)
            self._pipeline = None

    def analyze(self, text: str) -> Dict:
        """Return sentiment label and score for a single piece of text."""
        self._load_pipeline()
        if self._pipeline:
            return self._finbert_analyze(text)
        return self._lexicon_analyze(text)

    def analyze_batch(self, texts: List[str]) -> List[Dict]:
        """Analyse a list of texts efficiently."""
        self._load_pipeline()
        if self._pipeline:
            try:
                results = self._pipeline(texts, truncation=True, max_length=512)
                return [_map_finbert_result(r) for r in results]
            except Exception as exc:
                logger.error("FinBERT batch error: %s", exc)
        return [self._lexicon_analyze(t) for t in texts]

    # ------------------------------------------------------------------
    def _finbert_analyze(self, text: str) -> Dict:
        try:
            result = self._pipeline(text, truncation=True, max_length=512)[0]
            return _map_finbert_result(result)
        except Exception as exc:
            logger.error("FinBERT inference error: %s", exc)
            return self._lexicon_analyze(text)

    def _lexicon_analyze(self, text: str) -> Dict:
        words = set(text.lower().split())
        pos_count = len(words & self._lexicon_pos)
        neg_count = len(words & self._lexicon_neg)

        if pos_count > neg_count:
            label, score = "positive", round(0.5 + min(pos_count * 0.1, 0.45), 2)
        elif neg_count > pos_count:
            label, score = "negative", round(0.5 + min(neg_count * 0.1, 0.45), 2)
        else:
            label, score = "neutral", 0.5

        return {"sentiment": label, "score": score, "confidence": score}


def _map_finbert_result(result: Dict) -> Dict:
    """Map a HuggingFace pipeline result to our standard format."""
    label_map = {"positive": "positive", "negative": "negative", "neutral": "neutral"}
    label = label_map.get(result.get("label", "neutral").lower(), "neutral")
    score = float(result.get("score", 0.5))
    return {"sentiment": label, "score": score, "confidence": score}


# Module-level singleton
sentiment_analyzer = SentimentAnalyzer()
