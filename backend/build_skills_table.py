import os

import pandas as pd
from sqlalchemy import text

from db import get_admin_engine


BAD_SKILLS = {
    "",
    "not available",
    "nan",
    "none",
    "null",
}


def split_skills(value):
    if not isinstance(value, str):
        return []

    skills = []
    seen = set()

    for raw in value.split(","):
        skill = raw.strip().lower()

        if skill in BAD_SKILLS:
            continue

        if len(skill) > 60:
            continue

        if skill not in seen:
            seen.add(skill)
            skills.append(skill)

    return skills


def main():
    engine = get_admin_engine()

    query = text("SELECT job_id, skills_required FROM jobs")

    with engine.connect() as conn:
        rows = conn.execute(query).fetchall()

    records = []

    for job_id, skills_required in rows:
        for skill in split_skills(skills_required):
            records.append(
                {
                    "job_id": job_id,
                    "skill": skill,
                }
            )

    df = pd.DataFrame(records, columns=["job_id", "skill"])

    df.to_sql(
        "job_skills",
        engine,
        if_exists="replace",
        index=False,
        chunksize=1000,
        method="multi",
    )

    with engine.begin() as conn:
        conn.execute(
            text("CREATE INDEX idx_job_skills_skill ON job_skills(skill(100))")
        )
        conn.execute(
            text(
                "CREATE INDEX idx_job_skills_job_id "
                "ON job_skills(job_id)"
            )
        )

    print("Jobs read:", len(rows))
    print("Skill rows:", len(df))
    print("Distinct skills:", df["skill"].nunique())

    print("\nTop 10 skills:")

    with engine.connect() as conn:
        result = conn.execute(
            text(
                """
                SELECT skill, COUNT(*) AS jobs_count
                FROM job_skills
                GROUP BY skill
                ORDER BY jobs_count DESC
                LIMIT 10
                """
            )
        )

        for skill, count in result:
            print(skill, count)


if __name__ == "__main__":
    main()
