from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from model.db_models import Transaction, Category, Merchant


@pytest.fixture
def model_transaction():
    return Transaction(
        transaction_id=None,
        merchant_id=1,
        category_id=1,
        amount_minor=12500,
        bank_transaction_id=12345,
        currency="CZK",
        merchant_message="Test",
        recipient=None,
        sender=None,
        transaction_date=date(2026, 4, 25),
        type="sent_from_me"
    )


def test_transaction_hash_generated(model_transaction):
    assert isinstance(model_transaction.transaction_hash, str)
    assert len(model_transaction.transaction_hash) == 64


def test_transaction_hash_deterministic(model_transaction):
    second = replace(model_transaction)

    assert model_transaction.transaction_hash == second.transaction_hash


def test_transaction_hash_ignores_classification(model_transaction):
    second = replace(
        model_transaction,
        merchant_id=2,
        category_id=3
    )

    assert model_transaction.transaction_hash == second.transaction_hash


def test_transaction_hash_ignores_id(model_transaction):
    second = replace(
        model_transaction,
        transaction_id=999
    )

    assert second.transaction_hash == model_transaction.transaction_hash


@pytest.mark.parametrize("attribute, value", [
    ("transaction_date", date(2026, 5, 1)),
    ("bank_transaction_id", 99999),
    ("amount_minor", 25000),
    ("currency", "EUR"),
    ("type", "received"),
    ("merchant_message", "Different message"),
    ("sender", "John Doe"),
    ("recipient", "Lidl"),
])
def test_transaction_hash_changes(model_transaction, attribute, value):
    second = replace(
        model_transaction,
        **{attribute: value}
    )

    assert second.transaction_hash != model_transaction.transaction_hash

@pytest.mark.parametrize("amount_minor, expected", [
    (12500, Decimal("125.00")),
    (0, Decimal("0.00")),
    (1, Decimal("0.01")),
    (-1, Decimal("-0.01")),
    (-12500, Decimal("-125.00")),
    (12345, Decimal("123.45")),
    (999999999, Decimal("9999999.99")),
])
def test_transaction_amount(model_transaction, amount_minor, expected):
    trans = replace(
        model_transaction,
        amount_minor=amount_minor
    )

    assert isinstance(trans.amount, Decimal)
    assert trans.amount == expected


def test_transaction_default_category():
    trans = Transaction(
        transaction_id=None,
        transaction_date=date(2026, 4, 25),
        bank_transaction_id=12345,
        amount_minor=12500,
        currency="CZK",
        type="sent_from_me",
        merchant_id=None,
        merchant_message=None,
        recipient=None,
        sender=None
    )

    assert trans.category_id == 0


@pytest.mark.parametrize("category_id, name, expected", [
    (1, "Groceries", "ID 1 | Name Groceries"),
    (0, "Uncategorized", "ID 0 | Name Uncategorized"),
    (5, "Entertainment", "ID 5 | Name Entertainment"),
])
def test_category_str(category_id, name, expected):
    category = Category(category_id, name)

    assert str(category) == expected


@pytest.mark.parametrize("merchant_id, category_id, name, aliases, expected", [
    (
        1, 1, "Lidl",
        ["LIDL CZ", "LIDL PRAHA"],
        "ID 1 | Name Lidl | Aliases ['LIDL CZ', 'LIDL PRAHA']"
    ),
    (
        2, 0, "Tesco",
        [],
        "ID 2 | Name Tesco | Aliases []"
    ),
    (
        3, 5, "Netflix",
        ["NETFLIX.COM"],
        "ID 3 | Name Netflix | Aliases ['NETFLIX.COM']"
    ),
    (
        10, 2, "Česká pošta",
        ["ČESKÁ POŠTA", "CESKA POSTA"],
        "ID 10 | Name Česká pošta | Aliases ['ČESKÁ POŠTA', 'CESKA POSTA']"
    ),
    (
        1000000, 3, "Amazon",
        ["AMZN", "AMAZON DE", "AMAZON EU"],
        "ID 1000000 | Name Amazon | Aliases ['AMZN', 'AMAZON DE', 'AMAZON EU']"
    ),
])
def test_merchant_str(merchant_id, category_id, name, aliases, expected):
    merchant = Merchant(
        merchant_id=merchant_id,
        category_id=category_id,
        merchant_name=name,
        aliases=aliases
    )

    assert str(merchant) == expected


def test_merchant_default_aliases():
    merchant = Merchant(
        merchant_id=1,
        category_id=2,
        merchant_name="Lidl"
    )

    assert merchant.aliases == []


def test_merchant_independent_aliases():
    first = Merchant(
        merchant_id=1,
        category_id=2,
        merchant_name="Lidl"
    )

    second = Merchant(
        merchant_id=2,
        category_id=2,
        merchant_name="Tesco"
    )

    first.aliases.append("LIDL CZ")

    assert first.aliases == ["LIDL CZ"]
    assert second.aliases == []