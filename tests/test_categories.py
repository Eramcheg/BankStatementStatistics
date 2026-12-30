from database.db import (
    insert_category,
    get_category,
    get_categories,
    delete_category, update_category,
)
import sqlite3
import pytest

from model.db_models import Category


def test_default_category_exists(con):
    category = get_category(con, 0)

    assert category is not None
    assert category.category_id == 0
    assert category.category_name == "Uncategorized"


def test_insert_and_get_category(con):
    name = "groceries"
    inserted_id = insert_category(con, name)
    category = get_category(con, inserted_id)

    assert category.category_name == name


def test_insert_category_with_whitespace(con):
    name = "\t  groceries   "
    inserted_id = insert_category(con, name)
    row = con.execute(
        "SELECT category_name FROM categories WHERE category_id = ?",
        (inserted_id,)
    ).fetchone()

    assert row is not None
    assert row["category_name"] == "groceries"


@pytest.mark.parametrize("name", [
    "Groceries",
    "  Groceries",
    "Groceries  ",
    "\tGroceries\t"
])
def test_insert_duplicate_category(con, category, name):
    with pytest.raises(sqlite3.IntegrityError):
        insert_category(con, name)

    row = con.execute(
        "SELECT COUNT(*) FROM categories WHERE category_name = ?",
        ("Groceries",)
    ).fetchone()

    assert row[0] == 1


@pytest.mark.parametrize("name", ["", " ", "   ", "\t"])
def test_insert_category_empty_name(con, name):
    with pytest.raises(ValueError):
        insert_category(con, name)


def test_update_category_correctly(con, category):
    result = update_category(con, category, "NoGroceries")

    row = con.execute("""
            SELECT *
            FROM categories
            WHERE category_id=?
        """, (category,)).fetchone()

    assert result == 1
    assert category is not None
    assert row["category_id"] == category
    assert row["category_name"] == "NoGroceries"


def test_update_category_not_found(con):
    result = update_category(con, 999999, "New category")

    assert result == 0


def test_update_category_duplicate_name(con, category):
    con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )

    with pytest.raises(sqlite3.IntegrityError):
        update_category(con, category, "Entertainment")

    row = con.execute(
        "SELECT category_name FROM categories WHERE category_id = ?",
        (category,)
    ).fetchone()

    assert row["category_name"] == "Groceries"


def test_update_correct_category(con, category):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )
    second_id = cur.lastrowid

    result = update_category(con, category, "Food")

    assert result == 1

    first = con.execute(
        "SELECT category_name FROM categories WHERE category_id = ?",
        (category,)
    ).fetchone()

    second = con.execute(
        "SELECT category_name FROM categories WHERE category_id = ?",
        (second_id,)
    ).fetchone()

    assert first["category_name"] == "Food"
    assert second["category_name"] == "Entertainment"


@pytest.mark.parametrize("name", ["", " ", "   ", "\t"])
def test_update_category_empty_name(con, category, name):
    with pytest.raises(ValueError):
        update_category(con, category, name)


def test_update_category_same_name(con, category):
    result = update_category(con, category, "Groceries")

    assert result == 1


def test_get_nonexistent_category(con):
    category = get_category(con, 999)

    assert category is None


def test_get_categories_only_default(con):
    result = get_categories(con)

    assert len(result) == 2
    assert isinstance(result[0], Category)
    assert result[0].category_id == -1
    assert result[1].category_id == 0
    assert result[0].category_name == "Other"
    assert result[1].category_name == "Uncategorized"


def test_get_categories(con):
    categories = get_categories(con)

    assert isinstance(categories, list)
    assert len(categories) == 2
    assert categories[0].category_id == -1
    assert categories[1].category_id == 0


def test_delete_category(con):

    insert_category(con, "Groceries")
    result = delete_category(con, 1)

    assert result == 1
    assert get_category(con, 1) is None


def test_delete_default_category(con):
    with pytest.raises(ValueError):
        delete_category(con, 0)

    row = con.execute(
        "SELECT * FROM categories WHERE category_id = 0"
    ).fetchone()

    assert row is not None
    assert row["category_name"] == "Uncategorized"


def test_delete_nonexistent_category(con):
    result = delete_category(con, 999)

    assert result == 0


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


def test_delete_category_transaction_fallback(
    con, category, inserted_transaction
):
    result = delete_category(con, category)

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    assert result == 1
    assert row is not None
    assert row["category_id"] == 0


def test_invalid_merchant_category(con):
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("""
            INSERT INTO merchants (merchant_name, category_id)
            VALUES ('Lidl', 999)
        """)