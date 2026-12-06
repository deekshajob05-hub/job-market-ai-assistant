from db import get_reader_engine


def main():
    engine = get_reader_engine()

    with engine.connect() as conn:
        result = conn.exec_driver_sql(
            "SELECT COUNT(*) FROM jobs"
        )
        count = result.scalar()

    print(f"Reader can access jobs table. Rows: {count}")


if __name__ == "__main__":
    main()