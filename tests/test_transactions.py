from dataclasses import replace

from database.db import (
    insert_transaction,
    get_transaction,
    get_merchants,
    insert_merchant_alias,
    get_merchant_aliases,
    get_merchant_by_alias,
    delete_transaction, delete_category, get_transactions, update_transaction, upsert_transaction,
)
import sqlite3
import pytest

from model.db_models import Transaction


def test_insert_transaction(con, transaction):
    result = insert_transaction(con, transaction)

    cur = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (result,)
    )
    row = cur.fetchone()

    assert row is not None
    assert row["transaction_id"] == result
    assert row["merchant_id"] == transaction.merchant_id
    assert row["category_id"] == transaction.category_id
    assert row["transaction_date"] == transaction.transaction_date.isoformat()
    assert row["transaction_hash"] == transaction.transaction_hash
    assert row["bank_transaction_id"] == transaction.bank_transaction_id
    assert row["amount_minor"] == transaction.amount_minor
    assert row["currency"] == transaction.currency
    assert row["type"] == transaction.type
    assert row["merchant_message"] == transaction.merchant_message
    assert row["recipient"] == transaction.recipient
    assert row["sender"] == transaction.sender


def test_insert_duplicate_transaction(con, transaction):
    insert_transaction(con, transaction)

    with pytest.raises(sqlite3.IntegrityError):
        insert_transaction(con, transaction)

    row = con.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()

    assert row[0] == 1


def test_insert_transaction_without_merchant(con, transaction):
    transaction.merchant_id = None

    result = insert_transaction(con, transaction)

    row = con.execute(
        "SELECT merchant_id FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert row is not None
    assert row["merchant_id"] is None


def test_insert_transaction_invalid_merchant(con, transaction):
    transaction.merchant_id = 999999

    with pytest.raises(ValueError):
        insert_transaction(con, transaction)


def test_insert_transaction_invalid_category(con, transaction):
    trans = replace(
        transaction,
        merchant_id=None,
        category_id=999999
    )

    with pytest.raises(sqlite3.IntegrityError):
        insert_transaction(con, trans)


def test_insert_duplicate_hash(con, transaction, inserted_transaction):
    duplicate = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1
    )

    duplicate.transaction_hash = transaction.transaction_hash

    with pytest.raises(sqlite3.IntegrityError, match="transactions.transaction_hash"):
        insert_transaction(con, duplicate)


def test_insert_duplicate_bank_transaction(con, transaction, inserted_transaction):
    duplicate = replace(
        transaction,
        amount_minor=transaction.amount_minor + 100
    )

    assert duplicate.transaction_hash != transaction.transaction_hash

    with pytest.raises(
        sqlite3.IntegrityError,
        match="transactions.transaction_date, transactions.bank_transaction_id"
    ):
        insert_transaction(con, duplicate)


def test_insert_multiple_transactions(con, transaction):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1,
        amount_minor=transaction.amount_minor + 100
    )

    first_id = insert_transaction(con, transaction)
    second_id = insert_transaction(con, second_transaction)

    assert first_id != second_id

    row = con.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()

    assert row[0] == 2


def test_insert_transaction_optional_fields(con, transaction):
    trans = replace(
        transaction,
        merchant_message="Payment for groceries",
        recipient="Lidl",
        sender="John Doe"
    )

    result = insert_transaction(con, trans)

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert row is not None
    assert row["merchant_message"] == trans.merchant_message
    assert row["recipient"] == trans.recipient
    assert row["sender"] == trans.sender


def test_insert_transaction_inherits_merchant_category(
    con, transaction, category
):
    trans = replace(transaction, category_id=0)

    result = insert_transaction(con, trans)

    row = con.execute(
        "SELECT category_id FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert row is not None
    assert row["category_id"] == category


def test_update_transaction_correctly(con, inserted_transaction):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )
    new_category = cur.lastrowid

    cur = con.execute(
        "INSERT INTO merchants (merchant_name, category_id) VALUES (?, ?)",
        ("Netflix", new_category)
    )
    new_merchant = cur.lastrowid

    result = update_transaction(
        con, inserted_transaction, new_merchant, new_category
    )

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    assert result == 1
    assert row is not None
    assert row["transaction_id"] == inserted_transaction
    assert row["merchant_id"] == new_merchant
    assert row["category_id"] == new_category


def test_update_transaction_not_found(con, merchant, category):
    result = update_transaction(
        con, 999999, merchant, category
    )

    assert result == 0


def test_update_transaction_inherits_merchant_category(
    con, merchant, category, inserted_transaction
):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )
    different_category = cur.lastrowid

    result = update_transaction(
        con, inserted_transaction, merchant, different_category
    )

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    assert result == 1
    assert row["merchant_id"] == merchant
    assert row["category_id"] == category


def test_update_transaction_without_merchant(
    con, inserted_transaction
):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Rent",)
    )
    new_category = cur.lastrowid

    result = update_transaction(
        con, inserted_transaction, None, new_category
    )

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    assert result == 1
    assert row["merchant_id"] is None
    assert row["category_id"] == new_category


