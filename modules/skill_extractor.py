"""
Skill and Information Extraction Module
---------------------------------------
Extracts structured candidate information (name, email, phone, education,
projects, work experience, certifications) and identifies technical skills
from both resumes and job descriptions using curated skill dictionaries,
aliases, and strict token-boundary matching.
"""

import re
from typing import Dict, List, Set


# Predefined categorized skills database:
# Category -> { Canonical Skill Name: [list of search aliases] }
SKILLS_CATALOG: Dict[str, Dict[str, List[str]]] = {
    "programming_languages": {
        "Python": ["python", "python3", "python 3"],
        "Java": ["java"],
        "JavaScript": ["javascript", "js", "ecmascript", "es6"],
        "TypeScript": ["typescript", "ts"],
        "C": ["c"],
        "C++": ["c++", "cpp"],
        "C#": ["c#", "csharp"],
        "Go": ["golang", "go"],
        "Rust": ["rust"],
        "Ruby": ["ruby"],
        "PHP": ["php"],
        "Swift": ["swift"],
        "Kotlin": ["kotlin"],
        "R": ["r"],
        "SQL": ["sql", "structured query language"],
        "HTML": ["html", "html5"],
        "CSS": ["css", "css3"],
        "Bash": ["bash", "shell scripting", "shell script"],
        "Dart": ["dart"],
    },
    "frameworks_libraries": {
        "Flask": ["flask"],
        "Django": ["django"],
        "FastAPI": ["fastapi", "fast api"],
        "Spring Boot": ["spring boot", "springboot"],
        "React": ["react", "reactjs", "react.js"],
        "Angular": ["angular", "angularjs"],
        "Vue.js": ["vue", "vuejs", "vue.js"],
        "Node.js": ["node.js", "nodejs", "node js"],
        "Express.js": ["express", "expressjs", "express.js"],
        "Next.js": ["next.js", "nextjs"],
        "Bootstrap": ["bootstrap"],
        "Tailwind CSS": ["tailwind", "tailwind css", "tailwindcss"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
        "TensorFlow": ["tensorflow"],
        "PyTorch": ["pytorch"],
        "Keras": ["keras"],
        "NLTK": ["nltk"],
        "spaCy": ["spacy"],
        "OpenCV": ["opencv"],
        "Matplotlib": ["matplotlib"],
        "Seaborn": ["seaborn"],
        "jQuery": ["jquery"],
        "SQLAlchemy": ["sqlalchemy"],
    },
    "databases_tools": {
        "PostgreSQL": ["postgresql", "postgres"],
        "MySQL": ["mysql"],
        "SQLite": ["sqlite", "sqlite3"],
        "MongoDB": ["mongodb", "mongo"],
        "Redis": ["redis"],
        "Firebase": ["firebase"],
        "Git": ["git"],
        "GitHub": ["github"],
        "GitLab": ["gitlab"],
        "Docker": ["docker"],
        "Kubernetes": ["kubernetes", "k8s"],
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "Google Cloud": ["google cloud", "gcp"],
        "Linux": ["linux", "ubuntu"],
        "VS Code": ["vs code", "visual studio code", "vscode"],
        "Jupyter Notebook": ["jupyter", "jupyter notebook"],
        "Postman": ["postman"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "Excel": ["microsoft excel", "ms excel", "excel"],
        "PyMuPDF": ["pymupdf", "fitz"],
        "Jira": ["jira"],
    },
    "concepts_methodologies": {
        "REST APIs": ["rest api", "rest apis", "restful api", "restful apis", "rest"],
        "GraphQL": ["graphql"],
        "Microservices": ["microservices", "microservice"],
        "Object-Oriented Programming": ["object-oriented programming", "object oriented programming", "oop"],
        "Data Structures": ["data structures", "data structure", "dsa"],
        "Algorithms": ["algorithms", "algorithm"],
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning"],
        "Natural Language Processing": ["natural language processing", "nlp"],
        "Data Analysis": ["data analysis", "data analytics"],
        "Unit Testing": ["unit testing", "unit tests", "pytest", "unittest"],
        "CI/CD": ["ci/cd", "cicd", "continuous integration"],
        "Agile": ["agile", "scrum"],
        "Problem-solving": ["problem-solving", "problem solving"],
        "Teamwork": ["teamwork", "team player", "collaboration"],
        "Communication": ["communication", "communication skills"],
        "Debugging": ["debugging", "troubleshooting"],
        "Version Control": ["version control"],
    },
}

# Skills that require uppercase or stricter context so common English words do
# not cause false positives (e.g., "go to", "r&d", "c.").
CASE_SENSITIVE_ALIASES: Set[str] = {"go", "r", "c", "ts", "js", "ml", "rest"}

CATEGORY_LABELS: Dict[str, str] = {
    "programming_languages": "Programming Languages",
    "frameworks_libraries": "Frameworks & Libraries",
    "databases_tools": "Databases, Tools & Cloud",
    "concepts_methodologies": "Concepts & Soft Skills",
}

# Section header keywords used to segment a resume cleanly
SECTION_PATTERNS: Dict[str, List[str]] = {
    "summary": [
        r"professional summary",
        r"career summary",
        r"summary",
        r"objective",
        r"career objective",
        r"about me",
        r"profile",
    ],
    "education": [
        r"education",
        r"academic background",
        r"academic qualifications",
        r"qualifications",
    ],
    "skills": [
        r"technical skills",
        r"skills",
        r"core competencies",
        r"technologies",
        r"tech stack",
    ],
    "experience": [
        r"work experience",
        r"professional experience",
        r"experience",
        r"employment history",
        r"internships?",
    ],
    "projects": [
        r"projects?",
        r"academic projects?",
        r"personal projects?",
        r"key projects?",
    ],
    "certifications": [
        r"certifications?",
        r"licenses? & certifications?",
        r"courses? & certifications?",
        r"achievements?",
    ],
}


def _compile_alias_pattern(alias: str) -> re.Pattern:
    """
    Build a strict boundary regex for a skill alias so partial words do not match.
    For example: 'Java' will NOT match 'JavaScript', and 'C' will NOT match 'CSS'.
    """
    escaped = re.escape(alias)
    flags = 0 if alias.lower() in CASE_SENSITIVE_ALIASES else re.IGNORECASE

    if alias.lower() == "go":
        # Match uppercase 'Go' only when not followed by normal English verbs/prepositions
        return re.compile(r"(?<![A-Za-z0-9_+#.])Go(?![A-Za-z0-9_+#.])(?!\s+(?:to|for|with|on|in|through|ahead|back))")
    if alias.lower() == "r":
        # Match uppercase 'R' used as a programming language token
        return re.compile(r"(?<![A-Za-z0-9_+#.&])R(?![A-Za-z0-9_+#.&])")
    if alias.lower() == "c":
        # Match uppercase 'C' not immediately followed by ++ or # or .
        return re.compile(r"(?<![A-Za-z0-9_+#.])C(?![A-Za-z0-9_+#.])")
    if alias.lower() in {"ts", "js", "ml"}:
        return re.compile(rf"(?<![A-Za-z0-9_+#.]){alias.upper()}(?![A-Za-z0-9_+#.])")
    if alias.lower() == "rest":
        return re.compile(r"(?<![A-Za-z0-9_+#.])REST(?![A-Za-z0-9_+#.])")

    return re.compile(rf"(?<![A-Za-z0-9_+#.]){escaped}(?![A-Za-z0-9_+#.])", flags)


# Precompile all patterns once at import time for speed
_COMPILED_SKILL_PATTERNS: Dict[str, Dict[str, List[re.Pattern]]] = {
    category: {
        skill: [_compile_alias_pattern(alias) for alias in aliases]
        for skill, aliases in skills_map.items()
    }
    for category, skills_map in SKILLS_CATALOG.items()
}


def extract_skills_by_category(text: str) -> Dict[str, List[str]]:
    """
    Detect technical and core skills in text, grouped by category.
    Uses strict boundary regexes so similar words are not confused.
    """
    if not text:
        return {cat: [] for cat in SKILLS_CATALOG}

    # Collapse line breaks and extra whitespace so multi-word skills like
    # "Version Control" still match when wrapped across PDF lines.
    normalized_text = re.sub(r"\s+", " ", text)

    found: Dict[str, List[str]] = {}
    for category, skills_map in _COMPILED_SKILL_PATTERNS.items():
        matched_skills = []
        for skill_name, patterns in skills_map.items():
            if any(pattern.search(normalized_text) for pattern in patterns):
                matched_skills.append(skill_name)
        found[category] = matched_skills
    return found


def flatten_skills(categorized_skills: Dict[str, List[str]]) -> List[str]:
    """Return a deduplicated, order-preserving flat list of skills."""
    seen = set()
    ordered = []
    for category in SKILLS_CATALOG:
        for skill in categorized_skills.get(category, []):
            if skill not in seen:
                seen.add(skill)
                ordered.append(skill)
    return ordered


def extract_email(text: str) -> str:
    """Extract the first valid-looking email address from text."""
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else "Not found"


def extract_phone(text: str) -> str:
    """Extract the first phone number from text (supports international formats)."""
    pattern = re.compile(
        r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}"
    )
    for match in pattern.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Filter out years like 2022-2026 (only 8 digits) or short numbers
        if 10 <= len(digits) <= 13 and not re.match(r"^(19|20)\d{2}[\s.-](19|20)\d{2}$", candidate):
            return candidate
    return "Not found"


def extract_candidate_name(text: str) -> str:
    """
    Heuristically extract the candidate's name from the top lines of a resume.
    Skips lines containing emails, URLs, phone numbers, or generic headers.
    """
    ignored_terms = {
        "resume",
        "curriculum vitae",
        "cv",
        "profile",
        "summary",
        "contact",
        "objective",
        "education",
        "skills",
        "experience",
        "projects",
    }
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    for line in lines[:8]:
        lower = line.lower()
        if any(term in lower for term in ignored_terms):
            continue
        if "@" in line or "http" in lower or "linkedin.com" in lower or "github.com" in lower:
            continue
        if re.search(r"\d{4,}", line):
            continue

        # Clean trailing separators like "|" or "-"
        clean_line = re.split(r"[|•]", line)[0].strip()
        words = clean_line.split()
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            return clean_line.title() if clean_line.isupper() else clean_line
    return "Not detected"


def extract_sections(text: str) -> Dict[str, List[str]]:
    """
    Segment resume lines into standard sections based on heading detection.
    """
    sections: Dict[str, List[str]] = {key: [] for key in SECTION_PATTERNS}
    current_section = None

    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue

        normalized_heading = re.sub(r"[:\-–—|_]+$", "", line).strip().lower()
        matched_section = None
        if len(normalized_heading.split()) <= 5:
            for sec_name, patterns in SECTION_PATTERNS.items():
                if any(re.fullmatch(pat, normalized_heading) for pat in patterns):
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            continue

        if current_section:
            sections[current_section].append(line)

    return sections


def extract_education(text: str, sections: Dict[str, List[str]]) -> List[str]:
    """Extract educational qualifications from the education section or full text."""
    edu_lines = sections.get("education", [])
    if edu_lines:
        return [line.lstrip("•-* ").strip() for line in edu_lines if len(line.strip()) > 3][:8]

    # Fallback: scan full text for degree/institution keywords
    degree_pattern = re.compile(
        r"\b(b\.?tech|b\.?e\.?|b\.?sc|bca|m\.?tech|m\.?sc|mca|bachelor|master|"
        r"diploma|university|institute of technology|college|cgpa|gpa)\b",
        re.IGNORECASE,
    )
    matches = []
    for line in text.split("\n"):
        clean = line.strip().lstrip("•-* ")
        if clean and degree_pattern.search(clean) and clean not in matches:
            matches.append(clean)
    return matches[:6]


def _clean_section_items(lines: List[str], limit: int = 10) -> List[str]:
    """Format bullet lines or entries cleanly for display."""
    items = []
    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022]+\s*", "", line).strip()
        if len(cleaned) > 3:
            items.append(cleaned)
        if len(items) >= limit:
            break
    return items


