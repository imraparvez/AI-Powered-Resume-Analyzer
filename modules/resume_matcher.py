"""
Resume Matching and NLP Analysis Module
---------------------------------------
Performs text preprocessing, tokenization, stopword removal, TF-IDF cosine
similarity, keyword extraction, skill comparison, qualification matching,
transparent compatibility scoring, and beginner-friendly learning advice.
"""

import re
from collections import Counter
from typing import Dict, List, Tuple

import nltk
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from modules.skill_extractor import CATEGORY_LABELS, extract_job_info, extract_resume_info


# Built-in fallback English stopwords so the app works reliably even offline
FALLBACK_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
    "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
    "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more", "most",
    "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once", "only", "or",
    "other", "our", "ours", "ourselves", "out", "over", "own", "same", "she", "should",
    "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves",
    "then", "there", "these", "they", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "whom", "why", "will", "with", "would", "you", "your", "yours", "yourself",
    "yourselves",
}

# Generic job-posting filler words excluded from keyword matching
JOB_FILLER_WORDS = {
    "ability", "applicant", "applicants", "application", "apply", "build", "building",
    "candidate", "candidates", "company", "create", "creating", "day", "demonstrated",
    "description", "develop", "developer", "developing", "duties", "eager", "effective",
    "efficient", "ensure", "environment", "excellent", "experience", "experienced",
    "familiar", "familiarity", "fast", "good", "great", "help", "helping", "ideal",
    "including", "intern", "internship", "job", "join", "knowledge", "learn", "learning",
    "level", "like", "looking", "maintain", "make", "must", "need", "new", "nice",
    "opportunity", "paced", "passion", "passionate", "plus", "position", "preferred",
    "projects", "provide", "pursuing", "qualifications", "related", "relevant", "require",
    "required", "requirements", "responsibilities", "responsibility", "role", "seeking",
    "should", "skill", "skills", "solid", "strong", "support", "task", "tasks", "team",
    "teams", "technologies", "technology", "understanding", "use", "used", "using",
    "well", "work", "working", "write", "writing", "year", "years",
}

LEARNING_SUGGESTIONS: Dict[str, str] = {
    "Python": "Review Python fundamentals (functions, lists, dictionaries, OOP) and build 2 small CLI scripts before moving to web apps.",
    "Flask": "Follow the official Flask tutorial to create a 3-route web app with Jinja2 templates, forms, and JSON responses.",
    "Django": "Build a beginner CRUD blog or task tracker with Django models, views, templates, and the built-in admin panel.",
    "FastAPI": "Build a small REST API with FastAPI using Pydantic models and explore its automatic Swagger (/docs) UI.",
    "SQL": "Practice SELECT, WHERE, JOIN, GROUP BY, and aggregate queries using SQLite or SQLBolt interactive exercises.",
    "PostgreSQL": "Install PostgreSQL locally, design a 3-table schema with foreign keys, and connect it to Python.",
    "MySQL": "Create a relational database in MySQL Workbench and practice writing parameterized queries from Python.",
    "SQLite": "Use Python's built-in sqlite3 module to store and query data for a small Flask project.",
    "HTML": "Learn semantic HTML5 tags (<header>, <main>, <section>, <form>) and build a clean multi-section portfolio page.",
    "CSS": "Practice Flexbox, CSS Grid, responsive media queries, and card layouts without relying only on frameworks.",
    "JavaScript": "Learn DOM manipulation, event listeners, fetch() API calls, and async/await for interactive web pages.",
    "TypeScript": "Add type annotations and interfaces to a small JavaScript project to catch bugs early.",
    "REST APIs": "Learn HTTP methods (GET, POST, PUT, DELETE), status codes, JSON payloads, and test endpoints with Postman.",
    "Git": "Practice git init, status, add, commit, branch, merge, and resolving simple merge conflicts in a test repo.",
    "GitHub": "Push your projects to GitHub with clear README.md files, screenshots, and clean commit messages.",
    "Docker": "Write a simple Dockerfile for a Flask app and run it locally in a container.",
    "Pandas": "Practice loading CSV files into DataFrames, filtering rows, handling missing values, and computing groupby summaries.",
    "NumPy": "Learn array creation, vectorized operations, and basic matrix indexing for data science workflows.",
    "Scikit-learn": "Build a small classification or TF-IDF similarity notebook using train_test_split and evaluation metrics.",
    "NLTK": "Practice tokenization, stopword removal, and frequency distributions on sample text paragraphs.",
    "spaCy": "Explore spaCy's pretrained English pipeline for Named Entity Recognition (NER) and part-of-speech tagging.",
    "React": "Build a small single-page app using functional components, useState, and useEffect fetching data from an API.",
    "Bootstrap": "Use Bootstrap's grid system, cards, alerts, and navbar components to prototype responsive UIs quickly.",
    "Problem-solving": "Solve 3-5 beginner/easy coding challenges per week on LeetCode or HackerRank and explain your logic aloud.",
    "Data Structures": "Review arrays, hash maps, stacks, queues, and trees, focusing on when to use each structure.",
    "Algorithms": "Practice searching, sorting, recursion, and basic time/space complexity (Big-O) analysis.",
    "Object-Oriented Programming": "Refactor a procedural Python script into clean classes with __init__, methods, and inheritance.",
    "Unit Testing": "Write pytest unit tests for your functions, covering normal inputs, edge cases, and invalid inputs.",
    "Linux": "Learn essential terminal commands (ls, cd, grep, chmod, ps, curl) for deploying and debugging apps.",
    "AWS": "Explore AWS free tier basics: S3 for storage, EC2 for hosting, and IAM permissions.",
    "Machine Learning": "Study supervised vs. unsupervised learning and train a simple linear/logistic regression model.",
    "Natural Language Processing": "Learn text cleaning, TF-IDF vectorization, and cosine similarity on real text datasets.",
    "Debugging": "Use VS Code breakpoints, stack traces, and logging statements instead of guessing where errors occur.",
    "Communication": "Document your projects clearly in README files and practice summarizing technical work in 2-3 sentences.",
    "Teamwork": "Collaborate on a small GitHub project using feature branches and pull requests.",
}


