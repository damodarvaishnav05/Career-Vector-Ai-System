"""Skill taxonomy loading and fuzzy skill extraction."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz, process

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=1)
def load_taxonomy() -> dict[str, list[str]]:
    path = DATA_DIR / "skills_taxonomy.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _canonical_skills() -> dict[str, str]:
    """Map normalized skill phrase -> canonical display form."""
    mapping: dict[str, str] = {}
    for category, skills in load_taxonomy().items():
        for skill in skills:
            key = _normalize(skill)
            mapping[key] = skill
    return mapping


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def _tokenize_for_phrases(text: str) -> str:
    return _normalize(text)


@lru_cache(maxsize=1)
def _all_skills_flat() -> list[tuple[str, str]]:
    """Return list of (canonical_skill, category)."""
    items: list[tuple[str, str]] = []
    for category, skills in load_taxonomy().items():
        for skill in skills:
            items.append((skill, category))
    return items


def extract_skills(text: str, fuzzy_threshold: int = 88) -> dict[str, set[str]]:
    """
    Extract skills from text grouped by taxonomy category.
    Uses exact substring matching first, then fuzzy matching for near misses.
    """
    normalized_text = _tokenize_for_phrases(text)
    found: dict[str, set[str]] = {cat: set() for cat in load_taxonomy()}
    canonical = _canonical_skills()

    # Exact / substring pass (longer phrases first to avoid partial hits)
    sorted_skills = sorted(_all_skills_flat(), key=lambda x: len(x[0]), reverse=True)
    matched_spans: list[tuple[int, int]] = []

    for skill, category in sorted_skills:
        pattern = re.escape(_normalize(skill))
        for match in re.finditer(rf"\b{pattern}\b", normalized_text):
            start, end = match.span()
            if any(not (end <= s or start >= e) for s, e in matched_spans):
                continue
            found[category].add(skill)
            matched_spans.append((start, end))

    # Fuzzy pass on multi-word skills not yet found
    words = set(re.findall(r"[a-z0-9+#.]+", normalized_text))
    for skill, category in _all_skills_flat():
        if skill in found[category]:
            continue
        if " " not in skill and _normalize(skill) not in words:
            # single token — try fuzzy against words
            best = process.extractOne(
                _normalize(skill),
                list(words),
                scorer=fuzz.ratio,
                score_cutoff=fuzzy_threshold,
            )
            if best:
                found[category].add(skill)
        elif " " in skill:
            # check if most tokens appear
            tokens = _normalize(skill).split()
            hits = sum(1 for t in tokens if t in normalized_text)
            if hits / len(tokens) >= 0.75:
                found[category].add(skill)

    return {k: v for k, v in found.items() if v}


def flatten_skills(skill_map: dict[str, set[str]]) -> set[str]:
    result: set[str] = set()
    for skills in skill_map.values():
        result.update(skills)
    return result


def compute_skill_overlap(
    resume_skills: dict[str, set[str]],
    jd_skills: dict[str, set[str]],
) -> tuple[list[str], list[str], list[str]]:
    """Return matched, missing (in JD not resume), extra (in resume not JD)."""
    resume_flat = flatten_skills(resume_skills)
    jd_flat = flatten_skills(jd_skills)

    matched = sorted(resume_flat & jd_flat, key=str.lower)
    missing = sorted(jd_flat - resume_flat, key=str.lower)
    extra = sorted(resume_flat - jd_flat, key=str.lower)
    return matched, missing, extra


def skill_importance(skill: str, jd_text: str) -> float:
    """Estimate how prominently a skill appears in the job description."""
    text = _normalize(jd_text)
    skill_norm = _normalize(skill)
    count = len(re.findall(rf"\b{re.escape(skill_norm)}\b", text))
    # Also count partial mentions for compound skills
    tokens = skill_norm.split()
    token_hits = sum(text.count(t) for t in tokens) / max(len(tokens), 1)
    score = count * 2.0 + token_hits * 0.5
    return min(score, 10.0) / 10.0 + 0.3  # baseline importance
