from database.db import initialize_database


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