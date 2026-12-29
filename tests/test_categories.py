from database.db import (
    insert_category,
    get_category,
    get_categories,
    delete_category,
)
import sqlite3
import pytest


def test_default_category_exists(con):
    category = get_category(con, 0)

    assert category is not None
    assert category.category_id == 0
    assert category.category_name == "Uncategorized"


def test_get_nonexistent_category(con):
    category = get_category(con, 999)

    assert category is None


def test_insert_and_get_category(con):
    name = "groceries"
    inserted_id = insert_category(con, name)
    category = get_category(con, inserted_id)

    assert category.category_name == name


def test_get_categories(con):
    categories = get_categories(con)

    assert isinstance(categories, list)
    assert len(categories) == 1
    assert categories[0].category_id == 0


def test_delete_category(con):

    insert_category(con, "Groceries")
    result = delete_category(con, 1)

    assert result == 1
    assert get_category(con, 1) is None


def test_delete_nonexistent_category(con):
    result = delete_category(con, 999)

    assert result == 0


def test_invalid_merchant_category(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("""
            INSERT INTO merchants (merchant_name, category_id)
            VALUES ('Lidl', 999)
        """)


def test_delete_category_sets_default(con):
    con.execute("""
        INSERT INTO categories (category_id, category_name)
        VALUES (1, 'Groceries')
    """)

    con.execute("""
        INSERT INTO merchants (merchant_name, category_id)
        VALUES ('Lidl', 1)
    """)

    delete_category(con, 1)

    row = con.execute("""
        SELECT category_id
        FROM merchants
        WHERE merchant_name = 'Lidl'
    """).fetchone()

    assert row["category_id"] == 0
