"""Apply / pass recommendation logic."""

from __future__ import annotations

from careervector.models import Recommendation


def compute_confidence(
    overall_score: float,
    skill_coverage: float,
    semantic_score: float,
    missing_count: int,
) -> float:
    """Higher when scores agree; lower when signals conflict."""
    agreement = 100 - abs(overall_score - semantic_score) * 0.5
    coverage_factor = skill_coverage * 0.3
    missing_penalty = min(missing_count * 2, 20)
    confidence = (agreement * 0.5 + coverage_factor + overall_score * 0.2) - missing_penalty
    return round(max(35.0, min(confidence, 95.0)), 1)


def recommend(
    overall_score: float,
    missing_skills: list[str],
    semantic_score: float,
    experience_score: float,
    matched_count: int,
    jd_skill_count: int,
) -> tuple[Recommendation, str, list[str]]:
    skill_coverage = (matched_count / jd_skill_count * 100) if jd_skill_count else 70.0
    critical_missing = len(missing_skills)

    action_items: list[str] = []

    if overall_score >= 78 and skill_coverage >= 65 and experience_score >= 60:
        rec = Recommendation.STRONG_APPLY
        summary = (
            "Your profile aligns strongly with this role. "
            "Skill overlap, semantic fit, and experience signals support applying now."
        )
        action_items = [
            "Tailor your resume headline to mirror the job title.",
            "Highlight matched skills in the first third of your resume.",
            "Prepare examples that map directly to the JD responsibilities.",
        ]
    elif overall_score >= 62 and skill_coverage >= 50:
        rec = Recommendation.APPLY
        summary = (
            "Good fit overall. You meet most requirements and should apply, "
            "emphasizing strengths while addressing gaps in your cover letter."
        )
        action_items = [
            "Lead with your top matched skills in the application.",
            "Address 1–2 gap areas with adjacent experience or quick-learning examples.",
        ]
        if missing_skills:
            action_items.append(f"Brush up on: {', '.join(missing_skills[:3])} before interviews.")
    elif overall_score >= 48 or (skill_coverage >= 40 and semantic_score >= 50):
        rec = Recommendation.APPLY_WITH_GAPS
        summary = (
            "Partial fit — worth applying if you're interested in the company or role growth, "
            "but expect to invest in closing skill gaps."
        )
        action_items = [
            "Apply selectively; prioritize if you have referral or strong domain overlap.",
            f"Upskill on priority gaps: {', '.join(missing_skills[:5]) or 'core JD requirements'}.",
            "Use projects or certifications to demonstrate missing skills quickly.",
        ]
    elif overall_score >= 35 or semantic_score >= 45:
        rec = Recommendation.UPSKILL_FIRST
        summary = (
            "Significant gaps detected. Building missing skills first will improve "
            "your odds before applying."
        )
        action_items = [
            f"Focus learning path on: {', '.join(missing_skills[:6]) or 'JD core stack'}.",
            "Complete 1–2 portfolio projects showcasing target skills.",
            "Re-run this analysis after upskilling in 4–8 weeks.",
        ]
    else:
        rec = Recommendation.PASS
        summary = (
            "Low alignment with this role's requirements. "
            "Consider passing unless strategic reasons apply (career pivot, internal move)."
        )
        action_items = [
            "Search for roles with higher skill overlap to save application effort.",
            "If pivoting, target junior/transition roles in this domain first.",
        ]
        if critical_missing > 5:
            action_items.append(f"Major gaps: {', '.join(missing_skills[:8])}.")

    if experience_score < 45:
        action_items.append("Experience level may be below what the role expects — consider adjacent seniority bands.")

    return rec, summary, action_items[:5]
