from unittest.mock import patch

from router import route_question


def test_sql_route_for_count():
    assert route_question("How many jobs are there?") == "sql"


def test_sql_route_for_top_companies():
    assert route_question("What are the top companies?") == "sql"


def test_rag_route_for_career_advice():
    assert route_question("How can I prepare for a data analyst job?") == "rag"


def test_rag_route_for_skill_advice():
    assert route_question("Which skills should I learn?") == "rag"


def test_gemini_fallback():
    with patch(
        "router.gemini_classify",
        return_value="rag",
    ):
        assert route_question("Tell me about career growth") == "rag"