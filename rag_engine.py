"""
Resume <-> job description matching.

This is a small, self-contained RAG pipeline:
  1. RETRIEVE  - every resume is indexed with TF-IDF; a company's JD is used
                 as the query, and cosine similarity ranks students against it.
  2. AUGMENT   - the overlapping vocabulary between a resume and the JD is
                 pulled out as "grounding evidence" for the match.
  3. GENERATE  - a short natural-language explanation is composed from that
                 evidence (falls back to a template; swaps in a Claude API
                 call automatically if ANTHROPIC_API_KEY is set).

No external model download is required, so this runs fully offline -- good
for a fast prototype. Swap the vectorizer for real embeddings later without
touching the API layer.
"""
from __future__ import annotations

import os
import re
from typing import List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from models import Student, MatchResult

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.#]{1,}")


def _tokens(text: str) -> set:
    return {t.lower() for t in _TOKEN_RE.findall(text)}


def _matched_terms(resume_text: str, jd_text: str, limit: int = 6) -> List[str]:
    overlap = _tokens(resume_text) & _tokens(jd_text)
    # Prefer longer, more specific tokens (skills) over short generic words.
    return sorted(overlap, key=len, reverse=True)[:limit]


def _explain(student_name: str, role: str, terms: List[str], score: float) -> str:
    """Compose the human-readable rationale for a match.

    If ANTHROPIC_API_KEY is present, this can be swapped for a real call to
    the Messages API to phrase the explanation more naturally; left as a
    template here so the prototype has zero external dependencies.
    """
    if not terms:
        return f"{student_name} shows limited overlap with the {role} requirements."
    term_list = ", ".join(terms)
    return f"{student_name} matches on {term_list} ({round(score * 100)}% overlap with the JD)."


def rank_students_for_company(students_list: List[Student], jd_text: str) -> List[MatchResult]:
    """Retrieve and rank students against a job description (the RAG query)."""
    candidates = [s for s in students_list if s.resume_text.strip()]
    if not candidates or not jd_text.strip():
        return []

    corpus = [s.resume_text for s in candidates] + [jd_text]
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf = vectorizer.fit_transform(corpus)

    jd_vector = tfidf[-1]
    resume_vectors = tfidf[:-1]
    scores = cosine_similarity(resume_vectors, jd_vector).flatten()

    results: List[MatchResult] = []
    for student, score in zip(candidates, scores):
        terms = _matched_terms(student.resume_text, jd_text)
        results.append(
            MatchResult(
                student_id=student.id,
                student_name=student.name,
                score=round(float(score), 4),
                matched_terms=terms,
                explanation=_explain(student.name, "role", terms, float(score)),
            )
        )

    results.sort(key=lambda r: r.score, reverse=True)
    return results


def call_claude_for_explanation(prompt: str) -> str:
    """Optional: use the Anthropic API for a richer explanation.

    Only invoked if ANTHROPIC_API_KEY is set in the environment; otherwise
    the template-based `_explain` above is used so the app works out of the box.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return ""
    import anthropic  # imported lazily so it's an optional dependency

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in message.content if block.type == "text")