_CACHED_STOPWORDS = None


def _get_stopwords() -> set:
    """Return NLTK English stopwords if available locally, otherwise built-in fallback."""
    global _CACHED_STOPWORDS
    if _CACHED_STOPWORDS is not None:
        return _CACHED_STOPWORDS

    try:
        from nltk.corpus import stopwords
        _CACHED_STOPWORDS = set(stopwords.words("english"))
    except Exception:
        _CACHED_STOPWORDS = FALLBACK_STOPWORDS
    return _CACHED_STOPWORDS


def tokenize_text(text: str) -> List[str]:
    """
    Lowercase and tokenize text while preserving technical terms like c++, c#, node.js.
    Uses NLTK word_tokenize when available, falling back to regex tokenization.
    """
    if not text:
        return []
    lowered = text.lower()
    # Regex tokenizer keeps terms like c++, c#, scikit-learn, node.js intact
    tokens = re.findall(r"[a-z0-9]+(?:[+#._-][a-z0-9+#]+)*", lowered)
    return tokens


def preprocess_text(text: str, remove_filler: bool = False) -> str:
    """
    Preprocess text for NLP analysis:
    1. Lowercase and tokenize
    2. Remove stopwords (and optionally generic job-posting filler words)
    3. Remove 1-character noise tokens (except meaningful symbols handled separately)
    """
    stopwords_set = _get_stopwords()
    tokens = tokenize_text(text)
    filtered = []
    for tok in tokens:
        if tok in stopwords_set:
            continue
        if remove_filler and tok in JOB_FILLER_WORDS:
            continue
        if len(tok) <= 1 and tok not in {"c", "r"}:
            continue
        if tok.isdigit():
            continue
        filtered.append(tok)
    return " ".join(filtered)


def calculate_tfidf_similarity(resume_text: str, jd_text: str) -> float:
    """
    Compute TF-IDF cosine similarity (0 to 100%) between preprocessed resume
    and job description texts using scikit-learn.
    """
    clean_resume = preprocess_text(resume_text, remove_filler=False)
    clean_jd = preprocess_text(jd_text, remove_filler=False)

    if not clean_resume.strip() or not clean_jd.strip():
        return 0.0

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        token_pattern=r"(?u)\b[a-zA-Z0-9_+#.-]{2,}\b",
    )
    try:
        tfidf_matrix = vectorizer.fit_transform([clean_resume, clean_jd])
        sim_score = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        return round(max(0.0, min(100.0, sim_score * 100.0)), 1)
    except ValueError:
        return 0.0


