"""Data models for analysis results."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Recommendation(str, Enum):
    STRONG_APPLY = "Strong Apply"
    APPLY = "Apply"
    APPLY_WITH_GAPS = "Apply with Gaps"
    UPSKILL_FIRST = "Upskill First"
    PASS = "Pass"


@dataclass
class CategoryScore:
    name: str
    score: float
    weight: float
    details: str


@dataclass
class SkillMatch:
    skill: str
    category: str
    in_resume: bool
    in_job_description: bool
    importance: float = 1.0


@dataclass
class AnalysisResult:
    overall_score: float
    recommendation: Recommendation
    confidence: float
    strengths: list[str]
    missing_skills: list[str]
    matched_skills: list[str]
    category_scores: list[CategoryScore]
    semantic_similarity: float
    experience_alignment: str
    summary: str
    action_items: list[str]
    skill_matches: list[SkillMatch] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 2),
            "recommendation": self.recommendation.value,
            "confidence": round(self.confidence, 2),
            "strengths": self.strengths,
            "missing_skills": self.missing_skills,
            "matched_skills": self.matched_skills,
            "semantic_similarity": round(self.semantic_similarity, 2),
            "experience_alignment": self.experience_alignment,
            "summary": self.summary,
            "action_items": self.action_items,
            "category_scores": [
                {
                    "name": c.name,
                    "score": round(c.score, 2),
                    "weight": c.weight,
                    "details": c.details,
                }
                for c in self.category_scores
            ],
        }
