import json
from pathlib import Path

import numpy as np

from embeddings import embed_texts


KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"


def main():
    cards_path = KNOWLEDGE_DIR / "cards.json"

    if not cards_path.exists():
        raise FileNotFoundError(
            f"Missing {cards_path}. Run build_cards.py first."
        )

    cards = json.loads(cards_path.read_text(encoding="utf-8"))

    texts = [card["text"] for card in cards]

    if not texts:
        raise ValueError("No cards found.")

    print(f"Embedding {len(texts)} cards...")

    vectors = embed_texts(
        texts,
        task_type="RETRIEVAL_DOCUMENT",
    )

    vectors = np.asarray(vectors, dtype=np.float32)

    np.save(KNOWLEDGE_DIR / "vectors.npy", vectors)

    meta = []
    for card in cards:
        meta.append(
            {
                "id": card["id"],
                "type": card["type"],
                "title": card["title"],
            }
        )

    (KNOWLEDGE_DIR / "meta.json").write_text(
        json.dumps(meta, indent=2),
        encoding="utf-8",
    )

    print(f"Saved vectors: {vectors.shape}")
    print(f"Saved metadata: {len(meta)} cards")


if __name__ == "__main__":
    main()