def extract_important_keywords(jd_text: str, resume_text: str, top_n: int = 18) -> Tuple[List[str], List[str], float]:
    """
    Extract high-signal keywords from the job description using Pandas frequency
    analysis after stopword/filler removal, then check which appear in the resume.

    Returns:
        (matching_keywords, missing_keywords, keyword_match_percentage)
    """
    jd_clean = preprocess_text(jd_text, remove_filler=True)
    jd_tokens = jd_clean.split()

    if not jd_tokens:
        return [], [], 0.0

    # Use Pandas Series to count and rank keyword frequency cleanly
    freq_series = pd.Series(jd_tokens).value_counts()
    # Keep top_n unique keywords with at least 3 chars (or known short tech tokens)
    short_tech = {"c", "r", "go", "js", "ts", "sql", "css", "git", "aws", "api", "oop", "nlp"}
    candidate_keywords = [
        kw for kw in freq_series.index.tolist()
        if len(kw) >= 3 or kw in short_tech
    ][:top_n]

    if not candidate_keywords:
        return [], [], 0.0

    resume_tokens = set(tokenize_text(resume_text))
    resume_lower = resume_text.lower()

    matching = []
    missing = []
    for kw in candidate_keywords:
        if kw in resume_tokens or re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", resume_lower):
            matching.append(kw)
        else:
            missing.append(kw)

    pct = round((len(matching) / len(candidate_keywords)) * 100.0, 1)
    return matching, missing, pct


def match_qualifications(jd_qualifications: List[str], resume_text: str, resume_education: List[str]) -> Tuple[List[str], List[str]]:
    """
    Check which job qualifications appear supported by the resume's education or text.
    """
    combined_resume = (resume_text + " " + " ".join(resume_education)).lower()
    stopwords_set = _get_stopwords()

    matched = []
    missing = []
    for qual in jd_qualifications:
        qual_tokens = [
            tok for tok in tokenize_text(qual)
            if tok not in stopwords_set and tok not in JOB_FILLER_WORDS and len(tok) > 2
        ]
        if not qual_tokens:
            continue
        hits = sum(1 for tok in qual_tokens if tok in combined_resume)
        # Qualification is considered supported if at least 40% of its key terms match
        if hits / len(qual_tokens) >= 0.4:
            matched.append(qual)
        else:
            missing.append(qual)
    return matched, missing


def build_improvement_suggestions(
    missing_skills: List[str],
    missing_keywords: List[str],
    missing_qualifications: List[str],
) -> List[Dict[str, str]]:
    """
    Generate beginner-friendly, actionable learning recommendations for missing skills.
    """
    suggestions: List[Dict[str, str]] = []
    for skill in missing_skills:
        tip = LEARNING_SUGGESTIONS.get(
            skill,
            f"Study the core concepts of {skill} through official documentation and build a small hands-on mini-project to add to your portfolio.",
        )
        suggestions.append({
            "skill": skill,
            "priority": "High" if len(suggestions) < 4 else "Recommended",
            "tip": tip,
        })

    if missing_keywords and not missing_skills:
        suggestions.append({
            "skill": "Role-Specific Keywords",
            "priority": "Recommended",
            "tip": (
                "Incorporate relevant job terms such as "
                + ", ".join(missing_keywords[:5])
                + " naturally into your project descriptions if you have experience with them."
            ),
        })

    if missing_qualifications:
        suggestions.append({
            "skill": "Qualifications & Coursework",
            "priority": "Recommended",
            "tip": (
                "Make sure your Education section clearly lists your degree, expected graduation year, "
                "and relevant coursework matching the job requirements."
            ),
        })

    return suggestions


