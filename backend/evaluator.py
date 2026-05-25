"""Per-query evaluation metrics.

These are heuristic, not ground-truth labels — they answer "did the pipeline
retrieve well and produce something specific" rather than "was the answer
factually correct". Tracked over time, they highlight weak retrievals and
projects that need richer READMEs.
"""

from __future__ import annotations

import re
from typing import Any

from langchain_core.documents import Document


# Match numbers (with optional decimals/percent) followed by common units OR
# common ML/CS metric keywords. The two patterns cover most factual numeric
# claims a portfolio answer would contain.
_UNIT_PATTERN = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*"
    r"(?:%|percent|ms|sec(?:s|ond(?:s)?)?|fps|hz|"
    r"[kmgt]?b|[kmg]?bps|[kmg]?hz|"
    r"cm|mm|m(?:eter[s]?)?|km|"
    r"px|pixels?|samples?|images?|frames?|epochs?|"
    r"params?|parameters?|tokens?|stations?|games?|fields?)\b",
    re.IGNORECASE,
)
_METRIC_KEYWORD_PATTERN = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*[%]?\s*"
    r"(?:accuracy|precision|recall|auc|map|f1[- ]?score|f1|"
    r"win[- ]?rate|loss|score|wer|cer|bleu|rouge|iou|psnr|ssim)\b",
    re.IGNORECASE,
)
_BARE_PCT_OR_RANGE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|cm|mm|m|s)\b|"
    r"\b\d+\s*[-–to]+\s*\d+\s*(?:%|cm|mm|m|ms|s)\b",
    re.IGNORECASE,
)


def has_quantitative_metrics(text: str) -> bool:
    if not text:
        return False
    return bool(
        _UNIT_PATTERN.search(text)
        or _METRIC_KEYWORD_PATTERN.search(text)
        or _BARE_PCT_OR_RANGE.search(text)
    )


def _rescale_relevance(raw: float) -> float:
    """Map raw Chroma relevance (typically 0.15-0.55) onto a 0-1 confidence
    scale that better reflects answer quality to a human reader.

    Anchors:
      0.15 -> 0.30 (floor we still accept)
      0.30 -> 0.65
      0.45 -> 0.85
      0.55+ -> 0.95
    Anything below the floor is clamped to 0.
    """
    if raw <= 0.0:
        return 0.0
    if raw < 0.15:
        return round(raw / 0.15 * 0.30, 3)
    if raw < 0.30:
        return round(0.30 + (raw - 0.15) / 0.15 * 0.35, 3)
    if raw < 0.45:
        return round(0.65 + (raw - 0.30) / 0.15 * 0.20, 3)
    if raw < 0.55:
        return round(0.85 + (raw - 0.45) / 0.10 * 0.10, 3)
    return 0.95


def compute_metrics(
    answer: str,
    scored_documents: list[tuple[Document, float]],
    latency_ms: int,
) -> dict[str, Any]:
    """Compute per-query metrics for the /chat response and SQLite log."""
    if scored_documents:
        scores = [s for _, s in scored_documents]
        retrieval_score = round(sum(scores) / len(scores), 3)
        unique_projects = {doc.metadata.get("project_name", "?") for doc, _ in scored_documents}
        source_count = len(unique_projects)
    else:
        retrieval_score = 0.0
        source_count = 0

    response_length = len(answer.split())
    has_metrics = has_quantitative_metrics(answer)

    rescaled = _rescale_relevance(retrieval_score)
    confidence = round(rescaled * (1.0 if source_count > 0 else 0.5), 3)
    if has_metrics and confidence > 0:
        confidence = round(min(1.0, confidence + 0.05), 3)

    return {
        "retrieval_score": retrieval_score,
        "source_count": source_count,
        "response_length": response_length,
        "has_metrics": has_metrics,
        "confidence": confidence,
        "latency_ms": latency_ms,
    }
