
from src.analytics.run_analytics import split_sql_queries, SQL_FILE


def test_sql_parser_detects_all_ten_queries():
    sql_content = SQL_FILE.read_text(encoding="utf-8")
    queries = split_sql_queries(sql_content)

    assert len(queries) == 10


def test_sql_parser_removes_empty_statements():
    sql_content = """
    -- First query
    SELECT 1;

    -- Second query
    SELECT 2;
    ;
    """

    queries = split_sql_queries(sql_content)

    assert len(queries) == 2
    assert queries[0] == "SELECT 1"
    assert queries[1] == "SELECT 2"


def test_analytics_sql_file_exists():
    assert SQL_FILE.exists()



def test_all_queries_are_read_only_queries():
    sql_content = SQL_FILE.read_text(encoding="utf-8")
    queries = split_sql_queries(sql_content)

    for query in queries:
        normalized = query.lstrip().upper()

        assert (
            normalized.startswith("SELECT")
            or normalized.startswith("WITH")
        )