def extract_qualifications_from_jd(jd_text: str) -> List[str]:
    """
    Identify educational or experience qualification lines mentioned in a job description.
    """
    qual_keywords = re.compile(
        r"\b(bachelor|master|b\.?tech|b\.?sc|degree|computer science|"
        r"engineering|pursuing|graduate|internship|experience|knowledge of|"
        r"familiarity with|understanding of|strong foundation)\b",
        re.IGNORECASE,
    )
    qualifications = []
    for line in re.split(r"[\n.]+", jd_text):
        cleaned = re.sub(r"^[•\-\*\u2022]+\s*", "", line).strip()
        if 12 <= len(cleaned) <= 180 and qual_keywords.search(cleaned):
            if cleaned not in qualifications:
                qualifications.append(cleaned)
    return qualifications[:8]


def extract_resume_info(resume_text: str) -> dict:
    """
    Run full structured extraction on resume text.

    Returns a dictionary containing contact info, categorized skills,
    education, projects, experience, certifications, and summary.
    """
    sections = extract_sections(resume_text)
    categorized_skills = extract_skills_by_category(resume_text)
    all_skills = flatten_skills(categorized_skills)

    education = extract_education(resume_text, sections)
    projects = _clean_section_items(sections.get("projects", []), limit=10)
    experience = _clean_section_items(sections.get("experience", []), limit=10)
    certifications = _clean_section_items(sections.get("certifications", []), limit=8)
    summary_lines = _clean_section_items(sections.get("summary", []), limit=4)

    summary_text = (
        " ".join(summary_lines)
        if summary_lines
        else " ".join(resume_text.split()[:45]) + ("..." if len(resume_text.split()) > 45 else "")
    )

    return {
        "candidate_name": extract_candidate_name(resume_text),
        "email": extract_email(resume_text),
        "phone": extract_phone(resume_text),
        "summary": summary_text,
        "education": education,
        "projects": projects,
        "experience": experience,
        "certifications": certifications,
        "categorized_skills": categorized_skills,
        "all_skills": all_skills,
        "programming_languages": categorized_skills["programming_languages"],
        "frameworks_libraries": categorized_skills["frameworks_libraries"],
        "databases_tools": categorized_skills["databases_tools"],
        "concepts_methodologies": categorized_skills["concepts_methodologies"],
        "word_count": len(resume_text.split()),
    }


def extract_job_info(jd_text: str) -> dict:
    """
    Extract required skills, categorized skills, and qualifications from a job description.
    """
    categorized_skills = extract_skills_by_category(jd_text)
    required_skills = flatten_skills(categorized_skills)
    qualifications = extract_qualifications_from_jd(jd_text)

    return {
        "categorized_skills": categorized_skills,
        "required_skills": required_skills,
        "qualifications": qualifications,
        "word_count": len(jd_text.split()),
    }
