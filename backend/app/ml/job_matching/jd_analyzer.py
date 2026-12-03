"""Structured Job Description Analyzer: mandatory vs preferred skills, experience, education, and responsibilities."""

from dataclasses import dataclass, field
import re
from typing import Dict, List, Optional, Tuple

SKILL_CANONICAL_ALIASES: Dict[str, str] = {
    "python": "Python",
    "python3": "Python",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "sql": "SQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "GCP",
    "google cloud": "GCP",
    "azure": "Azure",
    "git": "Git",
    "linux": "Linux",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "rest api": "REST API",
    "restful api": "REST API",
    "restful apis": "REST API",
    "rest apis": "REST API",
    "graphql": "GraphQL",
    "ci/cd": "CI/CD",
    "java": "Java",
    "go": "Go",
    "golang": "Go",
    "c++": "C++",
    "tailwind css": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "html": "HTML",
    "css": "CSS",
    "pytest": "Pytest",
}

_SKILL_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    (
        canonical,
        re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)", re.IGNORECASE),
    )
    for alias, canonical in sorted(SKILL_CANONICAL_ALIASES.items(), key=lambda kv: -len(kv[0]))
]

_REQUIRED_SECTION_RE = re.compile(
    r"\b(required|requirements|must[\s-]have|mandatory|minimum qualifications|what you bring|essential skills|qualifications)\b",
    re.IGNORECASE,
)
_PREFERRED_SECTION_RE = re.compile(
    r"\b(preferred|nice[\s-]to[\s-]have|good[\s-]to[\s-]have|bonus|desired|optional|plus|advantageous)\b",
    re.IGNORECASE,
)
_RESP_SECTION_RE = re.compile(
    r"\b(responsibilities|what you(?:'ll| will) do|key duties|your role|day[- ]to[- ]day)\b",
    re.IGNORECASE,
)
_YEARS_RANGE_RE = re.compile(
    r"(\d{1,2})\s*(?:-|to|–)\s*(\d{1,2})\+?\s*(?:years?|yrs?)", re.IGNORECASE
)
_YEARS_MIN_RE = re.compile(
    r"(?:at least|minimum|min\.?|over)?\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)?",
    re.IGNORECASE,
)

EDUCATION_RANK: Dict[str, int] = {
    "diploma": 1,
    "bootcamp": 1,
    "associate": 2,
    "bachelor": 3,
    "master": 4,
    "phd": 5,
}


@dataclass
class AnalyzedJobDescription:
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    experience_level: Optional[str] = None
    required_education: Optional[str] = None
    responsibilities: List[str] = field(default_factory=list)
    has_explicit_mandatory_split: bool = False


def canonicalize_skill(raw: str) -> str:
    cleaned = raw.strip()
    return SKILL_CANONICAL_ALIASES.get(cleaned.lower(), cleaned)


def _extract_skills_from_text(text: str) -> List[str]:
    found: Dict[str, str] = {}
    masked = text
    for canonical, pattern in _SKILL_PATTERNS:
        if pattern.search(masked):
            found.setdefault(canonical.lower(), canonical)
            masked = pattern.sub(" ", masked)
    return list(found.values())


def extract_experience_years(text: str) -> Tuple[Optional[float], Optional[float]]:
    range_match = _YEARS_RANGE_RE.search(text)
    if range_match:
        low, high = float(range_match.group(1)), float(range_match.group(2))
        if low <= high <= 25:
            return low, high
    min_match = _YEARS_MIN_RE.search(text)
    if min_match:
        years = float(min_match.group(1))
        if 0 <= years <= 25:
            return years, None
    return None, None


def extract_education_requirement(text: str) -> Optional[str]:
    low = text.lower()
    if re.search(r"\b(ph\.?d|doctorate)\b", low):
        return "phd"
    if re.search(r"\b(master'?s|m\.?tech|m\.?s\.?|m\.?sc|mca|mba)\b", low):
        return "master"
    if re.search(r"\b(bachelor'?s|b\.?tech|b\.?e\.?|b\.?sc|bca|undergraduate degree)\b", low):
        return "bachelor"
    if re.search(r"\b(diploma|associate degree)\b", low):
        return "associate"
    return None


def analyze_job_description(
    *,
    title: str,
    description_text: str,
    existing_skills: Optional[List[str]] = None,
    existing_experience_level: Optional[str] = None,
) -> AnalyzedJobDescription:
    """Analyze JD text to separate mandatory vs preferred skills, experience, education, and duties."""
    lines = [line.strip() for line in (description_text or "").splitlines() if line.strip()]

    required_lines: List[str] = []
    preferred_lines: List[str] = []
    responsibilities: List[str] = []
    general_lines: List[str] = [title or ""]

    current_section = "general"
    for line in lines:
        is_heading = len(line) <= 85 and (line.endswith(":") or len(line.split()) <= 7)
        if is_heading and _PREFERRED_SECTION_RE.search(line):
            current_section = "preferred"
            continue
        if is_heading and _REQUIRED_SECTION_RE.search(line):
            current_section = "required"
            continue
        if is_heading and _RESP_SECTION_RE.search(line):
            current_section = "responsibilities"
            continue

        # Inline sentence-level classification
        if current_section == "preferred" or _PREFERRED_SECTION_RE.search(line):
            preferred_lines.append(line)
        elif current_section == "required" or _REQUIRED_SECTION_RE.search(line):
            required_lines.append(line)
        elif current_section == "responsibilities":
            cleaned_duty = line.lstrip("•-* ").strip()
            if len(cleaned_duty) > 12:
                responsibilities.append(cleaned_duty)
            general_lines.append(line)
        else:
            general_lines.append(line)

    req_from_sections = _extract_skills_from_text("\n".join(required_lines))
    pref_from_sections = _extract_skills_from_text("\n".join(preferred_lines))
    general_skills = _extract_skills_from_text("\n".join(general_lines))

    # Merge explicit existing source tags carefully
    tag_skills: List[str] = []
    for s in existing_skills or []:
        canon = canonicalize_skill(s)
        if canon:
            tag_skills.append(canon)

    has_explicit_split = bool(pref_from_sections) or bool(req_from_sections)

    req_map: Dict[str, str] = {}
    pref_map: Dict[str, str] = {}

    for s in req_from_sections + general_skills + tag_skills:
        req_map.setdefault(s.lower(), s)

    for s in pref_from_sections:
        if s.lower() not in req_map:
            pref_map.setdefault(s.lower(), s)
        elif has_explicit_split and s.lower() not in {x.lower() for x in req_from_sections}:
            # Mentioned specifically in preferred section and not in required section
            req_map.pop(s.lower(), None)
            pref_map[s.lower()] = s

    min_yrs, max_yrs = extract_experience_years(f"{title}\n{description_text}")
    exp_level = existing_experience_level
    if not exp_level and min_yrs is not None:
        if min_yrs == 0:
            exp_level = "entry"
        elif min_yrs <= 2:
            exp_level = "entry"
        elif min_yrs <= 5:
            exp_level = "mid"
        else:
            exp_level = "senior"

    education = extract_education_requirement(description_text or "")

    return AnalyzedJobDescription(
        required_skills=list(req_map.values()),
        preferred_skills=list(pref_map.values()),
        min_experience_years=min_yrs,
        max_experience_years=max_yrs,
        experience_level=exp_level,
        required_education=education,
        responsibilities=responsibilities[:8],
        has_explicit_mandatory_split=has_explicit_split,
    )
