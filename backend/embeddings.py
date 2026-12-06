import os
import time

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

EMBED_MODEL = os.getenv("EMBED_MODEL", "gemini-embedding-001")
DIMENSIONS = 768
BATCH_SIZE = 20


def get_client():
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    return genai.Client(api_key=api_key)


def embed_texts(texts, task_type, batch_size=BATCH_SIZE):
    if not texts:
        return np.empty((0, DIMENSIONS), dtype=np.float32)

    client = get_client()
    vectors = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]

        last_error = None

        for attempt in range(5):
            try:
                response = client.models.embed_content(
                    model=EMBED_MODEL,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        output_dimensionality=DIMENSIONS,
                    ),
                )

                batch_vectors = [
                    np.asarray(item.values, dtype=np.float32)
                    for item in response.embeddings
                ]

                vectors.extend(batch_vectors)
                last_error = None
                break

            except Exception as error:
                last_error = error

                if attempt == 4:
                    raise

                time.sleep(1)

        if last_error is not None:
            raise last_error

    matrix = np.vstack(vectors).astype(np.float32)

    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0

    return matrix / norms


if __name__ == "__main__":
    result = embed_texts(
        ["Job market assistant test"],
        task_type="RETRIEVAL_QUERY",
    )

    print("Embedding shape:", result.shape)
    print("Embedding model:", EMBED_MODEL)
