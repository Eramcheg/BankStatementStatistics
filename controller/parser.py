from datetime import datetime
from decimal import Decimal

from model.db_models import Merchant


def identify_merchant(m_message, merchants: list[Merchant]) -> Merchant | None:
    message = m_message.casefold()

    for merchant in merchants:
        for keyword in merchant.aliases:
            if keyword.casefold() in message:
                return merchant
    return None


def identify_transfer_category(name, amount, direction, date, rules):
    name = name.strip().casefold()
    t_date = date
    if not direction:
        direction = "incoming" if amount > 0 else "outgoing"

    for rule in rules.get(direction, []):
        names = {n.strip().casefold() for n in rule["names"]}
        date_from = datetime.strptime(rule.get("date_from", "1000-01-01"), "%Y-%m-%d").date()
        date_to = datetime.strptime(rule.get("dates_to", "3000-01-01"), "%Y-%m-%d").date()
        if date_from >= t_date >= date_to:
            continue
        if name not in names:
            continue
        if amount < rule.get("min_amount", float("-inf")) or amount > rule.get("max_amount", float("inf")):
            continue
        return rule.get("category", 0)
    return 0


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

    elif value_type == "integer":
        value = string.replace(" ", "").replace("\xa0", "")
        value = value.replace(",", ".")
        return int(value)

    elif value_type == "date":
        date = string.replace(" ", "")

        return datetime.strptime(f"{date}.{statement_year}", "%d.%m.%Y").date()

    raise ValueError(f"Unknown type: {value_type}")
