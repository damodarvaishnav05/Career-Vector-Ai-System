"""Weighted composite scoring engine."""

from __future__ import annotations

from careervector.models import CategoryScore
from careervector.skills import flatten_skills


WEIGHTS = {
    "technical_skills": 0.40,
    "semantic_fit": 0.25,
    "experience": 0.15,
    "education_certifications": 0.10,
    "soft_skills": 0.10,
}


def _pct(matched: int, total: int) -> float:
    if total == 0:
        return 75.0  # neutral when category absent from JD
    return (matched / total) * 100


def score_technical_skills(
    resume_skills: dict[str, set[str]],
    jd_skills: dict[str, set[str]],
) -> tuple[float, str]:
    tech_cats = ["programming_languages", "frameworks_libraries"]
    jd_tech = set()
    res_tech = set()
    for cat in tech_cats:
        jd_tech.update(jd_skills.get(cat, set()))
        res_tech.update(resume_skills.get(cat, set()))

    if not jd_tech:
        return 72.0, "No explicit technical stack listed in job description."

    matched = len(jd_tech & res_tech)
    score = _pct(matched, len(jd_tech))
    detail = f"{matched}/{len(jd_tech)} required technical skills matched."
    return score, detail


def score_education(resume_skills: dict[str, set[str]], jd_skills: dict[str, set[str]]) -> tuple[float, str]:
    jd_edu = jd_skills.get("certifications_education", set())
    res_edu = resume_skills.get("certifications_education", set())
    if not jd_edu:
        return 80.0, "No specific education/certification requirements detected."
    matched = len(jd_edu & res_edu)
    score = _pct(matched, len(jd_edu))
    return score, f"{matched}/{len(jd_edu)} education/certification signals matched."


def score_soft_skills(resume_skills: dict[str, set[str]], jd_skills: dict[str, set[str]]) -> tuple[float, str]:
    jd_soft = jd_skills.get("soft_skills", set())
    res_soft = resume_skills.get("soft_skills", set())
    if not jd_soft:
        return 78.0, "Soft skills not explicitly listed in job description."
    matched = len(jd_soft & res_soft)
    score = _pct(matched, len(jd_soft))
    return score, f"{matched}/{len(jd_soft)} soft skills matched."


def compute_overall_score(
    technical_score: float,
    semantic_score: float,
    experience_score: float,
    education_score: float,
    soft_score: float,
) -> tuple[float, list[CategoryScore]]:
    categories = [
        CategoryScore("Technical Skills", technical_score, WEIGHTS["technical_skills"], ""),
        CategoryScore("Semantic Fit", semantic_score, WEIGHTS["semantic_fit"], ""),
        CategoryScore("Experience", experience_score, WEIGHTS["experience"], ""),
        CategoryScore("Education & Certs", education_score, WEIGHTS["education_certifications"], ""),
        CategoryScore("Soft Skills", soft_score, WEIGHTS["soft_skills"], ""),
    ]

    overall = sum(c.score * c.weight for c in categories)
    return round(overall, 2), categories


def build_strengths(
    matched_skills: list[str],
    resume_skills: dict[str, set[str]],
    jd_skills: dict[str, set[str]],
    semantic_score: float,
) -> list[str]:
    strengths: list[str] = []

    if matched_skills:
        top = matched_skills[:8]
        strengths.append(f"Strong skill overlap: {', '.join(top)}.")

    extra = flatten_skills(resume_skills) - flatten_skills(jd_skills)
    if extra:
        bonus = sorted(extra, key=str.lower)[:5]
        strengths.append(f"Bonus skills beyond JD: {', '.join(bonus)}.")

    prog = resume_skills.get("programming_languages", set())
    if len(prog) >= 3:
        strengths.append(f"Multi-language proficiency: {', '.join(sorted(prog)[:5])}.")

    if semantic_score >= 70:
        strengths.append("High textual/semantic alignment with the role description.")
    elif semantic_score >= 55:
        strengths.append("Moderate semantic alignment — language and terminology fit the role.")

    soft = resume_skills.get("soft_skills", set()) & jd_skills.get("soft_skills", set())
    if soft:
        strengths.append(f"Soft skill signals: {', '.join(sorted(soft)[:4])}.")

    if not strengths:
        strengths.append("Resume demonstrates relevant background; review detailed skill gaps below.")

    return strengths[:6]
