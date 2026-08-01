"""Semantic similarity and experience-level analysis."""

from __future__ import annotations

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def compute_semantic_similarity(resume_text: str, jd_text: str) -> float:
    """TF-IDF cosine similarity between resume and job description."""
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=8000,
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform([resume_text, jd_text])
    sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
    return float(sim * 100)


def extract_years_requirement(jd_text: str) -> int | None:
    patterns = [
        r"(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)",
        r"(?:minimum|min\.?|at least)\s+(\d+)\s+(?:years?|yrs?)",
        r"(\d+)\s*-\s*\d+\s+years?",
    ]
    text = jd_text.lower()
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return int(match.group(1))
    return None


def extract_resume_experience_years(resume_text: str) -> int | None:
    patterns = [
        r"(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)",
        r"(?:experience|exp)[:\s]+(\d+)\+?\s*(?:years?|yrs?)",
    ]
    text = resume_text.lower()
    years_found = []
    for pattern in patterns:
        years_found.extend(int(m.group(1)) for m in re.finditer(pattern, text))
    return max(years_found) if years_found else None


def analyze_experience_alignment(resume_text: str, jd_text: str) -> tuple[float, str]:
    """
    Score experience alignment and return descriptive label.
    Returns score 0-100 and alignment description.
    """
    required = extract_years_requirement(jd_text)
    candidate = extract_resume_experience_years(resume_text)

    seniority_jd = _detect_seniority(jd_text)
    seniority_resume = _detect_seniority(resume_text)

    if required is None and seniority_jd is None:
        return 70.0, "Experience level not explicitly specified in job description."

    score = 70.0
    notes: list[str] = []

    if required is not None and candidate is not None:
        if candidate >= required:
            score = min(100.0, 75 + (candidate - required) * 3)
            notes.append(f"Resume indicates ~{candidate} years; role asks for {required}+.")
        elif candidate >= required - 1:
            score = 60.0
            notes.append(f"Close match: ~{candidate} years vs {required}+ required.")
        else:
            gap = required - candidate
            score = max(20.0, 70 - gap * 15)
            notes.append(f"Gap: ~{candidate} years vs {required}+ required.")
    elif required is not None:
        notes.append(f"Role requires {required}+ years; could not detect years on resume.")
        score = 55.0

    if seniority_jd and seniority_resume:
        order = {"intern": 0, "junior": 1, "mid": 2, "senior": 3, "lead": 4, "principal": 5}
        jd_level = order.get(seniority_jd, 2)
        res_level = order.get(seniority_resume, 2)
        if res_level >= jd_level:
            score = min(100.0, score + 10)
            notes.append(f"Seniority alignment: resume ({seniority_resume}) meets JD ({seniority_jd}).")
        elif res_level == jd_level - 1:
            score = max(score - 5, 45)
            notes.append(f"Slightly below seniority: resume ({seniority_resume}) vs JD ({seniority_jd}).")
        else:
            score = max(score - 20, 25)
            notes.append(f"Seniority mismatch: resume ({seniority_resume}) vs JD ({seniority_jd}).")

    return score, " ".join(notes)


def _detect_seniority(text: str) -> str | None:
    text_lower = text.lower()
    if re.search(r"\b(principal|staff|director|vp|head of)\b", text_lower):
        return "principal"
    if re.search(r"\b(lead|leading|team lead|tech lead)\b", text_lower):
        return "lead"
    if re.search(r"\b(senior|sr\.?)\b", text_lower):
        return "senior"
    if re.search(r"\b(junior|jr\.?|entry[- ]level|graduate)\b", text_lower):
        return "junior"
    if re.search(r"\b(intern|internship)\b", text_lower):
        return "intern"
    if re.search(r"\b(mid[- ]level|intermediate)\b", text_lower):
        return "mid"
    return None
