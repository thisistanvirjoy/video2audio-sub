"""Confidence scoring utilities for ASR segments."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ConfidenceResult:
    """Confidence score result for a segment."""

    score: float
    bucket: str


def compute_confidence(
    avg_logprob: Optional[float],
    no_speech_prob: Optional[float],
    speech_ratio: Optional[float],
    duration: Optional[float],
    text: str,
) -> ConfidenceResult:
    """Compute a confidence score for a segment.

    Args:
        avg_logprob: Average log probability from ASR (typically negative).
        no_speech_prob: Probability that the segment contains no speech.
        speech_ratio: Ratio of speech frames to total frames (0-1).
        duration: Segment duration in seconds.
        text: Transcript text.

    Returns:
        ConfidenceResult with score [0,1] and bucket label.
    """
    score = 0.0

    # Base score from logprob (normalize from typical range [-1.5, 0])
    if avg_logprob is not None:
        score_logprob = (avg_logprob + 1.5) / 1.5
        score_logprob = max(0.0, min(1.0, score_logprob))
        score += 0.5 * score_logprob

    # Penalize no-speech probability
    if no_speech_prob is not None:
        score += 0.3 * (1.0 - max(0.0, min(1.0, no_speech_prob)))

    # Reward speech ratio
    if speech_ratio is not None:
        score += 0.15 * max(0.0, min(1.0, speech_ratio))

    # Penalize very short or empty text
    if not text or len(text.strip()) < 3:
        score *= 0.5

    # Penalize very short segments (<2s) or too long (>30s)
    if duration is not None:
        if duration < 2.0:
            score *= 0.6
        elif duration > 30.0:
            score *= 0.7

    score = max(0.0, min(1.0, score))

    if score >= 0.75:
        bucket = "high"
    elif score >= 0.5:
        bucket = "medium"
    else:
        bucket = "low"

    return ConfidenceResult(score=score, bucket=bucket)

