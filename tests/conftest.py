import sqlite3
import pytest

from database.db import initialize_database


@pytest.fixture
def con():
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row

    initialize_database(connection)

    yield connection

    connection.close()


@pytest.fixture
def category(con):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Groceries",)
    )

    return cur.lastrowid


@pytest.fixture
def merchant(con, category):
    cur = con.execute(
        """
        INSERT INTO merchants (merchant_name, category_id)
        VALUES (?, ?)
        """,
        ("Lidl", category)
    )

    return cur.lastrowid


@pytest.fixture
def merchant_with_aliases(con, merchant):
    con.executemany(
        """
        INSERT INTO merchant_aliases (merchant_id, alias)
        VALUES (?, ?)
        """,
        [
            (merchant, "LIDL PRAHA"),
            (merchant, "LIDL CZ"),
            (merchant, "LIDL 0123")
        ]
    )

    return merchant

