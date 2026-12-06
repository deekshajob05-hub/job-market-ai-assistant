import os
import re
from collections import Counter

import pandas as pd
from sqlalchemy import text

from db import get_admin_engine


OUT_DIR = os.getenv("KNOWLEDGE_DIR", "knowledge")
MIN_JOBS = 30
MAX_CARDS = 400
TOP_CITIES = 30


def clean_value(value):
    if pd.isna(value):
        return "Not Available"

    value = str(value).strip()

    if not value:
        return "Not Available"

    return value


def skill_shares(values):
    counts = Counter()
    with_skills = 0

    for value in values:
        value = clean_value(value)

        if value.lower() == "not available":
            continue

        skills = []

        for raw in value.split(","):
            skill = raw.strip().lower()

            if not skill or skill == "not available":
                continue

            if len(skill) > 60:
                continue

            skills.append(skill)

        if skills:
            with_skills += 1
            for skill in set(skills):
                counts[skill] += 1

    if not with_skills:
        return [], 0

    result = [
        (skill, round(100 * count / with_skills))
        for skill, count in counts.most_common(10)
    ]

    return result, with_skills


def salary_text(frame):
    if "salary_disclosed" in frame.columns:
        salary_frame = frame[frame["salary_disclosed"] == 1]
    else:
        salary_frame = frame

    if "salary_midpoint_lpa" not in salary_frame.columns:
        return "Salary: limited or unavailable."

    values = pd.to_numeric(
        salary_frame["salary_midpoint_lpa"],
        errors="coerce",
    ).dropna()

    if len(values) < 10:
        return "Salary: limited disclosed salary data."

    median = values.median()
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)

    return (
        f"Salary in LPA (from {len(values)} jobs with a disclosed salary): "
        f"median {median:.1f}, middle half between {q1:.1f} and {q3:.1f}."
    )


def make_card_text(title, frame):
    parts = [title + "."]

    parts.append(f"Jobs in the dataset: {len(frame)}.")

    if "experience_tier" in frame.columns:
        levels = (
            frame["experience_tier"]
            .fillna("Not Available")
            .astype(str)
            .value_counts(normalize=True)
        )

        level_text = ", ".join(
            f"{level} ({share:.0%})"
            for level, share in levels.head(6).items()
        )

        if level_text:
            parts.append(f"Experience levels: {level_text}.")

    if "skills_required" in frame.columns:
        skills, with_skills = skill_shares(
            frame["skills_required"].tolist()
        )

        if skills:
            skill_text = ", ".join(
                f"{skill} ({share}%)"
                for skill, share in skills[:10]
            )

            parts.append(
                f"Most requested skills "
                f"(share of the {with_skills} jobs that list skills): "
                f"{skill_text}."
            )

    parts.append(salary_text(frame))

    if "primary_city" in frame.columns:
        cities = (
            frame["primary_city"]
            .fillna("Not Available")
            .astype(str)
        )

        cities = cities[cities.str.lower() != "not available"]

        if len(cities):
            city_counts = cities.value_counts(normalize=True).head(5)

            city_text = ", ".join(
                f"{city} ({share:.0%})"
                for city, share in city_counts.items()
            )

            parts.append(f"Top cities: {city_text}.")

    if "work_mode" in frame.columns:
        modes = (
            frame["work_mode"]
            .fillna("Not Available")
            .astype(str)
            .value_counts(normalize=True)
        )

        if len(modes):
            mode_text = ", ".join(
                f"{mode} ({share:.0%})"
                for mode, share in modes.head(4).items()
            )

            parts.append(f"Work mode: {mode_text}.")

    if "is_fresher_friendly" in frame.columns:
        values = pd.to_numeric(
            frame["is_fresher_friendly"],
            errors="coerce",
        )

        if values.notna().any():
            parts.append(
                "Share of jobs marked fresher friendly: "
                f"{values.mean():.0%}."
            )

    if "skill_domain" in frame.columns:
        domains = (
            frame["skill_domain"]
            .fillna("Not Available")
            .astype(str)
        )

        domains = domains[
            domains.str.lower() != "not available"
        ]

        if len(domains):
            domain_counts = domains.value_counts(normalize=True).head(5)

            domain_text = ", ".join(
                f"{domain} ({share:.0%})"
                for domain, share in domain_counts.items()
            )

            parts.append(f"Main skill domains: {domain_text}.")

    return " ".join(parts)


