import sqlite3
from dataclasses import replace

import pdfplumber
import re
import json
# the command to clear is `cls` on Windows and `clear` on most everything else

from controller.parser import identify_transfer_category, identify_merchant, parse_main_values, parse_table_values
from database.db import initialize_database, get_connection, get_merchants, get_categories, \
    upsert_transaction
from model.db_models import Transaction

from view.view import show_statistics
from controller.patterns import (
    STATEMENT_PATTERNS,
    TRANSACTION_PATTERNS
)

year = 2026


def read_pdf(connection: sqlite3.Connection):
    start_pattern = r"(?m)^\d{2}\.\d{2}\.[ \t]+"

    transactions_calculated = []
    merchants = get_merchants(connection)
    categories = get_categories(connection)

    with open("transaction_filters.json", encoding="utf-8") as transaction_filters:
        TRANSACTION_FILTERS = json.load(transaction_filters)
        transaction_filters.close()

    results = {}

    with pdfplumber.open("statements/statement_26_05.pdf") as pdf:

        page_text = ""
        for p_page in pdf.pages:
            page_text += p_page.extract_text().replace("okamžitá", "")

        print(repr(page_text))

        for name, pattern_dict in STATEMENT_PATTERNS.items():
            value_type, pattern = pattern_dict.get("type", "str"), pattern_dict.get("pattern", "")

            match = re.search(pattern, page_text)
            if match:
                results[name] = parse_main_values(match, value_type)

        statement_year = results.get("date").get("end").year

        header = "Protiúčet nebo poznámka VS KS SS"

        start = page_text.find(header)

        if start == -1:
            raise ValueError("Transaction table not found")

        table_text = page_text[start + len(header):]
        matches = list(re.finditer(start_pattern, table_text))

        transaction_blocks = []

        for i, match in enumerate(matches):
            start = match.start()

            if i + 1 < len(matches):
                end = matches[i + 1].start()
            else:
                end = len(table_text)
            block = table_text[start:end].strip()
            transaction_blocks.append(block)

        recognized_transactions = 0
        overall_transactions = len(transaction_blocks)
        for t_block in transaction_blocks:
            flag = False
            for t_type, t_pattern in TRANSACTION_PATTERNS.items():
                x_match = re.search(t_pattern, t_block, re.IGNORECASE)

                if not x_match:
                    continue

                recognized_transactions += 1

                t_date = parse_table_values(x_match.group(1), "date", statement_year)
                counter_party = None
                if t_type in ["card_payment", "top_up"]:
                    t_bank_id = parse_table_values(x_match.group(2), "integer")
                    t_amount = parse_table_values(x_match.group(3), "decimal")
                else:
                    t_bank_id = parse_table_values(x_match.group(3), "integer")
                    counter_party = parse_table_values(x_match.group(2), "str")
                    t_amount = parse_table_values(x_match.group(4), "decimal")
                t_recipient = None
                t_sender = None
                merchant_message = None
                if t_type == "card_payment":
                    merchant_message = parse_table_values(x_match.group(5).lower(), "str")
                    t_merchant = identify_merchant(merchant_message, merchants)
                    t_category = t_merchant.category_id if t_merchant is not None else 0
                elif t_type in "top_up":
                    t_merchant = None
                    t_category = identify_transfer_category(t_type, t_amount, None, t_date, TRANSACTION_FILTERS)
                elif t_type in "sent":
                    t_merchant = None
                    t_sender = counter_party
                    t_category = identify_transfer_category(t_sender, t_amount, None, t_date, TRANSACTION_FILTERS)
                elif t_type in "sent_to_me":
                    t_merchant = None
                    t_sender = counter_party
                    t_category = identify_transfer_category(t_sender, t_amount, "incoming", t_date, TRANSACTION_FILTERS)
                elif t_type == "sent_from_me":
                    t_merchant = None
                    t_recipient = counter_party
                    t_category = identify_transfer_category(t_recipient, t_amount, "outgoing", t_date, TRANSACTION_FILTERS)
                else:
                    t_merchant = None
                    t_category = 0

                transaction = Transaction(
                    category_id=t_category,
                    merchant_id=t_merchant.merchant_id if t_merchant is not None else None,
                    transaction_date=t_date,
                    bank_transaction_id=t_bank_id,
                    amount_minor=round(t_amount*100),
                    currency="CZK",
                    type=t_type,
                    merchant_message=merchant_message,
                    recipient=t_recipient,
                    sender=t_sender,
                    transaction_id=None
                )
                transaction_id = upsert_transaction(connection, transaction)
                transaction.transaction_id = transaction_id
                transactions_calculated.append(transaction)

                flag = True
                break
            if not flag:
                print(t_block)
        for T in transactions_calculated:
            print(T)

        show_statistics(transactions_calculated, categories, results["date"])
        print("=========================================+====")
        print(f"Overall {overall_transactions}")
        print(f"Overall recognised {recognized_transactions}")
        print("=============================================")
        print(results)
        connection.commit()


def extract_transactions(pdf):
    pass

def categorize_transaction(transaction):
    pass

def calculate_monthly_expenses(transactions):
    pass


def main():
    # # Your program starts here
    # os.system('cls' if os.name == 'nt' else 'clear')
    connection = get_connection()
    initialize_database(connection)
    read_pdf(connection)
    connection.commit()
    connection.close()
    print("CSOB Expense Tracker")


if __name__ == "__main__":
    main()
