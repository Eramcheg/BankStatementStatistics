import sqlite3
from datetime import date
import random
import pytest

from database.db import initialize_database
from model.db_models import Transaction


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
def amount():
    return 12000

@pytest.fixture
def transaction(merchant, category, amount):
    trans = Transaction(merchant_id=merchant,
                        category_id=category,
                        amount_minor=amount,
                        bank_transaction_id=amount,
                        currency="CZK",
                        merchant_message="Test",
                        recipient=None,
                        sender=None,
                        transaction_date=date(2026, 4, 25),
                        type="sent_from_me",
                        transaction_id=None
                        )

    return trans


@pytest.fixture
def inserted_transaction(con, transaction):
    cur = con.execute("""
        INSERT INTO transactions (
            merchant_id, category_id, transaction_date,
            transaction_hash, bank_transaction_id,
            amount_minor, currency, type,
            merchant_message, recipient, sender
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        transaction.merchant_id,
        transaction.category_id,
        transaction.transaction_date.isoformat(),
        transaction.transaction_hash,
        transaction.bank_transaction_id,
        transaction.amount_minor,
        transaction.currency,
        transaction.type,
        transaction.merchant_message,
        transaction.recipient,
        transaction.sender
    ))

    return cur.lastrowid


@pytest.fixture
def transaction_factory(con):
    def _insert(transaction):
        cur = con.execute("""
            INSERT INTO transactions (
                merchant_id, category_id, transaction_date,
                transaction_hash, bank_transaction_id,
                amount_minor, currency, type,
                merchant_message, recipient, sender
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            transaction.merchant_id,
            transaction.category_id,
            transaction.transaction_date.isoformat(),
            transaction.transaction_hash,
            transaction.bank_transaction_id,
            transaction.amount_minor,
            transaction.currency,
            transaction.type,
            transaction.merchant_message,
            transaction.recipient,
            transaction.sender
        ))

        return cur.lastrowid

    return _insert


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

