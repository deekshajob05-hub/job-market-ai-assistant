import json
import os
from pathlib import Path

import numpy as np
from google import genai

from embeddings import embed_texts


KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"

TOP_K = 4
MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.30"))


def load_knowledge():
    cards = json.loads(
        (KNOWLEDGE_DIR / "cards.json").read_text(encoding="utf-8")
    )

    vectors = np.load(KNOWLEDGE_DIR / "vectors.npy")

    meta = json.loads(
        (KNOWLEDGE_DIR / "meta.json").read_text(encoding="utf-8")
    )

    return cards, vectors, meta


def retrieve(query: str, top_k: int = TOP_K):
    cards, vectors, meta = load_knowledge()

    query_vector = embed_texts(
        [query],
        task_type="RETRIEVAL_QUERY",
    )[0]

    query_vector = np.asarray(query_vector, dtype=np.float32)

    scores = vectors @ query_vector

    indices = np.argsort(scores)[::-1][:top_k]

    results = []

    for index in indices:
        score = float(scores[index])

        if score < MIN_SCORE:
            continue

        results.append(
            {
                "card": cards[index],
                "meta": meta[index],
                "score": score,
            }
        )

    return results


def answer_with_rag(query: str):
    results = retrieve(query)

    if not results:
        return {
            "answer": (
                "I could not find matching information in the "
                "job market knowledge base."
            ),
            "sources": [],
            "results": [],
        }

    context_parts = []

    for result in results:
        card = result["card"]
        context_parts.append(
            f"[{card['id']}] {card['title']}\n{card['text']}"
        )

    context = "\n\n".join(context_parts)

    prompt = f"""
You are a job market assistant.

Answer the user's question using ONLY the job market knowledge
provided below.

If the information is not available in the knowledge base, say so.
Do not invent statistics.

User question:
{query}

Job market knowledge:
{context}

Give a clear, useful answer.
"""

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt,
    )

    sources = [
        {
            "id": result["card"]["id"],
            "title": result["card"]["title"],
            "score": round(result["score"], 4),
        }
        for result in results
    ]

    return {
        "answer": response.text,
        "sources": sources,
        "results": results,
    }