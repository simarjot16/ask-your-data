import sqlite3

import pytest

from askdata import database
from askdata.database import MAX_ROWS, QueryError, run_query
from askdata.schema import BLOCKED_COLUMNS, TABLES


@pytest.mark.parametrize("sql", [
    "DELETE FROM orders",
    "UPDATE products SET list_price = 0",
    "DROP TABLE customers",
    "INSERT INTO products VALUES (99, 'x', 'x', 1, 1)",
    "CREATE TEMP TABLE t AS SELECT * FROM orders",
    "PRAGMA table_info(customers)",
    "ATTACH DATABASE '/tmp/other.db' AS other",
    "WITH x AS (SELECT 1) DELETE FROM orders",
    "SELECT 1; DROP TABLE orders",
    "SELECT load_extension('x')",
    "SELECT randomblob(10)",
    "SELECT * FROM sqlite_master",
    "SELECT * FROM pragma_table_info('customers')",
    "SELECT nothing FROM nowhere",
    "VACUUM", "BEGIN", "", "-- only a comment", "not sql",
])
def test_unsafe_or_broken_sql_is_refused(sql):
    before = database.DATABASE.read_bytes()
    with pytest.raises(QueryError):
        run_query(sql)
    assert database.DATABASE.read_bytes() == before


@pytest.mark.parametrize("sql", [
    "SELECT email FROM customers",
    "SELECT * FROM customers",
    "SELECT COUNT(*) FROM customers WHERE email LIKE 'a%'",
    "WITH c AS (SELECT email AS e FROM customers) SELECT e FROM c",
    "SELECT (SELECT c.email FROM customers c WHERE c.customer_id = o.customer_id) FROM orders o",
    "SELECT name FROM customers ORDER BY email",
])
def test_personal_data_cannot_be_read(sql):
    with pytest.raises(QueryError, match="personal data"):
        run_query(sql)


@pytest.mark.parametrize("sql", [
    "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n) SELECT MAX(x) FROM n",
    "SELECT COUNT(*) FROM order_items a, order_items b, order_items c",
])
def test_slow_queries_are_stopped(sql, monkeypatch):
    monkeypatch.setattr(database, "TIMEOUT_SECONDS", 0.2)
    with pytest.raises(QueryError, match="took longer"):
        run_query(sql)


def test_large_results_are_cut():
    result = run_query("SELECT order_id FROM orders")
    assert len(result.rows) == MAX_ROWS and result.truncated


@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM customers",
    "WITH t AS (SELECT status, COUNT(*) AS n FROM orders GROUP BY status) SELECT * FROM t",
    "SELECT order_id, ROW_NUMBER() OVER (ORDER BY order_date) FROM orders LIMIT 3",
    "SELECT strftime('%Y', order_date) AS y, COUNT(*) FROM orders GROUP BY y",
])
def test_normal_queries_run(sql):
    assert run_query(sql).rows


def test_descriptions_match_the_real_database():
    connection = sqlite3.connect(database.DATABASE)
    for table, info in TABLES.items():
        real = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        assert set(info["columns"]) == real - {c for t, c in BLOCKED_COLUMNS if t == table}
    connection.close()
