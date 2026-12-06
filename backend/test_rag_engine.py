from unittest.mock import patch

import numpy as np

import rag_engine


def test_retrieve_returns_matching_card():
    cards = [
        {
            "id": "card_1",
            "type": "overview",
            "title": "Overview",
            "text": "Python is a popular skill.",
        },
        {
            "id": "card_2",
            "type": "role",
            "title": "Data Analyst",
            "text": "Data Analyst jobs require SQL.",
        },
    ]

    meta = [
        {
            "id": "card_1",
            "type": "overview",
            "title": "Overview",
        },
        {
            "id": "card_2",
            "type": "role",
            "title": "Data Analyst",
        },
    ]

    vectors = np.array(
        [
            [1.0, 0.0],
            [0.0, 1.0],
        ],
        dtype=np.float32,
    )

    with patch(
        "rag_engine.load_knowledge",
        return_value=(cards, vectors, meta),
    ):
        with patch(
            "rag_engine.embed_texts",
            return_value=[[1.0, 0.0]],
        ):
            results = rag_engine.retrieve("Python")

    assert len(results) == 1
    assert results[0]["card"]["id"] == "card_1"


def test_no_match():
    cards = [
        {
            "id": "card_1",
            "type": "overview",
            "title": "Overview",
            "text": "Python is a popular skill.",
        }
    ]

    meta = [
        {
            "id": "card_1",
            "type": "overview",
            "title": "Overview",
        }
    ]

    vectors = np.array(
        [[1.0, 0.0]],
        dtype=np.float32,
    )

    with patch(
        "rag_engine.load_knowledge",
        return_value=(cards, vectors, meta),
    ):
        with patch(
            "rag_engine.embed_texts",
            return_value=[[0.0, 1.0]],
        ):
            results = rag_engine.retrieve("Unknown")

    assert results == []