import pytest

from sql_guard import UnsafeSQLError, validate_sql


def test_normal_query_gets_limit():
    sql = validate_sql("SELECT city, COUNT(*) FROM jobs GROUP BY city")
    assert sql.endswith("LIMIT 100")


def test_big_limit_is_cut_down():
    sql = validate_sql("SELECT * FROM jobs LIMIT 500")
    assert sql.endswith("LIMIT 100")


def test_small_limit_is_kept():
    sql = validate_sql("SELECT * FROM jobs ORDER BY job_id DESC LIMIT 10")
    assert sql.endswith("LIMIT 10")


def test_trailing_semicolon_is_removed():
    sql = validate_sql("SELECT * FROM jobs;")
    assert ";" not in sql


def test_word_inside_string_is_ok():
    validate_sql("SELECT * FROM jobs WHERE LOWER(title) LIKE '%delete%'")


def test_replace_function_is_ok():
    validate_sql("SELECT REPLACE(title, 'a', 'b') FROM jobs")


def test_with_query_is_ok():
    validate_sql("WITH t AS (SELECT * FROM jobs) SELECT COUNT(*) FROM t")


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DELETE FROM jobs",
        "UPDATE jobs SET title = 'x'",
        "DROP TABLE jobs",
        "SELECT 1; DROP TABLE jobs",
        "SELECT * FROM jobs -- comment",
        "SELECT * FROM jobs /* comment */",
        "SELECT SLEEP(5)",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM mysql.user",
        "SELECT * FROM jobs INTO OUTFILE 'x.txt'",
        "SELECT @@version",
        "SELECT * FROM jobs WHERE title = 'abc",
        "",
        "   ",
    ],
)
def test_bad_queries_are_blocked(bad_sql):
    with pytest.raises(UnsafeSQLError):
        validate_sql(bad_sql)
