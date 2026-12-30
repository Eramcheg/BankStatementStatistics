# database/db.py
import sqlite3
from datetime import date
from pathlib import Path

from model.db_models import Transaction, Category, Merchant

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "expenses.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    con.execute("PRAGMA foreign_keys = ON")
    con.row_factory = sqlite3.Row
    return con


def initialize_database(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute("""
                CREATE TABLE IF NOT EXISTS "categories" (
                    "category_id"	INTEGER,
                    "category_name"	TEXT NOT NULL UNIQUE,
                    "created_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    "updated_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY("category_id")
                )
                """)
    cur.execute("""
        INSERT INTO categories (category_id, category_name)
        VALUES (0, 'Uncategorized')
        ON CONFLICT(category_id) DO NOTHING
    """)
    cur.execute("""
            INSERT INTO categories (category_id, category_name)
            VALUES (-1, 'Other')
            ON CONFLICT(category_id) DO NOTHING
        """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS "merchants" (
            "merchant_id"	INTEGER,
            "merchant_name"	TEXT NOT NULL UNIQUE,
            "category_id"	INTEGER NOT NULL DEFAULT 0,
            "created_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            "updated_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY("merchant_id"),
            FOREIGN KEY("category_id") REFERENCES "categories"("category_id") ON DELETE SET DEFAULT
        )
        """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS "merchant_aliases" (
            "alias_id"	INTEGER,
            "merchant_id"	INTEGER NOT NULL,
            "alias"    TEXT NOT NULL UNIQUE, 
            "created_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            "updated_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY("alias_id"),
            FOREIGN KEY("merchant_id") REFERENCES "merchants"("merchant_id") ON DELETE CASCADE
        )
        """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS "transactions" (
        "transaction_id"	INTEGER,
        "merchant_id"	INTEGER,
        "category_id"	INTEGER NOT NULL DEFAULT 0,
        "transaction_date"	TEXT NOT NULL,
        "transaction_hash"	TEXT NOT NULL UNIQUE,
        "bank_transaction_id"	INTEGER NOT NULL,
        "amount_minor"	INTEGER NOT NULL,
        "currency"	TEXT NOT NULL,
        "type"	TEXT NOT NULL,
        "merchant_message"	TEXT,
        "recipient"	TEXT,
        "sender"	TEXT,
        "created_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        "updated_at"	TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE("transaction_date","bank_transaction_id"),
        PRIMARY KEY("transaction_id"),
        FOREIGN KEY("category_id") REFERENCES "categories"("category_id") ON DELETE SET DEFAULT,
        FOREIGN KEY("merchant_id") REFERENCES "merchants"("merchant_id") ON DELETE SET NULL
    )
    """)

    con.commit()


def insert_category(con: sqlite3.Connection, category_name: str) -> int:
    category_name = category_name.strip()
    if not category_name:
        raise ValueError("Category name cannot be empty")
    cur = con.cursor()
    cur.execute("INSERT INTO categories (category_name) VALUES (?)", (category_name,))
    return cur.lastrowid


def delete_category(con: sqlite3.Connection, category_id: int) -> int:
    if category_id == 0:
        raise ValueError("Cannot delete the default category")
    cur = con.cursor()
    cur.execute("DELETE FROM categories WHERE category_id=?", (category_id,))
    return cur.rowcount


def update_category(con: sqlite3.Connection, category_id: int, category_name: str) -> int:
    category_name = category_name.strip()
    if not category_name:
        raise ValueError("Category name cannot be empty")
    cur = con.cursor()
    cur.execute("UPDATE categories SET category_name=? WHERE category_id=?", (category_name, category_id,))
    return cur.rowcount


def get_category(con: sqlite3.Connection, category_id: int) -> Category | None:
    cur = con.execute("SELECT category_id,category_name FROM categories WHERE category_id=?", (category_id,))
    row = cur.fetchone()
    if row is None:
        return None

    return Category(**dict(row))


def get_categories(con: sqlite3.Connection) -> list[Category]:
    cur = con.execute("SELECT category_id, category_name FROM categories ORDER BY category_name")
    rows = cur.fetchall()

    return [Category(**dict(row)) for row in rows]


def insert_merchant(con: sqlite3.Connection, merchant_name: str, category_id: int) -> int:
    merchant_name = merchant_name.strip()
    if not merchant_name:
        raise ValueError("Merchant name cannot be empty")
    cur = con.cursor()

    cur.execute(
        "INSERT INTO merchants (merchant_name, category_id) VALUES (?, ?)",
        (merchant_name, category_id)
    )
    return cur.lastrowid


def update_merchant(con: sqlite3.Connection, merchant_id: int, category_id: int, merchant_name: str) -> int:
    merchant_name = merchant_name.strip()
    if not merchant_name:
        raise ValueError("Merchant name cannot be empty")
    cur = con.cursor()

    cur.execute("""
        UPDATE merchants SET merchant_name=?, category_id=? 
        WHERE merchant_id=?
        """,
                (merchant_name, category_id, merchant_id,)
                )

    updated_merchants = cur.rowcount

    if updated_merchants == 0:
        return 0

    cur.execute(
        """
        UPDATE transactions
        SET category_id=?
        WHERE merchant_id=?
        """,
        (category_id, merchant_id)
    )

    return updated_merchants


def delete_merchant(con: sqlite3.Connection, merchant_id: int) -> int:
    cur = con.cursor()
    cur.execute("DELETE FROM merchants WHERE merchant_id=?", (merchant_id,))
    return cur.rowcount


def get_merchant(con: sqlite3.Connection, merchant_id: int) -> Merchant | None:
    cur = con.execute("SELECT merchant_id, merchant_name, category_id FROM merchants WHERE merchant_id=?",
                      (merchant_id,))

    row = cur.fetchone()

    if row is None:
        return None

    merchant = Merchant(**dict(row))
    merchant.aliases = get_merchant_aliases(con, merchant_id)

    return merchant


def get_merchant_aliases(
        con: sqlite3.Connection,
        merchant_id: int
) -> list[str]:
    cur = con.execute(
        "SELECT alias FROM merchant_aliases WHERE merchant_id = ?",
        (merchant_id,)
    )

    return [row["alias"] for row in cur.fetchall()]


def get_merchant_by_alias(
        con: sqlite3.Connection,
        alias: str
) -> Merchant | None:
    row = con.execute(
        "SELECT merchant_id FROM merchant_aliases WHERE alias = ?",
        (alias,)
    ).fetchone()

    if row is None:
        return None

    return get_merchant(con, row["merchant_id"])


def get_merchants(con: sqlite3.Connection) -> list[Merchant]:
    cur = con.execute("SELECT merchant_id, category_id, merchant_name FROM merchants ORDER BY merchant_name")
    rows = cur.fetchall()
    merchants = {
        row["merchant_id"]: Merchant(**dict(row))
        for row in rows
    }
    aliases = con.execute("""
            SELECT merchant_id, alias
            FROM merchant_aliases
        """).fetchall()

    for row in aliases:
        merchants[row["merchant_id"]].aliases.append(row["alias"])

    return list(merchants.values())


def insert_merchant_alias(con: sqlite3.Connection, merchant_id: int, alias: str) -> int:
    alias = alias.strip()
    if not alias:
        raise ValueError("Alias cannot be empty")
    cur = con.cursor()

    cur.execute(
        "INSERT INTO merchant_aliases (merchant_id, alias) VALUES (?, ?)",
        (merchant_id, alias)
    )
    return cur.lastrowid


def insert_transaction(
        con: sqlite3.Connection, transaction: Transaction
) -> int:
    category_id = transaction.category_id

    if transaction.merchant_id is not None:
        row = con.execute(
            "SELECT category_id FROM merchants WHERE merchant_id = ?",
            (transaction.merchant_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Merchant does not exist")

        category_id = row["category_id"]

    cur = con.cursor()

    cur.execute("""
        INSERT INTO transactions (
            merchant_id, category_id, transaction_date,
            transaction_hash, bank_transaction_id,
            amount_minor, currency, type,
            merchant_message, recipient, sender
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        transaction.merchant_id,
        category_id,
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


def update_transaction(con: sqlite3.Connection, transaction_id: int, merchant_id: int | None, category_id: int) -> int:
    if merchant_id is not None:
        row = con.execute(
            "SELECT category_id FROM merchants WHERE merchant_id = ?",
            (merchant_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Merchant does not exist")

        category_id = row["category_id"]

    cur = con.cursor()
    cur.execute("""
            UPDATE transactions 
            SET merchant_id=?, category_id=?
            WHERE transaction_id=?
        """,
                (merchant_id,
                 category_id,
                 transaction_id,)
                )

    return cur.rowcount


def upsert_transaction(con: sqlite3.Connection, transaction: Transaction) -> int:
    category_id = transaction.category_id
    if transaction.merchant_id is not None:
        row = con.execute(
            "SELECT category_id FROM merchants WHERE merchant_id = ?",
            (transaction.merchant_id,)
        ).fetchone()

        if row is None:
            raise ValueError("Merchant does not exist")

        category_id = row["category_id"]

    cursor = con.execute("""
            INSERT INTO transactions (
                transaction_hash,
                transaction_date,
                bank_transaction_id,
                amount_minor,
                currency,
                type,
                merchant_id,
                merchant_message,
                recipient,
                sender,
                category_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(transaction_hash) DO UPDATE SET
            category_id = excluded.category_id,
            merchant_id = excluded.merchant_id

      
    """, (
        transaction.transaction_hash,
        transaction.transaction_date.isoformat(),
        transaction.bank_transaction_id,
        transaction.amount_minor,
        transaction.currency,
        transaction.type,
        transaction.merchant_id,
        transaction.merchant_message,
        transaction.recipient,
        transaction.sender,
        category_id
    ))
    row = con.execute(
        "SELECT transaction_id FROM transactions WHERE transaction_hash = ?",
        (transaction.transaction_hash,)
    ).fetchone()

    return row["transaction_id"]


def delete_transaction(con: sqlite3.Connection, transaction_id: int) -> int:
    cur = con.cursor()
    cur.execute("DELETE FROM transactions WHERE transaction_id=?", (transaction_id,))
    return cur.rowcount


def get_transaction(con: sqlite3.Connection, transaction_id: int) -> Transaction | None:
    cur = con.execute("""
        SELECT transaction_id, merchant_id, 
        category_id, transaction_date, bank_transaction_id,
        amount_minor, currency, type, merchant_message,
        recipient, sender FROM transactions WHERE transaction_id=?
        """,
                      (transaction_id,))
    row = cur.fetchone()
    if row is None:
        return None
    data = dict(row)
    data["transaction_date"] = date.fromisoformat(data["transaction_date"])
    return Transaction(**dict(data))


def get_transactions(con: sqlite3.Connection) -> list[Transaction]:
    cur = con.execute("""
        SELECT transaction_id, merchant_id, 
        category_id, transaction_date, bank_transaction_id,
        amount_minor, currency, type,
        merchant_message, recipient, sender 
        FROM transactions 
    """)
    rows = cur.fetchall()
    transactions = []

    for row in rows:
        data = dict(row)
        data["transaction_date"] = date.fromisoformat(
            data["transaction_date"]
        )

        transactions.append(Transaction(**data))

    return transactions
