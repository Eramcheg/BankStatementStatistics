import pdfplumber
import re
import json
# the command to clear is `cls` on Windows and `clear` on most everything else
from decimal import Decimal
from datetime import datetime

from controller.parser import identify_transfer_category, identify_merchant
from model.models import Transaction
from view.view import show_statistics
from controller.patterns import (
    STATEMENT_PATTERNS,
    TRANSACTION_PATTERNS
)

year = 2026


def read_pdf():
    start_pattern = r"(?m)^\d{2}\.\d{2}\.[ \t]+"

    transactions_calculated = []

    with open("merchants.json") as json_data:
        merchants = json.load(json_data)
        json_data.close()

    with open("transaction_filters.json") as transaction_filters:
        TRANSACTION_FILTERS = json.load(transaction_filters)
        transaction_filters.close()

    results = {}

    with pdfplumber.open("statements/statement_26_07.pdf") as pdf:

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
                second_party = None
                if t_type in ["card_payment", "top_up"]:
                    t_amount = parse_table_values(x_match.group(2), "decimal")
                else:
                    second_party = parse_table_values(x_match.group(2), "str")
                    t_amount = parse_table_values(x_match.group(3), "decimal")
                t_recipient = None
                t_sender = None
                merchant_message = None
                if t_type == "card_payment":
                    merchant_message = parse_table_values(x_match.group(4).lower(), "str")
                    t_merchant = identify_merchant(merchant_message, merchants)
                    t_category = merchants.get(t_merchant, {}).get('category', 'Other')
                elif t_type in "sent_to_me":
                    t_merchant = None
                    t_sender = second_party
                    t_category = identify_transfer_category(t_sender, t_amount, "incoming", t_date, TRANSACTION_FILTERS)
                elif t_type == "sent_from_me":
                    t_merchant = None
                    t_recipient = second_party
                    t_category = identify_transfer_category(t_recipient, t_amount, "outgoing", t_date, TRANSACTION_FILTERS)
                else:
                    t_merchant = "Other"
                    t_category = "Other"

                transactions_calculated.append(Transaction(
                    date=t_date,
                    amount=t_amount,
                    currency="CZK",
                    type=t_type,
                    merchant=t_merchant,
                    merchant_message=merchant_message,
                    category=t_category,
                    sender=t_sender,
                    recipient=t_recipient
                ))
                flag = True
                break
            if not flag:
                print(t_block)
        for T in transactions_calculated:
            print(T)

        show_statistics(transactions_calculated, merchants, results["date"])
        print("=============================================")
        print(f"Overall {overall_transactions}")
        print(f"Overall recognised {recognized_transactions}")
        print("=============================================")
        print(results)


def parse_main_values(match, value_type, statement_year=0):
    if value_type == "str":
        return match.group(1)

    elif value_type == "decimal":
        value = match.group(1)
        value = value.replace(" ", "").replace("\xa0", "")
        value = value.replace(",", ".")
        return Decimal(value)

    elif value_type == "date":
        date = match.replace(" ", "")

        return datetime.strptime(f"{date}.{statement_year}", "%d.%m.%Y").date(),

    elif value_type == "date_range":
        start = match.group(1).replace(" ", "")
        end = match.group(2).replace(" ", "")

        return {
            "start": datetime.strptime(start, "%d.%m.%Y").date(),
            "end": datetime.strptime(end, "%d.%m.%Y").date(),
        }

    raise ValueError(f"Unknown type: {value_type}")





def parse_table_values(string, value_type, statement_year=0):
    if value_type == "str":
        return str(string)

    elif value_type == "decimal":
        value = string.replace(" ", "").replace("\xa0", "")
        value = value.replace(",", ".")
        return Decimal(value)

    elif value_type == "date":
        date = string.replace(" ", "")

        return datetime.strptime(f"{date}.{statement_year}", "%d.%m.%Y").date()

    raise ValueError(f"Unknown type: {value_type}")


def extract_transactions(pdf):
    pass

def categorize_transaction(transaction):
    pass

def calculate_monthly_expenses(transactions):
    pass


def main():
    # # Your program starts here
    # os.system('cls' if os.name == 'nt' else 'clear')
    read_pdf()
    print("CSOB Expense Tracker")


if __name__ == "__main__":
    main()
