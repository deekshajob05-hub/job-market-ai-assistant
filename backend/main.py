import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from limiter import check_rate_limit
from rag_engine import answer_with_rag
from router import classify_intent, route_question
from sql_engine import answer_question


app = FastAPI(title="Job Market AI Assistant")


allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Question(BaseModel):
    question: str


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/schema")
def schema():
    return {
        "message": "Schema endpoint available.",
    }

@app.get("/api/stats")
def stats():
    from db import get_reader_engine
    from sqlalchemy import text

    with get_reader_engine().connect() as conn:
        result = conn.execute(
            text("SELECT COUNT(*) AS total_jobs FROM jobs")
        )

        row = result.fetchone()

        return {
            "total_jobs": row[0],
        }


@app.post("/api/ask")
def ask(question: Question):
    return answer_question(question.question)


@app.post("/api/chat")
def chat(question: Question, request: Request):
    allowed, message = check_rate_limit(request)

    if not allowed:
        return {
            "mode": "error",
            "answer": message,
            "sources": [],
        }

    query = question.question.strip()

    if not query:
        return {
            "mode": "error",
            "answer": "Please enter a question.",
            "sources": [],
        }

    intent = classify_intent(query)
    mode = route_question(query)

    # Unsafe SQL / blocked request
    if mode == "blocked":
        return {
            "mode": "blocked",
            "intent": intent,
            "answer": (
                "I can't execute destructive or unsafe SQL commands. "
                "I can only answer safe, read-only job-market questions."
            ),
            "sources": [],
        }

    # Out-of-scope question
    if mode == "out_of_scope":
        return {
            "mode": "out_of_scope",
            "intent": intent,
            "answer": (
                "I can help with Indian tech job-market questions such as "
                "job roles, skills, salaries, companies, cities, and career paths. "
                "I can't provide information about this topic."
            ),
            "sources": [],
        }

    # SQL question
    if mode == "sql":
        try:
            result = answer_question(query)

            return {
                "mode": "sql",
                "intent": intent,
                **result,
            }

        except Exception:
            result = answer_with_rag(query)

            return {
                "mode": "rag",
                "intent": intent,
                **result,
            }

    # RAG question
    result = answer_with_rag(query)

    return {
        "mode": "rag",
        "intent": intent,
        **result,
    }


frontend_dir = Path(__file__).parent.parent / "frontend"

if frontend_dir.exists():
    app.mount(
        "/",
        StaticFiles(directory=str(frontend_dir), html=True),
        name="frontend",
    )