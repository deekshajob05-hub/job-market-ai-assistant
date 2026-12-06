import os
import re

from google import genai


# ---------------------------------------------------------
# Unsafe SQL detection
# ---------------------------------------------------------

UNSAFE_SQL_PATTERNS = [
    r"\bdrop\b",
    r"\bdelete\b",
    r"\btruncate\b",
    r"\balter\b",
    r"\bupdate\b",
    r"\binsert\b",
    r"\breplace\b",
    r"\bcreate\b",
    r"\bgrant\b",
    r"\brevoke\b",
    r"\brename\b",
    r"\bexecute\b",
    r"\bexec\b",
]


def is_unsafe_sql(query: str) -> bool:
    text = query.lower().strip()

    # Detect obvious SQL commands
    for pattern in UNSAFE_SQL_PATTERNS:
        if re.search(pattern, text):
            return True

    return False


# ---------------------------------------------------------
# Out-of-scope detection
# ---------------------------------------------------------

OUT_OF_SCOPE_PATTERNS = [
    # Weather
    "weather",
    "temperature",
    "forecast",
    "rain today",
    "will it rain",

    # Sports
    "cricket score",
    "football score",
    "soccer score",
    "match score",
    "ipl score",
    "sports",

    # General news
    "latest news",
    "breaking news",
    "news today",

    # Entertainment
    "movie review",
    "movies",
    "netflix",
    "song lyrics",
    "celebrity",

    # Food / unrelated local information
    "restaurant",
    "restaurants",
    "recipe",
    "recipes",

    # Travel
    "flight ticket",
    "flights",
    "hotel booking",
    "tourist places",
]


def is_out_of_scope(query: str) -> bool:
    text = query.lower().strip()

    for pattern in OUT_OF_SCOPE_PATTERNS:
        if pattern in text:
            return True

    return False


# ---------------------------------------------------------
# Intent classification
# ---------------------------------------------------------

def classify_intent(query: str) -> str:
    text = query.lower().strip()

    # -----------------------------------------------------
    # Safety checks FIRST
    # -----------------------------------------------------
    if is_unsafe_sql(text):
        return "unsafe_sql"

    if is_out_of_scope(text):
        return "out_of_scope"

    # -----------------------------------------------------
    # Comparison
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        " vs ",
        "versus",
        "compare ",
        "comparison between",
        "difference between",
    ]):
        return "comparison"

    # -----------------------------------------------------
    # Job count
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "how many jobs",
        "how many job",
        "number of jobs",
        "total jobs",
        "total number of jobs",
        "how many positions",
    ]):
        return "job_count"

    # -----------------------------------------------------
    # City ranking
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "which cities",
        "top cities",
        "best cities",
        "cities have the most",
        "cities with the most",
        "most jobs by city",
        "jobs by city",
    ]):
        return "city_ranking"

    # -----------------------------------------------------
    # Company ranking
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "top companies",
        "best companies",
        "which companies hire",
        "companies hire the most",
        "companies with the most",
        "most jobs by company",
        "jobs by company",
    ]):
        return "company_ranking"

    # -----------------------------------------------------
    # Fresher / entry-level jobs
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "fresher",
        "freshers",
        "entry level",
        "entry-level",
        "beginner jobs",
        "jobs for beginners",
        "0-2 years",
        "0 to 2 years",
    ]):
        return "fresher_roles"

    # -----------------------------------------------------
    # Salary questions
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "average salary",
        "avg salary",
        "median salary",
        "salary range",
        "salary statistics",
        "salary",
        "pay",
        "ctc",
        "package",
    ]):
        return "salary_insight"

    # -----------------------------------------------------
    # Skill demand / ranking
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "most demanded skills",
        "most demanded",
        "most in-demand skills",
        "most in demand skills",
        "top skills",
        "skills in demand",
        "skills are in demand",
        "highest demanded skills",
        "demanded skills",
    ]):
        return "skill_ranking"

    # -----------------------------------------------------
    # Career roadmap / learning
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "how do i become",
        "how can i become",
        "what should i learn",
        "which skills should i learn",
        "what skills should i learn",
        "skills should i learn for",
        "roadmap",
        "how to become",
        "how to prepare",
        "prepare for",
    ]):
        return "career_roadmap"

    # -----------------------------------------------------
    # Job role ranking / recommendations
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "best job roles",
        "best jobs",
        "top job roles",
        "top roles",
        "best roles",
        "most common roles",
        "most popular roles",
        "job roles",

        # Easy-to-get jobs
        "easiest jobs",
        "easiest job",
        "easy jobs",
        "easy job",
        "jobs that are easy",
        "jobs that are easy to get",
        "job that is easy to get",
        "easy to get jobs",
        "jobs easy to get",
        "easy to get a job",
        "easiest to get",
        "jobs are easy to get",
        "job is easy to get",
        "easy jobs to get",

        # Personal recommendations
        "jobs for me",
        "job for me",
        "best job for me",
        "best jobs for me",
        "which job should i choose",
        "which job should i take",
        "which jobs should i choose",
        "which jobs should i take",
        "which job is best for me",
        "which jobs are best for me",
        "what job should i choose",
        "what job should i take",
        "what jobs are best for me",
        "what job is best for me",
    ]):
        return "job_role_ranking"

    # -----------------------------------------------------
    # General career / knowledge question
    # -----------------------------------------------------
    if any(pattern in text for pattern in [
        "career",
        "career advice",
        "recommend",
        "recommendation",
        "explain",
        "describe",
        "what is",
        "tell me about",
    ]):
        return "general_rag"

    # -----------------------------------------------------
    # Default
    # -----------------------------------------------------
    return "general_rag"


# ---------------------------------------------------------
# SQL / RAG router
# ---------------------------------------------------------

def route_question(query: str) -> str:
    intent = classify_intent(query)

    if intent == "unsafe_sql":
        return "blocked"

    if intent == "out_of_scope":
        return "out_of_scope"

    sql_intents = {
        "job_count",
        "city_ranking",
        "company_ranking",
        "fresher_roles",
        "salary_insight",
        "skill_ranking",
        "job_role_ranking",
    }

    rag_intents = {
        "career_roadmap",
        "comparison",
        "general_rag",
    }

    if intent in sql_intents:
        return "sql"

    if intent in rag_intents:
        return "rag"

    return gemini_classify(query.lower().strip())


# ---------------------------------------------------------
# Gemini fallback classifier
# ---------------------------------------------------------

def gemini_classify(query: str) -> str:
    prompt = f"""
Classify the following job-market question as exactly one of:

SQL
RAG

Use SQL for:
- counts
- rankings
- averages
- salary statistics
- job listings
- companies
- cities
- skills
- experience levels
- numerical database questions
- job role rankings
- fresher job rankings

Use RAG for:
- career advice
- recommendations that require explanation
- explanations
- preparation advice
- skill guidance
- roadmaps
- comparisons that require career guidance

Question:
{query}

Return only SQL or RAG.
"""

    try:
        client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY")
        )

        response = client.models.generate_content(
            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.5-flash-lite"
            ),
            contents=prompt,
        )

        result = response.text.strip().upper()

        if result == "SQL":
            return "sql"

        return "rag"

    except Exception:
        return "rag"