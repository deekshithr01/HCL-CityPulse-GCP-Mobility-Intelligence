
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


import pytest
import duckdb
from src.analytics import run_analytics as runner


@pytest.fixture
def analytics_fixture(tmp_path):
    database = tmp_path / "test.duckdb"

    con = duckdb.connect(str(database))
    con.close()

    sql = tmp_path / "analytics.sql"
    sql.write_text(
        "\n".join("SELECT 1;" for _ in range(10))
    )

    output = tmp_path / "outputs"
    output.mkdir()

    return database, sql, output


def mock_gate(monkeypatch, allowed, status):
    monkeypatch.setattr(
        runner,
        "run_reconciliation",
        lambda path: {
            "publication_gate": {
                "status": status,
                "trusted_revenue_publication_allowed": allowed,
                "critical_issue_count": 0 if allowed else 1,
                "critical_issues": [] if allowed else ["MISMATCH"]
            }
        }
    )


def test_blocked_gate_prevents_revenue(
    analytics_fixture, monkeypatch
):
    database, sql, output = analytics_fixture

    mock_gate(monkeypatch, False, "BLOCKED")

    report = runner.run_analytics(database, sql, output)

    assert report["successful_queries"] == 9
    assert report["blocked_queries"] == 1
    assert report["trusted_revenue_published"] is False
    assert not (output / "query_06.csv").exists()


def test_allowed_gate_publishes_revenue(
    analytics_fixture, monkeypatch
):
    database, sql, output = analytics_fixture

    mock_gate(monkeypatch, True, "PASS")

    report = runner.run_analytics(database, sql, output)

    assert report["successful_queries"] == 10
    assert report["blocked_queries"] == 0
    assert report["trusted_revenue_published"] is True
    assert (output / "query_06.csv").exists()


def test_blocked_gate_removes_stale_revenue(
    analytics_fixture, monkeypatch
):
    database, sql, output = analytics_fixture

    revenue = output / "query_06.csv"
    revenue.write_text("stale revenue")

    mock_gate(monkeypatch, False, "BLOCKED")

    runner.run_analytics(database, sql, output)

    assert not revenue.exists()


def test_missing_gate_fails_closed(
    analytics_fixture, monkeypatch
):
    database, sql, output = analytics_fixture

    monkeypatch.setattr(
        runner, "run_reconciliation", lambda path: {}
    )

    report = runner.run_analytics(database, sql, output)

    assert report["status"] == "FAILED"
    assert report["trusted_revenue_published"] is False
    assert not (output / "query_06.csv").exists()


def test_analytics_failure_propagates(
    analytics_fixture, monkeypatch
):
    database, sql, output = analytics_fixture

    mock_gate(monkeypatch, True, "PASS")

    sql.write_text(
        "SELECT * FROM nonexistent_table;\n"
        + "\n".join("SELECT 1;" for _ in range(9))
    )

    report = runner.run_analytics(database, sql, output)

    assert report["status"] == "FAILED"
    assert report["failed_queries"] == 1
