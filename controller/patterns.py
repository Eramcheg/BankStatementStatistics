STATEMENT_PATTERNS = {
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

TRANSACTION_PATTERNS = {
    "card_payment": (
        r"(\d{2}\.\d{2})\."
        r"[ \t]+Transakce[ \t]+platební[ \t]+kartou[ \t]+"
        r"(\d+[ \t]+)"
        r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"
        r"(-?\d+(?: \d{3})*,\d{2})\n"
        r"\d+[ \t]+\d+[ \t]+\d+\n"
        r"Místo:[ \t]*([^\r\n]+)"                 # Merchant
        # r"[^\d\n]+?( [\w\- ]+)?\n"                #
    ),
    "top_up": (
        r"(\d{2}\.\d{2})\.[ \t]+"                                           # Date
        r"Platba[ \t]+služeb[ \t]+mobilního[ \t]+operátora[ \t]+DOBÍJENÍ[ \t]+O2[ \t]+"    #
        r"(\d+[ \t]+)"
        r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"
        r"(-?\d+(?: \d{3})*,\d{2})\n"
    ),
    "sent": (
        r"(\d{2}\.\d{2})\.[ \t]+"
        r"Bezhotovostní[ \t]+převod[ \t]+EB[ \t]+" 
        r"([^\d\n]+?)[ \t]+"               # Sender name 
        r"(\d+[ \t]+)"                       # transaction number
        r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"  # Amount
        r"(-?\d+(?: \d{3})*,\d{2})\n"      # Balance
        ),
    "sent_to_me": (
        r"(\d{2}\.\d{2})\.[ \t]+"          # Date
        r"Příchozí[ \t]+úhrada[ \t]+"
        r"([^\d\n]+?)[ \t]+"               # Sender name
        r"(\d+[ \t]+)"
        r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"  # Amount
        r"(-?\d+(?: \d{3})*,\d{2})\n"      # Balance
        r"((?:\d+-)?\d+/\d{4})"            # Sender bank number
    ),
    "sent_from_me": (
        r"(\d{2}\.\d{2})\."                # Date
        r"[ \t]+Odchozí[ \t]+úhrada[ \t]+"
        r"([^\d\r\n]*?)[ \t]*"             # Recipient name
        r"(\d+[ \t]+)"
        r"(-?\d+(?: \d{3})*,\d{2})[ \t]+"  # Amount
        r"(-?\d+(?: \d{3})*,\d{2})\n"      # Balance
        r"((?:\d+-)?\d+/\d{4})"            # Recipient bank number
    ),
}