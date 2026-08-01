"""Main analysis orchestrator."""

from __future__ import annotations

from careervector.matcher import analyze_experience_alignment, compute_semantic_similarity
from careervector.models import AnalysisResult, SkillMatch
from careervector.recommender import compute_confidence, recommend
from careervector.scorer import (
    build_strengths,
    compute_overall_score,
    score_education,
    score_soft_skills,
    score_technical_skills,
)
from careervector.skills import (
    compute_skill_overlap,
    extract_skills,
    flatten_skills,
    skill_importance,
)


def analyze(resume_text: str, jd_text: str) -> AnalysisResult:
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched, missing, _extra = compute_skill_overlap(resume_skills, jd_skills)

    # Rank missing skills by JD importance
    missing_ranked = sorted(
        missing,
        key=lambda s: skill_importance(s, jd_text),
        reverse=True,
    )

    semantic = compute_semantic_similarity(resume_text, jd_text)
    exp_score, exp_detail = analyze_experience_alignment(resume_text, jd_text)

    tech_score, tech_detail = score_technical_skills(resume_skills, jd_skills)
    edu_score, edu_detail = score_education(resume_skills, jd_skills)
    soft_score, soft_detail = score_soft_skills(resume_skills, jd_skills)

    overall, categories = compute_overall_score(
        tech_score, semantic, exp_score, edu_score, soft_score
    )
    details_map = {
        "Technical Skills": tech_detail,
        "Semantic Fit": f"TF-IDF cosine similarity: {semantic:.1f}%.",
        "Experience": exp_detail,
        "Education & Certs": edu_detail,
        "Soft Skills": soft_detail,
    }
    for cat in categories:
        cat.details = details_map.get(cat.name, "")

    strengths = build_strengths(matched, resume_skills, jd_skills, semantic)

    jd_count = len(flatten_skills(jd_skills))
    rec, summary, actions = recommend(
        overall, missing_ranked, semantic, exp_score, len(matched), jd_count
    )

    confidence = compute_confidence(
        overall,
        (len(matched) / jd_count * 100) if jd_count else 70,
        semantic,
        len(missing_ranked),
    )

    skill_matches = []
    resume_flat = flatten_skills(resume_skills)
    jd_flat = flatten_skills(jd_skills)
    for skill in sorted(jd_flat | resume_flat, key=str.lower):
        skill_matches.append(
            SkillMatch(
                skill=skill,
                category=_skill_category(skill, resume_skills, jd_skills),
                in_resume=skill in resume_flat,
                in_job_description=skill in jd_flat,
                importance=skill_importance(skill, jd_text) if skill in jd_flat else 0.2,
            )
        )

    return AnalysisResult(
        overall_score=overall,
        recommendation=rec,
        confidence=confidence,
        strengths=strengths,
        missing_skills=missing_ranked[:15],
        matched_skills=matched,
        category_scores=categories,
        semantic_similarity=semantic,
        experience_alignment=exp_detail,
        summary=summary,
        action_items=actions,
        skill_matches=skill_matches,
        metadata={
            "resume_skill_count": len(flatten_skills(resume_skills)),
            "jd_skill_count": jd_count,
            "matched_count": len(matched),
        },
    )


def _skill_category(skill: str, resume_skills: dict, jd_skills: dict) -> str:
    for source in (jd_skills, resume_skills):
        for cat, skills in source.items():
            if skill in skills:
                return cat.replace("_", " ").title()
    return "General"
