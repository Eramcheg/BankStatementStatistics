import sqlite3

import pytest

from database.db import initialize_database, get_connection


@pytest.fixture
def database_path(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    working_dir = tmp_path / "database"
    working_dir.mkdir()

    monkeypatch.chdir(working_dir)

    return data_dir / "expenses.db"


def test_get_connection(tmp_path):
    db_path = tmp_path / "test.db"

    con = get_connection(db_path)

    try:
        assert db_path.is_file()
        assert isinstance(con, sqlite3.Connection)
    finally:
        con.close()


def test_get_connection_foreign_keys(database_path):
    con = get_connection()

    try:
        row = con.execute("PRAGMA foreign_keys").fetchone()

        assert row[0] == 1
    finally:
        con.close()


def test_get_connection_row_factory(database_path):
    con = get_connection()

    try:
        assert con.row_factory is sqlite3.Row

        row = con.execute("SELECT 1 AS value").fetchone()

        assert isinstance(row, sqlite3.Row)
        assert row["value"] == 1
    finally:
        con.close()


def test_database_persistence(tmp_path):
    db_path = tmp_path / "test.db"
    con = get_connection(db_path)

    try:
        initialize_database(con)

        con.execute(
            "INSERT INTO categories (category_name) VALUES (?)",
            ("Groceries",)
        )

        con.commit()
    finally:
        con.close()

    con = get_connection(db_path)

    try:
        row = con.execute(
            "SELECT category_name FROM categories WHERE category_name = ?",
            ("Groceries",)
        ).fetchone()

        assert row is not None
        assert row["category_name"] == "Groceries"
    finally:
        con.close()


def test_initialize_database_twice(con, inserted_transaction):
    before = dict(con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone())

    initialize_database(con)

    after = dict(con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone())

    row = con.execute(
        "SELECT COUNT(*) FROM categories WHERE category_id = 0"
    ).fetchone()

    assert row[0] == 1
    assert before == after