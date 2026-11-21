import pdfplumber
import re
# the command to clear is `cls` on Windows and `clear` on most everything else
from decimal import Decimal
from datetime import datetime
from models import Transaction
from view import show_statistics
year = 2026

def read_pdf():
    start_pattern = r"(?m)^\d{2}\.\d{2}\.[ \t]+"
    patterns = {
        "date": {
            "pattern": r"Období:\s*(\d{1,2}\.\s*\d{1,2}\.\s*\d{4})\s*-\s*(\d{1,2}\.\s*\d{1,2}\.\s*\d{4})",
            "type": "date_range"
        },
        "currency": {
            "pattern": r"Měna:\s(\w+)",
            "type": "str"
        },
        "initial_balance": {
            "pattern": r"Počáteční zůstatek:\s*([\d ]+,\d{2})",
            "type": "decimal",
        },
        "final_balance": {
            "pattern": r"Konečný zůstatek:\s*([\d ]+,\d{2})",
            "type": "decimal",
        },
        "total_income": {
            "pattern": r"Celkové příjmy:\s*([\d ]+,\d{2})",
            "type": "decimal",
        },
        "total_expenses": {
            "pattern": r"Celkové výdaje:\s*([\d ]+,\d{2})",
            "type": "decimal",
        }
    }
    transaction_patterns = {
        "card_payment": (
            r"(\d{2}\.\d{2})\."
            r"[ \t]+Transakce[ \t]+platební[ \t]+kartou[ \t]+"
            r"\d+[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})\n"
            r"\d+[ \t]+\d+[ \t]+\d+\n"
            r"Místo:[ \t]*([^\r\n]+)"                 # Merchant
            # r"[^\d\n]+?( [\w\- ]+)?\n"                #
        ),
        "top_up": (
            r"(\d{2}\.\d{2})\.[ \t]+"                                           # Date
            r"Platba[ \t]+služeb[ \t]+mobilního[ \t]+operátora[ \t]+DOBÍJENÍ[ \t]+O2[ \t]+"    #
            r"\d+[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})\n"
        ),
        # "savings_got": r"(\d{2}\.\d{2})\.\s+Bezhotovostní\s+převod\s+EB\s+[",
        "sent_to_me": (
            r"(\d{2}\.\d{2})\.[ \t]+"          # Date
            r"Příchozí[ \t]+úhrada[ \t]+"
            r"([^\d\n]+?)[ \t]+"               # Sender name
            r"\d+[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"  # Amount
            r"(-?\d+(?: \d{3})*,\d{2})\n"      # Balance
            r"((?:\d+-)?\d+/\d{4})"            # Sender bank number
        ),
        "sent_from_me": (
            r"(\d{2}\.\d{2})\."                # Date
            r"[ \t]+Odchozí[ \t]+úhrada[ \t]+"
            r"([^\d\r\n]*?)[ \t]*"             # Recipient name
            r"\d+[ \t]+"
            r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"  # Amount
            r"(-?\d+(?: \d{3})*,\d{2})\n"      # Balance
            r"((?:\d+-)?\d+/\d{4})"            # Recipient bank number
        ),
        }
    transactions_calculated = []
    merchants = {

        # Groceries
        "Lidl": ["lidl"],
        "Albert": ["albert"],
        "Billa": ["billa"],
        "Kaufland": ["kaufland"],
        "Spar": ["spar"],
        "Mix Markt": ["mix markt"],
        "Zabka": ["zabka"],
        "Supermarket": ["supermarket"],
        "Tesco": ["tesco"],

        # Fast food
        "KFC": ["kfc"],
        "Burger King": ["bk palladium", "bk", "bk praha"],
        "McDonalds": ["mcdonald", "mcd"],
        "Bageterie": ["bageterie", "bb"],
        "Burgers": ["burgers"],
        "Pizzeria": ["pizzeria"],

        # Cafes and restaurants
        "Kavarna": ["kavarna"],
        "Bistro": ["bistro"],
        "Gasperini": ["gasperini"],
        "Gelateria": ["gelateria"],
        "Restaurace": ["restaurace"],

        # Clothing
        "Celio": ["celiostore.cz", "celio"],
        "Reserved": ["reserved"],
        "H&M": ["hm"],

        # Toiletries and medicine
        "DM": ["dm", "dm dekuje za vas naku"],
        "Benu": ["benu"],

        # Technology
        "Alza": ["alza.cz"],

        # Music
        "Kytary": ["kytary.cz"],
        "Muziker": ["muziker"],

        # Sport
        "YMCA": ["ymca"],

        # Education
        "Preply": ["preply"],

        # Airlines
        "Ryanair": ["ryanair"],
        "Smartwings": ["https://www.smartwings/", "smartwings"],
        "SAS": ["sas"],

        # Trains
        "RegioJet": ["regiojet.cz", "regiojet"],
        "Ceske Drahy": ["www.cd.cz/eshop/"],
        "Trenitalia": ["trenitalia"],

        # Buses
        "FlixBus": ["flixbus", "flix"],
        "Liburnija": ["liburnija"],

        # Accommodation
        "Booking": ["booking.com"],

        # Other travel expenses
        "Ceske Pojisteni": ["ceskepojisteni"],
        "Chram": ["chram"],
        "PID Litacka": ["pidlitacka"],

        # Miscellaneous
        "Albi": ["albi"],
        "Action": ["action"],
        "Luxor": ["luxor"],
        "Suvenyr": ["suvenyr"],

    }
    categories = {
        # Groceries
        "Lidl": "groceries",
        "Albert": "groceries",
        "Billa": "groceries",
        "Kaufland": "groceries",
        "Spar": "groceries",
        "Mix Markt": "groceries",
        "Zabka": "groceries",
        "Supermarket": "groceries",
        "Tesco": "groceries",

        # Fast food
        "KFC": "fast_food",
        "Burger King": "fast_food",
        "McDonalds": "fast_food",
        "Bageterie": "fast_food",
        "Burgers": "fast_food",
        "Pizzeria": "fast_food",

        # Cafes and restaurants
        "Kavarna": "cafes",
        "Bistro": "cafes",
        "Gasperini": "cafes",
        "Gelateria": "cafes",
        "Restaurace": "cafes",

        # Clothing
        "Celio": "clothing",
        "Reserved": "clothing",
        "H&M": "clothing",

        # Toiletries and medicine
        "DM": "toiletries",
        "Benu": "medicine",

        # Technology
        "Alza": "tech",

        # Music
        "Kytary": "music",
        "Muziker": "music",

        # Sport
        "YMCA": "sport",

        # Education
        "Preply": "education",

        # Airlines
        "Ryanair": "airlines",
        "Smartwings": "airlines",
        "SAS": "airlines",

        # Trains
        "RegioJet": "trains",
        "Ceske Drahy": "trains",
        "Trenitalia": "trains",

        # Buses
        "FlixBus": "buses",
        "Liburnija": "buses",

        # Accommodation
        "Booking": "accommodation",

        # Other travel expenses
        "Ceske Pojisteni": "traveling",
        "Chram": "traveling",
        "PID Litacka": "traveling",

        # Miscellaneous
        "Albi": "miscellaneous",
        "Action": "miscellaneous",
        "Luxor": "miscellaneous",
        "Suvenyr": "miscellaneous",

        # Other transaction categories
        "Other": "other",
        "outgoing payment": "outgoing payment",
        "incoming payment": "incoming payment",
        "Rent": "rent",
    }

    results = {}

    with pdfplumber.open("statements/statement_26_07.pdf") as pdf:

        page_text = ""
        for p_page in pdf.pages:
            page_text += p_page.extract_text().replace("okamžitá", "")

        print(repr(page_text))

        for name, pattern_dict in patterns.items():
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
            for t_type, t_pattern in transaction_patterns.items():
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
                elif t_type in "sent_to_me":
                    t_merchant = None
                    t_sender = second_party
                    if t_sender.casefold() in ["kyrylo buryk", "andrii kulahin"] and t_amount > 2000:
                        t_category = "rent"
                    else:
                        t_category = "incoming payment"
                elif t_type == "sent_from_me":
                    t_merchant = None
                    t_recipient = second_party
                    if t_recipient.casefold() == "jana kotrbová":
                        t_category = "rent"
                    else:
                        t_category = "outgoing_payment"
                else:
                    t_merchant = "Other"

                if t_merchant:
                    t_category = categories.get(t_merchant, "Other")
                if t_category == "other":
                    print(t_block)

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
            # if not flag:
            #     print(t_block)
        for T in transactions_calculated:
            print(T)

        show_statistics(transactions_calculated, categories, results["date"])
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


def identify_merchant(m_message, merchants):
    message = m_message.casefold()

    for merchant, m_keywords in merchants.items():
        for keyword in m_keywords:
            if keyword.casefold() in message:
                return merchant
    return "Other"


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
