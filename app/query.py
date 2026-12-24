import sqlite3
import time

import streamlit as st

from data import load_table

TABLES = [
    "orders",
    "product_sales",
    "products",
    "customers",
    "customer_products",
    "recommendations",
    "product_pairs",
]
MAX_ROWS = 20
MAX_SECONDS = 5
MAX_VALUE_BYTES = 1_000_000
ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}


@st.cache_resource
def build_database():
    connection = sqlite3.connect(":memory:")
    for name in TABLES:
        table = load_table(name)
        if name == "orders":
            table["OrderCount"] = (~table.pop("IsReturn")).astype(int)
        dates = table.select_dtypes("datetime").columns
        table[dates] = table[dates].apply(lambda column: column.dt.strftime("%Y-%m-%d"))
        table.to_sql(name, connection, index=False)
    content = connection.serialize()
    connection.close()
    return content


def allow_reading_only(action, *_):
    return sqlite3.SQLITE_OK if action in ALLOWED_ACTIONS else sqlite3.SQLITE_DENY


def open_database():
    connection = sqlite3.connect(":memory:")
    connection.deserialize(build_database())
    connection.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_VALUE_BYTES)
    connection.set_authorizer(allow_reading_only)
    deadline = time.monotonic() + MAX_SECONDS
    connection.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    return connection


def run_query(sql):
    connection = open_database()
    try:
        cursor = connection.execute(sql)
        rows = cursor.fetchmany(MAX_ROWS + 1)
        columns = [column[0] for column in cursor.description or []]
    except (sqlite3.Error, sqlite3.Warning) as error:
        raise ValueError(f"The query failed: {str(error).rstrip('.')}.") from None
    finally:
        connection.close()
    if not columns:
        raise ValueError("Only SELECT queries are allowed.")
    return {
        "query": sql,
        "verified": False,
        "columns": columns,
        "rows": [list(row) for row in rows[:MAX_ROWS]],
        "more_rows": len(rows) > MAX_ROWS,
    }
