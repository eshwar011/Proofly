"""
Statistical AI-Generated Text Detection Heuristic Service.
IMPORTANT: No statistical detector can prove with 100% certainty that text is AI-generated.
This module computes transparent, deterministic linguistic signals:
- Sentence-length burstiness (human writing typically has higher variance).
- Type-token lexical diversity (TTR).
- Density of common LLM phrasing markers & overly symmetric transition patterns.
- Repeated n-gram ratio (formulaic phrasing).
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, List

COMMON_AI_PHRASES = [
    "delve into", "it is important to note", "in conclusion", "furthermore",
    "moreover", "additionally", "comprehensive overview", "plays a crucial role",
    "in today's fast-paced world", "tapestry", "testament to", "landscape of",
    "multifaceted", "nuanced understanding", "seamlessly", "pivotal role",
    "leverage", "facilitate", "underscores the importance", "it is worth noting",
    "robust framework", "ever-evolving", "holistic approach", "foster",
    "navigating the complexities", "paradigm shift", "synergy", "embark on",
]


def analyze_text_authenticity(text: str) -> Dict[str, Any]:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    words = re.findall(r"[A-Za-z']+", cleaned.lower())
    word_count = len(words)

    if word_count < 35:
        return {
            "supported": False,
            "word_count": word_count,
            "ai_likelihood": None,
            "metrics": {},
            "indicators": [],
            "note": (
                "Insufficient prose text (<35 words) for meaningful linguistic AI-text analysis. "
                "Certificates, IDs, and short forms are evaluated primarily via structural and visual forensics."
            ),
        }

    sentences = [s.strip() for s in re.split(r"[.!?]+", cleaned) if len(s.strip().split()) >= 3]
    sentence_lengths = [len(re.findall(r"[A-Za-z']+", s)) for s in sentences] or [word_count]

    mean_len = sum(sentence_lengths) / len(sentence_lengths)
    variance = sum((l - mean_len) ** 2 for l in sentence_lengths) / len(sentence_lengths)
    std_len = math.sqrt(variance)
    # Coefficient of variation (burstiness proxy)
    burstiness = (std_len / mean_len) if mean_len > 0 else 0.0

    # Type-token ratio over windowed sample to avoid length bias
    window = words[:250]
    ttr = len(set(window)) / len(window)

    # AI phrase matches
    lowered = cleaned.lower()
    phrase_hits = [p for p in COMMON_AI_PHRASES if p in lowered]
    phrase_density = (len(phrase_hits) / max(1, word_count / 100))

    # 3-gram repetition ratio
    trigrams = [" ".join(words[i:i + 3]) for i in range(max(0, len(words) - 2))]
    tri_counts = Counter(trigrams)
    repeated_trigrams = sum(c - 1 for c in tri_counts.values() if c > 1)
    repetition_ratio = repeated_trigrams / max(1, len(trigrams))

    # Deterministic scoring (0..100 likelihood proxy)
    score = 18.0  # neutral low baseline
    indicators: List[Dict[str, str]] = []

    if len(sentences) >= 4 and burstiness < 0.32:
        score += 24
        indicators.append({
            "severity": "medium",
            "title": "Low sentence-length burstiness",
            "detail": f"Sentence length variation is unusually uniform (CV={burstiness:.2f}), which can occur in AI-generated or heavily templated prose.",
        })
    elif len(sentences) >= 4 and burstiness < 0.45:
        score += 10
    elif len(sentences) >= 4 and burstiness >= 0.60:
        score -= 8

    if phrase_hits:
        add_pts = min(32, len(phrase_hits) * 9)
        score += add_pts
        sample = ", ".join(f'"{p}"' for p in phrase_hits[:4])
        indicators.append({
            "severity": "medium" if len(phrase_hits) >= 2 else "low",
            "title": f"Formulaic AI-associated phrasing ({len(phrase_hits)} hit{'s' if len(phrase_hits) > 1 else ''})",
            "detail": f"Detected phrasing frequently overrepresented in LLM outputs: {sample}.",
        })

    if repetition_ratio > 0.06:
        score += min(18, repetition_ratio * 160)
        indicators.append({
            "severity": "low",
            "title": "Elevated n-gram repetition",
            "detail": f"Repeated 3-word phrases represent {repetition_ratio * 100:.1f}% of text.",
        })

    if 0.48 <= ttr <= 0.62 and len(window) >= 120:
        score += 6

    ai_likelihood = round(max(4.0, min(92.0, score)), 1)

    return {
        "supported": True,
        "word_count": word_count,
        "sentence_count": len(sentences),
        "ai_likelihood": ai_likelihood,
        "metrics": {
            "burstiness_cv": round(burstiness, 3),
            "avg_sentence_words": round(mean_len, 1),
            "lexical_diversity_ttr": round(ttr, 3),
            "ngram_repetition_pct": round(repetition_ratio * 100, 2),
            "ai_phrase_hits": len(phrase_hits),
        },
        "phrase_hits": phrase_hits[:10],
        "indicators": indicators,
        "note": (
            "Computed via local statistical linguistic heuristics (burstiness, lexical diversity, phrase density, repetition). "
            "Formal/academic writing can resemble AI text — treat this as supporting evidence only."
        ),
    }
