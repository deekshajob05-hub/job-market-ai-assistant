import re

MAX_ROWS = 100
MAX_LENGTH = 3000

FORBIDDEN_WORDS = [
    "insert", "update", "delete", "drop", "alter", "create", "truncate",
    "grant", "revoke", "load", "load_file", "outfile", "dumpfile", "into",
    "call", "execute", "prepare", "handler", "lock", "unlock", "set",
    "use", "show", "describe", "explain", "kill", "flush", "rename",
    "sleep", "benchmark", "get_lock", "release_lock",
    "information_schema", "performance_schema", "mysql", "sys",
]

FORBIDDEN_RE = re.compile(
    r"\b(" + "|".join(FORBIDDEN_WORDS) + r")\b", re.IGNORECASE
)


class UnsafeSQLError(ValueError):
    pass


def strip_strings(sql):
    sql = re.sub(r"'(?:[^'\\]|\\.|'')*'", "''", sql)
    sql = re.sub(r'"(?:[^"\\]|\\.|"")*"', '""', sql)
    return sql


def add_limit(sql):
    match = re.search(r"\blimit\s+(\d+)\s*,\s*(\d+)\s*$", sql, re.IGNORECASE)
    if match:
        if int(match.group(2)) > MAX_ROWS:
            sql = sql[: match.start()] + "LIMIT " + match.group(1) + ", " + str(MAX_ROWS)
        return sql

    match = re.search(r"\blimit\s+(\d+)(\s+offset\s+(\d+))?\s*$", sql, re.IGNORECASE)
    if match:
        if int(match.group(1)) > MAX_ROWS:
            tail = (" OFFSET " + match.group(3)) if match.group(3) else ""
            sql = sql[: match.start()] + "LIMIT " + str(MAX_ROWS) + tail
        return sql

    return sql + " LIMIT " + str(MAX_ROWS)


def validate_sql(sql):
    if not isinstance(sql, str) or not sql.strip():
        raise UnsafeSQLError("Empty query")

    sql = sql.strip()
    if sql.endswith(";"):
        sql = sql[:-1].rstrip()
    if len(sql) > MAX_LENGTH:
        raise UnsafeSQLError("Query is too long")

    stripped = strip_strings(sql)

    leftover = stripped.replace("''", "").replace('""', "")
    if "'" in leftover or '"' in leftover:
        raise UnsafeSQLError("Unbalanced quotes")

    if ";" in stripped:
        raise UnsafeSQLError("More than one statement")

    for bad in ("--", "/*", "*/", "#", "@"):
        if bad in stripped:
            raise UnsafeSQLError("Not allowed: " + bad)

    first_word = stripped.split(None, 1)[0].lower()
    if first_word not in ("select", "with"):
        raise UnsafeSQLError("Only SELECT queries are allowed")

    found = FORBIDDEN_RE.search(stripped)
    if found:
        raise UnsafeSQLError("Not allowed: " + found.group(1).lower())

    return add_limit(sql)