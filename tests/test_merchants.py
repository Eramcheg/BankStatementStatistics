from database.db import (
    insert_merchant,
    get_merchant,
    get_merchants,
    insert_merchant_alias,
    get_merchant_aliases,
    get_merchant_by_alias,
    delete_merchant, delete_category,
)
import sqlite3
import pytest


def test_insert_merchant(con, category):
    result = insert_merchant(con, "Lidl", category)
    cur = con.execute("SELECT merchant_id, merchant_name, category_id FROM merchants WHERE merchant_id=?",
                      (result,))
    row = cur.fetchone()

    assert row is not None
    assert row[0] == result
    assert row[1] == "Lidl"
    assert row[2] == category


@pytest.mark.parametrize("name", ["", " ", "   ", "\t"])
def test_insert_empty_merchant(con, category, name):
    with pytest.raises(ValueError):
        insert_merchant(con, name, category)


def test_insert_merchant_strips_whitespace(con, category):
    merchant_id = insert_merchant(con, "  Lidl  ", category)

    row = con.execute(
        "SELECT merchant_name FROM merchants WHERE merchant_id = ?",
        (merchant_id,)
    ).fetchone()

    assert row["merchant_name"] == "Lidl"


def test_insert_duplicate_merchant(con, merchant, category):
    with pytest.raises(sqlite3.IntegrityError):
        insert_merchant(con, "Lidl", category)


def test_insert_merchant_invalid_category(con):
    with pytest.raises(sqlite3.IntegrityError):
        insert_merchant(con, "Lidl", 999)


def test_insert_uncategorized_merchant(con):
    merchant_id = insert_merchant(con, "Lidl", 0)

    row = con.execute(
        "SELECT category_id FROM merchants WHERE merchant_id = ?",
        (merchant_id,)
    ).fetchone()

    assert row["category_id"] == 0


def test_get_merchant(con, merchant):
    result = get_merchant(con, merchant)

    assert result is not None
    assert result.merchant_id == merchant
    assert result.merchant_name == "Lidl"


def test_get_nonexistent_merchant(con):
    assert get_merchant(con, 999) is None


def test_get_merchant_aliases(con, merchant_with_aliases):
    aliases = get_merchant_aliases(con, merchant_with_aliases)

    assert len(aliases) == 3
    assert set(aliases) == {
        "LIDL PRAHA",
        "LIDL CZ",
        "LIDL 0123"
    }


def test_get_merchant_with_aliases(con, merchant_with_aliases):
    result = get_merchant(con, merchant_with_aliases)

    assert result is not None
    assert result.merchant_name == "Lidl"
    assert len(result.aliases) == 3.



def test_get_merchant_by_alias(con, merchant_with_aliases):
    result = get_merchant_by_alias(con, "LIDL CZ")

    assert result is not None
    assert result.merchant_id == merchant_with_aliases


def test_delete_merchant(con, merchant):
    assert delete_merchant(con, merchant) == 1
    assert get_merchant(con, merchant) is None


def test_delete_merchant_cascade(con, merchant_with_aliases):
    delete_merchant(con, merchant_with_aliases)

    aliases = get_merchant_aliases(
        con, merchant_with_aliases
    )

    assert aliases == []


def test_delete_nonexistent_merchant(con):
    assert delete_merchant(con, 999) == 0


def test_merchant_category_fallback(con, merchant, category):
    delete_category(con, category)

    result = get_merchant(con, merchant)

    assert result is not None
    assert result.category_id == 0


def test_get_merchants(con, merchant):
    merchants = get_merchants(con)

    assert isinstance(merchants, list)
    assert len(merchants) == 1
    assert merchants[0].category_id == 1


def test_get_merchants_empty(con):
    assert get_merchants(con) == []


def test_insert_merchant_alias(con, merchant):
    alias_id = insert_merchant_alias(con, merchant, "LIDL CZ")

    row = con.execute(
        "SELECT * FROM merchant_aliases WHERE alias_id = ?",
        (alias_id,)
    ).fetchone()

    assert row is not None
    assert row["merchant_id"] == merchant
    assert row["alias"] == "LIDL CZ"


@pytest.mark.parametrize("alias", ["", " ", "\t"])
def test_insert_empty_alias(con, merchant, alias):
    with pytest.raises(ValueError):
        insert_merchant_alias(con, merchant, alias)


def test_insert_duplicate_alias(con, merchant_with_aliases):
    with pytest.raises(sqlite3.IntegrityError):
        insert_merchant_alias(
            con, merchant_with_aliases, "LIDL CZ"
        )


def test_insert_alias_invalid_merchant(con):
    with pytest.raises(sqlite3.IntegrityError):
        insert_merchant_alias(con, 999, "LIDL CZ")


def test_get_nonexistent_merchant_by_alias(con):
    assert get_merchant_by_alias(con, "UNKNOWN") is None


def test_get_merchant_without_aliases(con, merchant):
    assert get_merchant_aliases(con, merchant) == []


def test_get_merchants_multiple(con, category):
    lidl = insert_merchant(con, "Lidl", category)
    albert = insert_merchant(con, "Albert", category)

    insert_merchant_alias(con, lidl, "LIDL CZ")
    insert_merchant_alias(con, lidl, "LIDL PRAHA")
    insert_merchant_alias(con, albert, "ALBERT CZ")

    merchants = get_merchants(con)

    assert len(merchants) == 2

    assert [m.merchant_name for m in merchants] == [
        "Albert", "Lidl"
    ]

    assert merchants[0].merchant_id == albert
    assert merchants[1].merchant_id == lidl

    assert merchants[0].aliases == ["ALBERT CZ"]
    assert set(merchants[1].aliases) == {
        "LIDL CZ", "LIDL PRAHA"
    }