def test_update_transaction_invalid_merchant(
    con, category, inserted_transaction
):
    with pytest.raises(ValueError):
        update_transaction(
            con, inserted_transaction, 999999, category
        )


def test_update_transaction_invalid_category(
    con, inserted_transaction
):
    with pytest.raises(sqlite3.IntegrityError):
        update_transaction(
            con, inserted_transaction, None, 999999
        )


def test_update_transaction_preserves_original_data(
    con, inserted_transaction
):
    before = dict(con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone())

    result = update_transaction(
        con, inserted_transaction, None, 0
    )

    after = dict(con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone())

    assert result == 1

    excluded_fields = {"merchant_id", "category_id", "updated_at"}

    for field in before:
        if field not in excluded_fields:
            assert before[field] == after[field]


def test_update_correct_transaction(
    con, transaction, transaction_factory
):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1
    )

    first_id = transaction_factory(transaction)
    second_id = transaction_factory(second_transaction)

    result = update_transaction(con, first_id, None, 0)

    rows = con.execute(
        "SELECT transaction_id, merchant_id, category_id FROM transactions"
    ).fetchall()

    transactions = {
        row["transaction_id"]: row for row in rows
    }

    assert result == 1
    assert len(rows) == 2

    assert transactions[first_id]["merchant_id"] is None
    assert transactions[first_id]["category_id"] == 0

    assert transactions[second_id]["merchant_id"] == transaction.merchant_id
    assert transactions[second_id]["category_id"] == transaction.category_id


def test_upsert_transaction_insert(con, transaction):
    result = upsert_transaction(con, transaction)

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert row is not None
    assert row["transaction_id"] == result
    assert row["transaction_hash"] == transaction.transaction_hash
    assert row["amount_minor"] == transaction.amount_minor
    assert row["merchant_id"] == transaction.merchant_id
    assert row["category_id"] == transaction.category_id


def test_upsert_transaction_update(
    con, transaction, inserted_transaction
):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )
    new_category = cur.lastrowid

    cur = con.execute(
        "INSERT INTO merchants (merchant_name, category_id) VALUES (?, ?)",
        ("Netflix", new_category)
    )
    new_merchant = cur.lastrowid

    trans = replace(
        transaction,
        merchant_id=new_merchant,
        category_id=new_category
    )

    result = upsert_transaction(con, trans)

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert result == inserted_transaction
    assert row is not None
    assert row["merchant_id"] == new_merchant
    assert row["category_id"] == new_category
    assert row["transaction_hash"] == transaction.transaction_hash

    count = con.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()[0]

    assert count == 1


def test_upsert_transaction_idempotent(con, transaction):
    first_id = upsert_transaction(con, transaction)
    second_id = upsert_transaction(con, transaction)
    third_id = upsert_transaction(con, transaction)

    assert first_id == second_id == third_id

    count = con.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()[0]

    assert count == 1


def test_upsert_multiple_transactions(con, transaction):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1,
        amount_minor=transaction.amount_minor + 100
    )

    first_id = upsert_transaction(con, transaction)
    second_id = upsert_transaction(con, second_transaction)

    assert first_id != second_id

    count = con.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()[0]

    assert count == 2


def test_upsert_transaction_without_merchant(
    con, transaction, inserted_transaction
):
    trans = replace(transaction, merchant_id=None)

    result = upsert_transaction(con, trans)

    row = con.execute(
        "SELECT merchant_id FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert result == inserted_transaction
    assert row is not None
    assert row["merchant_id"] is None


def test_upsert_transaction_inherits_merchant_category(
    con, transaction, category, inserted_transaction
):
    cur = con.execute(
        "INSERT INTO categories (category_name) VALUES (?)",
        ("Entertainment",)
    )
    different_category = cur.lastrowid

    trans = replace(
        transaction,
        category_id=different_category
    )

    result = upsert_transaction(con, trans)

    row = con.execute(
        "SELECT category_id FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert result == inserted_transaction
    assert row is not None
    assert row["category_id"] == category


def test_upsert_transaction_invalid_merchant(
    con, transaction, inserted_transaction
):
    trans = replace(
        transaction,
        merchant_id=999999
    )

    with pytest.raises(ValueError):
        upsert_transaction(con, trans)


def test_upsert_transaction_invalid_category(
    con, transaction, inserted_transaction
):
    trans = replace(
        transaction,
        merchant_id=None,
        category_id=999999
    )

    with pytest.raises(sqlite3.IntegrityError):
        upsert_transaction(con, trans)


def test_upsert_duplicate_bank_transaction(
    con, transaction, inserted_transaction
):
    duplicate = replace(
        transaction,
        amount_minor=transaction.amount_minor + 100
    )

    assert duplicate.transaction_hash != transaction.transaction_hash

    with pytest.raises(
        sqlite3.IntegrityError,
        match="transactions.transaction_date, transactions.bank_transaction_id"
    ):
        upsert_transaction(con, duplicate)


def test_upsert_preserves_original_transaction_data(
    con, transaction, inserted_transaction
):
    before = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    trans = replace(
        transaction,
        merchant_id=None,
        category_id=0
    )

    result = upsert_transaction(con, trans)

    after = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (result,)
    ).fetchone()

    assert result == inserted_transaction

    fields = (
        "transaction_id",
        "transaction_hash",
        "transaction_date",
        "bank_transaction_id",
        "amount_minor",
        "currency",
        "type",
        "merchant_message",
        "recipient",
        "sender",
        "created_at"
    )

    for field in fields:
        assert before[field] == after[field], f"{field} was modified"


def test_get_transaction(con, transaction, inserted_transaction):
    result = get_transaction(con, inserted_transaction)

    assert result is not None
    assert isinstance(result, Transaction)
    assert result.transaction_id == inserted_transaction
    assert result.merchant_id == transaction.merchant_id
    assert result.category_id == transaction.category_id
    assert result.transaction_date == transaction.transaction_date
    assert result.transaction_hash == transaction.transaction_hash
    assert result.bank_transaction_id == transaction.bank_transaction_id
    assert result.amount_minor == transaction.amount_minor
    assert result.currency == transaction.currency
    assert result.type == transaction.type
    assert result.merchant_message == transaction.merchant_message
    assert result.recipient == transaction.recipient
    assert result.sender == transaction.sender


def test_get_transaction_not_found(con):
    result = get_transaction(con, 999999)

    assert result is None


def test_get_correct_transaction(
    con, transaction, transaction_factory
):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1,
        amount_minor=transaction.amount_minor + 100
    )

    first_id = transaction_factory(transaction)
    second_id = transaction_factory(second_transaction)

    first = get_transaction(con, first_id)
    second = get_transaction(con, second_id)

    assert first is not None
    assert second is not None

    assert first.transaction_id == first_id
    assert second.transaction_id == second_id

    assert first.amount_minor == transaction.amount_minor
    assert second.amount_minor == second_transaction.amount_minor