def analyze_resume_against_job(resume_text: str, jd_text: str, filename: str = "Uploaded Resume") -> dict:
    """
    Full end-to-end NLP comparison between a resume and a job description.

    Scoring Formula (transparent & rule-based):
      Overall Score = 55% * Matching Skills % + 25% * Keyword Match % + 20% * TF-IDF Similarity %
    """
    resume_info = extract_resume_info(resume_text)
    job_info = extract_job_info(jd_text)

    resume_skills = resume_info["all_skills"]
    required_skills = job_info["required_skills"]
    resume_skill_set = set(resume_skills)
    required_skill_set = set(required_skills)

    # Exact skill comparison preserving JD order
    matching_skills = [s for s in required_skills if s in resume_skill_set]
    missing_skills = [s for s in required_skills if s not in resume_skill_set]
    additional_skills = [s for s in resume_skills if s not in required_skill_set]

    # Categorize missing skills for the "Skills You Should Improve" section
    jd_cats = job_info["categorized_skills"]
    missing_technical_skills = [
        s for s in (jd_cats["programming_languages"] + jd_cats["frameworks_libraries"])
        if s not in resume_skill_set
    ]
    missing_tools_technologies = [
        s for s in jd_cats["databases_tools"] if s not in resume_skill_set
    ]
    missing_concepts = [
        s for s in jd_cats["concepts_methodologies"] if s not in resume_skill_set
    ]

    # Skill coverage metrics
    if required_skills:
        matching_skills_pct = round((len(matching_skills) / len(required_skills)) * 100.0, 1)
        skills_coverage_text = f"{len(matching_skills)} of {len(required_skills)} required skills matched"
    else:
        matching_skills_pct = 0.0
        skills_coverage_text = "No predefined technical skills detected in job description"

    # Keyword extraction & TF-IDF similarity
    matching_keywords, missing_keywords, keyword_match_pct = extract_important_keywords(
        jd_text, resume_text
    )
    tfidf_similarity_pct = calculate_tfidf_similarity(resume_text, jd_text)

    # Transparent weighted overall score
    if required_skills:
        overall_score = round(
            (0.55 * matching_skills_pct)
            + (0.25 * keyword_match_pct)
            + (0.20 * tfidf_similarity_pct),
            1,
        )
    else:
        overall_score = round((0.55 * keyword_match_pct) + (0.45 * tfidf_similarity_pct), 1)

    overall_score = max(0.0, min(100.0, overall_score))

    if overall_score >= 75:
        score_tier = "Strong Match"
        tier_color = "success"
    elif overall_score >= 50:
        score_tier = "Moderate Match"
        tier_color = "warning"
    else:
        score_tier = "Needs Improvement"
        tier_color = "danger"

    matched_qualifications, missing_qualifications = match_qualifications(
        job_info["qualifications"], resume_text, resume_info["education"]
    )

    improvement_suggestions = build_improvement_suggestions(
        missing_skills, missing_keywords, missing_qualifications
    )

    # Category-by-category skill breakdown for charts and comparison cards
    category_breakdown = []
    for cat_key, cat_label in CATEGORY_LABELS.items():
        jd_cat_skills = jd_cats.get(cat_key, [])
        res_cat_skills = resume_info["categorized_skills"].get(cat_key, [])
        matched_cat = [s for s in jd_cat_skills if s in set(res_cat_skills)]
        missing_cat = [s for s in jd_cat_skills if s not in set(res_cat_skills)]
        category_breakdown.append({
            "key": cat_key,
            "label": cat_label,
            "matched": matched_cat,
            "missing": missing_cat,
            "resume_only": [s for s in res_cat_skills if s not in set(jd_cat_skills)],
            "matched_count": len(matched_cat),
            "missing_count": len(missing_cat),
        })

    return {
        "filename": filename,
        "resume_info": resume_info,
        "job_info": job_info,
        "scores": {
            "overall_score": overall_score,
            "matching_skills_pct": matching_skills_pct,
            "keyword_match_pct": keyword_match_pct,
            "tfidf_similarity_pct": tfidf_similarity_pct,
            "skills_coverage_text": skills_coverage_text,
            "score_tier": score_tier,
            "tier_color": tier_color,
            "weights": {
                "skills_weight": 55 if required_skills else 0,
                "keywords_weight": 25 if required_skills else 55,
                "tfidf_weight": 20 if required_skills else 45,
            },
            "disclaimer": (
                "This compatibility score is a transparent rule-based and TF-IDF text "
                "similarity estimate for educational self-assessment. It is not an "
                "official Applicant Tracking System (ATS) score and does not guarantee "
                "interview selection."
            ),
        },
        "comparison": {
            "matching_skills": matching_skills,
            "missing_skills": missing_skills,
            "additional_skills": additional_skills,
            "missing_technical_skills": missing_technical_skills,
            "missing_tools_technologies": missing_tools_technologies,
            "missing_concepts": missing_concepts,
            "matching_keywords": matching_keywords,
            "missing_keywords": missing_keywords,
            "matched_qualifications": matched_qualifications,
            "missing_qualifications": missing_qualifications,
            "category_breakdown": category_breakdown,
        },
        "improvement_suggestions": improvement_suggestions,
    }