def make_card(card_id, card_type, title, frame):
    return {
        "id": card_id,
        "type": card_type,
        "title": title,
        "text": make_card_text(title, frame),
        "job_count": len(frame),
    }


def build_cards(frame):
    cards = []

    cards.append(
        make_card(
            "card_001",
            "overview",
            "Overview of the job market",
            frame,
        )
    )

    def add_grouped_cards(column, card_type, prefix, limit=None):
        nonlocal cards

        if column not in frame.columns:
            return

        grouped = frame.groupby(column, dropna=False)

        items = []

        for value, group in grouped:
            value = clean_value(value)

            if value.lower() == "not available":
                continue

            if len(group) >= MIN_JOBS:
                items.append((value, group))

        items.sort(key=lambda item: len(item[1]), reverse=True)

        if limit:
            items = items[:limit]

        for value, group in items:
            if len(cards) >= MAX_CARDS:
                break

            title = f"{prefix}: {value}"

            cards.append(
                make_card(
                    f"card_{len(cards) + 1:03d}",
                    card_type,
                    title,
                    group,
                )
            )

    add_grouped_cards(
        "role_category",
        "role",
        "Role",
    )

    if "experience_tier" in frame.columns:
        roles = frame["role_category"].dropna().unique()

        for role in roles:
            role_frame = frame[
                frame["role_category"] == role
            ]

            for level in role_frame["experience_tier"].dropna().unique():
                level_frame = role_frame[
                    role_frame["experience_tier"] == level
                ]

                if len(level_frame) < MIN_JOBS:
                    continue

                if len(cards) >= MAX_CARDS:
                    break

                title = f"Role: {role} - {level}"

                cards.append(
                    make_card(
                        f"card_{len(cards) + 1:03d}",
                        "role_level",
                        title,
                        level_frame,
                    )
                )

    add_grouped_cards(
        "primary_city",
        "city",
        "City",
        limit=TOP_CITIES,
    )

    return cards[:MAX_CARDS]


def main():
    engine = get_admin_engine()

    query = text(
        """
        SELECT
            job_id,
            job_title,
            role_category,
            experience_tier,
            skills_required,
            salary_min_lpa,
            salary_midpoint_lpa,
            salary_disclosed,
            primary_city,
            work_mode,
            is_fresher_friendly,
            skill_domain
        FROM jobs
        """
    )

    with engine.connect() as conn:
        frame = pd.read_sql(query, conn)

    print("Jobs read:", len(frame))

    cards = build_cards(frame)

    os.makedirs(OUT_DIR, exist_ok=True)

    output_path = os.path.join(OUT_DIR, "cards.json")

    pd.DataFrame(
        [
            {
                "id": card["id"],
                "type": card["type"],
                "title": card["title"],
                "text": card["text"],
                "job_count": card["job_count"],
            }
            for card in cards
        ]
    ).to_json(
        output_path,
        orient="records",
        indent=2,
        force_ascii=False,
    )

    counts = Counter(card["type"] for card in cards)

    print("Cards written:", len(cards))
    print(dict(counts))
    print("Saved to", output_path)

    if cards:
        print("\nEXAMPLE CARD:")
        print(cards[min(1, len(cards) - 1)]["id"], cards[min(1, len(cards) - 1)]["title"])
        print(cards[min(1, len(cards) - 1)]["text"])


if __name__ == "__main__":
    main()