def test_get_transaction_without_merchant(
    con, transaction, transaction_factory
):
    trans = replace(transaction, merchant_id=None)

    transaction_id = transaction_factory(trans)

    result = get_transaction(con, transaction_id)

    assert result is not None
    assert result.merchant_id is None


def test_get_transaction_optional_fields(
    con, transaction, transaction_factory
):
    trans = replace(
        transaction,
        merchant_message="Payment for groceries",
        recipient="Lidl",
        sender="John Doe"
    )

    transaction_id = transaction_factory(trans)

    result = get_transaction(con, transaction_id)

    assert result is not None
    assert result.merchant_message == trans.merchant_message
    assert result.recipient == trans.recipient
    assert result.sender == trans.sender


def test_delete_transaction(con, inserted_transaction):
    result = delete_transaction(con, inserted_transaction)

    assert result == 1

    row = con.execute(
        "SELECT * FROM transactions WHERE transaction_id = ?",
        (inserted_transaction,)
    ).fetchone()

    assert row is None


def test_delete_transaction_not_found(con):
    result = delete_transaction(con, 999999)

    assert result == 0


def test_delete_correct_transaction(
    con, transaction, transaction_factory
):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1
    )

    first_id = transaction_factory(transaction)
    second_id = transaction_factory(second_transaction)

    result = delete_transaction(con, first_id)

    assert result == 1

    rows = con.execute(
        "SELECT transaction_id FROM transactions"
    ).fetchall()

    assert len(rows) == 1
    assert rows[0]["transaction_id"] == second_id


def test_delete_transaction_twice(con, inserted_transaction):
    first_result = delete_transaction(con, inserted_transaction)
    second_result = delete_transaction(con, inserted_transaction)

    assert first_result == 1
    assert second_result == 0


def test_get_transactions_empty(con):
    result = get_transactions(con)

    assert result == []


def test_get_transactions_single(
    con, transaction, inserted_transaction
):
    result = get_transactions(con)

    assert isinstance(result, list)
    assert len(result) == 1

    trans = result[0]

    assert isinstance(trans, Transaction)
    assert trans.transaction_id == inserted_transaction
    assert trans.merchant_id == transaction.merchant_id
    assert trans.category_id == transaction.category_id
    assert trans.transaction_date == transaction.transaction_date
    assert trans.transaction_hash == transaction.transaction_hash
    assert trans.bank_transaction_id == transaction.bank_transaction_id
    assert trans.amount_minor == transaction.amount_minor
    assert trans.currency == transaction.currency
    assert trans.type == transaction.type
    assert trans.merchant_message == transaction.merchant_message
    assert trans.recipient == transaction.recipient
    assert trans.sender == transaction.sender


def test_get_transactions_multiple(
    con, transaction, transaction_factory
):
    second_transaction = replace(
        transaction,
        bank_transaction_id=transaction.bank_transaction_id + 1,
        amount_minor=transaction.amount_minor + 100
    )

    first_id = transaction_factory(transaction)
    second_id = transaction_factory(second_transaction)

    result = get_transactions(con)

    assert len(result) == 2

    transactions = {
        trans.transaction_id: trans for trans in result
    }

    assert set(transactions) == {first_id, second_id}

    assert transactions[first_id].amount_minor == transaction.amount_minor
    assert transactions[second_id].amount_minor == second_transaction.amount_minor

