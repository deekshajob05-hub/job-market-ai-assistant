import pandas as pd

import build_cards


def sample_frame():
    rows = []
    for i in range(40):
        rows.append(
            {
                "job_id": i,
                "role_category": "Data Analyst" if i < 30 else "Developer",
                "experience_tier": "Fresher" if i % 2 == 0 else "Mid",
                "skills_required": "SQL, Python, Excel" if i % 3 else "Not Available",
                "salary_midpoint_lpa": 5.0 + i * 0.1,
                "salary_disclosed": 1,
                "primary_city": "Pune" if i % 2 else "Bangalore",
                "work_mode": "Hybrid",
                "is_fresher_friendly": 1 if i % 2 == 0 else 0,
                "skill_domain": "Data",
            }
        )
    return pd.DataFrame(rows)


def test_skill_shares_ignores_not_available():
    skills, with_skills = build_cards.skill_shares(["SQL, Python", "Not Available", "sql"])
    assert with_skills == 2
    assert skills[0] == ("sql", 100)


def test_salary_text_needs_enough_values():
    assert "limited" in build_cards.salary_text(sample_frame().head(5))


def test_salary_text_has_median():
    assert "median" in build_cards.salary_text(sample_frame())


def test_card_text_has_main_facts():
    text = build_cards.make_card_text("Role: Data Analyst", sample_frame())
    assert "Jobs in the dataset: 40" in text
    assert "sql" in text
    assert "Pune" in text


def test_build_cards_makes_unique_ids_and_types():
    big = pd.concat([sample_frame()] * 3, ignore_index=True)
    cards = build_cards.build_cards(big)
    assert cards[0]["type"] == "overview"
    assert cards[0]["id"] == "card_001"
    kinds = {card["type"] for card in cards}
    assert "role" in kinds
    assert "city" in kinds
    ids = [card["id"] for card in cards]
    assert len(ids) == len(set(ids))
