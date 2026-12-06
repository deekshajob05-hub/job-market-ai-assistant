import os
import pandas as pd
from sqlalchemy import text

from db import get_admin_engine


CSV_PATH = os.path.join(
    os.path.dirname(__file__),
    "data",
    "indian_tech_jobs_2026_cleaned.csv"
)

TABLE_NAME = "jobs"


def main():
    print(f"Reading CSV: {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)

    print(f"Rows loaded from CSV: {len(df)}")

    engine = get_admin_engine()

    with engine.begin() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS {TABLE_NAME}"))

    df.to_sql(
        TABLE_NAME,
        engine,
        if_exists="replace",
        index=False,
    )

    print(f"Inserted {len(df)} rows into `{TABLE_NAME}`")


if __name__ == "__main__":
    main()